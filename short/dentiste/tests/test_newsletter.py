"""R8 : newsletter mensuelle et flashs (historique et labos fictifs)."""

from datetime import date

import pytest

from prospection import conformite, newsletter

from test_concurrents import _ferme, construire_monde
from test_mouvements import batir, suite


def _cree(siret, jour, nom, *, cj="5499", commune="61006", diffusion="O"):
    e = _ferme(siret, jour, cj=cj, commune=commune, diffusion=diffusion, cesse=False)
    e["dateCreationEtablissement"] = jour
    e["periodesEtablissement"] = [{"dateFin": None, "dateDebut": jour, "etatAdministratifEtablissement": "A"}]
    e["uniteLegale"]["denominationUniteLegale"] = nom
    return e


@pytest.fixture
def monde(tmp_path, monkeypatch, tout_livrable):
    from prospection.ingest import sirene_flux

    batir(tmp_path, monkeypatch, suite(6))
    con = construire_monde(tmp_path, monkeypatch)
    flux = [_ferme("11111111100011", "2026-11-02"),                                   # labo connu : compté
            _ferme("22222222200022", "2026-11-03", cesse=False),
            _ferme("66666666600011", "2026-11-03"),                                   # pas un labo dentaire
            _ferme("12121212100011", "2026-11-03", diffusion="P"),                    # diffusion partielle
            _cree("90000000100011", "2026-11-04", "LABORATOIRE DE PROTHESE DENTAIRE NEUF"),   # pas encore importé
            _cree("90000000200011", "2026-11-04", "GARAGE DU CENTRE"),                # pas un labo dentaire
            _cree("90000000300011", "2026-11-04", None, cj="1000"),                   # nom propre, sans nom archivé
            _cree("55555555500099", "2026-11-05", "LABO DE DIJON", commune="21231")]
    monkeypatch.setattr(sirene_flux, "lire", lambda **k: flux)
    yield con
    con.close()


def test_chiffres_du_mois(monde, tmp_path):
    n = newsletter.calculer("2026-11", con=monde, dossier_textes=tmp_path / "textes")
    assert n["mois"] == "2026-11" and n["nom_mois"] == "novembre 2026" and not n["mois_complet"]
    assert n["precedent"] is None and n["france"]["signaux_avant"] is None
    # les signaux de structures se retrouvent région par région et département par département
    assert n["france"]["signaux"] > 0
    assert sum(r["signaux"] for r in n["regions"]) == n["france"]["signaux"] == sum(d["signaux"] for d in n["departements"])
    assert len(n["regions"]) == 18 and n["regions"][-1]["nom"] == "Provence-Alpes-Côte d'Azur"
    normandie = next(r for r in n["regions"] if r["nom"] == "Normandie")
    # labos fermés : le labo cessé et l'établissement fermé (pas le non dentaire, pas la diffusion partielle)
    assert normandie["labos_fermes"] == {"nombre": None, "libelle": "moins de 3"}
    assert n["france"]["labos_crees"]["libelle"] == "moins de 3"          # NEUF + DIJON, sous le seuil
    orne = next(d for d in n["departements"] if d["code"] == "61")
    assert orne["labos_fermes"]["libelle"] == "moins de 3" and orne["labos_crees"]["libelle"] == "moins de 3"
    # cabinets individuels : à la région seulement, jamais 1 ou 2, et pas au département
    for r in n["regions"]:
        assert r["installations"]["nombre"] not in (1, 2)
    assert all("installations" not in d for d in n["departements"])
    assert n["france"]["installations"]["nombre"] is None or all(
        r["installations"]["nombre"] is not None for r in n["regions"])
    assert n["textes"]["edito"] == newsletter.A_REDIGER and not n["textes"]["complet"]


def test_labos_crees_et_fermes_au_seuil(monde, tmp_path, monkeypatch):
    from prospection.ingest import sirene_flux

    flux = [_cree(f"9100000{i}100011", "2026-11-04", f"LABO DENTAIRE {i}") for i in range(3)]
    monkeypatch.setattr(sirene_flux, "lire", lambda **k: flux)
    n = newsletter.calculer("2026-11", con=monde, dossier_textes=tmp_path)
    assert n["france"]["labos_crees"] == {"nombre": 3, "libelle": "3"}
    assert n["france"]["labos_fermes"] == {"nombre": 0, "libelle": "0"}


def test_brouillon_et_textes_de_l_auteur(monde, tmp_path):
    textes = tmp_path / "textes"
    textes.mkdir()
    (textes / "2026-11.toml").write_text(
        'edito = "Un mois calme."\nconseil = "Mettre à jour son fichier clients."\n'
        '[[veille]]\ntitre = "100 % Santé"\ntexte = "Nouveaux plafonds."\nsource = "https://www.legifrance.gouv.fr/x"\n',
        encoding="utf-8")
    o = newsletter.produire("2026-11", con=monde, dossier_textes=textes, sortie=tmp_path / "out")
    assert o["newsletter"]["textes"]["complet"]
    html, txt = o["html"].read_text(encoding="utf-8"), o["txt"].read_text(encoding="utf-8")
    for t in (html, txt):
        assert "Un mois calme." in t and "100 % Santé" in t and newsletter.A_REDIGER not in t
        assert "FICTIF" not in t and "LABO DENTAIRE DU CALVADOS" not in t and "NEUF" not in t
        assert conformite.problemes([t]) == []
    assert "<img" not in html and "&#39;" not in txt
    assert "Rien n'est envoyé" in o["lisezmoi"].read_text(encoding="utf-8")


def test_flash(tmp_path):
    o = newsletter.flash("Nouveau plafond 100 % Santé", "Premier paragraphe.\n\nSecond paragraphe.",
                         sortie=tmp_path, le=date(2026, 12, 22))
    html = o["html"].read_text(encoding="utf-8")
    assert o["html"].name == "flash-2026-12-22.html" and "Second paragraphe." in html and "22/12/2026" in html
    with pytest.raises(ValueError):
        newsletter.flash("", "texte", sortie=tmp_path)
    with pytest.raises(conformite.LivraisonRefusee):
        newsletter.flash("Titre", f"Un mot banni : {conformite.VOCABULAIRE_BANNI[0]}.", sortie=tmp_path)


