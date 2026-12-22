"""Labos Sirene (page Recrutement, étape 2) : import local sur des réponses d'API simulées, sans réseau."""

from __future__ import annotations

import json
import re

import httpx
import pytest

from prospection import labos, store
from prospection.enrich import siret

COMMUNES = {
    "21231": {"nom": "Dijon", "lat": 47.32, "lon": 5.04, "codes_postaux": ["21000"], "departement": "21"},
    "71270": {"nom": "Mâcon", "lat": 46.31, "lon": 4.83, "codes_postaux": ["71000"], "departement": "71"},
}


def etab(siret_, cp, commune, *, siege=False, lat="47.3", lon="5.0", idcc=None, etat="A"):
    return {"siret": siret_, "code_postal": cp, "commune": commune, "libelle_commune": "X", "adresse": f"1 RUE A {cp}",
            "est_siege": siege, "etat_administratif": etat, "latitude": lat, "longitude": lon,
            "liste_idcc": idcc, "tranche_effectif_salarie": "02", "annee_tranche_effectif_salarie": "2024",
            "activite_principale": "32.50A", "date_creation": "2015-01-01", "date_debut_activite": "2015-01-01"}


def entreprise(siren, nom, *, idcc=None, tranche="02", cat="PME", ouverts=1, opposition=False, ei=False,
               dirigeants=None, siege=None, matching=None, finances=None):
    return {"siren": siren, "nom_complet": nom, "nom_raison_sociale": nom, "activite_principale": "32.50A",
            "activite_principale_naf25": "32.50Y", "categorie_entreprise": cat, "nature_juridique": "1000" if ei else "5499",
            "tranche_effectif_salarie": tranche, "annee_tranche_effectif_salarie": "2024", "date_creation": "2023-05-01",
            "etat_administratif": "A", "nombre_etablissements": ouverts, "nombre_etablissements_ouverts": ouverts,
            "opposition_diffusion_commerciale": opposition, "statut_diffusion": "O",
            "complements": {"liste_idcc": idcc, "est_entrepreneur_individuel": ei, "est_ess": False},
            "dirigeants": dirigeants or [], "finances": finances or {}, "siege": siege,
            "matching_etablissements": matching or []}


def jeu(tranche_alpha="02", avec_podo=True):
    """Côte-d'Or fictive : IDCC 0993 → ALPHA (+ un établissement à Mâcon), LABO SECRET (opposition) ;
    NAF 32.50A → ALPHA, ORTHOPEDIE BETA (groupe), PROTHESES GAMMA (EI), PODO LABO (à revoir), sur 2 pages."""
    a21 = etab("11111111100011", "21000", "21231", siege=True, idcc=["0993"])
    a71 = etab("11111111100029", "71000", "71270", lat=None, lon=None, idcc=["0993"])
    alpha = lambda matching: entreprise(  # noqa: E731
        "111111111", "LABO DENTAIRE ALPHA", idcc=["0993"], tranche=tranche_alpha, ouverts=2, siege=a21,
        matching=matching, finances={"2023": {"ca": 1, "resultat_net": 1}, "2024": {"ca": 500000, "resultat_net": 20000}},
        dirigeants=[{"siren": "999999999", "denomination": "HOLDING A", "qualite": "Président de SAS",
                     "type_dirigeant": "personne morale"},
                    {"siren": "888888888", "denomination": "CAC", "qualite": "Commissaire aux comptes titulaire",
                     "type_dirigeant": "personne morale"}])
    s21 = etab("22222222200010", "21000", "21231", siege=True)
    secret = entreprise("222222222", "LABO SECRET", idcc=["0993"], opposition=True, siege=s21, matching=[s21])
    beta = entreprise("333333333", "ORTHOPEDIE BETA", cat="ETI", ouverts=40,
                      siege=etab("33333333300010", "31300", "31555", siege=True),
                      matching=[etab("33333333300099", "21000", "21231")])
    g21 = etab("44444444400010", "21000", "21231", siege=True)
    gamma = entreprise("444444444", "JEAN SECRET (PROTHESES GAMMA)", ei=True, tranche="NN", siege=g21, matching=[g21],
                       dirigeants=[{"nom": "SECRET", "prenoms": "Jean", "date_de_naissance": "1960-01",
                                    "qualite": "Entrepreneur individuel", "type_dirigeant": "personne physique"}])
    podo = entreprise("555555555", "PODO LABO", siege=etab("55555555500010", "21000", "21231", siege=True),
                      matching=[etab("55555555500010", "21000", "21231", siege=True)])
    # ressortie par un établissement fermé du département : hors zone, pas gardée
    fermee = entreprise("666666666", "LABO DENTAIRE FERME", siege=etab("66666666600010", "89000", "89024", siege=True),
                        matching=[etab("66666666600028", "21000", "21231", etat="F")])
    naf_pages = [[alpha([a21]), beta, gamma, fermee], [podo] if avec_podo else []]
    return {"idcc": [alpha([a21]), secret], "naf": naf_pages, "nom_alpha": alpha([a21, a71])}


class FausseApi:
    def __init__(self, donnees, *, premier_429=False):
        self.d = donnees
        self.appels: list[dict] = []
        self.premier_429 = premier_429

    def __call__(self, request: httpx.Request) -> httpx.Response:
        p = dict(request.url.params)
        self.appels.append(p)
        if self.premier_429 and len(self.appels) == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        page = int(p.get("page", 1))
        if p.get("activite_principale") == "32.50Y":
            return httpx.Response(400, json={"erreur": "Au moins un paramètre `activite_principale` est non valide."})
        if "q" in p:
            res = [self.d["nom_alpha"]] if p["q"] == "LABO DENTAIRE ALPHA" else []
            return self._page(res, 1, 1)
        if p.get("departement") != "21":
            return self._page([], 1, 1)
        if p.get("id_convention_collective") == "0993":
            return self._page(self.d["idcc"], 1, 1)
        pages = self.d["naf"]
        return self._page(pages[page - 1], page, len(pages))

    @staticmethod
    def _page(results, page, total_pages):
        return httpx.Response(200, json={"results": results, "page": page, "total_pages": total_pages,
                                         "total_results": len(results)})


def _import(con, api, tmp_path, jour="1"):
    client = siret.Client(cache_dir=tmp_path / "cache" / jour, http=httpx.Client(transport=httpx.MockTransport(api)),
                          min_interval=0)
    return labos.importer(con, departements=["21"], client=client, placer=labos.Placement(COMMUNES))


