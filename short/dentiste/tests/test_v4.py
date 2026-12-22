"""Phase A (v4.1) : archive filtrée, périmètre, sites, correction des contacts, fichier, mesure."""

import gzip
import json
from datetime import date, timedelta
from pathlib import Path

import duckdb
import httpx
import pytest
from openpyxl import load_workbook
from test_pipeline import COMMUNES, act, write_snapshot

from prospection import categories, completer, conformite, contenus, correction, fichier, geo, historique, mesure, opposition, perimetre, segment, vente
from prospection.dedup import group_sites, propagate_contacts
from prospection.enrich import ameli as ameli_enrich
from prospection.enrich import email, manuel, phones, siret
from prospection.ingest import ameli, bodacc, finess, rpps


# ---------------------------------------------------------------- archive filtrée (A1)

def test_filtered_lines_keeps_header_and_dentists(tmp_path):
    raw = tmp_path / "f.download"
    raw.write_bytes("Identifiant PP|Code profession|Nom\n1|40|A\n2|10|B\n3|40 |C\n4|400|D\n".encode())
    out = b"".join(rpps.filtered_lines(raw, "Code profession", "40"))
    assert out == "Identifiant PP|Code profession|Nom\n1|40|A\n3|40 |C\n".encode()


def test_month_has_full_copy(tmp_path):
    full = tmp_path / "2026-12-01"
    full.mkdir()
    (full / "personne-activite.txt.gz").touch()
    (full / "manifest.json").write_text(json.dumps({"personne-activite.txt": {"subset": None}}))
    sub = tmp_path / "2026-12-02"
    sub.mkdir()
    (sub / "personne-activite.txt.gz").touch()
    (sub / "manifest.json").write_text(json.dumps({"personne-activite.txt": {"subset": "Code profession = 40"}}))
    assert rpps.month_has_full_copy(tmp_path / "2026-12-03")
    assert not rpps.month_has_full_copy(full)                      # elle-même ne compte pas
    assert not rpps.month_has_full_copy(tmp_path / "2027-01-01")    # nouveau mois : copie complète


def test_archive_url_with_transform_records_subset(tmp_path):
    from prospection import archive

    body = b"Code profession|x\n40|a\n10|b\n"
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=body)))
    raw = tmp_path / "f.txt.download"
    archive.download_resumable("http://x/f", raw, client=client, backoff=0)
    rec = archive.archive_stream(tmp_path, "f.txt", rpps.filtered_lines(raw, "Code profession", "40"),
                                 source_url="u", upstream_id="r", upstream_modified="t", subset="Code profession = 40")
    assert gzip.open(tmp_path / "f.txt.gz").read() == b"Code profession|x\n40|a\n"
    assert archive.read_manifest(tmp_path)["f.txt"]["subset"] == "Code profession = 40"
    assert rec.subset == "Code profession = 40"


# ---------------------------------------------------------------- correction unitaire (A3)

@pytest.mark.parametrize("raw, expected, kind", [
    ("03 80 53 19 49", "+33380531949", "fixe"),
    ("+33 0380531949", "+33380531949", "fixe"),
    ("03.80.53.19.49", "+33380531949", "fixe"),
    ("06 12 34 56 78", "+33612345678", "mobile"),
    ("0590 12 34 56", "+590590123456", None),        # Guadeloupe : valide avec la région GP
    ("12345", None, None),
    ("", None, None),
])
def test_phone_normalise(raw, expected, kind):
    e164, ok, typ = phones.normalise(raw)
    assert e164 == expected and ok == (expected is not None)
    if kind:
        assert typ == kind


class FakeResolver:
    def __init__(self, ok):
        self.ok, self.lifetime, self.calls = ok, None, []

    def resolve(self, domain, rtype):
        import dns.resolver

        self.calls.append(domain)
        if domain in self.ok:
            return [object()]
        raise dns.resolver.NXDOMAIN()


def test_email_check_syntax_mssante_and_mx(tmp_path, monkeypatch):
    monkeypatch.setattr(email, "CACHE", tmp_path / "mx.json")
    con = duckdb.connect()
    con.execute("CREATE TABLE v AS SELECT * FROM (VALUES ('dr@cabinet.fr'), ('pas une adresse'), "
                "('x@medecin.mssante.fr'), ('y@inconnu.zz')) t(e)")
    res = FakeResolver({"cabinet.fr"})
    email.check_table(con, "SELECT e FROM v", resolver=res)
    got = {r[0]: r[1:] for r in con.execute("SELECT valeur, syntaxe_ok, mssante, mx_ok, valide FROM email_check").fetchall()}
    assert got["dr@cabinet.fr"] == (True, False, True, True)
    assert got["pas une adresse"] == (False, False, None, False)
    assert got["x@medecin.mssante.fr"] == (True, True, None, False)   # MSSanté exclue, pas de requête DNS
    assert got["y@inconnu.zz"] == (True, False, False, False)
    assert "medecin.mssante.fr" not in res.calls
    # deuxième passe : cache, aucune requête
    res2 = FakeResolver(set())
    email.check_table(con, "SELECT e FROM v", resolver=res2)
    assert res2.calls == []


def test_siret_address_match():
    assert siret.address_match("44 A RUE DE LONGVIC", "44 RUE DE LONGVIC 21000 DIJON", "21000")
    assert siret.address_match("3 Rue d'Abrantes", "3 RUE D'ABRANTES 21500 MONTBARD", "21500")
    assert siret.address_match("12 AV Victor Hugo", "12 AVENUE VICTOR HUGO 21000 DIJON", "21000")
    assert not siret.address_match("12 Rue Pasteur", "14 RUE PASTEUR 21000 DIJON", "21000")
    assert not siret.address_match("12 Rue Pasteur", "12 BOULEVARD DE LA TREMOUILLE 21000 DIJON", "21000")


def _resp(*etabs, opposition=False):
    return {"results": [{"siren": e["siret"][:9], "opposition_diffusion_commerciale": opposition,
                         "matching_etablissements": [e]} for e in etabs]}


def _etab(siret_, cp="21000", adresse="5 RUE DE LA LIBERTE 21000 DIJON", etat="A"):
    return {"siret": siret_, "code_postal": cp, "adresse": adresse, "etat_administratif": etat}


def test_siret_choose_rules():
    one = _etab("11111111100011")
    assert siret.choose(_resp(one), code_postal="21000", adresse="5 Rue de la Liberté") == ("11111111100011", "accepté")
    assert siret.choose(_resp(one, _etab("22222222200022")), code_postal="21000",
                        adresse="5 Rue de la Liberté")[1] == "plusieurs établissements"
    assert siret.choose(_resp(_etab("1" * 14, etat="F")), code_postal="21000",
                        adresse="5 Rue de la Liberté")[1] == "aucun établissement actif au code postal"
    assert siret.choose(_resp(one, opposition=True), code_postal="21000",
                        adresse="5 Rue de la Liberté")[1] == "opposition à la diffusion commerciale"
    assert siret.choose(_resp(one), code_postal="21000", adresse="9 Rue Monge")[1] == "adresse discordante"
    assert siret.choose({"results": []}, code_postal="21000", adresse="x")[0] is None


def test_siret_client_caches_and_retries(tmp_path):
    calls = []

    def handler(request):
        calls.append(str(request.url))
        if len(calls) == 1:
            return httpx.Response(429)
        return httpx.Response(200, json=_resp(_etab("11111111100011")))

    http = httpx.Client(transport=httpx.MockTransport(handler))
    c = siret.Client(cache_dir=tmp_path, http=http, min_interval=0)
    params = {"q": "SELARL X", "code_postal": "21000"}
    assert c.search(params)["results"]
    assert c.search(params)["results"]          # depuis le cache
    assert len(calls) == 2                       # 429 puis 200, rien ensuite
    assert siret.Client(cache_dir=tmp_path, network=False).search({"q": "autre"}) is None


# ---------------------------------------------------------------- périmètre, sites, fichier (A2, A4)

OLD = [
    act("A", "S1", siret="11111111100011"),
    act("B", "S2", role="FON-02", secteur="SA09"),
    act("C", "S3"),
]
NEW = [
    # S1 (cabinet individuel) et S1B (SELARL) : même adresse, même praticien -> même site, propagation
    act("A", "S1", siret="11111111100011") | {"telephone": "03 80 00 00 01", "voie": "RUE MONGE", "num_voie": "5"},
    act("A", "S1B", role="FON-02", secteur="SA09") | {"voie": "RUE MONGE", "num_voie": "5"},
    # S2b : même adresse que S1, autre praticien -> même site, mais pas de propagation
    act("D", "S2B", role="FON-02", secteur="SA09", nom="MARTIN") | {"voie": "RUE MONGE", "num_voie": "5"},
    act("B", "S2", role="FON-02", secteur="SA09") | {"email": "contact@cab.fr"},
    act("F", "S2", role="FON-02", secteur="SA09"),            # associé arrivé dans un cabinet existant
    act("C", "S4", commune="", cp="21300") | {"commune": ""},                   # déménagé, commune vide
    act("E", "S5", mode="S", role="FON-33", secteur="SA05", commune="21171", cp="21300")
    | {"finess_site": "210000001"},                                            # centre de santé
    act("H", "S6", role="FON-33", secteur="SA01"),                              # hôpital : hors périmètre
    act("P", "S8", commune="75056", cp="75001"),                                # hors zone
]


