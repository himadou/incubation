"""BAN réduite (plan amélioration v2, C5) : adresses et identifiants inventés, aucun appel réseau."""

from __future__ import annotations

import json

import pytest

from prospection import adresses, ban, mouvements
from prospection.ban import Resultat

from test_mouvements import APRES, C, S, batir, par_nom, suite


def R(id_, score, label="25 Avenue des Tilleuls 14700 Falaise", type_="housenumber", cp="14700", lat=48.9, lon=-0.2):
    return Resultat(id_, type_, score, label, cp, "14258", "Falaise", lat, lon)


@pytest.fixture
def poser(monkeypatch):
    def f(entrees: dict[tuple[str, str], Resultat | None]):
        monkeypatch.setattr(ban, "cache", lambda: {ban.cle(a, cp): r for (a, cp), r in entrees.items()})
    return f


@pytest.mark.parametrize("avant, apres, attendu", [
    # le type de voie change ; la route n'existe pas, la BAN la rattache à l'avenue trouvée telle quelle
    (R("p1", 0.51), R("p1", 0.76), (adresses.CORRECTION, ban.REGLE)),
    (R("p1", 0.35), R("p1", 0.95), (adresses.CORRECTION, ban.REGLE)),
    # deux adresses qui existent toutes deux : deux points, rien ne change
    (R("p1", 0.95), R("p2", 0.95), (adresses.A_VERIFIER, "type_de_voie_different")),
    # rattachement trop faible, ou rue seulement : rien ne change
    (R("p1", 0.2), R("p1", 0.95), (adresses.A_VERIFIER, "type_de_voie_different")),
    (R("p1", 0.9, type_="street"), R("p1", 0.9, type_="street"), (adresses.A_VERIFIER, "type_de_voie_different")),
    (None, R("p1", 0.95), (adresses.A_VERIFIER, "type_de_voie_different")),
])
def test_type_de_voie(poser, avant, apres, attendu):
    poser({("25 route des Tilleuls", "14700"): avant, ("25 avenue des Tileuls", "14700"): apres})
    assert ban.comparer("25 route des Tilleuls", "14700", "25 avenue des Tileuls", "14700") == attendu


def test_code_postal_seul_et_regles_non_concernees(poser):
    poser({("3 rue A", "14700"): R("p1", 0.9), ("3 rue A", "14701"): R("p1", 0.9, cp="14700"),
           ("5 rue A", "14700"): R("p1", 0.9)})
    assert ban.comparer("3 rue A", "14701", "3 rue A", "14700") == (adresses.CORRECTION, ban.REGLE)
    # même rue, autre numéro : la BAN ne tranche pas (verdicts de l'auteur), même avec un même point
    assert ban.comparer("5 rue A", "14700", "3 rue A", "14700")[1] == "meme_voie_autre_numero"


def test_commune_et_distance(poser):
    poser({("1 rue X", "14700"): R("p1", 0.9), ("2 rue X", "14700"): R("p2", 0.5),
           ("3 rue X", "14700"): R("p3", 0.9, cp="14000"), ("4 rue X", "14700"): R("p4", 0.9, lat=48.9009)})
    assert ban.commune("1 rue X", "14700") == ("14258", "Falaise")
    assert ban.commune("2 rue X", "14700") is None and ban.commune("3 rue X", "14700") is None   # score, code postal
    assert ban.commune("9 rue X", "14700") is None
    assert ban.distance_m("1 rue X", "14700", "4 rue X", "14700") == 100
    assert ban.distance_m("1 rue X", "14700", "9 rue X", "14700") is None


def test_a_geocoder_et_completer(tmp_path, monkeypatch):
    lignes = [{"regle_classement": "code_postal_seul", "ancienne_adresse": "3 rue A", "ancien_code_postal": "14701",
               "adresse": "3  rue A", "code_postal": "14700", "commune": "Falaise", "commune_source": "rpps"},
              {"regle_classement": "autre_voie", "ancienne_adresse": "9 rue B", "ancien_code_postal": "14700",
               "adresse": "1 rue C", "code_postal": "14700", "commune": None, "commune_source": None}]
    paires = ban.a_geocoder(lignes)
    assert paires == [("3 rue A", "14701"), ("3  rue A", "14700"), ("1 rue C", "14700")]   # jamais « 9 rue B »
    monkeypatch.setattr(ban, "fichier", lambda: tmp_path / "ban" / "geocodage.json")
    monkeypatch.setattr(ban, "cache", lambda: ({k: Resultat(**v) if v else None for k, v in json.loads(
        ban.fichier().read_text()).items()} if ban.fichier().exists() else {}))
    envoyes = []
    monkeypatch.setattr(ban, "_interroger", lambda client, a, cp: envoyes.append((a, cp)) or (
        R("p1", 0.9) if a.startswith("3") else None))
    monkeypatch.setattr(ban, "PAR_SECONDE", 10_000)
    assert ban.completer(paires) == {"demandees": 3, "deja": 0, "trouvees": 2, "introuvables": 1}
    assert envoyes == [("3 rue A", "14701"), ("3 rue A", "14700"), ("1 rue C", "14700")]       # adresses seules
    assert ban.completer(paires) == {"demandees": 0, "deja": 3, "trouvees": 0, "introuvables": 0}
    assert ban.resultat("3 RUE A", "14700").id == "p1" and ban.resultat("1 rue C", "14700") is None


def test_type_de_voie_corrige_dans_les_mouvements(tmp_path, monkeypatch, poser):
    """Déménagement « 23 rue G » → « 23 place G » : même point BAN, donc administratif pour tous les lecteurs."""
    place = (*C(70, "23 place G", [6, 7])[:2], "23 place G", *C(70, "23 place G", [6, 7])[3:])
    apres = [place if x[0] == S(70) else x for x in APRES]
    batir(tmp_path, monkeypatch, {j: v if i == 0 else apres for i, (j, v) in enumerate(suite(6).items())})
    farid = par_nom(mouvements.lister())["Dr Farid NOIR"][0]
    assert farid["regle_classement"] == "type_de_voie_different" and farid["distance_adresses_m"] is None
    poser({("23 rue G", "14700"): R("p1", 0.95, label="23 Rue G 14700 Falaise"),
           ("23 place G", "14700"): R("p1", 0.4, label="23 Rue G 14700 Falaise")})
    assert "Dr Farid NOIR" not in par_nom(mouvements.lister())
    # écarté dès la lecture de l'historique : une seule ligne pour le cabinet, avec ses deux titulaires
    [m] = [x for x in mouvements.lister(administratif=True)["mouvements"] if x["id_structure"] == S(70)]
    assert m["categorie"] == "administratif" and m["regle_classement"] == ban.REGLE and m["distance_adresses_m"] == 0
    assert m["praticien"] == "Dr Farid NOIR ; Dr Gaelle VERT"


def test_tache_du_worker_apres_l_historique(monkeypatch):
    """Le worker géocode les nouveaux mouvements après chaque reconstruction de l'historique."""
    from prospection import taches
    assert taches.SUITES["historique"] == ["ban", "sirene", "rapports_mensuels"]
    monkeypatch.setattr(mouvements, "lister", lambda **k: {"mouvements": [
        {"regle_classement": "autre_voie", "adresse": "1 rue C", "code_postal": "14700", "commune": None,
         "commune_source": None}]})
    vus = []
    monkeypatch.setattr(ban, "completer", lambda paires: vus.extend(paires) or {"demandees": len(vus)})
    assert taches.TYPES["ban"]({}, lambda t: None) == {"demandees": 1} and vus == [("1 rue C", "14700")]