@pytest.fixture
def con(tmp_path):
    return store.connect(tmp_path / "app.sqlite")


def _labo(con, siren):
    return dict(con.execute("SELECT * FROM labo WHERE siren = ?", (siren,)).fetchone())


def test_import_classe_fusionne_et_complete(con, tmp_path):
    api = FausseApi(jeu(), premier_429=True)
    bilan = _import(con, api, tmp_path)

    assert bilan["entreprises"] == 5
    assert "refusé" in bilan["verifications"]["naf25"]
    assert bilan["changements"]["nouveau"] == 5
    alpha = _labo(con, "111111111")
    assert (alpha["est_labo_certain"], alpha["est_labo_probable"], alpha["est_groupe"]) == (1, 0, 0)
    assert json.loads(alpha["trouve_par"]) == ["idcc", "naf"]          # union par SIREN
    assert (alpha["a_holding"], alpha["siren_holding"]) == (1, "999999999")   # commissaire aux comptes ignoré
    assert (alpha["ca_dernier"], alpha["ca_annee"], alpha["resultat_net_dernier"]) == (500000, "2024", 20000)
    # établissement de Mâcon : absent de la requête par département, retrouvé par le nom ; placé à la commune
    assert alpha["etablissements_complets"] == 1
    etabs = {r["siret"]: dict(r) for r in con.execute("SELECT * FROM labo_etablissement WHERE siren = '111111111'")}
    assert set(etabs) == {"11111111100011", "11111111100029"}
    assert etabs["11111111100029"]["departement"] == "71"
    assert (etabs["11111111100029"]["latitude"], etabs["11111111100029"]["geocode_niveau"]) == (46.31, "commune")
    assert etabs["11111111100011"]["geocode_niveau"] == "sirene"

    beta = _labo(con, "333333333")
    assert beta["est_groupe"] == 1 and beta["etablissements_complets"] == 0
    assert not any(a.get("q") == "ORTHOPEDIE BETA" for a in api.appels)   # groupe : pas de complément
    gamma = _labo(con, "444444444")
    assert gamma["est_labo_probable"] == 1 and gamma["est_entrepreneur_individuel"] == 1
    podo = _labo(con, "555555555")
    assert (podo["est_labo_certain"], podo["est_labo_probable"], podo["est_groupe"]) == (0, 0, 0)
    assert _labo(con, "222222222")["opposition_diffusion_commerciale"] == 1
    assert con.execute("SELECT count(*) FROM labo WHERE siren = '666666666'").fetchone()[0] == 0

    # pagination : la page 2 du NAF a été demandée ; le 429 a été réessayé
    assert any(a.get("activite_principale") == "32.50A" and a.get("page") == "2" for a in api.appels)
    assert api.appels[0] == api.appels[1]


def test_aucun_dirigeant_stocke(con, tmp_path):
    _import(con, FausseApi(jeu()), tmp_path)
    dump = "\n".join(con.iterdump())
    assert "dirigeants" not in dump and "1960-01" not in dump and "Jean\"" not in dump
    assert '"prenoms"' not in dump and "Commissaire" not in dump
    # la raison sociale d'un entrepreneur individuel reste (c'est son nom d'entreprise)
    assert _labo(con, "444444444")["nom"] == "JEAN SECRET (PROTHESES GAMMA)"


def test_import_idempotent_historique_et_changements(con, tmp_path):
    _import(con, FausseApi(jeu()), tmp_path, "1")
    n = con.execute("SELECT count(*) FROM labo_etablissement").fetchone()[0]
    bilan = _import(con, FausseApi(jeu()), tmp_path, "2")
    assert bilan["changements"]["nouveau"] == 0 and bilan["changements"]["tranche"] == 0
    assert con.execute("SELECT count(*) FROM labo").fetchone()[0] == 5
    assert con.execute("SELECT count(*) FROM labo_etablissement").fetchone()[0] == n
    premier = _labo(con, "111111111")["premier_import"]

    bilan = _import(con, FausseApi(jeu(tranche_alpha="03", avec_podo=False)), tmp_path, "3")
    assert bilan["changements"]["tranche"] == 1 and bilan["changements"]["absent"] == 1
    assert [tuple(r) for r in con.execute("SELECT type, avant, apres FROM labo_changement "
                                          "WHERE siren = '111111111' AND import_id = 3")] == [("tranche", "02", "03")]
    assert _labo(con, "555555555")["present"] == 0
    assert _labo(con, "111111111")["premier_import"] == premier
    hist = con.execute("SELECT tranche_effectif FROM labo_historique WHERE siren = '111111111' ORDER BY import_id")
    assert [r[0] for r in hist] == ["02", "02", "03"]


def test_meme_jour_reutilise_le_cache(con, tmp_path):
    _import(con, FausseApi(jeu()), tmp_path, "1")
    api = FausseApi(jeu())
    bilan = _import(con, api, tmp_path, "1")
    assert api.appels == [] and bilan["requetes"] == 0


def test_stats(con, tmp_path):
    _import(con, FausseApi(jeu()), tmp_path)
    st = labos.stats(con, departements=["21"])
    assert (st["labos"], st["certains"], st["probables"], st["a_revoir"], st["groupes"], st["opposition"]) == (5, 2, 1, 1, 1, 1)
    assert st["coeur_de_cible"] == 1 and st["crees_depuis_2022"] == 2
    assert labos.stats(con, departements=["71"])["labos"] == 1          # ALPHA, par son établissement de Mâcon
    assert labos.dernier_import(con)["verifications"]["naf25"].startswith("refusé")


@pytest.mark.parametrize("nom, idcc, attendu", [
    ("LABORATOIRE DE PROTHESE DENTAIRE X", [], (False, True, False)),
    ("SARL DENTAL CERAM", [], (False, True, False)),
    ("LABO ORTHOPEDIE DU PIED", [], (False, False, False)),
    ("PROTHESES ET ORTHESES Y", [], (False, False, False)),
    ("ACCIDENT SERVICES", [], (False, False, False)),
    ("NIMPORTE", ["0993"], (True, False, False)),
])
def test_classer(nom, idcc, attendu):
    assert labos.classer(entreprise("1", nom, siege={}), idcc) == attendu