AMELI_HEADER = list(ameli.PS_COLUMNS) + ["option_tarifaire_code"]          # colonne inconnue : ignorée
AMELI_PS = [
    # (nom, prénom, téléphone, voie, code postal)
    ("DUPONT", "JEAN", "0380999000", "5 RUE MONGE", "21000"),        # S1 : le téléphone RPPS reste prioritaire
    ("MARTIN", "JEAN", "0380111111", "5 rue Monge", "21000"),        # S2B : accepté
    ("DUPONT", "JEAN", "0380222222", "RUE S2", "21000"),             # S2 : accepté (homonyme de S1 écarté)
    ("DUPONT", "JEAN", "0380333333", "9 AVENUE FOCH", "21300"),      # S4 : adresse discordante
    ("DUPONT", "JEAN", "0380444444", "RUE S4", "75001"),             # homonyme dans un autre code postal
]


def finess_structures(pmej_info=None):
    """JSON « FINESS – Structures » minimal : une entité juridique, une EGE fermée puis l'EGE ouverte de S5."""
    def ege(n, tel, fermeture=None, siret_=None):
        return {"informationsGeneralesEGE": {"numFinessEge": n, "siret": siret_, "dateFermeture": fermeture},
                "contact": [{"typeContact": {"roleContact": "01"}, "telecom": {"telephone": tel}}]}
    info = pmej_info or {"denominationPm": "MUTUELLE TEST", "siren": "775567761", "numFinessPm": "210000000"}
    return {"schemaVersion": "v1.0.0", "gco": [], "gcc": [], "pmej": [{
        "informationsGeneralesPMEJ": info,
        "contact": [{"typeContact": {"roleContact": "01"}, "telecom": {"telephone": "0380555555"}}],
        "ege": [ege("210000001", "0380777777", fermeture="2020-01-01"),
                ege("210000001", "0380999999", siret_="12345678900099")],
    }]}


def write_finess_structures(folder: Path, data=None) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with gzip.open(folder / f"{finess.NAME_STRUCTURES}.gz", "wt", encoding="utf-8") as f:
        json.dump(data or finess_structures(), f)


def write_ameli(folder: Path, rows, header=AMELI_HEADER) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    lines = [";".join(header)]
    for nom, prenom, tel, voie, cp in rows:
        values = {"ps_activite_nom": nom, "ps_activite_prenom": prenom, "type_ps_code": "5",
                  "coordonnees_num_tel": tel, "coordonnees_voie": voie, "coordonnees_code_postal": cp}
        lines.append(";".join(f'"{values.get(h, "")}"' for h in header))
    with gzip.open(folder / f"{ameli.PS}.gz", "wt", encoding="utf-8") as f:
        f.write("\ufeff" + "\n".join(lines) + "\n")


@pytest.fixture
def v4env(tmp_path, monkeypatch):
    return construire_v4env(tmp_path, monkeypatch)


def construire_v4env(tmp_path, monkeypatch):
    """Archive fictive (RPPS, FINESS, Ameli…) et modules pointés dessus ; aussi pour test_conformite."""
    raw = tmp_path / "raw"
    write_snapshot(raw / "rpps", "2026-11-01", OLD)
    write_snapshot(raw / "rpps", "2026-12-01", NEW)
    communes = [dict(c, codesPostaux=cp) for c, cp in zip(COMMUNES, (["21000"], ["21300"], ["21300"], ["75001"]))]
    communes[2]["codesPostaux"] = ["21300", "21301"]
    communes.append({"code": "21999", "nom": "Seule", "centre": {"type": "Point", "coordinates": [5.0, 47.3]},
                     "codesPostaux": ["21998"]})
    ref = tmp_path / "communes.json.gz"
    with gzip.open(ref, "wt", encoding="utf-8") as f:
        json.dump(communes, f)
    fin = raw / "finess" / "2026-05-12"
    fin.mkdir(parents=True)
    line = ["structureet", "210000001", "210000000", "CENTRE DENTAIRE"] + [""] * 12 + ["0380999999"] + [""] * 5 \
        + ["12345678900099"] + [""] * 8
    with gzip.open(fin / f"{finess.NAME}.gz", "wt", encoding="utf-8") as f:
        f.write("finess;etalab;98;2026-05-12\n" + ";".join(line) + ";\n" + "geolocalisation;210000001;1;2;x\n")
    bfolder = raw / "bodacc" / "2026-11-20"
    bfolder.mkdir(parents=True)
    with gzip.open(bfolder / "annonces.jsonl.gz", "wt", encoding="utf-8") as f:
        for n in [
            {"id": "B1", "dateparution": "2026-11-25", "numerodepartement": "21", "familleavis": "creation",
             "commercant": "SELARL DU DR DUPONT", "registre": ["111111111"], "typeavis": "annonce",
             "listepersonnes": "chirurgien-dentiste"},
            {"id": "B2", "dateparution": "2026-11-10", "numerodepartement": "21", "familleavis": "creation",
             "commercant": "SELARL INCONNUE", "registre": ["999999999"], "typeavis": "annonce",
             "listepersonnes": "chirurgien-dentiste"},
            {"id": "B3", "dateparution": "2026-11-10", "numerodepartement": "21", "familleavis": "creation",
             "commercant": "SELARL ANNULEE", "registre": ["888888888"], "typeavis": "annulation",
             "listepersonnes": "chirurgien-dentiste"},
        ]:
            f.write(json.dumps(n) + "\n")
    write_ameli(raw / "ameli" / "2026-11-09", AMELI_PS)
    write_finess_structures(raw / finess.SOURCE_STRUCTURES / "2026-11-20")
    monkeypatch.setattr(manuel, "FICHIER", tmp_path / "contacts-manuels.csv")
    monkeypatch.setattr(finess, "CACHE_DIR", tmp_path / "cache-finess")
    for mod in (rpps, finess, bodacc, ameli):
        monkeypatch.setattr(mod, "RAW_DIR", raw)
    monkeypatch.setattr(geo, "REF_PATH", ref)
    monkeypatch.setattr(perimetre, "DATA_DIR", tmp_path)
    monkeypatch.setattr(historique, "DATA_DIR", tmp_path)    # jamais l'historique réel (même date d'extraction)
    monkeypatch.setattr(opposition, "COMMUNE", tmp_path / "opposition.csv")
    monkeypatch.setattr(email, "CACHE", tmp_path / "mx.json")
    monkeypatch.setattr(siret, "CACHE_DIR", tmp_path / "cache-api")
    return tmp_path


def test_perimetre_statut_apparition_localisation(v4env):
    pr = perimetre.prepare()
    con = pr.con
    ids = {r[0] for r in con.execute("SELECT id_structure FROM structures").fetchall()}
    assert ids == {"S1", "S1B", "S2B", "S2", "S4", "S5", "S8"}            # S6 hôpital exclu
    statut = dict(con.execute("SELECT id_structure, statut FROM diff").fetchall())
    assert statut["S4"] == "déménagé" and statut["S2B"] == "nouveau" and statut["S3"] == "remplacé"
    assert statut["S2"] == "existant"             # v4.11 : un décideur arrivé ne rend pas la structure nouvelle
    app = dict(con.execute("SELECT id_structure, apparu_le FROM apparitions").fetchall())
    assert app["S1"] == date(2026, 11, 1) and app["S2B"] == date(2026, 12, 1)
    # 21300 désigne deux communes : pas de commune reconstituée, centroïde du code postal
    s4 = con.execute("SELECT commune, geocode_niveau FROM structures WHERE id_structure = 'S4'").fetchall()[0]
    assert s4 == (None, "code postal")
    assert pr.previous == "2026-11-01" and pr.archive_start == "2026-11-01"


def test_commune_reconstituee_quand_code_postal_unique(v4env, monkeypatch):
    con = duckdb.connect()
    geo.load_communes(con)
    con.execute("CREATE TABLE structures AS SELECT 'X' AS id_structure, '21998' AS code_postal, "
                "NULL::VARCHAR AS code_commune, NULL::VARCHAR AS commune")
    perimetre.localise(con)
    assert con.execute("SELECT code_commune, commune, commune_reconstituee, geocode_niveau FROM structures"
                       ).fetchall() == [("21999", "Seule", True, "commune")]


def test_sites_and_propagation(v4env):
    pr = perimetre.prepare()
    group_sites(pr.con)
    g = {r[0]: r[1:] for r in pr.con.execute("SELECT id_structure, groupe_id, lien_id FROM groupes").fetchall()}
    assert g["S1"][0] == g["S1B"][0] == g["S2B"][0]          # même adresse numérotée = même site
    assert g["S1"][1] == g["S1B"][1] != g["S2B"][1]          # lien strict : praticien commun seulement
    counts = propagate_contacts(pr.con, pr.snapshot)
    assert counts == {"telephone": 1, "email": 0}
    rows = pr.con.execute("SELECT id_structure, valeur, methode FROM enrichissement").fetchall()
    assert rows == [("S1B", "03 80 00 00 01", "propagation")]


