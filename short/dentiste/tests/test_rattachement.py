"""R1.2 : stock Sirene archivé et rattachement des cabinets de groupe (données fictives)."""

import gzip
import json

import duckdb
import pytest
from openpyxl import load_workbook

from prospection import diffusion, historique, rattachement
from prospection.ingest import sirene_stock

ETAB = ["siren", "siret", "statutDiffusionEtablissement", "etatAdministratifEtablissement",
        "activitePrincipaleEtablissement", "activitePrincipaleNAF25Etablissement", "numeroVoieEtablissement",
        "indiceRepetitionEtablissement", "typeVoieEtablissement", "libelleVoieEtablissement",
        "codePostalEtablissement", "codeCommuneEtablissement", "denominationUsuelleEtablissement",
        "enseigne1Etablissement", "enseigne2Etablissement", "enseigne3Etablissement"]
UL = ["siren", "statutDiffusionUniteLegale", "etatAdministratifUniteLegale", "categorieJuridiqueUniteLegale",
      "denominationUniteLegale", "denominationUsuelle1UniteLegale", "denominationUsuelle2UniteLegale",
      "denominationUsuelle3UniteLegale"]


def _parquet(con, path, colonnes, lignes):
    vals = ", ".join("(" + ", ".join("NULL" if v is None else "'" + str(v).replace("'", "''") + "'" for v in r) + ")"
                     for r in lignes)
    con.execute(f"COPY (SELECT * FROM (VALUES {vals}) t({', '.join(colonnes)})) TO '{path}' (FORMAT parquet)")
    raw = path.read_bytes()
    with gzip.open(str(path) + ".gz", "wb") as f:
        f.write(raw)
    path.unlink()


def _etab(siren, nic, num, voie, cp="21000", typ="RUE", naf="86.23Z", diff="O"):
    return [siren, siren + nic, diff, "A", naf, None, num, None, typ, voie, cp, "21231", None, None, None, None]


