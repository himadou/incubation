"""Message de test d'une zone (structures fictives)."""

from datetime import date
from types import SimpleNamespace

import pytest

from prospection import message_test as mt
from prospection import presentation, sans_nom, signaux


def S(k, signal, fiabilite, km, **c):
    return {"id_signal": f"s{k}", "id_structure": f"R{k}", "signal": signal, "fiabilite": fiabilite, "distance_km": km,
            "structure": f"SELARL ESSAI {k}", "type_structure": "société d'exercice", "adresse": f"{k} RUE DE L'EGLISE",
            "code_postal": "14700", "commune": "FALAISE", "code_commune": None, "source": signaux.SOURCE_RPPS,
            "praticiens": "Camille NOMINTERDIT", "telephone": "0231000000", **c}


C, L, A = signaux.CONFIRME_SIRENE, signaux.LU_AU_REGISTRE, signaux.A_CONFIRMER
LIGNES = [S(1, signaux.NOUVELLE_STRUCTURE, A, 1), S(2, signaux.NOUVELLE_ADRESSE, L, 12),
          S(3, signaux.NOUVELLE_STRUCTURE, C, 30, source=signaux.SOURCE_SIRENE),
          S(4, "La structure compte désormais 2 à 3 praticiens", A, 2), S(5, signaux.NOUVELLE_ADRESSE, L, 5),
          S(6, signaux.NOUVEAU_TITULAIRE, A, 9)]


def preparer_essai(tmp_path, monkeypatch, lignes=LIGNES, etape="test"):
    monkeypatch.setattr(signaux, "lister", lambda **k: SimpleNamespace(signaux=lignes))
    monkeypatch.setattr(mt.geo, "communes", lambda: {})
    monkeypatch.setattr(presentation, "signature", lambda: "Camille EXEMPLE")
    monkeypatch.setattr(presentation, "portrait", lambda *a: {
        "commune": "Falaise", "code_postal": "14700", "du": "2026-11-19", "au": "2026-12-23", "distances": [],
        "config": SimpleNamespace(rayon_km=40), "par_categorie": {"installation": 4, "reprise": 2, "depart": 3}})
    return mt.preparer("14258", 40, "14700", le=date(2026, 12, 24), etape=etape)


def test_les_plus_surs_d_abord_puis_les_plus_proches(tmp_path, monkeypatch):
    r = preparer_essai(tmp_path, monkeypatch)
    assert [x["id_signal"] for x in r["lignes"]] == ["s3", "s1", "s5", "s2", "s4"] and r["complet"]   # groupés par signal
    assert [x["lettre"] for x in r["lignes"]] == list("ABCDE") and r["nb_signaux"] == 6


def test_signal_rappele_avant_les_cabinets(tmp_path, monkeypatch):
    c = preparer_essai(tmp_path, monkeypatch)["courriel"]
    assert ("NOUVEAU CABINET : un cabinet vient d'apparaître à cette adresse\n"
            "A. Cabinet dentaire, 3 Rue de l'Eglise à Falaise (30 km)\nB. Cabinet dentaire, 1 Rue") in c["corps"]
    assert "4 nouveaux cabinets ouverts et 3 départs à moins de 40 km de Falaise (14700)" in c["corps"]
    assert c["objet"] == "Nouveau cabinet à Falaise, déménagement à Falaise… le saviez-vous ?"
    assert "et Sirene (Insee)" in c["corps"] and "Excel joint" in c["corps"]


def test_pret_a_envoyer_sans_fiabilite_nom_ni_telephone(tmp_path, monkeypatch):
    r = preparer_essai(tmp_path, monkeypatch)
    for t in (r["courriel"]["corps"], r["linkedin"]):
        assert t.startswith("Bonjour,\n") and not set("{}[]") & set(t)
        assert not any(x in t for x in ("NOMINTERDIT", "SELARL", "0231", "confirmer", "lu au registre", "29 €"))
    assert "Camille EXEMPLE" not in r["linkedin"]
    assert r["lignes"][0]["nom"].startswith("SELARL ESSAI 3") and "SELARL" not in r["lignes"][0]["cabinet"]   # auteur seul