def test_emails_du_rpps_jamais_lus(v4env):
    """v5.3 (R1.5) : l'extraction contient un e-mail (S2) ; aucun traitement ne le lit, rien ne le livre."""
    brut = gzip.open(v4env / "raw" / "rpps" / "2026-12-01" / "personne-activite.txt.gz").read()
    assert b"contact@cab.fr" in brut                     # présent dans l'extraction
    pr = perimetre.prepare()
    assert pr.con.execute("SELECT count(*) FROM structures WHERE email_rpps IS NOT NULL").fetchone()[0] == 0
    correction.run(pr, network=False, siret=False)
    correction.resolve(pr)
    assert pr.con.execute("SELECT count(*) FROM contacts WHERE email IS NOT NULL").fetchone()[0] == 0
    assert not {"email", "source_email", "email_rpps", "a_email"} & set(fichier.COLUMNS)
    assert segment.SpecV1.model_validate({"zone": {"type": "departements", "codes": ["21"]},
                                          "colonnes": ["telephone", "email"]}).colonnes == ["telephone"]


def test_mobile_jamais_livre(v4env, tout_livrable):
    """v5.3 (R1.4, D5) : le numéro RPPS de S1 est un mobile ; ni lui ni sa propagation (S1B) ne sont livrés."""
    import shutil

    shutil.rmtree(v4env / "raw" / "rpps" / "2026-12-01")
    write_snapshot(v4env / "raw" / "rpps", "2026-12-01",
                   [r | {"telephone": "06 12 34 56 78"} if r["id_structure"] == "S1" else r for r in NEW])
    pr = perimetre.prepare()
    correction.run(pr, network=False, siret=False)
    correction.resolve(pr)
    livres = dict(pr.con.execute("SELECT id_structure, telephone FROM contacts").fetchall())
    retires = {r[0] for r in pr.con.execute("SELECT id_structure FROM contacts WHERE mobile_retire").fetchall()}
    assert livres["S1"] is None and livres["S1B"] is None and {"S1", "S1B"} <= retires
    assert livres["S2B"] == "+33380111111" and "S2B" not in retires          # fixe (Ameli) : livré
    correction.resolve(pr, mobiles=True)                                       # mesures seulement
    assert dict(pr.con.execute("SELECT id_structure, telephone FROM contacts").fetchall())["S1"] == "+33612345678"
    pr.con.close()
    out, _ = fichier.build(fichier.parse_zone("21"), network=False, out_dir=v4env / "out", apercu=True)
    ws = load_workbook(out / "APERCU-cabinets-dentaires-dept-21.xlsx")["Cabinets"]
    hdr = [c.value for c in ws[1]]
    rows = {r[hdr.index("id_structure")]: dict(zip(hdr, r)) for r in ws.iter_rows(min_row=2, values_only=True)}
    assert rows["S1"]["telephone"] is None and "numéro mobile non transmis" in rows["S1"]["telephone_info"]
    assert "06 12" not in str(rows["S1"]) and "+3361" not in str(rows["S1"])


def test_opposition_par_rpps_en_clair_et_par_numero(v4env, tout_livrable):
    """v5.3 (R1.8) : une liste au numéro RPPS en clair (liste d'un client) retire ses structures, comparée par
    pseudonyme ; un numéro de téléphone opposé est retiré seul, la structure reste (D5)."""
    (v4env / "opposition.csv").write_text("rpps;telephone\nD;\n;03 80 00 00 01\n", encoding="utf-8")
    out, stats = fichier.build(fichier.parse_zone("21"), network=False, out_dir=v4env / "out", apercu=True)
    ws = load_workbook(out / "APERCU-cabinets-dentaires-dept-21.xlsx")["Cabinets"]
    hdr = [c.value for c in ws[1]]
    rows = {r[hdr.index("id_structure")]: dict(zip(hdr, r)) for r in ws.iter_rows(min_row=2, values_only=True)}
    assert "S2B" not in rows                                       # praticien D : structure retirée
    assert rows["S1"]["telephone"] is None and rows["S1"]["telephone_info"] == fichier.TELEPHONE_OPPOSE
    assert "telephone_rpps" not in rows["S1"] and rows["S1"]["a_telephone"] == "non"     # numéro brut jamais livré
    assert rows["S1B"]["telephone"] is None                        # même numéro propagé : retiré aussi


def test_diffusion_partielle_sirene_exclue(v4env, monkeypatch, tout_livrable):
    """v5.3 (R1.3) : S1 (SIRET au RPPS) est une unité en diffusion partielle dans Sirene : exclue, comptée ; la
    structure n'est pas seulement privée de son SIRET."""
    from prospection import diffusion

    monkeypatch.setattr(diffusion, "DATA_DIR", v4env)
    cache = v4env / "cache" / "recherche-entreprises"
    cache.mkdir(parents=True)
    (cache / "a.json").write_text(json.dumps({"results": [
        {"siren": "111111111", "statut_diffusion": "P", "matching_etablissements": [{"siret": "11111111100011"}]},
        {"siren": "222222222", "statut_diffusion": "O", "opposition_diffusion_commerciale": True}]}))
    assert diffusion.verifier(["11111111100011", "22222222200010", "99999999900019"]) == {
        "11111111100011": diffusion.MOTIF_PARTIELLE, "22222222200010": diffusion.MOTIF_OPPOSITION}
    out, stats = fichier.build(fichier.parse_zone("21"), network=False, out_dir=v4env / "out", apercu=True)
    ws = load_workbook(out / "APERCU-cabinets-dentaires-dept-21.xlsx")
    k = [c.value for c in ws["Cabinets"][1]].index("id_structure")
    ids = {r[k] for r in ws["Cabinets"].iter_rows(min_row=2, values_only=True)}
    assert "S1" not in ids and "S2B" in ids
    assert stats["retirees_diffusion"] == 1 and stats["diffusion_non_verifiee"] >= 1
    garde = {r[0]: r[1] for r in ws["Lisez-moi"].iter_rows(values_only=True)}
    assert garde["Diffusion Sirene"].startswith("1 structure(s) retirée(s)")


def test_fichier_end_to_end(v4env, tout_livrable):
    opp_file = v4env / "opposition.csv"
    opp_file.write_text("rpps;id_structure;siret\n;S2;\n", encoding="utf-8")
    out, stats = fichier.build(fichier.parse_zone("21"), network=False, out_dir=v4env / "out", apercu=True)
    csv_text = (out / "APERCU-cabinets-dentaires-dept-21.csv").read_text(encoding="utf-8-sig")
    assert "Source : RPPS" in csv_text
    wb = load_workbook(out / "APERCU-cabinets-dentaires-dept-21.xlsx")
    assert wb.sheetnames == ["Guide", "Lisez-moi", "Cabinets", "Changements", "Indices par commune", "Remplissage"]
    assert [c.value for c in wb["Changements"][1]] == [t for _, t in fichier.CHANGEMENTS_CLIENT]      # v5.3 : signaux
    ws = wb["Cabinets"]
    hdr = [c.value for c in ws[1]]
    assert hdr == fichier.colonnes_client()                                   # v5.3 (R4.6)
    rows = {r[hdr.index("id_structure")]: dict(zip(hdr, r)) for r in ws.iter_rows(min_row=2, values_only=True)}
    # catégorie pour un labo : sans historique publié, d'après le statut (nouveau = Installation)
    guide = [l[0] for l in wb["Guide"].iter_rows(min_row=2, values_only=True)]
    assert guide == [c.libelle for c in categories.CATEGORIES if c.dans_fichier for _ in c.sous_types] + ["Établi"]
    for r in rows.values():
        attendu = {"nouveau": "Installation", "nouvelle adresse de la structure": "Nouveau lieu"}.get(r["statut"], "Établi")
        assert r["evenement"] == attendu and r["que_faire"]
    assert any(r["evenement"] == "Installation" for r in rows.values())
    assert "S2" not in rows and stats["retirees_opposition"] == 1        # opposition appliquée
    assert "S8" not in rows                                              # hors zone
    assert rows["S1B"]["telephone"] == "+33380000001"
    assert rows["S1B"]["source_telephone"].startswith("RPPS – même site")
    assert "telephone_rpps" not in rows["S1B"]                            # numéro brut jamais livré
    assert rows["S5"]["telephone"] == "+33380999999" and rows["S5"]["source_telephone"].startswith("FINESS")
    assert rows["S5"]["source_telephone"].startswith("FINESS – structures du 20/11/2026")   # EGE fermée ignorée
    assert rows["S5"]["gestionnaire"] == "MUTUELLE TEST"
    assert rows["S5"]["telephone_gestionnaire"] == "+33380555555"          # standard : colonne séparée
    assert rows["S1"]["gestionnaire"] is None and rows["S1"]["telephone_gestionnaire"] is None
    assert rows["S5"]["siret"] == "12345678900099"
    assert rows["S1"]["telephone"] == "+33380000001"                      # RPPS avant Ameli
    assert rows["S2B"]["telephone"] == "+33380111111"
    assert rows["S2B"]["source_telephone"].startswith("Annuaire santé Ameli (CNAM) – extraction du 09/11/2026")
    assert rows["S2B"]["confiance_contact"] == "A"
    assert rows["S4"]["telephone"] is None                                # adresse discordante
    assert rows["S2B"]["statut"] == "nouveau" and rows["S2B"]["apparu_le"] == "2026-12-01"
    assert rows["S1"]["apparu_le"] == "stock"
    assert rows["S1"]["est_groupe"] == "oui"                              # plusieurs structures sur le site
    assert stats["sites"] == len({r["groupe_id"] for r in rows.values()})
    rem = [r for r in wb["Remplissage"].iter_rows(min_row=2, values_only=True)]
    assert ("telephone", "toutes sources") in {(r[0], r[1]) for r in rem}
    cover = {r[0]: r[1] for r in wb["Lisez-moi"].iter_rows(values_only=True)}
    assert cover["Archive disponible depuis"] == "01/11/2026"
    assert "Annuaire santé Ameli (CNAM) – extraction du 09/11/2026" in cover["Données"]
    assert ("telephone", "Annuaire santé Ameli") in {(r[0], r[1]) for r in rem}
    assert ("telephone_gestionnaire", "FINESS (entité juridique)") in {(r[0], r[1]) for r in rem}


