"""Qualification, comparaison, score et pack sur une petite extraction fictive."""

import gzip
import json
from pathlib import Path

import duckdb
import pytest
from openpyxl import load_workbook

from prospection import geo, pack, score
from prospection.diff import compare
from prospection.ingest import bodacc, rpps
from prospection.qualify import qualify

# l'extraction réelle a aussi les colonnes que l'outil ne lit plus (v5.3 : e-mail) : elles restent dans le jeu de test
TOUTES = {**rpps.PERSONNE_ACTIVITE_COLUMNS, **{v: k for k, v in rpps.NON_LUES.items()}}
HEADER = list(TOUTES)
COL = {v: k for k, v in TOUTES.items()}

# Dijon et deux communes voisines ; Paris hors rayon
COMMUNES = [
    {"code": "21231", "nom": "Dijon", "centre": {"type": "Point", "coordinates": [5.0415, 47.3220]}},
    {"code": "21617", "nom": "Talant", "centre": {"type": "Point", "coordinates": [4.9989, 47.3364]}},
    {"code": "21171", "nom": "Chenôve", "centre": {"type": "Point", "coordinates": [5.0047, 47.2885]}},
    {"code": "75056", "nom": "Paris", "centre": {"type": "Point", "coordinates": [2.3488, 48.8534]}},
]


def act(rpps_id, site, commune="21231", cp="21000", *, mode="L", genre="GENR01", role="FON-01",
        secteur="SA07", prof="40", siret="", nom="DUPONT", prenom="JEAN", savoir=""):
    return {
        "rpps": rpps_id, "id_structure": site, "code_commune": commune, "code_postal": cp,
        "code_mode_exercice": mode, "code_genre_activite": genre, "code_role": role,
        "code_secteur": secteur, "code_profession": prof, "siret": siret, "nom": nom, "prenom": prenom,
        "raison_sociale": f"Cabinet {site}", "voie": f"RUE {site}", "commune": "Dijon", "savoir_faire": savoir,
    }


