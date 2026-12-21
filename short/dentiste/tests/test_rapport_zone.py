"""R5 : rapport de zone mensuel (sources de contexte et calcul, données fictives)."""

import gzip
import io
from datetime import date

import openpyxl
import pytest

from prospection import agregats, portrait, rapport_zone, signaux
from prospection.datagouv import Resource
from prospection.ingest import contexte

from test_mouvements import JOURS, batir, suite


def _gz(path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wb") as f:
        f.write(data)


ZONAGE = (
    '"source","date_maj","niveau","code","lib","com_code","com_lib","pop","zdent_niveau","zdent_date_arrete"\n'
    '"DataSanté","14/12/2026","COM","14258","Falaise","14258","Falaise","8 000","2_Sous_dotee","18/07/2024"\n'
    '"DataSanté","14/12/2026","COM","61006","Argentan","61006","Argentan","13 500","1_Tres_sous_dotee","18/07/2024"\n'
    '"DataSanté","14/12/2026","COM","75056","Paris","75056","Paris","2 100 000","NC",""\n'
    '"DataSanté","14/12/2026","ARM","75112","Paris 12e","75112","Paris 12e","140 000","4_Tres_dotee","01/02/2025"\n'
)
CNAM_EFF = (
    "\ufeffannee;profession_sante;region;libelle_region;departement;libelle_departement;classe_age;"
    "libelle_classe_age;libelle_sexe;effectif;densite\n"
    "2025;Ensemble des chirurgiens-dentistes;28;Normandie;14;Calvados;tout_age;Tout âge;tout sexe;400;57.0\n"
    "2025;Ensemble des chirurgiens-dentistes;28;Normandie;14;Calvados;tout_age;Tout âge;femmes;200;\n"
    "2020;Ensemble des chirurgiens-dentistes;28;Normandie;14;Calvados;tout_age;Tout âge;tout sexe;380;55.0\n"
    "2025;Chirurgiens-dentistes spécialistes d'orthopédie dento-faciale (ODF);28;Normandie;14;Calvados;tout_age;"
    "Tout âge;tout sexe;4;\n"
    "2025;Ensemble des chirurgiens-dentistes;28;Normandie;999;Tout département;tout_age;Tout âge;tout sexe;1500;50.0\n"
    "2025;Ensemble des chirurgiens-dentistes;99;FRANCE;999;FRANCE;tout_age;Tout âge;tout sexe;40149;58.0\n"
)
CNAM_HONO = (
    "\ufeffannee;profession_sante;region;libelle_region;departement;libelle_departement;"
    "hono_sans_depassement_moyens;depassements_moyens\n"
    "2025;Ensemble des chirurgiens-dentistes;28;Normandie;14;Calvados;150000;140000\n"
    "2025;Ensemble des chirurgiens-dentistes;99;FRANCE;999;FRANCE;168777;NS\n"
)


def _drees() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Effectifs"
    ws.append(["territoire", "region", "departement", "secteur_activite", "exercice", "tranche_age", "sexe",
               "effectif_2021", "effectif_2026"])
    ens = ("00-Ensemble", "0-Ensemble")
    for terr, reg, dep in (("0-France entière", "00-Ensemble", "000-Ensemble"),
                           ("1-France métropolitaine", "00-Ensemble", "000-Ensemble"),   # total partiel : ignoré
                           ("1-France métropolitaine", "28-Normandie", "014 -Calvados"),
                           ("1-France métropolitaine", "94-Corse", "02A -Corse-du-Sud")):
        ws.append([terr, reg, dep, ens[0], ens[1], "00-Ensemble", "0-Ensemble", 100, 120])
        ws.append([terr, reg, dep, ens[0], "1-Libéral", "00-Ensemble", "0-Ensemble", 80, 90])
        ws.append([terr, reg, dep, ens[0], ens[1], "09-entre 60 et 64 ans", "0-Ensemble", 10, 15])
        ws.append([terr, reg, dep, ens[0], ens[1], "10- 65 ans et plus", "0-Ensemble", 5, 9])
        ws.append([terr, reg, dep, ens[0], ens[1], "00-Ensemble", "1-Hommes", 60, 70])      # par sexe : ignoré
        ws.append([terr, reg, dep, "05-Cabinet individuel", ens[1], "00-Ensemble", "0-Ensemble", 1, 1])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.fixture
def sources(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    monkeypatch.setattr(contexte, "RAW_DIR", raw)
    _gz(raw / "zonage" / "2026-12-14" / f"{contexte.ZONAGE}.gz", ZONAGE.encode())
    _gz(raw / "cnam" / "2026-10-22" / "cnam-effectifs.csv.gz", CNAM_EFF.encode())
    _gz(raw / "cnam" / "2026-10-12" / "cnam-honoraires.csv.gz", CNAM_HONO.encode())
    _gz(raw / "drees" / "2026-11-17" / f"{contexte.DREES}.gz", _drees())
    for f in (contexte._zonage, contexte._cnam, contexte._drees):
        f.cache_clear()
    yield raw
    for f in (contexte._zonage, contexte._cnam, contexte._drees):
        f.cache_clear()


def test_lecture_des_sources(sources):
    z = contexte.zonage()
    assert z["14258"]["niveau"] == "Sous-dotée" and z["14258"]["population"] == 8000
    # Paris non classée : ses arrondissements comptent à sa place
    assert [e["code"] for e in contexte.zonage_communes({"75056", "14258", "99999"})] == ["14258", "75112"]
    c = contexte.cnam()
    assert c["14"]["effectifs"] == {2025: 400, 2020: 380} and c["14"]["densite"][2025] == 57.0
    assert c["14"]["odf"][2025] == 4 and c["14"]["honoraires_moyens"][2025] == 150000
    assert c["France"]["effectifs"][2025] == 40149 and c["France"]["depassements_moyens"][2025] is None
    assert "999" not in c                                       # total régional non lu
    d = contexte.drees()
    assert set(d) == {"France", "14", "2A"}
    assert d["14"] == {"effectifs": {2021: 100, 2026: 120}, "liberaux": {2021: 80, 2026: 90},
                       "60_et_plus": {2021: 15, 2026: 24}}
    assert contexte.publications() == {"zonage": "2026-12-14", "drees": "2026-11-17", "cnam": "2026-10-22"}


def test_sans_archive_rien_a_lire():
    assert contexte.zonage() == {} and contexte.cnam() == {} and contexte.drees() == {}
    assert contexte.publications() == {"zonage": None, "drees": None, "cnam": None}


def test_archivage_lien_stable_et_sous_ensemble(tmp_path, monkeypatch):
    monkeypatch.setattr(contexte, "RAW_DIR", tmp_path)
    res = {contexte.ZONAGE_DATASET: Resource("z1", "t-zonages-com.csv", "https://static/404/", "2026-12-14T16:10:23", 10),
           contexte.DREES_DATASET: Resource("d1", "Chirurgiens-dentistes RPPS 2012-2026.xlsx", "https://drees/x",
                                            "2026-11-17T13:43:15", None)}
    monkeypatch.setattr(contexte, "list_resources", lambda ds: [res[ds]])
    monkeypatch.setattr(contexte, "_modifie_cnam", lambda jeu: "2026-10-22T17:24:04+00:00")
    appels = []
    monkeypatch.setattr(contexte, "archive_url", lambda dossier, nom, url, **k: appels.append((dossier, nom, url, k)))
    contexte.archive()
    par_nom = {a[1]: a for a in appels}
    assert par_nom[contexte.ZONAGE][2] == "https://www.data.gouv.fr/api/1/datasets/r/z1"
    assert par_nom[contexte.ZONAGE][0] == tmp_path / "zonage" / "2026-12-14"
    assert par_nom[contexte.DREES][0] == tmp_path / "drees" / "2026-11-17"
    eff = par_nom["cnam-effectifs.csv"]
    assert eff[0] == tmp_path / "cnam" / "2026-10-22" and eff[3]["subset"] == "chirurgiens-dentistes, tout sexe"
    assert 'libelle_sexe = "tout sexe"' in eff[3]["params"]["where"]


def test_mois_par_defaut_et_bornes():
    assert rapport_zone.mois_par_defaut(("2026-11-19", "2026-12-21")) == "2026-11"
    assert rapport_zone.mois_par_defaut(("2026-12-02", "2026-12-21")) == "2026-12"     # aucun mois terminé couvert
    assert rapport_zone.mois_par_defaut(("2026-11-19", "2026-12-31")) == "2026-12"
    assert rapport_zone.bornes("2026-11", ("2026-11-19", "2026-12-21")) == (date(2026, 11, 19), date(2026, 11, 30), False)
    assert rapport_zone.bornes("2026-12", ("2026-11-01", "2027-01-05"))[2] is True
    with pytest.raises(ValueError):
        rapport_zone.bornes("2026-09", ("2026-11-19", "2026-12-21"))


def test_calibrage_du_rayon(monkeypatch):
    from test_mouvements import REF

    monkeypatch.setattr(rapport_zone.mouvements.geo, "communes", lambda: REF)
    monkeypatch.setattr(rapport_zone.mouvements.ameli, "snapshots", lambda: [])
    rapport_zone.mouvements._communes_version.cache_clear()
    monkeypatch.setattr(rapport_zone.mouvements, "communes", lambda: _Communes())

    def s(code):
        return {"code_commune": code, "code_postal": REF[code]["codes_postaux"][0]}

    # Argentan : 2 signaux sur place, 2 à Sévigny (≈ 3 km), 2 à Falaise (≈ 22 km) ; 60 jours mesurés
    r = signaux.Resultat(signaux=[s("61006")] * 2 + [s("61474")] * 2 + [s("14258")] * 2)
    c = rapport_zone.calibrer("61006", 40, {"2026-11": r}, 60)
    vol = {t["rayon_km"]: t["par_mois"] for t in c["table"]}
    assert vol[10] == 2.0 and vol[25] == 3.0 and c["par_mois"] == 3.0
    assert c["propose"] == 10 and c["cible"] == rapport_zone.CIBLE_PAR_MOIS
    assert rapport_zone.calibrer("61006", 40, {"2026-11": signaux.Resultat()}, 60)["propose"] is None


class _Communes:
    def __init__(self):
        from test_mouvements import REF
        self.ref = REF

    def point(self, code, cp):
        v = self.ref.get(code)
        return (v["lat"], v["lon"], "commune") if v else None


def _cases(x, chemin=()):
    if isinstance(x, dict):
        if set(x) >= {"nombre", "libelle"}:
            yield chemin, x
        for k, v in x.items():
            yield from _cases(v, (*chemin, k))
    elif isinstance(x, list):
        for v in x:
            yield from _cases(v, chemin)


def test_rapport_en_comptes_seulement(tmp_path, monkeypatch, sources, tout_livrable):
    batir(tmp_path, monkeypatch, suite(6))
    z = portrait.ZonePortrait("14258", 40)
    r = rapport_zone.calculer(z, JOURS[0][:7])
    assert r["mois"] == "2026-11" and r["historique_depuis"] == JOURS[0] and r["zone"].startswith("40 km autour")
    # aucun compte de personnes de 1 ou 2 ; les chiffres de la CNAM gardent son seuil de 5
    for chemin, c in _cases(r):
        if "cnam" in chemin:
            assert c["nombre"] is None or c["nombre"] >= agregats.SEUIL_CNAM, chemin
        elif chemin[:1] != ("signaux",):
            assert c["nombre"] not in (1, 2), chemin
    assert r["contexte"]["departements"][0]["cnam"]["odf"]["libelle"] == "moins de 5"
    texte = repr(r)
    assert "FICTIF" not in texte and "Dr " not in texte and "RPPS 1" not in texte
    # les signaux du mois sont ceux de l'export des signaux, comptés seulement (aucune dénomination dans le rapport)
    attendu = signaux.lister(zone=rapport_zone.mouvements.Zone("14258", 40), du=date(2026, 11, 1),
                             au=date(2026, 11, 30), le=date(2026, 11, 30))
    assert r["signaux"]["total"] == len(attendu.signaux) > 0
    assert all(s["structure"] not in texte for s in attendu.signaux if s["structure"])
    assert sum(e["nombre"] for e in r["signaux"]["evenements"]) == r["signaux"]["total"]
    assert [e["mois"] for e in r["evolution"]] == ["2026-11"]
    zon = r["contexte"]["zonage"]
    assert {n["niveau"] for n in zon["niveaux"]} >= {"Sous-dotée", "Très sous-dotée"}
    assert r["rayon"]["rayon_km"] == 40 and r["rayon"]["jours_mesures"] == 6
    # zone par départements : pas de rayon à proposer
    assert rapport_zone.calculer(portrait.ZonePortrait(departements=("14",)), "2026-11")["rayon"] is None


def test_rapport_produit_et_livre(tmp_path, monkeypatch, sources, tout_livrable):
    import prospection
    from openpyxl import load_workbook

    from prospection import conformite, export_signaux, obligations, store

    batir(tmp_path, monkeypatch, suite(6))
    monkeypatch.setattr(prospection, "DATA_DIR", tmp_path)
    monkeypatch.setattr(export_signaux, "DATA_DIR", tmp_path)
    z = portrait.ZonePortrait("14258", 40)
    # aperçu : comptes seulement, rien au journal, la liste des signaux n'est pas jointe
    a = rapport_zone.produire(z, "2026-11", le=date(2026, 12, 1))
    assert a["pdf"].read_bytes().startswith(b"%PDF") and a["signaux"] is None
    assert a["xlsx"].parent == tmp_path / "out" / "rapports" / "apercu" / "2026-11"
    wb = load_workbook(a["xlsx"])
    assert wb.sheetnames[0] == "Lisez-moi" and {"Ce mois-ci", "Sur 12 mois", "Zonage ARS", "Départements"} <= set(
        wb.sheetnames)
    textes = conformite.textes_xlsx(a["xlsx"])
    assert any(rapport_zone.LICENCE_CNAM in t for t in textes)          # attribution ODbL
    assert not any("FICTIF" in t or "Dr " in t for t in textes)
    assert "mois couvert en partie : dernière extraction le 06/11/2026" in rapport_zone.html(a["rapport"])
    # client : la page de bon usage est exigée, le rapport part avec les signaux du mois, inscrits au journal
    con = store.connect(tmp_path / "app.sqlite")
    try:
        with pytest.raises(ValueError, match="journal"):
            rapport_zone.produire(z, "2026-11", client="Labo C")
        monkeypatch.setattr(obligations, "url_page", lambda: "")
        with pytest.raises(conformite.LivraisonRefusee):
            rapport_zone.produire(z, "2026-11", client="Labo C", con=con)
        monkeypatch.setattr(obligations, "url_page", lambda: "https://exemple.invalid/bon-usage")
        c = rapport_zone.produire(z, "2026-11", client="Labo C", commande="C-1", con=con, le=date(2026, 12, 1))
        assert c["xlsx"].parent == c["signaux"].parent == tmp_path / "out" / "rapports" / "labo-c" / "2026-11"
        assert load_workbook(c["xlsx"]).properties.description == "Licence : Labo C, commande C-1"
        e = con.execute("SELECT export, destinataire, nb_lignes FROM envoi WHERE id = ?", (c["envoi_id"],)).fetchone()
        assert (e["export"], e["destinataire"]) == ("signaux", "Labo C")
        assert e["nb_lignes"] == c["rapport"]["signaux"]["total"] > 0
        assert "des signaux joint" in rapport_zone.html(c["rapport"], signaux_joints=True)
        assert con.execute("SELECT count(*) FROM envoi").fetchone()[0] == 1
    finally:
        con.close()


def test_zones_des_taches_et_des_abonnements(monkeypatch):
    from test_mouvements import REF

    monkeypatch.setattr(rapport_zone.geo, "communes", lambda: REF)
    assert rapport_zone.zone_de(departements=["21", " 71"]) == portrait.ZonePortrait(departements=("21", "71"))
    assert rapport_zone.zone_de(commune="14258", rayon_km=30) == portrait.ZonePortrait("14258", 30)
    assert rapport_zone.zone_de(code_postal="14700") == portrait.ZonePortrait("14258", 40)
    with pytest.raises(ValueError, match="inconnue"):
        rapport_zone.zone_de(commune="99999")
    with pytest.raises(ValueError):
        rapport_zone.zone_de()
    spec = {"zone": {"type": "rayon", "code_postal": "14700", "km": 25}}
    assert rapport_zone.zone_de_spec(spec) == portrait.ZonePortrait("14258", 25)
    assert rapport_zone.zone_de_spec({"zone": {"type": "region", "code": "27"}}).departements[:2] == ("21", "25")
    with pytest.raises(ValueError, match="nationale"):
        rapport_zone.zone_de_spec({"zone": {"type": "national"}})


def _abonner(con, client, spec, *, actif=1, debut="2026-12-01", fin=None):
    import json

    cid = con.execute("INSERT INTO client (nom, cree_le) VALUES (?, '2026-12-01')", (client,)).lastrowid
    return con.execute("INSERT INTO abonnement (client_id, spec, mode, actif, debut, fin) VALUES (?, ?, 'abonnement', "
                       "?, ?, ?)", (cid, json.dumps(spec), actif, debut, fin)).lastrowid


def test_taches_mensuelles(tmp_path, monkeypatch, sources, tout_livrable):
    import prospection
    from prospection import export_signaux, store, taches

    batir(tmp_path, monkeypatch, suite(6))
    db = tmp_path / "app.sqlite"
    monkeypatch.setattr(store, "CHEMIN", db)
    monkeypatch.setattr(prospection, "DATA_DIR", tmp_path)
    monkeypatch.setattr(taches, "DATA_DIR", tmp_path)
    monkeypatch.setattr(export_signaux, "DATA_DIR", tmp_path)
    con = store.connect(db)
    spec = {"zone": {"type": "departements", "codes": ["14"]}}
    actif = _abonner(con, "Labo A", spec)
    _abonner(con, "Labo B", spec, actif=0)                     # arrêté
    _abonner(con, "Labo C", spec, debut="2027-06-01")           # pas commencé
    _abonner(con, "Labo D", spec, fin="2026-11-30")             # fini
    assert [a["client"] for a in rapport_zone.abonnements_actifs(con, date(2026, 12, 21))] == ["Labo A"]
    assert "rapports_mensuels" in taches.SUITES["historique"]
    # une fois par mois : le mois traité est noté, un second passage ne dépose rien
    r = taches.rapports_mensuels({}, lambda _: None)
    assert r == {"mois": "2026-11", "deposes": 1}
    assert taches.rapports_mensuels({}, lambda _: None)["deposes"] == 0
    t = con.execute("SELECT type, params FROM tache").fetchall()
    assert [(x["type"], x["params"]) for x in t] == [("rapport_zone", f'{{"abonnement_id": {actif}, "mois": "2026-11"}}')]
    # la tâche livre le rapport au client de l'abonnement, signaux du mois au journal
    o = taches.rapport_zone({"abonnement_id": actif, "mois": "2026-11"}, lambda _: None)
    assert o["client"] == "Labo A" and o["pdf"].startswith("out/rapports/labo-a/2026-11/") and o["envoi_id"]
    assert con.execute("SELECT destinataire FROM envoi").fetchone()[0] == "Labo A"
    # aperçu par zone, sans abonnement ; abonnement inactif refusé
    a = taches.rapport_zone({"departements": ["14"], "mois": "2026-11"}, lambda _: None)
    assert a["pdf"].startswith("out/rapports/apercu/") and a["envoi_id"] is None and a["client"] is None
    with pytest.raises(taches.ParametreInvalide):
        taches.rapport_zone({"abonnement_id": actif + 1}, lambda _: None)
    con.close()


def test_route_du_rapport(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from prospection.api import create_app
    from test_mouvements import REF

    monkeypatch.setattr(rapport_zone.geo, "communes", lambda: REF)
    c = TestClient(create_app(tmp_path / "app.sqlite"))
    r = c.post("/v1/rapport-zone", json={"commune": "14258", "rayon_km": 30, "mois": "2026-11"})
    assert r.status_code == 202 and r.json()["type"] == "rapport_zone"
    assert r.json()["params"] == {"commune": "14258", "rayon_km": 30, "mois": "2026-11"}
    assert c.post("/v1/rapport-zone", json={"commune": "99999"}).status_code == 422
    assert c.post("/v1/rapport-zone", json={}).status_code == 422
    assert c.post("/v1/rapport-zone", json={"commune": "14258", "mois": "2026-13"}).status_code == 422