def test_fichier_rayon_et_periode(v4env):
    pr, rows, stats = fichier.compute(fichier.parse_zone(rayon="21000:10"), network=False, siret=False,
                                      periode=fichier.parse_periode("2026-11-15:2026-12-31"))
    idx = fichier.COLUMNS.index("id_structure")
    assert {r[idx] for r in rows} == {"S1B", "S2B", "S4", "S5"}   # apparues le 01/12 ; S1, S2 = stock
    assert rows[0][fichier.COLUMNS.index("distance_km")] is not None


def test_parse_zone_and_periode_errors():
    with pytest.raises(ValueError):
        fichier.parse_zone()
    with pytest.raises(ValueError):
        fichier.parse_zone("21", "21000:40")
    with pytest.raises(ValueError):
        fichier.parse_zone(rayon="21000")
    assert fichier.parse_zone("21, 2a").departements == ["21", "2A"]
    with pytest.raises(ValueError):
        fichier.parse_periode("2026-12-31:2026-01-01")


def test_gratuit_extrait(v4env, monkeypatch):
    from prospection import conformite

    with pytest.raises(conformite.SortieSuspendue, match="v5.3"):                # R0.2 : l'envoi est suspendu
        vente.gratuit(fichier.parse_zone("21"), network=False, siret=False, out_dir=v4env / "gratuit", docx=False)
    out = vente.gratuit(fichier.parse_zone("21"), network=False, siret=False, out_dir=v4env / "gratuit", docx=False,
                        apercu=True)
    wb = load_workbook(out / "APERCU-extrait-gratuit-dept-21.xlsx")
    entete, *rows = list(wb["Cabinets"].iter_rows(values_only=True))
    assert 0 < len(rows) <= vente.EXTRAIT_LIGNES
    assert rows[0][entete.index("statut")] in ("nouveau", "déménagé")
    # colonnes de l'extrait seulement ; pas de distance pour une zone en départements
    assert list(entete) == [c for c in vente.EXTRAIT_COLONNES if c != "distance_km"]
    # remplissage calculé sur toute la zone, pas sur les lignes choisies, et dit sur la page de garde
    _, tout, stats = fichier.compute(fichier.parse_zone("21"), network=False, siret=False)
    rem = {(r[0], r[1]): r for r in wb["Remplissage"].iter_rows(min_row=2, values_only=True)}
    assert rem[("siret", "toutes sources")][2] == sum(1 for r in tout if r[fichier.COLUMNS.index("siret")])
    garde = dict(wb["Lisez-moi"].iter_rows(values_only=True))
    assert "toute la zone" in garde["Remplissage"] and "pas représentatives" in garde["Remplissage"]
    assert "Colonnes *_rpps" not in garde and "confiance_contact" not in garde and "statut" in garde


def test_mesure_note_et_bodacc(v4env):
    note = mesure.run_mesure(["21"], network=False, note=v4env / "note.md", out_root=v4env / "mesure")
    text = note.read_text(encoding="utf-8")
    assert "Département 21" in text and "BODACC" in text
    assert "SELARL" not in text                       # aucune dénomination dans la note versionnée
    seul = (v4env / "mesure" / "2026-12-01" / "bodacc-seul-21.csv").read_text(encoding="utf-8-sig")
    assert "999999999" in seul and "888888888" not in seul    # annulation exclue


def test_palier_et_prix():
    prix = {"fichier_petit": 39, "fichier_moyen": 59, "fichier_grand": 79, "seuil_moyen": 300, "seuil_grand": 800,
            "rayon_min": 59, "rayon_max": 89}
    assert vente.palier(164, prix) == ("petit", 39)
    assert vente.palier(300, prix) == ("moyen", 59)
    assert vente.palier(801, prix) == ("grand", 79)
    assert vente.prix_fichier(fichier.parse_zone(rayon="21000:40"), 500, prix) == ("moyen", 74)


def test_courriers_modeles_sans_avantage():
    for m in contenus.MODELES:
        html = contenus.courrier(m).lower()
        for interdit in ("gratuit", "offert", "cadeau", "remise", "essai"):
            assert interdit not in html, (m, interdit)
        assert "vous opposer" in html and "rpps" in html


def test_suivi_conversations(tmp_path):
    from prospection import conversations

    path = conversations.build(tmp_path / "suivi.xlsx")
    wb = load_workbook(path)
    assert wb.sheetnames == ["Lisez-moi", "Conversations", "Synthèse"]
    ws = wb["Conversations"]
    assert ws["A31"].value == 30 and ws["A32"].value is None
    syn = {r[0]: r[1] for r in wb["Synthèse"].iter_rows(values_only=True) if r[0]}
    assert syn["Décision"].startswith("=IF(B3>=3")
    assert sum(conversations.SEGMENTS.values()) == conversations.OBJECTIF
    with pytest.raises(FileExistsError):                      # ne jamais écraser les notes
        conversations.build(path)
    conversations.build(path, force=True)


def test_messages_linkedin(v4env):
    import csv as _csv

    from prospection import linkedin

    prospects = v4env / "prospects.csv"
    prospects.write_text(
        "segment;prenom;nom;entreprise;code_postal;commune;zone;rayon_km;profil_linkedin;opposition\n"
        "labo;Camille;X;Labo Très Long Nom De Laboratoire De Prothèse Dentaire Exemple;21000;Dijon;;50;;\n"
        "labo;Alex;Y;Labo Opposé;21000;Dijon;;;;oui\n"
        "labo;Sam;Z;Labo Inconnu;99999;Nulle Part;;;;\n"
        "agent;Lou;A;;;;21;;;\n"
        "prestataire RDV;Noa;B;RDV Pro;;;21000:30;;;\n"
        "agence;Eli;C;Agence Longue Dénomination Sociale Pour Tester La Limite;;;21,75;;;\n"
        "inconnu;Max;D;;;;21;;;\n", encoding="utf-8")
    out = linkedin.build(prospects, out_dir=v4env / "li")
    rows = list(_csv.DictReader((out / "messages-linkedin.csv").open(encoding="utf-8-sig"), delimiter=";"))
    by = {r["prenom"]: r for r in rows}
    assert "Alex" not in by                                                   # opposition ignorée
    assert by["Sam"]["remarque"].startswith("non traité") and by["Max"]["remarque"].startswith("non traité")
    for p in ("Camille", "Lou", "Noa", "Eli"):
        r = by[p]
        assert int(r["nb_caracteres_invitation"]) <= linkedin.LIMITE_INVITATION, p
        assert int(r["sites"]) > 0 and "recontacté" in r["message"], p
        for interdit in ("gratuit", "offert", "garanti"):
            assert interdit not in r["message"].lower(), (p, interdit)
    assert "voici ce qu'elles montrent en Côte-d'Or" in by["Lou"]["message"] and "tournées" in by["Lou"]["message"]
    for r in (by["Camille"], by["Lou"], by["Noa"], by["Eli"]):                # valeur d'abord, puis l'échange
        m = r["message"]
        assert "chirurgiens-dentistes" in m and "Répondez simplement « oui »" in m and "extrait" not in m
        assert m.index("chirurgiens-dentistes") < m.index("20 minutes") < m.index("« oui »")
        assert "« oui »" in r["relance"] and "extrait" not in r["relance"]
    assert "en Côte-d'Or" in by["Lou"]["invitation"]
    labo = next(r for r in by.values() if r["segment"] == "labo")
    assert "comment votre laboratoire trouve" in labo["invitation"] and "nouveaux cabinets" in labo["message"]
    from prospection.linkedin import relance
    assert "répondez « oui »" in relance("agence", {"prenom": "Morgan"}, "en Côte-d'Or")
    assert "mission" in by["Noa"]["message"] and "30 km" in by["Noa"]["message"]
    assert "plusieurs clients" in by["Eli"]["message"] and "en Côte-d'Or et à Paris" in by["Eli"]["message"]
    assert "dépasse les limites" not in by["Eli"]["message"]                  # zone choisie par départements