def write_snapshot(root: Path, day: str, rows: list[dict]) -> Path:
    folder = root / day
    folder.mkdir(parents=True)
    lines = ["|".join(HEADER)] + ["|".join(r.get(TOUTES[h], "") for h in HEADER) for r in rows]
    with gzip.open(folder / "personne-activite.txt.gz", "wt", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return folder


OLD = [
    act("A", "S1"), act("B", "S2", role="FON-02", secteur="SA09"), act("C", "S3"),
    act("O", "S9", savoir="Orthopédie dento-faciale"),
]
NEW = [
    act("A", "S1"),
    act("B", "S2", role="FON-02", secteur="SA09", siret="12345678900011"),
    act("D", "S2", role="FON-02", secteur="SA09", nom="MARTIN", prenom="claire-marie"),
    act("C", "S4", commune="21617", cp="21300"),
    act("E", "S5", mode="S", role="FON-33", secteur="SA05", commune="21171", cp="21300"),  # centre de santé
    act("R", "S6", genre="GENR03", role="FON-22"),                                       # remplaçant : exclu
    act("X", "S7", prof="10"),                                                           # médecin : exclu
    act("P", "S8", commune="75056", cp="75001"),                                          # hors rayon
    act("O", "S9", savoir="Orthopédie dento-faciale"),                                   # ODF seul
]


@pytest.fixture
def env(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    write_snapshot(raw / "rpps", "2026-11-01", OLD)
    write_snapshot(raw / "rpps", "2026-12-01", NEW)
    bfolder = raw / "bodacc" / "2026-11-20"
    bfolder.mkdir(parents=True)
    notice = {"id": "A1", "dateparution": "2026-11-20", "numerodepartement": "21", "familleavis": "creation",
              "commercant": "SELARL DES DOCTEURS DUPONT", "registre": ["123456789", "123 456 789"],
              "typeavis": "annonce", "listepersonnes": '{"activite": "chirurgien-dentiste"}'}
    with gzip.open(bfolder / "annonces.jsonl.gz", "wt", encoding="utf-8") as f:
        f.write(json.dumps(notice) + "\n")
    ref = tmp_path / "communes.json.gz"
    with gzip.open(ref, "wt", encoding="utf-8") as f:
        json.dump(COMMUNES, f)
    monkeypatch.setattr(rpps, "RAW_DIR", raw)
    monkeypatch.setattr(bodacc, "RAW_DIR", raw)
    monkeypatch.setattr(score, "REF_PATH", ref)
    return tmp_path


def test_departement():
    assert geo.departement("21231") == "21"
    assert geo.departement("2A004") == "2A"
    assert geo.departement("97411") == "974"
    assert geo.departement(None, "20000") == "2A"
    assert geo.departement(None, "20200") == "2B"
    assert geo.departement("", "") is None


def test_qualify_keeps_decision_makers_and_centres(env):
    con = duckdb.connect()
    qualify(con, rpps.snapshots()[-1])
    sites = dict(con.sql("SELECT id_structure, nb_decideurs FROM sites").fetchall())
    assert set(sites) == {"S1", "S2", "S4", "S5", "S8", "S9"}  # S6 remplaçant, S7 médecin exclus
    assert sites["S2"] == 2 and sites["S5"] == 0
    assert con.sql("SELECT siren FROM sites WHERE id_structure = 'S2'").fetchall() == [("123456789",)]


def test_compare_statuses(env):
    con = duckdb.connect()
    old, new = rpps.snapshots()
    qualify(con, old, prefix="old_")
    qualify(con, new)
    compare(con, "old_sites", "sites")
    statut = dict(con.sql("SELECT id_structure, statut FROM diff").fetchall())
    assert statut["S1"] == "existant"
    assert statut["S2"] == "nouveau"      # décideur D arrivé
    assert statut["S4"] == "déménagé"     # C venait de S3
    assert statut["S3"] == "remplacé"     # C est parti en S4 (succession à une autre adresse)
    assert statut["S5"] == "nouveau"      # centre inconnu


def test_cabinets_radius_score_and_opposition(env):
    ctx = pack.prepare()
    cabs = pack.fetch_cabinets(ctx, lab_commune="21231", rayon_km=30, prefix="T")
    by_id = {c["id_cabinet"]: c for c in cabs}
    assert "S8" not in by_id                              # Paris hors rayon
    assert by_id["S2"]["bodacc_signal"] == "creation"     # jointure SIREN
    assert cabs[0]["id_cabinet"] == "S2" and cabs[0]["code"] == "T-001"
    assert by_id["S9"]["score"] < by_id["S1"]["score"]   # ODF seul pénalisé
    assert "Claire-Marie MARTIN" in by_id["S2"]["decideurs"]

    opp = env / "opposition.csv"
    opp.write_text("rpps;id_structure;siret\nA;;\n;S4;\n", encoding="utf-8")
    ids = {c["id_cabinet"] for c in pack.fetch_cabinets(ctx, lab_commune="21231", rayon_km=30, prefix="T",
                                                        opposition=opp)}
    assert "S1" not in ids and "S4" not in ids and "S2" in ids


def test_pack_build_end_to_end(env, monkeypatch):
    monkeypatch.setattr(pack, "DATA_DIR", env)
    client = env / "clients" / "test"
    client.mkdir(parents=True)
    toml = (Path(__file__).parents[1] / "templates" / "labo.example.toml").read_text(encoding="utf-8")
    (client / "labo.toml").write_text(toml, encoding="utf-8")
    out = pack.build(client / "labo.toml", out_dir=env / "pack", docx=False)
    for name in ["P1-liste-qualifiee.xlsx", "P1-liste-qualifiee.csv", "P3-script-appel.pdf",
                 "P4-tableau-de-suivi.xlsx", "P5-kit-rgpd.pdf", "LISEZ-MOI.txt",
                 "P2-courriers/courriers-nouvelle-installation.pdf", "P2-courriers/courriers-presentation.pdf"]:
        assert (out / name).exists(), name
    wb = load_workbook(out / "P4-tableau-de-suivi.xlsx")
    assert wb["Suivi"]["I2"].value == '=IF(H2="","",H2+7)'
    assert {"Suivi", "Opposition", "Indicateurs"} <= set(wb.sheetnames)
    assert "Source : RPPS" in (out / "P1-liste-qualifiee.csv").read_text(encoding="utf-8-sig")


def _sites(con, nom, lignes):
    con.execute(f"CREATE TABLE {nom} (id_structure VARCHAR, adresse VARCHAR, code_postal VARCHAR, "
                "rpps_decideurs VARCHAR[], rpps_praticiens VARCHAR[])")
    for ligne in lignes:
        con.execute(f"INSERT INTO {nom} VALUES (?, ?, ?, ?, ?)", list(ligne))


def test_compare_succession():
    """Cas réel (CABINET DU DR MAGNAN, 19 -> 20/11/2026) : le RPPS scinde un cabinet en une structure par
    praticien, à la même adresse réécrite. Ni nouveau, ni déménagé, ni disparu."""
    con = duckdb.connect()
    _sites(con, "old_s", [("X", "225 RUE PACCARD", "74400", ["r1"], ["r1", "r2"]),
                          ("M", "4 rue des reservoirs", "94410", ["r3"], ["r3"]),
                          ("F", "27 RUE LECLERC", "76410", [], ["r4"]),
                          ("G", "27 rue du Maréchal Leclerc", "76410", ["r5"], ["r5"]),
                          ("S", "1 rue a", "21000", ["r6"], ["r6", "r7"])])
    _sites(con, "new_s", [("Y1", "225 Rue du Docteur Paccard", "74400", ["r1"], ["r1"]),
                          ("Y2", "225 Rue du Docteur Paccard", "74400", ["r2"], ["r2"]),
                          ("N", "24 avenue des canadiens", "94410", ["r3"], ["r3"]),
                          ("G", "27 rue du Maréchal Leclerc", "76410", ["r5"], ["r5", "r4"]),
                          ("T", "9 rue b", "21000", ["r8"], ["r8", "r7"])])
    compare(con, "old_s", "new_s")
    statut = dict(con.sql("SELECT id_structure, statut FROM diff").fetchall())
    assert statut["Y1"] == statut["Y2"] == "existant" and statut["X"] == "remplacé"
    assert statut["N"] == "déménagé" and statut["M"] == "remplacé"
    assert statut["G"] == "existant" and statut["F"] == "remplacé"           # fusion à la même adresse
    assert statut["T"] == "nouveau" and statut["S"] == "disparu"              # salarié r7 parti : pas une reprise
    meme = {(a, n): m for a, n, m in con.sql("SELECT * FROM diff_succession").fetchall()}
    assert meme[("X", "Y1")] and meme[("X", "Y2")] and not meme[("M", "N")]


def test_compare_rattachement_vu_par_l_historique():
    """Cas réel (Cabinet du Dr CHABBERT -> SELAS DR CHABBERT, 25/11/2026) : la praticienne était sans
    structure à l'extraction précédente ; l'historique voit la reprise : la SELAS n'est pas « nouveau »."""
    con = duckdb.connect()
    _sites(con, "old_s", [("U", "9 rue u", "21000", ["r9"], ["r9"])])
    _sites(con, "new_s", [("U", "9 rue u", "21000", ["r9"], ["r9"]),
                          ("L2", "884 Avenue du Chemin Neuf", "34190", ["r3"], ["r3"]),
                          ("Z", "1 rue z", "21000", ["r7"], ["r7"])])
    con.execute("CREATE TABLE hs AS SELECT 'L' AS id_ancien, 'L2' AS id_nouveau, true AS meme_adresse")
    con.execute("CREATE TABLE hp AS SELECT 'L' AS id_structure, 'r3' AS rpps")
    compare(con, "old_s", "new_s", hist_succ="hs", hist_prat="hp")
    statut = dict(con.sql("SELECT id_structure, statut FROM diff").fetchall())
    assert statut == {"U": "existant", "L2": "existant", "Z": "nouveau"}
    compare(con, "old_s", "new_s")
    assert dict(con.sql("SELECT id_structure, statut FROM diff").fetchall())["L2"] == "nouveau"


def test_apparitions_heritent_des_reprises(tmp_path, monkeypatch):
    """apparu_le d'une structure qui en reprend une autre (de proche en proche) = celui de la plus ancienne."""
    from prospection import perimetre

    ids = {"2026-11-01": ["A", "B"], "2026-11-02": ["A1", "B"], "2026-11-03": ["A2", "B", "C"]}
    chemins = {}
    for jour, liste in ids.items():
        (tmp_path / jour).mkdir()
        p = tmp_path / f"{jour}.parquet"
        duckdb.sql("SELECT unnest(?::VARCHAR[]) AS id_structure", params=[liste]).write_parquet(str(p))
        chemins[jour] = p
    monkeypatch.setattr(perimetre, "structure_ids", lambda snap: chemins[snap.name])
    con = duckdb.connect()
    perimetre.load_apparitions(con, [tmp_path / j for j in ids], successions=[("A", "A1"), ("A1", "A2")])
    apparu = {i: str(d) for i, d in con.sql("SELECT * FROM apparitions").fetchall()}
    assert apparu["A2"] == apparu["A1"] == apparu["A"] == "2026-11-01" and apparu["C"] == "2026-11-03"
