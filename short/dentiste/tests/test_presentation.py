"""Dossier de présentation pour un labo : le premier message ne contient aucune donnée personnelle."""

import re

from prospection import presentation

from test_mouvements import batir, suite


def test_dossier_de_presentation(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    d = presentation.preparer("14258", 40, out_dir=tmp_path / "presentation")
    noms = {p.name for p in d.iterdir()}
    assert {"1-premier-message.txt", "2-fiche-mouvements.pdf", "2-fiche-mouvements.html", "4-message-envoi.txt",
            "LISEZMOI.html", "3-exemple-14258-40km.xlsx"} <= noms
    premier = (d / "1-premier-message.txt").read_text()
    assert "« exemple »" in premier and "dans un rayon de 40 km autour" in premier
    assert not re.search(r"\bDr\b|FICTIF|DURAND|ROUX|PETIT|\b0\d{9}\b|\b1\d{10}\b", premier)   # aucun nom ni numéro
    assert "6 fois sur 7" in (d / "2-fiche-mouvements.html").read_text()                 # justesse mesurée
    assert "avocat" in (d / "LISEZMOI.html").read_text()