def test_relances_courriel(tmp_path):
    from email import message_from_bytes, policy

    from prospection import conversations, relances

    path = conversations.build(tmp_path / "suivi.xlsx")
    wb = load_workbook(path)
    ws = wb["Conversations"]
    col = {c.value: c.column for c in ws[1]}
    data = [
        {"entreprise": "Labo A", "interlocuteur": "Camille A", "courriel": "a@labo.fr", "zone": "21",
         "sites_zone": 164},                                                         # premier contact
        {"entreprise": "Labo B", "interlocuteur": "Lou B", "courriel": "b@labo.fr", "zone": "21",
         "relance_envoyee": "oui"},                                                  # déjà relancé : rien
        {"entreprise": "Labo C", "interlocuteur": "Sam C", "courriel": "c@labo.fr", "zone": "21000:40",
         "date": "01/12/2026", "prix_annonce": 39},                                  # après conversation
        {"entreprise": "Labo D", "interlocuteur": "Noa D", "courriel": "d@labo.fr", "zone": "21,71",
         "prevente": "devis envoyé", "prix_annonce": 79},                            # relance du devis
        {"entreprise": "Labo E", "interlocuteur": "Eli E", "courriel": "e@labo.fr", "opposition": "oui"},
        {"entreprise": "Labo F", "interlocuteur": "Max F", "courriel": "", "prochaine_action": "envoyer documentation"},
        {"entreprise": "Labo G", "interlocuteur": "Ali G", "courriel": "g@labo.fr", "prevente": "payé"},
    ]
    for i, d in enumerate(data, start=2):
        for k, v in d.items():
            ws.cell(i, col[k], v)
    wb.save(path)
    out = relances.build(path, out_dir=tmp_path / "out")
    import csv as _csv
    rows = list(_csv.DictReader((out / "relances-courriel.csv").open(encoding="utf-8-sig"), delimiter=";"))
    assert [r["entreprise"] for r in rows] == ["Labo A", "Labo C", "Labo D", "Labo F"]
    assert rows[3]["remarque"] == "courriel manquant dans le suivi"
    msg = message_from_bytes((out / rows[0]["fichier_eml"]).read_bytes(), policy=policy.default)
    body = msg.get_content()
    assert msg["To"].endswith("<a@labo.fr>") and "en Côte-d'Or" in msg["Subject"]
    assert "164 cabinets" in body and "opposer" in body and "une seule relance" in body
    assert msg["Subject"] == "Cabinets dentaires en Côte-d'Or : 20 minutes d'échange ?"
    devis = message_from_bytes((out / rows[2]["fichier_eml"]).read_bytes(), policy=policy.default)
    assert "79 € HT" in devis.get_content() and "en Côte-d'Or et en Saône-et-Loire" in devis["Subject"]


def test_relances_telephone(tmp_path):
    import csv as _csv

    from prospection import appels, conversations

    path = conversations.build(tmp_path / "suivi.xlsx")
    wb = load_workbook(path)
    ws = wb["Conversations"]
    col = {c.value: c.column for c in ws[1]}
    data = [
        {"entreprise": "Labo A", "interlocuteur": "Camille A", "telephone": "03 80 00 00 00", "zone": "21",
         "sites_zone": 164},
        {"entreprise": "Labo B", "interlocuteur": "Lou B", "telephone": "03 80 00 00 01", "relance_envoyee": "oui"},
        {"entreprise": "Labo C", "interlocuteur": "Sam C", "telephone": "", "prevente": "devis envoyé",
         "prix_annonce": 59, "zone": "21000:40"},
        {"entreprise": "Labo D", "interlocuteur": "Noa D", "telephone": "03 80 00 00 03", "opposition": "oui"},
    ]
    for i, d in enumerate(data, start=2):
        for k, v in d.items():
            ws.cell(i, col[k], v)
    wb.save(path)
    out = appels.build(path, out_dir=tmp_path / "out")
    rows = list(_csv.DictReader((out / "relances-telephone.csv").open(encoding="utf-8-sig"), delimiter=";"))
    assert [r["entreprise"] for r in rows] == ["Labo A", "Labo C"]
    a, c = rows
    assert "une seule fois" in a["accroche"] and "164 cabinets" in a["si_oui"]
    assert "ne rappellerai pas" in a["repondeur"] and "opposition" in a["si_non"]
    assert "59 € HT" in c["accroche"] and "rayon de 40 km" in c["accroche"]
    assert c["remarque"] == "téléphone manquant dans le suivi"
    for r in rows:
        for interdit in ("gratuit", "offert", "garanti"):
            assert interdit not in (r["accroche"] + r["si_oui"] + r["repondeur"]).lower()


def test_relances_sms(tmp_path):
    import csv as _csv

    from prospection import conversations, sms

    assert sms.segments("é à è") == ("GSM-7", 5, 1)
    assert sms.segments("être")[0] == "UCS-2"
    assert sms.segments("a" * 161)[2] == 2 and sms.segments("€")[1] == 2
    path = conversations.build(tmp_path / "suivi.xlsx")
    wb = load_workbook(path)
    ws = wb["Conversations"]
    col = {c.value: c.column for c in ws[1]}
    data = [
        {"entreprise": "Labo A", "interlocuteur": "Camille A", "telephone": "06 12 34 56 78", "zone": "21"},
        {"entreprise": "Labo B", "interlocuteur": "Lou B", "telephone": "06 12 34 56 79", "date": "01/12/2026",
         "zone": "21"},
        {"entreprise": "Labo C", "interlocuteur": "Sam C", "telephone": "03 80 00 00 00", "prevente": "devis envoyé"},
        {"entreprise": "Labo D", "interlocuteur": "Noa D", "telephone": "06 12 34 56 70", "prevente": "devis envoyé",
         "prix_annonce": 59},
        {"entreprise": "Labo E", "interlocuteur": "Eli E", "telephone": "06 12 34 56 71", "date": "01/12/2026",
         "opposition": "oui"},
    ]
    for i, d in enumerate(data, start=2):
        for k, v in d.items():
            ws.cell(i, col[k], v)
    wb.save(path)
    out = sms.build(path, out_dir=tmp_path / "out")
    rows = {r["entreprise"]: r for r in _csv.DictReader((out / "relances-sms.csv").open(encoding="utf-8-sig"),
                                                        delimiter=";")}
    assert set(rows) == {"Labo B", "Labo C", "Labo D"}           # pas de SMS à froid, opposition exclue
    assert rows["Labo C"]["remarque"].startswith("pas un numéro mobile")
    for e in ("Labo B", "Labo D"):
        r = rows[e]
        assert r["encodage"] == "GSM-7" and int(r["segments"]) <= sms.MAX_SEGMENTS and "STOP" in r["sms"], r
        assert r["telephone"].startswith("+336")
    assert "59 € HT" in rows["Labo D"]["sms"]
    assert "en Cote-d'Or" in rows["Labo B"]["sms"] or "Cote-d'Or" in sms.gsm("Côte-d'Or")
    md = (out / "relances-sms.md").read_text(encoding="utf-8")
    assert "Labo C" not in md


def test_departements_locatif():
    from prospection.geo import DEPARTEMENTS_LOCATIF, dans_departements, nom_departement

    assert len(DEPARTEMENTS_LOCATIF) == 102
    assert dans_departements(["69"]) == "dans le Rhône"
    assert dans_departements(["21", "71", "89"]) == "en Côte-d'Or, en Saône-et-Loire et dans l'Yonne"
    assert dans_departements(["75", "92", "93", "94"]) == "dans les départements 75, 92, 93 et 94"
    assert dans_departements(["2a"]) == "en Corse-du-Sud"
    assert nom_departement("974") == "La Réunion" and nom_departement("99") == "département 99"


def test_de_lieu():
    from prospection.geo import de_lieu

    assert [de_lieu(x) for x in ("Dijon", "Le Creusot", "Les Mureaux", "Ahuy", "Écully", "Mâcon")] == [
        "de Dijon", "du Creusot", "des Mureaux", "d'Ahuy", "d'Écully", "de Mâcon"]


def test_portrait_zone_sans_donnee_personnelle():
    from prospection.linkedin import ChiffresZone, _commune, portrait

    z = ChiffresZone(sites=142, apparus=3, pct_telephone=17.6, praticiens=330,
                     par_departement=[("01", 61), ("69", 42), ("71", 38), ("42", 1)], multi=86, centres=7,
                     communes=[("Bourg-en-Bresse", 22), ("Villefranche-sur-Saône", 17), ("Mâcon", 13)])
    t = portrait(z, "dans un rayon de 40 km autour de Mâcon", "2026-11-19", "2026-11-20")
    assert "142 cabinets distincts et 330 chirurgiens-dentistes" in t
    assert "61 dans l'Ain, 42 dans le Rhône et 38 en Saône-et-Loire : votre zone dépasse" in t   # Loire < 10 % : omise
    assert "86 cabinets réunissent 2 praticiens ou plus, dont 7 centres de santé" in t
    assert "3 cabinets apparus dans les données officielles depuis le 19/11/2026" in t
    assert t.endswith("Mâcon (13).") and "17,6" not in t                       # le téléphone n'est pas annoncé
    assert _commune("Paris 16e  Arrondissement") == "Paris 16e"