def test_groupe_seulement_sans_nom_dentaire():
    assert labos.classer(entreprise("1", "ORTHO GROUPE", cat="ETI", siege={}), [])[2]
    assert not labos.classer(entreprise("1", "RESEAU DENTAIRE", cat="ETI", ouverts=8, siege={}), [])[2]
    assert not labos.classer(entreprise("1", "ORTHO GROUPE", cat="ETI", siege={}), ["0993"])[2]


def test_retry_after():
    assert siret._attente(httpx.Response(429, headers={"Retry-After": "3"}), defaut=9) == 3
    assert siret._attente(httpx.Response(429), defaut=9) == 9
    assert siret._attente(httpx.Response(429, headers={"Retry-After": "999"}), defaut=9) == 120


def test_nature_courte():
    assert labos.nature_courte("5499") == "SARL" and labos.nature_courte(None) is None
    assert labos.nature_courte("5308") == "Société en commandite par actions"   # libellé officiel avant « ( »


def test_libelles_officiels():
    assert labos.libelles("tranches-effectifs")["02"] == "3 à 5 salariés"
    assert labos.libelles("natures-juridiques")["5710"].startswith("SAS")


# ---------------------------------------------------------------- étape 3 : recherche, rayon, score, API

from datetime import date  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from prospection import geo, historique  # noqa: E402
from prospection.api import create_app  # noqa: E402

AUJOURDHUI = date(2026, 11, 29)
PLACER = labos.Placement(COMMUNES)


EVENEMENTS = [   # historique fictif : (jour, catégorie pour un labo, commune, code postal)
    ("2026-11-20", "installation", "21231", "21000"), ("2026-11-25", "reprise", "21231", "21000"),
    ("2026-11-22", "nouveau_lieu", "71270", "71000"), ("2025-06-01", "installation", "21231", "21000"),   # hors 1 an
    ("2026-11-21", "installation", "", "99999"),                                                        # non placé
]


@pytest.fixture(autouse=True)
def historique_fictif(monkeypatch):
    """Jamais l'historique réel : par défaut aucun historique publié ; ``historique_fictif(EVENEMENTS)`` en donne un."""
    def installer(evenements=None):
        def charger(du, au):
            if evenements is None:
                return None
            return ([{"jour": j, "categorie": t, "code_commune": c, "code_postal": cp, "commune": COMMUNES.get(c, {}).get("nom")}
                     for j, t, c, cp in evenements if du.isoformat() <= j <= au.isoformat()],
                    ("2025-01-01", "2026-11-28"))
        monkeypatch.setattr(labos, "charger_evenements", charger)
    installer()
    return installer


@pytest.fixture
def base(con, tmp_path):
    _import(con, FausseApi(jeu()), tmp_path)
    return con


def _cherche(con, **f):
    return labos.rechercher(con, labos.Recherche(**f), placer=PLACER, aujourd_hui=AUJOURDHUI)


def _sirens(res):
    return [x["siren"] for x in res["labos"]]


def test_distance_haversine_cas_connu():
    # Paris (Notre-Dame) – Lyon (Bellecour) : ≈ 392 km à vol d'oiseau
    assert geo.haversine_km(48.8530, 2.3499, 45.7578, 4.8320) == pytest.approx(392, abs=2)
    assert geo.haversine_km(47.0, 5.0, 47.0, 5.0) == 0


def test_valeurs_par_defaut_sures(base):
    res = _cherche(base)
    # certains et probables seulement ; groupe (BETA), à revoir (PODO) et opposition (SECRET) écartés
    assert set(_sirens(res)) == {"111111111", "444444444"}
    assert res["exclus_opposition"] == 1
    assert "222222222" not in str(res)                                 # jamais renvoyé, même en facette
    assert set(_sirens(_cherche(base, univers=["a_revoir"], inclure_groupes=True))) == {"333333333", "555555555"}


def test_rayon_un_labo_compte_une_fois_et_rend_le_plus_proche(base):
    res = _cherche(base, ref_lat=46.30, ref_lon=4.82, rayon_km=20)       # près de Mâcon
    assert _sirens(res) == ["111111111"] and res["total"] == 1
    alpha = res["labos"][0]
    assert alpha["siret_proche"] == "11111111100029" and alpha["code_postal"] == "71000"
    assert alpha["distance_km"] == pytest.approx(geo.haversine_km(46.30, 4.82, 46.31, 4.83), abs=0.1)
    assert res["reference"]["rayon_km"] == 20
    assert _cherche(base, ref_lat=46.30, ref_lon=4.82, rayon_km=1)["total"] == 0
    # depuis Dijon, l'établissement le plus proche d'ALPHA est celui de Dijon
    res = _cherche(base, ref_code_postal="21000", rayon_km=40, tri="distance")
    assert res["labos"][0]["siret_proche"] == "11111111100011" and res["reference"]["niveau"] == "code postal"


def test_reference_structure_rpps(base, monkeypatch):
    monkeypatch.setattr(historique, "structure", lambda i: {
        "id_structure": i, "raison_sociale": "SELARL NOUVELLE", "enseigne": None, "code_commune": "71270",
        "code_postal": "71000", "commune": "Mâcon"} if i == "R1" else None)
    res = _cherche(base, ref_structure="R1", rayon_km=30)
    assert _sirens(res) == ["111111111"]
    assert res["reference"]["libelle"] == "SELARL NOUVELLE, Mâcon" and res["reference"]["niveau"] == "commune"
    with pytest.raises(labos.ReferenceIntrouvable):
        _cherche(base, ref_structure="INCONNUE")


def test_filtres_un_par_un(base):
    tous = dict(univers=["certain", "probable", "a_revoir"], inclure_groupes=True)
    assert set(_sirens(_cherche(base, **tous, tranche=["NN"]))) == {"444444444"}
    assert set(_sirens(_cherche(base, **tous, entrepreneur_individuel=True))) == {"444444444"}
    assert set(_sirens(_cherche(base, **tous, reseau="multi_sites"))) == {"111111111", "333333333"}
    assert set(_sirens(_cherche(base, **tous, holding=True))) == {"111111111"}
    assert set(_sirens(_cherche(base, **tous, comptes_publies=True, resultat_min=10000))) == {"111111111"}
    assert _cherche(base, **tous, ca_max=1000)["total"] == 0
    assert set(_sirens(_cherche(base, **tous, departement=["71"]))) == {"111111111"}
    assert set(_sirens(_cherche(base, **tous, region=["27"]))) == {"111111111", "333333333", "444444444",
                                                                   "555555555"}
    assert set(_sirens(_cherche(base, **tous, code_postal=["31300"]))) == {"333333333"}
    assert _cherche(base, **tous, cree_avant=date(2020, 1, 1))["total"] == 0
    assert _cherche(base, **tous, cree_depuis_ans=5)["total"] == 4
    # combinaison
    assert set(_sirens(_cherche(base, **tous, departement=["21"], entrepreneur_individuel=False,
                                reseau="independant"))) == {"555555555"}


