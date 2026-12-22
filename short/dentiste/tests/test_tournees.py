"""D18.8 : planificateur de tournées de visite (fictif)."""
import pytest
from openpyxl import load_workbook

from prospection import conformite, tournees


def test_ordonner_communes_de_proche_en_proche():
    points = {"B": (47.0, 5.2), "A": (47.0, 5.1), "C": (47.0, 5.3), "X": None}
    assert tournees.ordonner_communes((47.0, 5.0), points) == ["A", "B", "C", "X"]


def test_decouper_garde_les_communes_entieres():
    def v(n):
        return [{"id": k} for k in range(n)]

    t = tournees.decouper([("A", v(3)), ("B", v(4)), ("C", v(2)), ("D", v(11))], 5)
    assert [[(c, len(x)) for c, x in tour] for tour in t] == [[("A", 3)], [("B", 4)], [("C", 2)], [("D", 5)],
                                                               [("D", 5)], [("D", 1)]]


def test_cle_visite_evenement_puis_rue():
    vs = [{"id_structure": "1", "adresse": "12 RUE DU PONT", "code_postal": "21000", "evenement": None},
          {"id_structure": "2", "adresse": "3 AVENUE FOCH", "code_postal": "21000", "evenement": None},
          {"id_structure": "3", "adresse": "2 RUE DU PONT", "code_postal": "21000", "evenement": None},
          {"id_structure": "4", "adresse": "9 RUE DU PONT", "code_postal": "21000", "evenement": "Installation"}]
    assert [v["id_structure"] for v in sorted(vs, key=tournees.cle_visite)] == ["4", "2", "3", "1"]


def test_config_refuse_une_cible_inconnue():
    with pytest.raises(ValueError, match="cible"):
        tournees.ConfigTournees("21231", cible="certains")


def produire_essai(tmp_path, monkeypatch, **kw):
    import prospection
    from prospection import geo, signaux

    from conftest import _ToutLivrable
    from test_v4 import construire_v4env

    env = construire_v4env(tmp_path, monkeypatch)
    monkeypatch.setattr(prospection, "DATA_DIR", env)
    monkeypatch.setattr(tournees, "DATA_DIR", env)
    monkeypatch.setattr(signaux, "natures", lambda: _ToutLivrable())
    lire = geo.communes
    monkeypatch.setattr(geo, "communes", lambda path=None: lire(geo.REF_PATH))
    cfg = tournees.ConfigTournees("21231", 30, visites_par_tournee=2, cible="tous", **kw)
    return tournees.produire(cfg, path=tmp_path / "tournees.xlsx")


def test_produire_toute_la_zone(tmp_path, monkeypatch):
    o = produire_essai(tmp_path, monkeypatch, client="Labo X", commande="C-1")
    assert o["visites"] and o["tournees"] >= 1 and o["hors_plan"] == 0
    wb = load_workbook(o["classeur"])
    assert wb.sheetnames == ["Lisez-moi", "Tournées", "Visites"]
    entetes = [c.value for c in wb["Visites"][1]]
    assert "Praticiens du cabinet" not in entetes and entetes[-3:] == list(tournees.SUIVI)     # sans D18
    assert wb.properties.description.startswith("Licence : Labo X")
    lignes = list(wb["Visites"].iter_rows(min_row=2, values_only=True))
    assert len(lignes) == o["visites"] and all(len([x for x in lignes if x[0] == n]) <= 2 for n in range(1, 20))
    assert conformite.problemes(conformite.textes_xlsx(o["classeur"])) == []


def test_avec_d18_les_praticiens_sont_nommes(tmp_path, monkeypatch):
    from prospection import obligations

    monkeypatch.setattr(obligations, "individuels_livres", lambda: True)
    o = produire_essai(tmp_path, monkeypatch)
    wb = load_workbook(o["classeur"])
    entetes = [c.value for c in wb["Visites"][1]]
    k = entetes.index("Praticiens du cabinet")
    lignes = list(wb["Visites"].iter_rows(min_row=2, values_only=True))
    assert any(x[k] for x in lignes)
    assert not any(x[k] for x in lignes if x[entetes.index("Type")] == "centre de santé")