# ---------------------------------------------------------------- annuaire santé Ameli (téléphones)

def test_ameli_filtered_lines_keeps_dentists(tmp_path):
    raw = tmp_path / "ps.download"
    raw.write_bytes('\ufeff"ps_activite_nom";"type_ps_code";"ville"\n"A";"5";"DIJON"\n"B";"1";"5"\n'
                    '"C";"5";"X; Y"\n"D";"55";"Z"\n'.encode())
    out = b"".join(ameli.filtered_lines(raw, "type_ps_code", "5")).decode()
    assert out == '\ufeff"ps_activite_nom";"type_ps_code";"ville"\n"A";"5";"DIJON"\n"C";"5";"X; Y"\n'


def test_ameli_colonne_absente(tmp_path):
    con = duckdb.connect()
    write_ameli(tmp_path / "2026-11-09", AMELI_PS, header=[h for h in AMELI_HEADER if h != "coordonnees_num_tel"])
    with pytest.raises(KeyError):
        ameli.load_ps(con, tmp_path / "2026-11-09")


def test_ameli_choose_rules():
    index = {
        ("DUPONT", "21000"): [("Jean", "03 80 00 00 01", "5 RUE MONGE"), ("JEAN", "0380000001", "5 R MONGE"),
                              ("PAUL", "0380000009", "5 RUE MONGE")],
        ("MARTIN", "21000"): [("Claire-Marie", "0380000002", "5 RUE MONGE")],
        ("DURAND", "21000"): [("ANNE", "", "5 RUE MONGE")],
        ("PETIT", "21000"): [("LEA", "0380000003", "12 RUE MONGE")],
    }
    choose = ameli_enrich.choose
    # deux lignes, même numéro (formats différents) : accepté ; homonyme d'un autre prénom ignoré
    assert choose([("JEAN", "DUPONT")], "5 RUE MONGE", "21000", index) == ("03 80 00 00 01", "accepté")
    assert choose([("Claire Marie", "Martin")], "5 RUE MONGE", "21000", index)[1] == "accepté"
    assert choose([("JEAN", "DUPONT"), ("CLAIRE-MARIE", "MARTIN")], "5 RUE MONGE", "21000",
                  index) == (None, "plusieurs numéros")
    assert choose([("JEAN", "DUPONT")], "5 RUE MONGE", "21300", index) == (None, "praticien absent d'Ameli")
    assert choose([("ANNE", "DURAND")], "5 RUE MONGE", "21000", index) == (None, "sans téléphone dans Ameli")
    assert choose([("LEA", "PETIT")], "5 RUE MONGE", "21000", index) == (None, "adresse discordante")


def test_ameli_enrich_motifs_et_propagation(v4env):
    pr = perimetre.prepare()
    correction.run(pr, network=False, siret=False)
    motifs = dict(pr.con.execute("SELECT id_structure, motif FROM ameli_essais").fetchall())
    assert motifs["S2B"] == "accepté" and motifs["S2"] == "accepté"
    assert motifs["S4"] == "adresse discordante"
    assert "S1" not in motifs and "S1B" not in motifs                     # déjà un téléphone RPPS
    assert pr.sources["Ameli"] == "2026-11-09"
    vals = pr.con.execute("SELECT valeur FROM enrichissement WHERE methode = 'ameli' AND id_structure = 'S2'"
                          ).fetchall()
    assert vals == [("0380222222",)]


def test_split_address_indice_colle():
    assert siret.split_address("1T COURS GENERAL DE GAULLE") == ("1", "COURS GENERAL DE GAULLE")
    assert siret.address_match("1 T COURS GENERAL DE GAULLE", "1T COURS GENERAL DE GAULLE", "21000")


def test_ameli_propagation_meme_lien():
    from prospection.enrich import add_rows

    con = duckdb.connect()
    con.execute("CREATE TABLE structures AS SELECT * FROM (VALUES ('X1', NULL), ('X2', NULL), ('Y1', NULL), "
                "('Y2', NULL), ('Y3', NULL)) t(id_structure, telephone_rpps)")
    con.execute("CREATE TABLE groupes AS SELECT * FROM (VALUES ('X1', 'LX'), ('X2', 'LX'), ('Y1', 'LY'), "
                "('Y2', 'LY'), ('Y3', 'LY')) t(id_structure, lien_id)")
    add_rows(con, [("X1", "telephone", "0380000001", "s", "ameli", date(2026, 11, 9), "A"),
                   ("Y1", "telephone", "0380000002", "s", "ameli", date(2026, 11, 9), "A"),
                   ("Y2", "telephone", "03 80 00 00 03", "s", "ameli", date(2026, 11, 9), "A")])
    assert ameli_enrich._propagate(con, "structures", "groupes", "Ameli", "2026-11-09") == 1
    rows = con.execute("SELECT id_structure, valeur, source FROM enrichissement WHERE source LIKE '%même site%'"
                       ).fetchall()
    assert rows == [("X2", "0380000001", "Ameli – même site (X1)")]      # LY : deux numéros, rien


# ---------------------------------------------------------------- FINESS – Structures, corrections manuelles

def test_finess_structures_champ_absent(tmp_path, monkeypatch):
    monkeypatch.setattr(finess, "CACHE_DIR", tmp_path / "cache")
    write_finess_structures(tmp_path / "2026-11-20", finess_structures({"denominationPm": "X", "numFinessPm": "1"}))
    with pytest.raises(KeyError):
        finess.load_structures(duckdb.connect(), tmp_path / "2026-11-20")


def _manuel(path: Path, rows: list[dict]) -> None:
    manuel.ensure_file(path)
    with path.open("a", encoding="utf-8", newline="") as f:
        for r in rows:
            f.write(";".join(r.get(c, "") for c in manuel.COLONNES) + "\n")


def test_manuel_fichier_cree_vide_et_jamais_ecrase(tmp_path):
    path = tmp_path / "contacts-manuels.csv"
    manuel.ensure_file(path)
    assert path.read_text(encoding="utf-8-sig").strip() == ";".join(manuel.COLONNES)
    path.write_text("contenu à garder", encoding="utf-8")
    manuel.ensure_file(path)
    assert path.read_text(encoding="utf-8") == "contenu à garder"


def test_manuel_controles():
    today = date(2026, 11, 23)
    ok = {"id_structure": "S1", "champ": "telephone", "valeur": "03 80 12 34 56", "action": "ajouter",
          "motif": manuel.MOTIF_SITE, "source_url": "https://www.mutuelle.example/centres",
          "date_verification": "2026-11-20"}
    assert manuel.controler(ok, today) is None
    assert "exclue" in manuel.controler(ok | {"source_url": "https://www.google.com/maps/place/x"}, today)
    assert "exclue" in manuel.controler(ok | {"source_url": "https://www.pagesjaunes.fr/pros/1"}, today)
    assert "source_url" in manuel.controler(ok | {"source_url": ""}, today)
    assert "invalide" in manuel.controler(ok | {"valeur": "12345"}, today)
    assert "futur" in manuel.controler(ok | {"date_verification": "2026-12-01"}, today)
    assert "6 mois" in manuel.controler(ok | {"date_verification": "2026-05-01"}, today)
    assert "reference_autorisation" in manuel.controler(ok | {"motif": manuel.MOTIF_FICHIER}, today)
    assert manuel.controler(ok | {"motif": "retour client", "source_url": ""}, today) is None
    assert "motif inconnu" in manuel.controler(ok | {"motif": "google"}, today)


def test_manuel_end_to_end(v4env):
    jour = (date.today() - timedelta(days=3)).isoformat()
    vieux = (date.today() - timedelta(days=250)).isoformat()
    base = {"champ": "telephone", "action": "ajouter", "date_verification": jour, "auteur": "test"}
    _manuel(manuel.FICHIER, [
        base | {"id_structure": "S4", "valeur": "03 80 12 34 56", "motif": manuel.MOTIF_SITE,
                "source_url": "https://www.mutuelle.example/centres"},                       # livré, B
        base | {"id_structure": "S4", "valeur": "03 80 65 43 21", "motif": "retour client",
                "date_verification": vieux},                                                # expiré
        base | {"id_structure": "S1", "valeur": "03 80 00 00 99", "motif": "retour client"},  # RPPS prioritaire
        base | {"id_structure": "S2B", "valeur": "0380111111", "motif": "retour client",
                "action": "invalider"},                                                     # numéro Ameli faux
        base | {"id_structure": "S2", "valeur": "03 80 44 44 44", "motif": "retour client"},  # opposé : retiré
        base | {"id_structure": "S1B", "valeur": "03 80 44 44 45", "motif": manuel.MOTIF_SITE,
                "source_url": "https://www.google.fr/maps"},                                # source exclue
        base | {"id_structure": "INCONNUE", "valeur": "03 80 44 44 46", "motif": "retour client"},
    ])
    (v4env / "opposition.csv").write_text("rpps;id_structure;siret\n;S2;\n", encoding="utf-8")
    pr, rows, _ = fichier.compute(fichier.parse_zone("21"), network=False, siret=False)
    idx = {c: i for i, c in enumerate(fichier.COLUMNS)}
    r = {row[idx["id_structure"]]: row for row in rows}
    assert r["S4"][idx["telephone"]] == "+33380123456" and r["S4"][idx["confiance_contact"]] == "B"
    assert r["S4"][idx["source_telephone"]].startswith("Vérification manuelle – site de l'organisme gestionnaire")
    assert "https://www.mutuelle.example/centres" in r["S4"][idx["source_telephone"]]
    assert r["S1"][idx["telephone"]] == "+33380000001"
    assert r["S2B"][idx["telephone"]] is None                                  # invalidé
    assert "S2" not in r                                                       # opposition appliquée
    rejets = {m for _, sid, m in pr.con.execute("SELECT * FROM manuel_rejets").fetchall()}
    assert any("6 mois" in m for m in rejets) and any("exclue" in m for m in rejets)
    assert any("inconnue" in m for m in rejets)
    conflits = pr.con.execute("SELECT id_structure, valeur_officielle FROM manuel_conflits").fetchall()
    assert ("S1", "03 80 00 00 01") in conflits


