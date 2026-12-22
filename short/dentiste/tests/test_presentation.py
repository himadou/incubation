"""Dossier de présentation pour un labo : le premier message ne contient aucune donnée personnelle."""

import re

import pytest

from prospection import presentation

from test_mouvements import batir, suite


def test_dossier_de_presentation(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    d = presentation.preparer("14258", 40, out_dir=tmp_path / "presentation")
    # v5.3 (R0.2) : plus d'exemple de fichier, de fiche ni de courriels d'évaluation (noms de praticiens)
    assert {p.name for p in d.iterdir()} == {"1-premier-message.txt", "1-linkedin.txt", "2-portrait-de-zone.pdf",
                                             "LISEZMOI.html"}
    premier = (d / "1-premier-message.txt").read_text()
    assert "« oui »" in premier and "« exemple »" not in premier and "dans un rayon de 40 km autour" in premier
    assert "Bonjour {prenom}," in premier and "{source_adresse}" in premier and "{total" not in premier
    assert premier.startswith("Objet : ") and "« STOP »" in premier and "Je prépare un service" in premier
    assert not re.search(r"\bDr\b|FICTIF|DURAND|ROUX|PETIT|\b0\d{9}\b|\b1\d{10}\b", premier)   # aucun nom ni numéro
    assert "page d'information publiée (D18)" in (d / "LISEZMOI.html").read_text()
    p = presentation.portrait("14258", 40)
    inv = presentation.invitation_linkedin(p)
    assert len(inv) <= presentation.LIMITE_INVITATION and inv.startswith("Bonjour [Prénom]")
    linkedin = (d / "1-linkedin.txt").read_text()
    assert inv in linkedin and "répondez « oui »" in linkedin and "une seule relance" in linkedin
    assert "exemple" not in linkedin and "fichier" not in linkedin
    assert not re.search(r"\bDr\b|FICTIF|DURAND|ROUX|PETIT|\b0\d{9}\b|\b1\d{10}\b", linkedin)


def test_dossier_retire_les_sorties_d_avant_la_v53(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    d = tmp_path / "presentation"
    d.mkdir()
    for nom in (*presentation.ANCIENS, "3-exemple-14258-40km.xlsx"):
        (d / nom).write_text("ancien")
    presentation.preparer("14258", 40, out_dir=d, avec_portrait=False)
    assert {p.name for p in d.iterdir()} == {"1-premier-message.txt", "1-linkedin.txt", "LISEZMOI.html"}


def test_commune_du_code_postal(monkeypatch):
    ref = {"21231": {"nom": "Dijon", "codes_postaux": ["21000"]},
           "14258": {"nom": "A", "codes_postaux": ["14000"]}, "14999": {"nom": "B", "codes_postaux": ["14000"]}}
    monkeypatch.setattr(presentation.geo, "communes", lambda: ref)
    assert presentation.commune_du_code_postal("21000") == "21231"
    with pytest.raises(ValueError, match="plusieurs communes"):
        presentation.commune_du_code_postal("14000")
    with pytest.raises(ValueError, match="inconnu"):
        presentation.commune_du_code_postal("99999")


def _cases(x):
    """Toutes les cases {nombre, libelle} d'une réponse."""
    if isinstance(x, dict):
        if set(x) >= {"nombre", "libelle"}:
            yield x
        for v in x.values():
            yield from _cases(v)
    elif isinstance(x, list):
        for v in x:
            yield from _cases(v)


def test_portrait_de_zone_sans_fiabilite_ni_donnee_personnelle(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from prospection.api import create_app

    batir(tmp_path, monkeypatch, suite(6))
    client = TestClient(create_app(tmp_path / "app.sqlite"))
    r = client.get("/v1/portrait", params={"code_commune": "14258", "rayon_km": 40})
    assert r.status_code == 200, r.text
    z = r.json()
    pz = z["portrait"]
    assert pz["zone"].startswith("40 km autour") and pz["du"] and pz["au"] and pz["seuil"] == 3
    cases = list(_cases(z))
    assert cases and all(c["nombre"] not in (1, 2) for c in cases)           # R2 : aucune case de 1 ou 2
    assert z["courriel"] == presentation.courriel_zone(presentation.portrait("14258", 40))   # mêmes chiffres
    assert z["linkedin"]["message"] == presentation.message_linkedin(presentation.portrait("14258", 40))
    avec_cp = client.get("/v1/portrait", params={"code_commune": "14258", "code_postal": "14700"}).json()
    assert "autour de 14700" in avec_cp["courriel"]["corps"]
    brut = r.text
    assert "fiabilit" not in brut and "sûr" not in brut                      # curiosité, pas détail
    assert not re.search(r"FICTIF|DURAND|ROUX|PETIT|\b0\d{9}\b", brut)
    assert client.get("/v1/portrait", params={"code_commune": "99999"}).status_code == 422
    assert client.get("/v1/portrait").status_code == 422