def test_prereglages_respectent_leurs_regles(base):
    tous = dict(univers=["certain", "probable", "a_revoir"], inclure_groupes=True)
    for p in labos.PREREGLAGES:
        res = _cherche(base, **tous, **p["filtres"])
        for x in res["labos"]:
            fiche = labos.fiche(base, x["siren"], placer=PLACER, aujourd_hui=AUJOURDHUI)
            if "tranche" in p["filtres"]:
                assert x["tranche_effectif"] in p["filtres"]["tranche"]
            if p["filtres"].get("reseau") == "independant":
                assert x["nb_etablissements_ouverts"] == 1
            if p["filtres"].get("entrepreneur_individuel") is False:
                assert not fiche["est_entrepreneur_individuel"]


def test_facettes_disjonctives_et_justes(base):
    res = _cherche(base, tranche=["02"])
    assert _sirens(res) == ["111111111"]
    tranches = {f["valeur"]: f["nombre"] for f in res["facettes"]["tranche"]}
    assert tranches == {"NN": 1, "02": 1}               # la facette tranche ignore son propre filtre
    univers = {f["valeur"]: f["nombre"] for f in res["facettes"]["univers"]}
    # la facette univers applique le filtre tranche mais pas le sien : PODO (02, à revoir) y figure
    assert univers == {"certain": 1, "probable": 0, "a_revoir": 1}     # toutes les valeurs, ordre fixe
    assert [f["valeur"] for f in res["facettes"]["univers"]] == ["certain", "probable", "a_revoir"]
    assert sum(n for v, n in univers.items() if v in ("certain", "probable")) == res["total"]
    assert {f["valeur"]: f["nombre"] for f in res["facettes"]["departement"]} == {"21": 1, "71": 1}
    libelles = {f["valeur"]: f["libelle"] for f in res["facettes"]["tranche"]}
    assert libelles["02"] == "3 à 5 salariés"


def test_score_detaille_et_signaux(base):
    res = _cherche(base)
    alpha = next(x for x in res["labos"] if x["siren"] == "111111111")
    assert alpha["score"] == 8                          # certain 2 + 3 à 9 3 + société 1 + récent 1 + résultat 1
    assert {d["critere"] for d in alpha["score_detail"]} == {"labo_certain", "tranche_3_9", "societe", "recent",
                                                             "resultat_positif"}
    gamma = next(x for x in res["labos"] if x["siren"] == "444444444")
    assert gamma["score"] == 2                          # indépendant 1 + récent 1
    for t in ("offre_essai", "recrutement_commercial", "site_web"):
        base.execute("INSERT INTO labo_signal (siren, type, date, cree_le) VALUES ('444444444', ?, '2026-11-29', 'x')",
                     (t,))
    res = _cherche(base)
    gamma = next(x for x in res["labos"] if x["siren"] == "444444444")
    assert gamma["score"] == 6                          # +2 par signal actif, plafonné à +4 ; site_web ne compte pas
    assert set(_sirens(_cherche(base, signal=["site_web"]))) == {"444444444"}
    assert _sirens(res) == ["111111111", "444444444"]   # tri par score décroissant


def test_recherche_incoherente():
    with pytest.raises(ValueError):
        labos.Recherche(tri="distance")
    with pytest.raises(ValueError):
        labos.Recherche(ref_code_postal="21000", ref_commune="21231")
    with pytest.raises(ValueError):
        labos.Recherche(ref_lat=47.0)
    with pytest.raises(ValueError):
        labos.Recherche(rayon_km=150)


@pytest.fixture
def api(base, tmp_path, monkeypatch):
    monkeypatch.setattr(labos, "placement_defaut", lambda: PLACER)
    return TestClient(create_app(tmp_path / "app.sqlite"))


def test_api_liste_fiche_etat(api):
    r = api.get("/v1/labos", params={"ref_lat": 46.30, "ref_lon": 4.82, "rayon_km": 20})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1 and body["labos"][0]["siren"] == "111111111" and body["exclus_opposition"] == 0
    assert body["source"]["libelle"].startswith("Sirene") and body["source"]["date"]
    r = api.get("/v1/labos", params=[("univers", "certain"), ("univers", "a_revoir"), ("inclure_groupes", "true")])
    assert {x["siren"] for x in r.json()["labos"]} == {"111111111", "333333333", "555555555"}

    f = api.get("/v1/labos/111111111", params={"ref_code_postal": "71000"}).json()
    assert len(f["etablissements"]) == 2 and f["idcc"] == ["0993"] and f["siren_holding"] == "999999999"
    assert {e["siret"]: e["distance_km"] for e in f["etablissements"]}["11111111100029"] == 0
    assert "dirigeants" not in str(f) and f["historique"] and f["changements"][0]["type"] == "nouveau"

    r = api.get("/v1/labos/222222222")
    assert r.status_code == 404 and "opposition" in r.json()["title"]
    assert api.get("/v1/labos/000000000").status_code == 404

    e = api.get("/v1/labos/etat-import").json()
    assert e["dernier_import"]["verifications"]["naf25"].startswith("refusé") and e["stats"]["certains"] == 2
    ref = api.get("/v1/referentiels").json()["labos"]
    assert ref["rayon"] == {"defaut": 40, "min": 1, "max": 100}
    assert {p["id"] for p in ref["prereglages"]} >= {"coeur_de_cible", "solo"}


def test_api_parametres_invalides(api):
    assert api.get("/v1/labos", params={"tri": "distance"}).status_code == 422
    assert api.get("/v1/labos", params={"rayon_km": 0}).status_code == 422
    assert api.get("/v1/labos", params={"inconnu": 1}).status_code == 422
    assert api.get("/v1/labos", params={"signal": "pas_un_type"}).status_code == 422
    assert api.get("/v1/labos", params={"ref_code_postal": "99999"}).status_code == 404


# ---------------------------------------------------------------- étape 5 : recrutement, signaux, statut