def test_a_completer(v4env):
    path = completer.ecrire(fichier.parse_zone("21"), out_dir=v4env / "a-completer")
    wb = load_workbook(path)
    assert wb.sheetnames == ["Lisez-moi", "Synthèse", "À compléter"]
    ws = wb["À compléter"]
    hdr = [c.value for c in ws[1]]
    rows = {r[hdr.index("id_structure")]: dict(zip(hdr, r)) for r in ws.iter_rows(min_row=2, values_only=True)}
    assert hdr == completer.COLONNES
    assert set(manuel.COLONNES) - {"finess"} <= set(hdr)                 # colonnes du fichier manuel
    assert not {"S1", "S1B", "S2B"} & set(rows)                           # leur site a un numéro
    s4 = rows["S4"]
    assert s4["priorite"] == 1 and s4["motif_ameli"] == "adresse discordante"
    assert "0380333333" in s4["ameli_candidats"] and "9 AVENUE FOCH" in s4["ameli_candidats"]
    assert s4["aide_verification"] and s4["champ"] == "telephone" and s4["action"] == "ajouter"
    assert (path.with_suffix(".csv")).exists() and manuel.FICHIER.exists()


def test_a_completer_national_et_import(v4env):
    path = completer.ecrire(None, out_dir=v4env / "a-completer")
    assert path.name == "a-completer-france.xlsx"
    wb = load_workbook(path)
    synth = {r[0]: r for r in wb["Synthèse"].iter_rows(min_row=2, values_only=True)}
    assert "France" in synth and synth["France"][1] == 1                  # S4 seul site sans numéro
    ws = wb["À compléter"]
    hdr = [c.value for c in ws[1]]
    col = {h: i + 1 for i, h in enumerate(hdr)}
    assert ws.cell(2, col["id_structure"]).value == "S4"
    # proposition pré-remplie : seul numéro Ameli du praticien, à une autre adresse
    assert ws.cell(2, col["valeur"]).value == "0380333333"
    assert ws.cell(2, col["regle_proposition"]).value == completer.REGLE_DEMENAGEMENT
    assert ws.cell(2, col["motif"]).value == manuel.MOTIF_AMELI
    # 1) non confirmée : ignorée
    assert completer.importer(path, auteur="test") == (0, []) and manuel.lire() == []
    # 2) confirmée mais source exclue : refusée
    ws.cell(2, col["confirme"], "oui")
    ws.cell(2, col["source_url"], "https://www.pagesjaunes.fr/x")
    wb.save(path)
    n, refus = completer.importer(path, auteur="test")
    assert n == 0 and len(refus) == 1 and "exclue" in refus[0][1] and manuel.lire() == []
    # 3) confirmée : ajoutée, une seule fois
    ws.cell(2, col["source_url"]).value = None
    wb.save(path)
    assert completer.importer(path, auteur="test") == (1, [])
    assert completer.importer(path, auteur="test") == (0, [])              # pas de doublon
    contenu = manuel.lire()
    assert contenu[0]["id_structure"] == "S4" and contenu[0]["auteur"] == "test"
    assert contenu[0]["date_verification"] == date.today().isoformat()
    pr, rows, _ = fichier.compute(fichier.parse_zone("21"), network=False, siret=False)
    idx = {c: i for i, c in enumerate(fichier.COLUMNS)}
    s4 = next(r for r in rows if r[idx["id_structure"]] == "S4")
    assert s4[idx["telephone"]] == "+33380333333" and s4[idx["confiance_contact"]] == "B"


def test_a_completer_valeur_modifiee_sans_confirmation(v4env):
    path = completer.ecrire(None, out_dir=v4env / "a-completer")
    wb = load_workbook(path)
    ws = wb["À compléter"]
    col = {c.value: i + 1 for i, c in enumerate(ws[1])}
    ws.cell(2, col["valeur"], "03 80 12 12 12")                            # saisie personnelle
    ws.cell(2, col["motif"], "retour client")
    wb.save(path)
    assert completer.importer(path, auteur="test") == (1, [])


def test_a_completer_mouvements(v4env, monkeypatch):
    """Cabinets des lignes de « À faire » sans téléphone, au format de a-completer, mouvement en tête ; un cabinet
    absent du registre actuel est seulement compté ; même import."""
    from prospection import mouvements

    def mv(sid, cat="nouveau_lieu", tel=None):
        return {"id_structure": sid, "categorie": cat, "telephone": tel, "categorie_libelle": "Nouveau lieu",
                "sous_type_libelle": "Déménagement", "fiabilite_libelle": "probable", "praticien": "Dr Jean FICTIF",
                "jour": "2026-12-01", "telephone_ancien_cabinet": "03 80 99 99 99"}
    monkeypatch.setattr(mouvements, "lister", lambda **k: {"mouvements": [
        mv("S4"), mv("S99"), mv("S1", tel="03 80 00 00 01"), mv("S2", cat="administratif")]})
    path, stats = completer.ecrire_mouvements(out_dir=v4env / "a-completer")
    assert stats == {"a_faire": 3, "sans_telephone": 2, "structures": 2, "dans_la_liste": 1, "hors_perimetre": 1,
                     "par_priorite": {1: 1}}
    ws = load_workbook(path)["À compléter"]
    col = {c.value: i + 1 for i, c in enumerate(ws[1])}
    assert [c.value for c in ws[1]][:5] == completer.CONTEXTE and ws.max_row == 2
    assert ws.cell(2, col["id_structure"]).value == "S4" and ws.cell(2, col["mouvement"]).value == "Nouveau lieu – Déménagement"
    assert (path.parent / "LISEZMOI-a-completer-mouvements.html").exists() and not path.with_suffix(".csv").exists()
    ws.cell(2, col["confirme"], "oui")
    ws.parent.save(path)
    assert completer.importer(path, auteur="test") == (1, [])
    with pytest.raises(FileExistsError):
        completer.ecrire_mouvements(out_dir=v4env / "a-completer")


def test_ameli_regles_seul_fixe_et_adresse_vide():
    from prospection.enrich import ameli as A
    index = {("DUPONT", "21000"): [("Jean", "03 80 10 10 10", "1 RUE A"), ("Jean", "06 10 10 10 10", "1 RUE A")],
             ("DURAND", "21000"): [("Paul", "03 80 20 20 20", "1 RUE A"), ("Paul", "03 80 30 30 30", "1 RUE A")],
             ("MARTIN", "21000"): [("Luc", "03 80 40 40 40", "5 RUE B")]}
    assert A.choose([("Jean", "Dupont")], "1 RUE A", "21000", index) == ("03 80 10 10 10", A.ACCEPTE_FIXE)
    assert A.choose([("Paul", "Durand")], "1 RUE A", "21000", index) == (None, "plusieurs numéros")
    assert A.choose([("Luc", "Martin")], None, "21000", index) == ("03 80 40 40 40", A.ACCEPTE_ADRESSE_VIDE)
    assert A.choose([("Luc", "Martin")], "", "21000", index, ["5 RUE B"]) == (None, "adresse discordante")
    assert A.choose([("Luc", "Martin")], "9 RUE C", "21000", index) == (None, "adresse discordante")
    from prospection.enrich.siret import address_match
    assert address_match("08 RUE DU FAUX BAIL", "8 RUE DU FAUX BAIL", "10000")