@pytest.fixture
def monde(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    snap = raw / "sirene-stock" / "2026-12-01"
    snap.mkdir(parents=True)
    monkeypatch.setattr(sirene_stock, "RAW_DIR", raw)
    monkeypatch.setattr(sirene_stock, "DATA_DIR", tmp_path)
    monkeypatch.setattr(rattachement, "CACHE", tmp_path / "cache" / "rattachement")
    monkeypatch.setattr(rattachement, "DOSSIER", tmp_path / "out" / "analyse-groupes")
    con = duckdb.connect()
    _parquet(con, snap / "etablissements.parquet", ETAB, [
        _etab("111111111", "00011", "10", "DE LA PAIX"),       # SELARL portant le nom MARTIN : classe A
        _etab("222222222", "00012", "5", "DES LILAS"),         # SCM sans nom de praticien : B
        _etab("333333333", "00013", "5", "DES LILAS"),         # 2e société à la même adresse que… (voir C)
        _etab("444444444", "00014", "8", "DU PORT"),           # société d'exercice d'un confrère : B douteux
        _etab("555555555", "00015", "8", "DU PORT", diff="P"),  # diffusion partielle : jamais rattachée
        _etab("666666666", "00016", "3", "HAUTE"),
        _etab("777777777", "00017", "3", "HAUTE"),             # deux sociétés : C plusieurs
    ])
    _parquet(con, snap / "unites.parquet", UL, [
        ["111111111", "O", "A", "5485", "SELARL MARTIN", None, None, None],
        ["222222222", "O", "A", "6589", "SCM LES LILAS", None, None, None],
        ["333333333", "O", "A", "6540", "SCI LILAS", None, None, None],      # SCI : pas candidate
        ["444444444", "O", "A", "5485", "SELARL DURAND", None, None, None],
        ["555555555", "P", "A", "5485", "[ND]", None, None, None],
        ["666666666", "O", "A", "5485", "SELARL A", None, None, None],
        ["777777777", "O", "A", "6589", "SCM B", None, None, None],
    ])
    hist = tmp_path / "historique"
    jour = hist / "snapshots" / "2026-12-20"
    jour.mkdir(parents=True)
    monkeypatch.setattr(historique, "racine", lambda: hist)
    monkeypatch.setattr(historique, "couverture", lambda: ("2026-11-19", "2026-12-20"))
    con.execute(f"""COPY (SELECT * FROM (VALUES
        ('G1', '21', 'SA08', '10 RUE DE LA PAIX', '21000', '21231', 'Dijon', NULL, 2, ['P1', 'P2'],
         [{{'prenom': 'Anne', 'nom': 'Martin'}}, {{'prenom': 'Paul', 'nom': 'Petit'}}]),
        ('G2', '21', 'SA08', '5 RUE DES LILAS', '21000', '21231', 'Dijon', NULL, 2, ['P3', 'P4'],
         [{{'prenom': 'Luc', 'nom': 'Roux'}}, {{'prenom': 'Eva', 'nom': 'Blanc'}}]),
        ('G3', '21', 'SA08', '8 RUE DU PORT', '21000', '21231', 'Dijon', NULL, 1, ['P5'],
         [{{'prenom': 'Max', 'nom': 'Noir'}}]),
        ('G4', '21', 'SA08', '3 RUE HAUTE', '21000', '21231', 'Dijon', NULL, 1, ['P6'],
         [{{'prenom': 'Léa', 'nom': 'Vert'}}]),
        ('G5', '21', 'SA08', '1 RUE BASSE', '21000', '21231', 'Dijon', NULL, 1, ['P7'],
         [{{'prenom': 'Ugo', 'nom': 'Gris'}}]),
        ('S1', '21', 'SA09', '8 RUE DU PORT', '21000', '21231', 'Dijon', '44444444400014', 1, ['P9'],
         [{{'prenom': 'Zoé', 'nom': 'Durand'}}]),
        ('I1', '21', 'SA07', '2 RUE BASSE', '21000', '21231', 'Dijon', NULL, 1, ['P8'],
         [{{'prenom': 'Ida', 'nom': 'Brun'}}]),
        ('C1', '21', 'SA05', '9 RUE BASSE', '21000', '21231', 'Dijon', NULL, 3, ['P10'],
         [{{'prenom': 'Eli', 'nom': 'Bleu'}}])
      ) t(id_structure, departement, code_secteur, adresse, code_postal, code_commune, commune, siret_rpps,
          nb_praticiens, rpps_praticiens, praticiens_liste)) TO '{jour / "structures.parquet"}' (FORMAT parquet)""")
    monkeypatch.setattr(rattachement, "_signaux", lambda an: {"Tous les signaux positifs": [
        {"id_structure": "G1", "type_structure": "cabinet de groupe", "categorie": "installation",
         "fiabilite": "probable"},
        {"id_structure": "I1", "type_structure": "cabinet individuel", "categorie": "installation",
         "fiabilite": "probable"}]})
    return tmp_path


def test_classes_et_nature(monde):
    an = rattachement.Analyse()
    r = an.resultats
    assert (r["G1"].classe, r["G1"].type_societe, r["G1"].douteux, r["G1"].denomination) == \
        ("A", "SEL", False, "SELARL MARTIN")
    assert (r["G2"].classe, r["G2"].type_societe, r["G2"].siren) == ("B", "SCM", "222222222")   # la SCI n'est pas candidate
    assert (r["G3"].classe, r["G3"].douteux, r["G3"].strict) == ("B", True, False)   # partielle ignorée, confrère
    assert (r["G4"].classe, r["G4"].raison) == ("C", "plusieurs")
    assert r["G5"].classe == "N"
    assert an.nature() == {"G1": "livrable", "G2": "livrable", "G3": "indice", "G4": "indice", "G5": "indice",
                           "S1": "livrable", "I1": "indice", "C1": "livrable"}


def test_executer_rapport_sans_noms_et_classeur(monde):
    out = rattachement.executer()
    assert (out["A"], out["B"], out["C"], out["N"], out["douteux"], out["strict"]) == (1, 2, 1, 1, 1, 2)
    texte = (monde / "out" / "analyse-groupes" / "rapport-rattachement.md").read_text()
    assert "Méthode stricte (D8) : 2 (40,0 %)" in texte
    for nom in ("MARTIN", "Martin", "ROUX", "DURAND", "Durand"):
        assert nom not in texte
    cache = json.loads((monde / "cache" / "rattachement" / "2026-12-20.json").read_text())
    assert cache["nature"]["G1"] == "livrable" and "praticiens_liste" not in json.dumps(cache)
    assert rattachement.charger()["stock"] == "2026-12-01"
    xlsx, guide = (monde / "out" / "analyse-groupes" / f"verification-rattachements.{x}" for x in ("xlsx", "html"))
    ws = load_workbook(xlsx)["À vérifier"]
    entetes = [c.value for c in ws[1]]
    assert ws.max_row == 4 and "verdict" in entetes and not {"nom", "praticien", "praticiens"} & set(entetes)
    assert guide.read_text().count("verdict") >= 1
    # un verdict saisi : le classeur n'est plus jamais réécrit
    ws.cell(2, entetes.index("verdict") + 1).value = "même cabinet"
    ws.parent.save(xlsx)
    assert rattachement.executer()["verification"] is None
    assert load_workbook(xlsx)["À vérifier"].cell(2, entetes.index("verdict") + 1).value == "même cabinet"


def test_diffusion_lit_le_stock(monde, monkeypatch):
    monkeypatch.setattr(diffusion, "DATA_DIR", monde)
    sirene_stock._diffusion.cache_clear()
    assert diffusion.verifier(["55555555500015", "11111111100011", "99999999900099"]) == {
        "55555555500015": diffusion.MOTIF_PARTIELLE, "11111111100011": None}


LIENS = ["siretEtablissementPredecesseur", "siretEtablissementSuccesseur", "dateLienSuccession", "transfertSiege",
         "continuiteEconomique", "dateDernierTraitementLienSuccession"]


def test_liens_de_succession_filtres_au_dentaire(monde, tmp_path, monkeypatch):
    """R6.2 : seuls les liens qui touchent un établissement archivé sont gardés ; archivés une seule fois."""
    from prospection.datagouv import Resource

    snap = tmp_path / "raw" / "sirene-stock" / "2026-12-01"
    brut = tmp_path / "liens-brut.parquet"
    con = duckdb.connect()
    vals = [("11111111100011", "11111111100099", "2026-06-01", "true", "true", "2026-06-02"),   # déménagement
            ("99999999900001", "44444444400014", "2026-03-01", "false", "true", "2026-03-02"),  # reprise d'un tiers
            ("88888888800001", "88888888800002", "2026-03-01", "false", "true", "2026-03-02")]  # hors dentaire
    rows = ", ".join("(" + ", ".join(f"'{v}'" for v in r[:3]) + f", {r[3]}, {r[4]}, '{r[5]}')" for r in vals)
    con.execute(f"COPY (SELECT * FROM (VALUES {rows}) t({', '.join(LIENS)})) TO '{brut}' (FORMAT parquet)")
    res = Resource("l1", "Sirene : Fichier StockEtablissementLiensSuccession - 01 décembre 2026 (format parquet)",
                   "https://static/liens.parquet", "2026-12-01T08:01:27", brut.stat().st_size)
    monkeypatch.setattr(sirene_stock, "list_resources", lambda ds: [res])
    monkeypatch.setattr(sirene_stock, "download_resumable", lambda url, dest: dest.write_bytes(brut.read_bytes()))
    rec = sirene_stock.archive_liens()
    assert [r.name for r in rec] == ["liens.parquet"] and (snap / "liens.parquet.gz").exists()
    assert not list(snap.glob("*.download*")) and not list(snap.glob(".liens*"))
    assert sirene_stock.archive_liens() == []                    # déjà archivé
    tous = sirene_stock.liens()
    assert {(x["predecesseur"], x["successeur"]) for x in tous} == {("11111111100011", "11111111100099"),
                                                                   ("99999999900001", "44444444400014")}
    dem = sirene_stock.liens({"11111111100099"})
    assert dem == [{"predecesseur": "11111111100011", "successeur": "11111111100099", "date": "2026-06-01",
                    "transfert_siege": True, "continuite_economique": True}]
