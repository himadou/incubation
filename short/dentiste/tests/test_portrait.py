"""R2 : portrait chiffré de zone (données fictives). Aucune case de 1 ou 2, aucun total qui permette d'en retrouver une."""

import re

import pytest

from prospection import agregats, courriel, fichier, portrait
from prospection.portrait import _telephone as telephone_reel     # importé avant le remplacement de conftest

from test_mouvements import batir, suite
from test_v4 import v4env  # noqa: F401  (fixture)


def test_total_sur():
    assert agregats.total_sur([5, 4]) == {"nombre": 9, "libelle": "9"}
    assert agregats.total_sur([0, 3]) == {"nombre": 3, "libelle": "3"}
    # une partie sous le seuil : le total la donnerait par soustraction
    assert agregats.total_sur([1, 3]) == {"nombre": None, "libelle": agregats.NON_PUBLIE}
    assert agregats.total_sur([1, 1]) == {"nombre": None, "libelle": "moins de 3"}
    assert agregats.total_sur([1, 1], 2)["nombre"] is None


def _cases(x):
    if isinstance(x, dict):
        if set(x) >= {"nombre", "libelle"}:
            yield x
        for v in x.values():
            yield from _cases(v)
    elif isinstance(x, list):
        for v in x:
            yield from _cases(v)


def test_portrait_sans_petite_case(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    p = portrait.calculer(portrait.ZonePortrait("14258", 40))
    cases = list(_cases(p))
    assert len(cases) > 10 and all(c["nombre"] not in (1, 2) for c in cases)
    # colonne d'un type de signal : une case masquée -> total non publié
    for k, c in enumerate(p["signaux"]["categories"]):
        if any(m["cases"][k]["nombre"] is None for m in p["signaux"]["mois"]):
            assert c["nombre"] is None
    if any(c["nombre"] is None for c in p["signaux"]["categories"]):
        assert p["signaux"]["total"]["nombre"] is None
    if any(s["nombre"] is None for s in p["structures"]):
        assert p["total_structures"]["nombre"] is None
    html = portrait.html(p)
    assert not re.search(r'class="n">\s*(<strong>)?\s*[12]\s*<', html)      # aucune case 1 ou 2 dans le PDF
    assert "FICTIF" not in html and "Dr " not in html
    pdf = portrait.ecrire_pdf(p, tmp_path / "portrait.pdf")
    assert pdf.read_bytes().startswith(b"%PDF")
    assert portrait.calculer(portrait.ZonePortrait(departements=("14",)))["zone"] == "département 14"
    with pytest.raises(ValueError):
        portrait.ZonePortrait()


def test_couverture_degradee_mesuree(monkeypatch):
    """Une région sous la moitié du taux national de signaux par structure est signalée ; rien n'est écrit en dur."""
    structures = ([{"departement": "21"}] * 100) + ([{"departement": "44"}] * 100)
    sig = [{"departement": "21"}] * 20 + [{"departement": "44"}] * 2
    monkeypatch.setattr(portrait, "_structures", lambda: ("2026-12-20", structures))
    monkeypatch.setattr(portrait.mouvements, "lister", lambda **k: {"mouvements": sig})
    portrait._couverture_regions.cache_clear()
    c = portrait._couverture_regions("v", "2026-12-20")
    assert c["france_pour_mille"] == 110.0
    assert c["regions"]["Pays de la Loire"]["degradee"] and not c["regions"]["Bourgogne-Franche-Comté"]["degradee"]
    portrait._couverture_regions.cache_clear()


def test_telephone_en_sites_distincts(v4env):  # noqa: F811
    _, rows, _ = fichier.compute(fichier.parse_zone("21"), network=False)
    i = {c: k for k, c in enumerate(fichier.COLUMNS)}
    ids = {r[i["id_structure"]] for r in rows}
    t = telephone_reel(portrait.ZonePortrait(departements=("21",)), ids, ["21"])
    sites = {r[i["groupe_id"]] for r in rows}
    avec = {r[i["groupe_id"]] for r in rows if r[i["telephone"]] is not None}
    assert t["sites"] == portrait.case(len(sites)) and t["avec_telephone"] == portrait.case(len(avec))
    assert telephone_reel(portrait.ZonePortrait(departements=("21",)), ids, []) ["sites"] == portrait.case(0)


def test_premier_courriel_au_seuil():
    d = {"code_postal": "21000", "date_debut": "2026-11-19", "date_fin": "2026-12-20", "nb_ouvertures": 1,
         "nb_reprises": 0, "nb_demenagements": 4, "nb_equipes": 2, "nb_departs": 3, "distances_km": [1, 2]}
    c = courriel.premier_courriel(d, "Signature")
    assert "- moins de 3 nouveaux cabinets ouverts" in c["corps"] and "- moins de 3 dentistes qui rejoignent" in c["corps"]
    assert "- 4 déménagements" in c["corps"] and "plusieurs changements" in c["corps"]
    assert "à moins de" not in c["objet"]                 # 2 changements proches : sous le seuil
    assert not re.search(r"\b[12] (changement|nouveau|dentiste|départ|cabinet)", c["corps"] + c["objet"])
    d.update(nb_ouvertures=3, nb_equipes=0)
    assert "10 changements" in courriel.premier_courriel(d, "S")["corps"]