def test_categorie_par_structure_la_plus_prioritaire(monkeypatch):
    """Fichier client : une structure prend le sous-type le plus prioritaire de ses événements encore valides
    (priorité et durée de validité du sous-type, v4.13), à égalité le plus récent ; l'administratif, les départs,
    les contacts et les arrivées à confirmer ne comptent pas (filtrés par l'historique)."""
    from datetime import date
    from types import SimpleNamespace

    vus = {}

    def ev(i, s, jour="2026-11-20"):
        return {"id_structure": i, "sous_type": s, "priorite": categories.SOUS_TYPES[s][1].priorite,
                "jour": date.fromisoformat(jour)}

    def evenements(**kw):
        vus.update(kw)
        return [ev("A", "deuxieme_site"), ev("A", "nouvelle_adresse"),          # plus récents d'abord
                ev("B", "nouveau_praticien"), ev("B", "demenage"),           # égalité (3) : le plus récent
                ev("C", "demenage"), ev("C", "passage_titulaire"),
                ev("D", "demenage", "2026-08-01"),                             # 90 jours : périmé le 30/10
                ev("E", "demenage", "2026-11-01"), ev("E", "nouvelle_adresse", "2026-05-01")]   # 180 jours : périmé
    monkeypatch.setattr(historique, "evenements", evenements)
    pr = SimpleNamespace(snapshot="2026-12-01")
    choix = fichier.categories_structures(pr)
    assert {i: e["sous_type"] for i, e in choix.items()} == {"A": "nouvelle_adresse", "B": "nouveau_praticien",
                                                             "C": "passage_titulaire", "E": "demenage"}
    assert choix["A"]["valide_jusqu_au"] == date(2027, 5, 19)
    assert str(vus["du"]) == "2026-06-04"                                     # plus longue validité : 180 jours
    assert not {"administratif", "depart", "contact", "arrivee"} & set(vus["categories_"])
    # avec une période : tous les événements de la période, même périmés
    assert "D" in fichier.categories_structures(pr, (date(2026, 7, 1), date(2026, 12, 1)))


def test_fichier_colonnes_evenement_et_changements(v4env, monkeypatch, tout_livrable):
    """v4.13 (K4) : la structure porte le détail de son événement retenu (sous-type, praticien concerné, ancien
    cabinet et son téléphone livré, fiabilité, date de validité) ; la feuille « Changements » a une ligne par
    événement valide de la zone, par priorité puis date ; hors zone et périmés exclus. Jamais de numéro RPPS."""
    from datetime import date

    def ev(i, s, jour, **kw):
        c, st = categories.SOUS_TYPES[s]
        return {"id_structure": i, "categorie": c.code, "sous_type": s, "priorite": st.priorite,
                "jour": date.fromisoformat(jour), "fiabilite": "sur", "id_evenement": None,
                "praticien_concerne": None, "id_ancien_cabinet": None, **kw}

    def evenements(**kw):
        return [ev("S1", "demenage", "2026-11-28"),
                ev("S2B", "nouvelle_adresse", "2026-11-25", praticien_concerne="ANNE TEST", id_ancien_cabinet="S1",
                   fiabilite="probable", id_evenement="abc"),
                ev("S8", "nouvelle_adresse", "2026-11-25"),                       # hors zone
                ev("S4", "demenage", "2026-08-01")]                               # périmé (90 jours)
    monkeypatch.setattr(historique, "evenements", evenements)
    monkeypatch.setattr(historique, "structures", lambda ids: {
        "S1": {"raison_sociale": "CABINET UN", "adresse": "1 rue a", "code_postal": "21000", "telephone_rpps": None}})
    out, _ = fichier.build(fichier.parse_zone("21"), network=False, out_dir=v4env / "out", apercu=True)
    wb = load_workbook(out / "APERCU-cabinets-dentaires-dept-21.xlsx")
    hdr = [c.value for c in wb["Cabinets"][1]]
    rows = {r[hdr.index("id_structure")]: dict(zip(hdr, r)) for r in wb["Cabinets"].iter_rows(min_row=2, values_only=True)}
    s = rows["S2B"]
    assert (s["evenement"], s["sous_type"], s["priorite"]) == ("Installation", "Nouvelle adresse", 1)
    assert s["id_evenement"] == "abc" and s["fiabilite"] == "à confirmer"             # v5.3 : vocabulaire D2
    assert not {"praticien_concerne", "ancien_cabinet", "telephone_ancien_cabinet", "contexte_exercice"} & set(s)
    assert "ANNE TEST" not in str(list(wb["Cabinets"].iter_rows(values_only=True)))
    assert s["valide_jusqu_au"] == "2027-05-24"
    assert rows["S4"]["valide_jusqu_au"] is None                  # événement périmé : classement d'après le statut
    # v5.3 : sans signal, le « Que faire » du client (jamais une colonne non livrée) ; « Changements » = les signaux
    assert s["que_faire"] == fichier.QUE_FAIRE_CLIENT["installation"]
    assert "ancien_cabinet" not in str(list(wb["Cabinets"].iter_rows(values_only=True)))
    g = list(wb["Guide"].iter_rows(values_only=True))
    assert g[0][:3] == ("Événement", "Précision", "Priorité")
    actions = [r[g[0].index("Que faire")] for r in g[1:]]
    assert not any("ancien cabinet" in (a or "") for a in actions) and fichier.QUE_FAIRE_CLIENT["nouveau_lieu"] in actions
    ch = list(wb["Changements"].iter_rows(values_only=True))
    assert ch[0] == tuple(t for _, t in fichier.CHANGEMENTS_CLIENT) and ch[1][0].startswith("Aucun signal")
    assert not any("rpps" in c for c in fichier.COLONNES_CHANGEMENTS)


def test_fichier_aligne_sur_les_signaux(v4env, monkeypatch, tout_livrable):
    """v5.3 : une structure qui a un signal porte, dans « Cabinets », son texte, sa fiabilité et sa validité (mêmes
    valeurs que l'export des signaux) ; « Changements » liste les signaux, en-têtes lisibles, identifiants masqués."""
    from datetime import date

    from prospection import signaux

    def ev(i, s, jour, **kw):
        c, st = categories.SOUS_TYPES[s]
        return {"id_structure": i, "categorie": c.code, "sous_type": s, "priorite": st.priorite,
                "jour": date.fromisoformat(jour), "fiabilite": "probable", "id_evenement": None,
                "praticien_concerne": None, "id_ancien_cabinet": None, **kw}

    monkeypatch.setattr(historique, "evenements", lambda **kw: [ev("S2B", "deuxieme_site", "2026-11-25")])
    sig = {"id_signal": "abc123", "jour": "2026-11-25", "signal": signaux.NOUVEAU_SITE,
           "que_faire": signaux.QUE_FAIRE[signaux.NOUVEAU_SITE], "fiabilite": "confirmé par Sirene",
           "a_contacter_avant": date(2027, 2, 23), "valable_jusqu_au": date(2027, 3, 25), "structure": "SELARL B",
           "adresse": "2 rue b", "code_postal": "21000", "commune": "Dijon", "nb_praticiens": "2 à 3",
           "telephone": "+33380000002", "id_structure": "S2B"}
    monkeypatch.setattr(fichier, "signaux_zone", lambda *a, **k: signaux.Resultat(signaux=[sig, dict(sig, id_structure="S9")]))
    out, _ = fichier.build(fichier.parse_zone("21"), network=False, out_dir=v4env / "out", apercu=True)
    wb = load_workbook(out / "APERCU-cabinets-dentaires-dept-21.xlsx")
    hdr = [c.value for c in wb["Cabinets"][1]]
    s = {r[hdr.index("id_structure")]: dict(zip(hdr, r)) for r in wb["Cabinets"].iter_rows(min_row=2, values_only=True)}["S2B"]
    assert (s["que_faire"], s["fiabilite"], s["valide_jusqu_au"]) == (sig["que_faire"], "confirmé par Sirene", "2027-03-25")
    wc = wb["Changements"]
    ch = list(wc.iter_rows(values_only=True))
    assert len(ch) == 2                                            # S9 hors du fichier : pas de ligne
    ligne = dict(zip(ch[0], ch[1]))
    assert ligne["Signal"] == signaux.NOUVEAU_SITE and ligne["id_signal"] == "abc123"
    assert ligne["Date du registre"].date() == date(2026, 11, 25) and ligne["Fiabilité"] == "confirmé par Sirene"
    assert wc.column_dimensions["N"].hidden and wc.column_dimensions["M"].hidden


def test_fichier_client_conforme_et_indices(v4env, monkeypatch):
    """v5.3 (R4.6) : le fichier ne livre que les structures livrables (les autres vont en indice par commune), sans
    colonne interdite, au vocabulaire livré ; sa livraison reste suspendue jusqu'au journal ligne par ligne (R4.7)."""
    from prospection import signaux

    monkeypatch.setattr(signaux, "natures", lambda: {"S5": "livrable", "S2B": "livrable"})
    out, stats = fichier.build(fichier.parse_zone("21"), network=False, out_dir=v4env / "out", apercu=True)
    path = out / "APERCU-cabinets-dentaires-dept-21.xlsx"
    wb = load_workbook(path)
    ws = wb["Cabinets"]
    hdr = [c.value for c in ws[1]]
    ids = {r[hdr.index("id_structure")] for r in ws.iter_rows(min_row=2, values_only=True)}
    types = {r[hdr.index("type_structure")] for r in ws.iter_rows(min_row=2, values_only=True)}
    assert ids <= {"S5", "S2B"} or "cabinet individuel" not in types
    assert "Indices par commune" in wb.sheetnames
    assert conformite.problemes(conformite.textes_xlsx(path), colonnes=hdr) == []
    garde = {r[0]: r[1] for r in wb["Lisez-moi"].iter_rows(values_only=True)}
    assert "en indice par commune" in garde["Structures livrées"] and "72 heures" in garde["Opposition"]
    with pytest.raises(conformite.SortieSuspendue):
        fichier.build(fichier.parse_zone("21"), network=False, out_dir=v4env / "out")
