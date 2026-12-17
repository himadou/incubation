"""Dossier de présentation pour un labo : le premier message ne contient aucune donnée personnelle."""

import re

import pytest

from prospection import presentation

from test_mouvements import batir, suite


def test_dossier_de_presentation(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    d = presentation.preparer("14258", 40, out_dir=tmp_path / "presentation")
    noms = {p.name for p in d.iterdir()}
    assert {"1-premier-message.txt", "2-fiche-mouvements.pdf", "2-fiche-mouvements.html", "4-message-envoi.txt",
            "LISEZMOI.html", "3-exemple-14258-40km.xlsx", "5-relance.txt"} <= noms
    premier = (d / "1-premier-message.txt").read_text()
    assert "« exemple »" in premier and "dans un rayon de 40 km autour" in premier
    assert premier.startswith("Objet : ") and "« STOP »" in premier and "Je prépare un service" in premier
    envoi = (d / "4-message-envoi.txt").read_text()
    assert presentation.CONDITIONS in envoi and "« STOP »" in envoi
    relance = (d / "5-relance.txt").read_text()
    assert "20 minutes" in relance and "€ HT par mois" in relance
    assert not re.search(r"\bDr\b|FICTIF|DURAND|ROUX|PETIT|\b0\d{9}\b|\b1\d{10}\b", premier)   # aucun nom ni numéro
    assert "6 fois sur 7" in (d / "2-fiche-mouvements.html").read_text()                 # justesse mesurée
    assert "avocat" in (d / "LISEZMOI.html").read_text()


def test_commune_du_code_postal(monkeypatch):
    ref = {"21231": {"nom": "Dijon", "codes_postaux": ["21000"]},
           "14258": {"nom": "A", "codes_postaux": ["14000"]}, "14999": {"nom": "B", "codes_postaux": ["14000"]}}
    monkeypatch.setattr(presentation.geo, "communes", lambda: ref)
    assert presentation.commune_du_code_postal("21000") == "21231"
    with pytest.raises(ValueError, match="plusieurs communes"):
        presentation.commune_du_code_postal("14000")
    with pytest.raises(ValueError, match="inconnu"):
        presentation.commune_du_code_postal("99999")