def test_recruter_idempotent_sans_ecraser(base):
    p, cree = labos.recruter(base, "111111111", motif="cabinet nouveau à Mâcon", siret="11111111100029",
                             distance_km=2.5, ref_structure="R1")
    assert cree and p["segment"] == "labo" and p["siren"] == "111111111"
    assert (p["entreprise"], p["code_postal"], p["siret"]) == ("LABO DENTAIRE ALPHA", "71000", "11111111100029")
    assert (p["motif_recrutement"], p["distance_km"], p["ref_structure"]) == ("cabinet nouveau à Mâcon", 2.5, "R1")
    assert p["prenom"] == "" and p["nom"] == "" and p["source"].startswith("Sirene")
    base.execute("UPDATE prospect SET prenom = 'Camille', notes = 'appelé' WHERE id = ?", (p["id"],))
    p2, cree2 = labos.recruter(base, "111111111", motif="autre motif")
    assert not cree2 and p2["id"] == p["id"]
    assert (p2["prenom"], p2["notes"], p2["motif_recrutement"]) == ("Camille", "appelé", "cabinet nouveau à Mâcon")
    assert base.execute("SELECT count(*) FROM prospect WHERE siren = '111111111'").fetchone()[0] == 1
    # défaut : le siège
    p3, _ = labos.recruter(base, "444444444")
    assert p3["siret"] == "44444444400010"


def test_recruter_retrouve_un_prospect_saisi_a_la_main(base):
    pid, _ = store.upsert_prospect(base, {"segment": "labo", "prenom": "Ana", "entreprise": "Gamma",
                                          "code_postal": "21000", "siret": "444 444 444 00010"})
    p, cree = labos.recruter(base, "444444444", motif="x")
    assert not cree and p["id"] == pid and p["siren"] == "444444444" and p["motif_recrutement"] == ""


def test_recruter_refuse_les_oppositions_et_les_inconnus(base):
    with pytest.raises(labos.LaboExclu):
        labos.recruter(base, "222222222")
    with pytest.raises(KeyError):
        labos.recruter(base, "000000000")
    res = labos.recruter_lot(base, [{"siren": "111111111"}, {"siren": "222222222"}, {"siren": "111111111"}])
    assert [(r["cree"], r["erreur"] is None) for r in res] == [(True, True), (False, False), (False, True)]
    assert base.execute("SELECT count(*) FROM prospect").fetchone()[0] == 1


def test_statut_du_recrutement_filtre_et_facette(base):
    assert {x["statut_recrutement"] for x in _cherche(base)["labos"]} == {"nouveau"}
    p, _ = labos.recruter(base, "111111111")
    res = _cherche(base)
    alpha = next(x for x in res["labos"] if x["siren"] == "111111111")
    assert (alpha["statut_recrutement"], alpha["prospect_id"]) == ("prospect", p["id"])
    store.creer_conversation(base, prospect_id=p["id"])
    assert _sirens(_cherche(base, statut=["conversation"])) == ["111111111"]
    assert _sirens(_cherche(base, statut=["nouveau"])) == ["444444444"]
    base.execute("UPDATE prospect SET opposition = 1 WHERE id = ?", (p["id"],))
    res = _cherche(base)
    assert {f["valeur"]: f["nombre"] for f in res["facettes"]["statut"]} == {
        "nouveau": 1, "prospect": 0, "conversation": 0, "refus": 1}


def test_signaux_saisis_a_la_main(base):
    s = labos.ajouter_signal(base, "444444444", type="offre_essai", source="https://exemple.fr/essai",
                             date_=date(2026, 11, 20), valeur="1er cas offert")
    assert s["date"] == "2026-11-20" and labos.signaux(base, "444444444")[0]["id"] == s["id"]
    with pytest.raises(labos.SignalInvalide):
        labos.ajouter_signal(base, "444444444", type="inconnu", source="x")
    with pytest.raises(labos.SignalInvalide):
        labos.ajouter_signal(base, "444444444", type="autre", source="  ")
    with pytest.raises(labos.LaboExclu):
        labos.ajouter_signal(base, "222222222", type="autre", source="x")
    labos.supprimer_signal(base, s["id"])
    assert labos.signaux(base, "444444444") == []


def test_api_recruter_et_signaux(api):
    r = api.post("/v1/labos/111111111/recruter", json={"motif": "zone de Dijon", "distance_km": 1.2})
    assert r.status_code == 201 and r.json()["cree"] and r.json()["prospect"]["siren"] == "111111111"
    r2 = api.post("/v1/labos/111111111/recruter", json={"motif": "autre"})
    assert r2.status_code == 200 and not r2.json()["cree"]
    assert r2.json()["prospect"]["motif_recrutement"] == "zone de Dijon"
    assert api.post("/v1/labos/222222222/recruter", json={}).status_code == 404
    p = next(x for x in api.get("/v1/prospects").json() if x["siren"] == "111111111")
    assert p["distance_km"] == 1.2 and p["recrute_le"]

    lot = api.post("/v1/labos/recruter-lot", json={"labos": [{"siren": "444444444"}, {"siren": "222222222"}],
                                                   "motif": "lot"}).json()
    assert lot[0]["cree"] and lot[1]["erreur"]
    assert api.post("/v1/labos/recruter-lot", json={"labos": []}).status_code == 422

    s = api.post("/v1/labos/444444444/signaux", json={"type": "recrutement_commercial", "source": "offre d'emploi vue"})
    assert s.status_code == 201
    assert api.post("/v1/labos/444444444/signaux", json={"type": "autre", "source": ""}).status_code == 422
    assert api.post("/v1/labos/444444444/signaux", json={"type": "pas_un_type", "source": "x"}).status_code == 422
    assert len(api.get("/v1/labos/444444444/signaux").json()) == 1
    assert api.delete(f"/v1/labos/signaux/{s.json()['id']}").status_code == 204
    assert api.delete(f"/v1/labos/signaux/{s.json()['id']}").status_code == 404
    liste = api.get("/v1/labos").json()
    assert {x["siren"]: x["statut_recrutement"] for x in liste["labos"]}["444444444"] == "prospect"


# ---------------------------------------------------------------- étape 6 : zone active, tendance

def test_zone_active_sans_historique(base):
    res = _cherche(base)
    assert res["zone_active"]["disponible"] is False
    assert {x["nb_evenements_proches"] for x in res["labos"]} == {None}
    assert not any(c["critere"] == "zone_active" for x in res["labos"] for c in x["score_detail"])


