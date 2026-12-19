"""Dossier de présentation pour un labo : le premier message ne contient aucune donnée personnelle."""

import re
from collections import Counter
from datetime import date

import pytest

from prospection import presentation

from test_mouvements import batir, suite


def test_dossier_de_presentation(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    d = presentation.preparer("14258", 40, out_dir=tmp_path / "presentation")
    noms = {p.name for p in d.iterdir()}
    assert {"1-premier-message.txt", "2-fiche-mouvements.pdf", "2-fiche-mouvements.html", "LISEZMOI.html",
            "3-exemple-14258-40km.xlsx"} <= noms
    premier = (d / "1-premier-message.txt").read_text()
    assert "« exemple »" in premier and "dans un rayon de 40 km autour" in premier
    assert "Bonjour {prenom}," in premier and "{source_adresse}" in premier and "{total" not in premier
    assert premier.startswith("Objet : ") and "« STOP »" in premier and "Je prépare un service" in premier
    # trop peu de changements à juger : pas de courriel d'évaluation, et le dossier le dit
    assert not {"4-message-envoi.txt", "5-relance.txt", "6-merci.txt"} & noms
    assert "Évaluation impossible" in (d / "LISEZMOI.html").read_text()
    assert not re.search(r"\bDr\b|FICTIF|DURAND|ROUX|PETIT|\b0\d{9}\b|\b1\d{10}\b", premier)   # aucun nom ni numéro
    assert "6 fois sur 7" in (d / "2-fiche-mouvements.html").read_text()                 # justesse mesurée
    assert "avocat" in (d / "LISEZMOI.html").read_text()
    p = presentation.portrait("14258", 40)
    inv = presentation.invitation_linkedin(p)
    assert len(inv) <= presentation.LIMITE_INVITATION and inv.startswith("Bonjour [Prénom]")
    linkedin = (d / "1-linkedin.txt").read_text()
    assert inv in linkedin and "« exemple » avec l'adresse courriel" in linkedin and "une seule relance" in linkedin
    assert not re.search(r"\bDr\b|FICTIF|DURAND|ROUX|PETIT|\b0\d{9}\b|\b1\d{10}\b", linkedin)


def test_commune_du_code_postal(monkeypatch):
    ref = {"21231": {"nom": "Dijon", "codes_postaux": ["21000"]},
           "14258": {"nom": "A", "codes_postaux": ["14000"]}, "14999": {"nom": "B", "codes_postaux": ["14000"]}}
    monkeypatch.setattr(presentation.geo, "communes", lambda: ref)
    assert presentation.commune_du_code_postal("21000") == "21231"
    with pytest.raises(ValueError, match="plusieurs communes"):
        presentation.commune_du_code_postal("14000")
    with pytest.raises(ValueError, match="inconnu"):
        presentation.commune_du_code_postal("99999")


def test_resume_de_zone_sans_fiabilite_ni_donnee_personnelle(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from prospection.api import create_app

    batir(tmp_path, monkeypatch, suite(6))
    client = TestClient(create_app(tmp_path / "app.sqlite"))
    r = client.get("/v1/mouvements/resume", params={"code_commune": "14258", "rayon_km": 40})
    assert r.status_code == 200
    z = r.json()
    assert z["zone"].startswith("dans un rayon de 40 km autour") and z["total"] > 0 and z["du"] and z["au"]
    assert sum(c["nombre"] for c in z["par_categorie"]) == z["total"]
    assert z["faible"] == (z["total"] < z["seuil_faible"])
    assert z["courriel"] == presentation.courriel_zone(presentation.portrait("14258", 40))   # mêmes chiffres
    assert z["linkedin"]["message"] == presentation.message_linkedin(presentation.portrait("14258", 40))
    avec_cp = client.get("/v1/mouvements/resume", params={"code_commune": "14258", "code_postal": "14700"}).json()
    assert "autour de 14700" in avec_cp["courriel"]["corps"]
    brut = r.text
    assert "fiabilit" not in brut and "sûr" not in brut and "telephone" not in brut          # curiosité, pas détail
    assert not re.search(r"FICTIF|DURAND|ROUX|PETIT|\b0\d{9}\b", brut)
    assert client.get("/v1/mouvements/resume", params={"code_commune": "99999"}).status_code == 422
    assert client.get("/v1/mouvements/resume").status_code == 422


def _m(i, fiabilite="sur", categorie="equipe", km=None, **x):
    return {"id_mouvement": f"id{i}", "fiabilite": fiabilite, "fiabilite_libelle": {"sur": "sûr"}.get(fiabilite, fiabilite),
            "categorie": categorie, "dans_zone": True, "_distance_km": float(i if km is None else km),
            "praticien": f"Dr Test FICTIF{i}", "commune": "Caen", "code_postal": "14000", "adresse": f"{i} rue Fictive",
            "jour": date(2026, 12, 8), "evenement_base": "Ouvre un deuxième cabinet", **x}


def _ids(lignes):
    return [m["id_mouvement"] for m in presentation.choisir_lignes(lignes)]


CINQ = [_m(1, categorie="reprise"), _m(2, "probable", "depart"), _m(3), _m(4, "probable", "nouveau_lieu"),
        _m(5, categorie="installation")]


def test_choix_des_lignes_a_juger():
    assert _ids(CINQ[::-1]) == ["id1", "id2", "id3", "id4", "id5"]                       # par distance
    # jamais « à vérifier », hors zone, sans praticien ni adresse
    exclues = [_m(0, "a_verifier"), _m(0, dans_zone=False), _m(0, praticien=None), _m(0, adresse=None)]
    assert _ids(CINQ + exclues) == _ids(CINQ)
    # 3 « sûr » et 2 « probable », même quand les « probable » sont plus proches
    proches = [_m(10 + i, "probable", c, km=0.1) for i, c in enumerate(("reprise", "depart", "nouveau_lieu"))]
    assert Counter(m["fiabilite"] for m in presentation.choisir_lignes(CINQ + proches)) == {"sur": 3, "probable": 2}
    # au plus deux du même type ; « sûr » complète les « probable » manquants
    assert _ids([_m(i) for i in range(1, 8)]) == ["id1", "id2"]
    cats = ("equipe", "equipe", "reprise", "depart", "installation")
    assert len(_ids([_m(i, categorie=c) for i, c in enumerate(cats, 1)])) == 5
    # un praticien ou un lieu une seule fois
    assert _ids([_m(1), _m(2, praticien="Dr Test FICTIF1"), _m(3, adresse="1 rue Fictive")]) == ["id1"]


def test_courriels_d_evaluation():
    p = {"jugees": presentation.choisir_lignes(CINQ)}
    for texte in (presentation.message_envoi(p), presentation.relance(p)):
        assert "1. Dr Test FICTIF1, Caen (1 km) : ouvre un deuxième cabinet, 1 rue Fictive (vu le 08/12)\n" in texte
        assert "\nÀ contacter : 1, 2, 4\nDéjà connu : 4\nFaux : 5\n" in texte and "« STOP »" in texte
        assert not re.search(r"\bsûr\b|probable|€|20 minutes", texte)     # ni fiabilité, ni prix
    assert presentation.CONDITIONS in presentation.message_envoi(p)
    assert "Avez-vous une remarque sur le fichier ? (facultatif)" in presentation.message_envoi(p)
    assert "chaque mois" in presentation.merci()
    assert "€" not in presentation.merci()


def test_ligne_de_demenagement_sans_adresse_en_double():
    m = _m(0, adresse="2 rue B", evenement_base="Déménage : 1 rue A → 2 rue B (Caen)")
    assert presentation.ligne_jugee(m) == ("Dr Test FICTIF0, Caen (votre commune) : déménage : 1 rue A → 2 rue B (Caen) "
                                           "(vu le 08/12)")


def test_dossier_avec_evaluation(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    monkeypatch.setattr(presentation, "choisir_lignes", lambda lignes: CINQ)
    d = presentation.preparer("14258", 40, out_dir=tmp_path / "presentation")
    assert {"4-message-envoi.txt", "5-relance.txt", "6-merci.txt"} <= {p.name for p in d.iterdir()}
    lisezmoi = (d / "LISEZMOI.html").read_text()
    assert "id3" in lisezmoi and "Évaluation impossible" not in lisezmoi