def test_fichier_complet_nomme_les_cabinets_sans_prix(tmp_path, monkeypatch):
    r = preparer_essai(tmp_path, monkeypatch, etape="complet")
    for t in (r["courriel"]["corps"], r["linkedin"]):
        assert "- SELARL ESSAI 3, 3 Rue de l'Eglise à Falaise (30 km)" in t and "6 changements" in t
        assert not set("{}[]") & set(t) and "€" not in t and "NOMINTERDIT" not in t and "connaissiez" not in t
    assert r["courriel"]["objet"].startswith("Votre fichier : 6 changements")


def test_signal_sans_nom_ne_modifie_pas_l_original():
    s = S(1, signaux.NOUVELLE_STRUCTURE, A, 1, siret="12345678901234", evenement="SELARL ESSAI 1 ouvre", enseigne="DR X")
    n = sans_nom.signal(s)
    assert n["structure"] == "Cabinet dentaire" and not any(n[c] for c in ("praticiens", "siret", "evenement", "enseigne"))
    assert (n["adresse"], n["telephone"]) == (s["adresse"], s["telephone"]) and s["structure"] == "SELARL ESSAI 1"
    assert sans_nom.signal({**s, "type_structure": "centre de santé"})["structure"] == "Centre de santé dentaire"


@pytest.mark.parametrize("reglage", [{}, {"profil": "Complet"}, {"colonnes": ["praticiens", "siret", "evenement"]}])
def test_classeur_sans_nom(tmp_path, monkeypatch, reglage):
    from prospection import conformite, export_signaux, obligations
    monkeypatch.setattr(obligations, "individuels_livres", lambda: True)          # même avec D18
    champs = {"a_contacter_avant": "2027-01-10", "valable_jusqu_au": "2027-05-01", "que_faire": "Appeler le cabinet.",
              "evenement": "SELARL ESSAI ouvre", "enseigne": "CABINET NOMINTERDIT", "siret": "12345678901234"}
    res = signaux.Resultat()
    res.signaux.extend({**s, **champs} for s in LIGNES)
    textes = {}
    for sans in (True, False):
        c = export_signaux.ConfigSignaux(sans_nom=sans, **reglage)
        p = export_signaux.exporter(c, path=tmp_path / f"{sans}.xlsx", resultat=res, le=date(2026, 12, 24))
        textes[sans] = "\n".join(conformite.textes_xlsx(p))
    assert not any(x in textes[True] for x in ("SELARL ESSAI", "NOMINTERDIT", "12345678901234", "nom d'exercice"))
    assert "Cabinet dentaire" in textes[True] and "ne sont pas transmis pendant le test" in textes[True]
    assert "SELARL ESSAI 1" in textes[False] and "NOMINTERDIT" in textes[False]


def test_trois_du_meme_type_au_plus_et_une_adresse_une_fois():
    memes = [S(k, signaux.NOUVELLE_STRUCTURE, L, k) for k in range(1, 7)]
    assert len(mt.choisir(memes)) == mt.MAX_PAR_TYPE
    assert len(mt.choisir([memes[0], {**memes[1], "adresse": memes[0]["adresse"]}])) == 1


def test_zone_trop_pauvre(tmp_path, monkeypatch):
    r = preparer_essai(tmp_path, monkeypatch, LIGNES[:2])
    assert r["courriel"] is None and r["linkedin"] is None and r["nb_signaux"] == 2 and not r["complet"]


def test_route(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from prospection.api import create_app
    preparer_essai(tmp_path, monkeypatch)
    client = TestClient(create_app(tmp_path / "app.sqlite"))
    r = client.get("/v1/message-test", params={"code_commune": "14258"})
    assert r.status_code == 200 and len(r.json()["lignes"]) == 5
    assert client.get("/v1/message-test").status_code == 422
    assert client.get("/v1/message-test", params={"code_commune": "14258", "etape": "vente"}).status_code == 422


@pytest.mark.parametrize("brut, lu", [("4 PLACE DE LA REPUBLIQUE", "4 Place de la Republique"),
                                      ("92 Avenue du Docteur Donat", "92 Avenue du Docteur Donat"),
                                      ("REZE", "Reze")])
def test_adresse_lisible(brut, lu):
    assert mt._lisible(brut) == lu