def test_zone_active_compte_rayon_periode_etablissements(base, historique_fictif):
    historique_fictif(EVENEMENTS)
    res = _cherche(base)
    z = res["zone_active"]
    assert z["disponible"] and z["evenements"] == 3 and z["non_places"] == 1
    assert (z["du"], z["couvert_du"]) == ("2025-11-29", "2025-01-01")
    n = {x["siren"]: x["nb_evenements_proches"] for x in res["labos"]}
    # ALPHA : Dijon (2) + son site de Mâcon (1) ; GAMMA : Dijon seulement (Mâcon ≈ 115 km)
    assert n == {"111111111": 3, "444444444": 2}
    alpha = next(x for x in res["labos"] if x["siren"] == "111111111")
    zone = next(c for c in alpha["score_detail"] if c["critere"] == "zone_active")
    assert zone["points"] == 3 and "3 cabinets" in zone["libelle"] and "40 km" in zone["libelle"]
    gamma = next(x for x in res["labos"] if x["siren"] == "444444444")
    assert next(c["points"] for c in gamma["score_detail"] if c["critere"] == "zone_active") == 2
    # période plus longue : l'événement de 2025 entre ; rayon de 1 km : Dijon (≈ 3,6 km) sort
    assert {x["siren"]: x["nb_evenements_proches"] for x in _cherche(base, periode_jours=730)["labos"]}["444444444"] == 3
    assert {x["siren"]: x["nb_evenements_proches"] for x in _cherche(base, rayon_km=1)["labos"]} == {
        "111111111": 1, "444444444": 0}
    # filtre « au moins N » et tri
    assert _sirens(_cherche(base, zone_active_min=3)) == ["111111111"]
    assert _sirens(_cherche(base, tri="zone_active")) == ["111111111", "444444444"]


def test_zone_active_fiche(base, historique_fictif):
    historique_fictif(EVENEMENTS)
    f = labos.fiche(base, "111111111", placer=PLACER, aujourd_hui=AUJOURDHUI)
    z = f["zone_active"]
    assert f["nb_evenements_proches"] == 3
    assert {t["valeur"]: t["nombre"] for t in z["par_type"]} == {"installation": 1, "reprise": 1, "nouveau_lieu": 1}
    assert z["communes"] == [{"commune": "Dijon", "nombre": 2}, {"commune": "Mâcon", "nombre": 1}]


def test_zone_active_grille_egale_au_calcul_brut():
    import random

    rnd = random.Random(7)
    communes = {f"C{i}": {"nom": f"C{i}", "lat": rnd.uniform(42.5, 50.5), "lon": rnd.uniform(-4.5, 7.5),
                          "codes_postaux": []} for i in range(400)}
    evs = [{"categorie": "installation", "code_commune": rnd.choice(list(communes)), "code_postal": "", "commune": None}
           for _ in range(1500)]
    zone = labos.ZoneActive(evs, labos.Placement(communes), rayon_km=37, du=AUJOURDHUI, au=AUJOURDHUI,
                            couvert=("x", "y"))
    for _ in range(200):
        lat, lon = rnd.uniform(42.5, 50.5), rnd.uniform(-4.5, 7.5)
        attendu = sum(1 for e in evs if geo.haversine_km(lat, lon, communes[e["code_commune"]]["lat"],
                                                          communes[e["code_commune"]]["lon"]) <= 37)
        assert sum(zone.points[k]["n"] for k in zone.autour(lat, lon)) == attendu


def test_tendance_apres_deux_imports(con, tmp_path):
    _import(con, FausseApi(jeu()), tmp_path, "1")
    assert {x["tendance"] for x in _cherche(con)["labos"]} == {"inconnue"}
    _import(con, FausseApi(jeu(tranche_alpha="11")), tmp_path, "2")
    res = _cherche(con)
    assert {x["siren"]: x["tendance"] for x in res["labos"]} == {"111111111": "hausse", "444444444": "stable"}
    assert _sirens(_cherche(con, tendance=["hausse"])) == ["111111111"]
    assert {f["valeur"]: f["nombre"] for f in res["facettes"]["tendance"]} == {
        "hausse": 1, "baisse": 0, "stable": 1, "inconnue": 0}
    _import(con, FausseApi(jeu(tranche_alpha="NN")), tmp_path, "3")
    assert {x["siren"]: x["tendance"] for x in _cherche(con)["labos"]}["111111111"] == "baisse"


def test_api_zone_active(api, historique_fictif):
    historique_fictif(EVENEMENTS)
    body = api.get("/v1/labos", params={"zone_active_min": 3, "periode_jours": 365}).json()
    assert [x["siren"] for x in body["labos"]] == ["111111111"] and body["zone_active"]["disponible"]
    f = api.get("/v1/labos/111111111", params={"rayon_km": 1}).json()
    assert f["zone_active"]["communes"] == [{"commune": "Mâcon", "nombre": 1}]
    assert api.get("/v1/labos", params={"periode_jours": 1}).status_code == 422
    ref = api.get("/v1/referentiels").json()["labos"]
    assert ref["periode"]["defaut"] == 365 and [t["valeur"] for t in ref["tendances"]][0] == "hausse"


# ---------------------------------------------------------------- étape 7 : couverture des filtres, facettes

TOUS = dict(univers=["certain", "probable", "a_revoir"], inclure_groupes=True)


def test_filtres_restants(base):
    base.execute("UPDATE labo SET est_qualiopi = 1, est_organisme_formation = 1, est_ess = 1 WHERE siren = '444444444'")
    base.execute("UPDATE labo SET nature_juridique = '5453' WHERE siren = '555555555'")  # SARL coopérative artisanale
    base.execute("UPDATE labo_etablissement SET date_debut_activite = '2026-03-01' WHERE siret = '11111111100029'")
    assert set(_sirens(_cherche(base, **TOUS, qualiopi=True))) == {"444444444"}
    assert set(_sirens(_cherche(base, **TOUS, organisme_formation=True))) == {"444444444"}
    assert set(_sirens(_cherche(base, **TOUS, ess=True))) == {"444444444"}
    assert "444444444" not in _sirens(_cherche(base, **TOUS, qualiopi=False))
    assert set(_sirens(_cherche(base, **TOUS, nature_juridique=["1000"]))) == {"444444444"}
    assert set(_sirens(_cherche(base, **TOUS, cooperative_gie=True))) == {"555555555"}
    assert "555555555" not in _sirens(_cherche(base, **TOUS, cooperative_gie=False))
    assert set(_sirens(_cherche(base, **TOUS, commune=["71270"]))) == {"111111111"}
    assert set(_sirens(_cherche(base, **TOUS, debut_activite_depuis=date(2026, 1, 1)))) == {"111111111"}
    assert set(_sirens(_cherche(base, **TOUS, ca_min=1))) == set(_sirens(_cherche(base, **TOUS, comptes_publies=True)))
    assert "111111111" not in _sirens(_cherche(base, **TOUS, resultat_max=0))
    # pagination : pages disjointes, même total
    p1, p2 = _cherche(base, **TOUS, tri="nom", taille=2, page=1), _cherche(base, **TOUS, tri="nom", taille=2, page=2)
    assert p1["total"] == p2["total"] == 4 and len(p1["labos"]) == 2 and not set(_sirens(p1)) & set(_sirens(p2))
    # combinaison de plusieurs familles : forme + commune + statut + signal
    labos.ajouter_signal(base, "444444444", type="offre_essai", source="x")
    assert _sirens(_cherche(base, **TOUS, nature_juridique=["1000"], commune=["21231"], statut=["nouveau"],
                            signal=["offre_essai"])) == ["444444444"]
    assert _cherche(base, **TOUS, nature_juridique=["1000"], statut=["prospect"])["total"] == 0


def test_chaque_champ_de_recherche_est_teste():
    """Un filtre ajouté à ``Recherche`` sans test fait échouer la suite."""
    source = open(__file__, encoding="utf-8").read()
    manquants = [c for c in labos.Recherche.model_fields if not re.search(rf"\b{c}\s*=", source)]
    assert manquants == []


@pytest.mark.parametrize("filtres", [{}, {"ref_lat": 47.3, "ref_lon": 5.0, "rayon_km": 50}, {"tranche": ["02"]}])
def test_compteurs_de_facettes_egaux_aux_resultats(base, historique_fictif, filtres):
    """Critère d'acceptation 7 : pour chaque valeur de chaque facette, filtrer sur elle (les autres filtres
    gardés) donne exactement le nombre affiché."""
    historique_fictif(EVENEMENTS)
    labos.recruter(base, "111111111")
    labos.ajouter_signal(base, "444444444", type="cfao_visible", source="x")
    base_f = {**TOUS, **filtres}
    res = _cherche(base, **base_f)
    verifies = 0
    for nom, valeurs in res["facettes"].items():
        for v in valeurs:
            if v["valeur"] == "?":
                continue
            f = dict(base_f)
            f[nom] = v["valeur"] if nom == "reseau" else [v["valeur"]]
            assert _cherche(base, **f)["total"] == v["nombre"], (nom, v)
            verifies += 1
    assert verifies >= 15


def test_points_zone_active_proportionnels_et_plafonnes(base):
    labo = labos._charger(base, ["444444444"])[0]
    labo["univers"] = labos.univers(labo)
    pts = {n: next((c["points"] for c in labos.score(labo, AUJOURDHUI, evenements_proches=n, rayon_km=40)[1]
                    if c["critere"] == "zone_active"), 0) for n in (None, 0, 1, 2, 3, 4, 9)}
    plafond = labos.bareme()["poids"]["zone_active_plafond"]
    assert pts == {None: 0, 0: 0, 1: 1, 2: 2, 3: 3, 4: min(4, plafond), 9: plafond}


# --- import hebdomadaire et bouton « Mettre à jour » -----------------------------------------------------------

def test_import_hebdomadaire_planifie_reessai_et_jamais_double(con):
    """Le worker dépose un import France une semaine après le dernier import France réussi (tout de suite s'il n'y
    en a jamais eu ; un import d'un département ne compte pas) ; après un échec, pas avant 6 h ; jamais deux en file."""
    from datetime import datetime, timedelta, timezone

    t0 = datetime(2026, 11, 30, 8, 0, tzinfo=timezone.utc)
    assert labos.import_du(con, t0)                                            # jamais importé
    con.execute("INSERT INTO labo_import (debut, fin, perimetre) VALUES (?, ?, ?)", (t0.isoformat(), t0.isoformat(), '["21"]'))
    assert labos.import_du(con, t0)                                            # un département seulement
    con.execute("INSERT INTO labo_import (debut, fin, perimetre) VALUES (?, ?, ?)", (t0.isoformat(), t0.isoformat(), '"france"'))
    assert not labos.import_du(con, t0 + timedelta(days=6, hours=23))
    assert labos.import_du(con, t0 + timedelta(days=7))
    assert labos.prochain_import(con, t0) == t0 + timedelta(days=7)

    t, cree = labos.lancer_import(con)                                         # bouton
    assert cree and labos.tache_import_en_cours(con) == t
    assert labos.lancer_import(con) == (t, False)                              # jamais doublé
    assert not labos.import_du(con, t0 + timedelta(days=8))                    # déjà en file

    echec = t0 + timedelta(days=8)
    store.finir_tache(con, t, erreur="Traceback…\nConnectError : réseau indisponible")
    con.execute("UPDATE tache SET fin = ? WHERE id = ?", (echec.isoformat(), t))
    assert not labos.import_du(con, echec + timedelta(hours=5, minutes=59))
    assert labos.import_du(con, echec + timedelta(hours=6))
    e = labos.etat_import(con)
    assert e["dernier_echec"]["erreur"] == "ConnectError : réseau indisponible" and e["tache_en_cours"] is None

    t2, _ = labos.lancer_import(con)                                           # réussi : l'échec n'est plus affiché
    store.finir_tache(con, t2, resultat={})
    assert labos.etat_import(con)["dernier_echec"] is None


def test_worker_depose_l_import_des_labos(con, tmp_path, monkeypatch):
    """Le worker met l'import France en file quand il est dû (seulement s'il archive : réseau), puis l'exécute."""
    from prospection import historique, taches, worker

    monkeypatch.setattr(store, "connect", lambda *a, **k: con)
    monkeypatch.setattr(worker, "_archive_due", lambda *a: False)              # ni archivage
    monkeypatch.setattr(historique, "courant", lambda: "publié")               # ni construction de l'historique
    appels = []
    monkeypatch.setitem(taches.TYPES, "labos_import", lambda params, progres: appels.append(params) or {"labos": 0})
    worker.run(une_fois=True, archiver=False)
    assert appels == []                                                        # --sans-archive : pas de réseau
    worker.run(une_fois=True, archiver=True)
    assert appels == [{}]
    assert con.execute("SELECT statut FROM tache WHERE type = 'labos_import'").fetchone()[0] == "termine"


def test_api_bouton_mettre_a_jour(api):
    r = api.post("/v1/labos/import")
    assert r.status_code == 202 and r.json()["type"] == "labos_import" and r.json()["params"] == {}
    assert api.post("/v1/labos/import").json()["id"] == r.json()["id"]        # pas de doublon
    e = api.get("/v1/labos/etat-import").json()
    assert e["tache_en_cours"] == r.json()["id"] and e["intervalle_jours"] == 7 and e["prochain_import"]


# ---------------------------------------------------------------- export XLSX des résultats

def _classeur(source):
    from io import BytesIO

    from openpyxl import load_workbook
    wb = load_workbook(BytesIO(source) if isinstance(source, bytes) else source, read_only=True)
    lignes = list(wb["Labos"].iter_rows(values_only=True))
    return lignes[0], lignes[1:], {k: v for k, v in wb["Lisez-moi"].iter_rows(values_only=True)}


def test_export_toutes_pages_dans_l_ordre_du_tri(base, tmp_path, historique_fictif):
    historique_fictif(EVENEMENTS)
    f = dict(**TOUS, ref_code_postal="21000", rayon_km=100, tri="distance", page=2, taille=1)
    res = _cherche(base, **f)
    ordre = [x["siren"] for p in range(1, res["total"] + 1) for x in _cherche(base, **{**f, "page": p})["labos"]]
    path = labos.exporter(base, labos.Recherche(**f), path=tmp_path / "labos.xlsx", placer=PLACER,
                          aujourd_hui=AUJOURDHUI)
    entete, lignes, garde = _classeur(path)
    assert [l[entete.index("siren")] for l in lignes] == ordre and len(ordre) == res["total"] > 1
    assert "distance_km" in entete and "evenements_proches" in entete
    assert "222222222" not in str(lignes)                                # opposition : jamais listé
    assert garde["Lignes"] == str(res["total"]) and garde["Exclus"].startswith(str(res["exclus_opposition"]))
    assert "code postal 21000, rayon de 100 km" in garde["Point de référence"]
    assert "inclure_groupes : oui" in garde["Filtres"] and garde["Tri"].startswith("distance")
    assert all(l[entete.index("annuaire_entreprises")].endswith(l[0]) for l in lignes)
    _, lignes, garde = _classeur(labos.exporter(base, labos.Recherche(), path=tmp_path / "defaut.xlsx",
                                                placer=PLACER, aujourd_hui=AUJOURDHUI))
    assert {l[0] for l in lignes} == {"111111111", "444444444"} and garde["Filtres"].startswith("par défaut")


def test_api_export(api, tmp_path, monkeypatch):
    monkeypatch.setattr(labos, "DATA_DIR", tmp_path)                    # jamais le vrai data/
    r = api.get("/v1/labos/export", params=[("univers", "certain"), ("univers", "a_revoir"), ("inclure_groupes", "true"),
                                            ("taille", "1")])
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxmlformats")
    entete, lignes, _ = _classeur(r.content)
    assert {l[0] for l in lignes} == {"111111111", "333333333", "555555555"} and "distance_km" not in entete
    assert api.get("/v1/labos/export", params={"ref_code_postal": "99999"}).status_code == 404
    assert api.get("/v1/labos/export", params={"tri": "distance"}).status_code == 422
    assert list((tmp_path / "out" / "labos").glob("*.xlsx"))


def test_zone_active_un_evenement_compte_une_fois():
    """v4.13 (K4) : deux lignes de même id_evenement (arrivée et départ liés) comptent pour un événement."""
    ev = [{"id_evenement": "a"}, {"id_evenement": "a"}, {"id_evenement": None}, {"id_evenement": None}, {"id_evenement": "b"}]
    assert len(labos.uniques(ev)) == 4


def test_carte_de_la_concurrence(base):
    """R7.3 : points des labos retenus (toutes pages) avec leurs alertes ; un labo fermé montré pour son alerte s'il
    est dans le rayon ; un labo opposé jamais, même avec une alerte."""
    base.execute("UPDATE labo SET present = 0 WHERE siren = '111111111'")      # ALPHA absent du dernier import
    alertes = [
        {"siren": "444444444", "type": "Annonce BODACC", "alerte": "Annonce BODACC publiée le 10/11/2026",
         "jour": "2026-11-10", "lien": "https://www.bodacc.fr/x", "lat": 47.32, "lon": 5.04},
        {"siren": "111111111", "type": "Labo fermé", "alerte": "Labo fermé (Sirene, le 02/11/2026)",
         "jour": "2026-11-02", "lien": None, "lat": 47.32, "lon": 5.04},
        {"siren": "222222222", "type": "Labo fermé", "alerte": "Labo fermé (Sirene, le 02/11/2026)",
         "jour": "2026-11-02", "lien": None, "lat": 47.32, "lon": 5.04},              # opposé : jamais
        {"siren": "111111111", "type": "Labo fermé", "alerte": "x", "jour": "2026-11-02", "lien": None,
         "lat": None, "lon": None},
    ]
    r = labos.carte(base, labos.Recherche(ref_commune="21231", rayon_km=30, entrepreneur_individuel=True), placer=PLACER,
                    aujourd_hui=AUJOURDHUI, alertes=alertes)
    par = {p["siren"]: p for p in r["points"]}
    assert "222222222" not in par
    assert par["444444444"]["alertes"] == [{"type": "Annonce BODACC", "alerte": "Annonce BODACC publiée le 10/11/2026",
                                            "jour": "2026-11-10", "lien": "https://www.bodacc.fr/x"}]
    assert par["111111111"]["ferme"] is True and len(par["111111111"]["alertes"]) == 2
    assert r["reference"]["rayon_km"] == 30 and r["alertes"] == 3
    loin = labos.carte(base, labos.Recherche(ref_commune="71270", rayon_km=5), placer=PLACER, aujourd_hui=AUJOURDHUI,
                       alertes=alertes)
    assert "111111111" not in {p["siren"] for p in loin["points"]}                   # hors du rayon
