"""D18 (22/12/2026) : cabinets individuels et de groupe livrés avec leurs données élémentaires, une fois la page
d'information publiée ; sans page, les règles de la v5.3 restent (indices par commune, aucun nom)."""

from datetime import date

import pytest

from prospection import conformite, export_signaux as es, fichier, information, obligations, signaux
from test_signaux import LE, M

INFOS = {"R00000000000001": {"code_secteur": "SA07", "praticiens": "Jean FICTIF", "nb_praticiens": 1},
         "R00000000000002": {"code_secteur": "SA05", "praticiens": "Anne SALARIEE, Paul SALARIE", "nb_praticiens": 2},
         "R00000000000003": {"code_secteur": "SA08", "praticiens": "Luc UN, Marc DEUX", "nb_praticiens": 2}}
ROWS = [M(1, "nouvelle_adresse", type_structure="cabinet individuel"),
        M(2, "nouvelle_adresse", type_structure="centre de santé"),
        M(3, "reprise", type_structure="cabinet de groupe")]


@pytest.fixture
def d18(monkeypatch):
    monkeypatch.setattr(obligations, "individuels_livres", lambda: True)


def test_sans_page_regles_v53():
    r = signaux.construire(ROWS, natures=signaux.natures(), structures=INFOS, le=LE)
    assert [s["id_structure"] for s in r.signaux] == ["R00000000000002"]          # centre seulement
    assert "praticiens" not in r.signaux[0] and r.indices                          # individuels en indices
    assert "praticiens" not in es.ConfigSignaux().codes()
    assert conformite.colonnes_interdites(["praticiens"])
    assert "praticiens" not in fichier.colonnes_client()


def test_avec_page_cabinets_individuels_nommes(d18):
    assert signaux.natures() is signaux.TOUT_LIVRABLE
    r = signaux.construire(ROWS, natures=signaux.natures(), structures=INFOS, le=LE)
    par = {s["id_structure"]: s for s in r.signaux}
    assert set(par) == set(INFOS) and not r.indices
    assert par["R00000000000001"]["praticiens"] == "Jean FICTIF"
    assert par["R00000000000003"]["praticiens"] == "Luc UN, Marc DEUX"
    assert par["R00000000000002"]["praticiens"] is None                           # jamais pour un centre de santé
    assert all("rpps" not in s and "detail" not in s for s in r.signaux)
    assert "praticiens" in es.ConfigSignaux().codes() and not conformite.colonnes_interdites(["praticiens"])
    assert conformite.colonnes_interdites(["rpps", "email", "praticien_concerne"])    # toujours interdites
    assert "praticiens" in fichier.colonnes_client()


def test_fichier_de_zone_livre_les_noms_sauf_centres(d18):
    i = {c: k for k, c in enumerate(fichier.COLUMNS)}

    def ligne(ids, type_, noms):
        r = [None] * len(fichier.COLUMNS)
        r[i["id_structure"]], r[i["type_structure"]], r[i["praticiens"]] = ids, type_, noms
        r[i["statut"]], r[i["nb_praticiens"]] = "présente", 1
        return r

    rows = [ligne("R1", "cabinet individuel", "Jean FICTIF"), ligne("R2", "centre de santé", "Anne SALARIEE")]
    out, _, _, _ = fichier.livrer(None, rows, natures=signaux.natures(), avec_indices=False)
    assert [r[i["praticiens"]] for r in out] == ["Jean FICTIF", None]


def test_page_information(tmp_path, monkeypatch):
    monkeypatch.setattr(obligations, "courriel_vendeur", lambda: "contact@exemple.invalid")
    o = information.produire(sortie=tmp_path, le=date(2026, 12, 22))
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "contact@exemple.invalid" in html and "décembre 2026" in html and "48 heures" in html
    assert "intérêt légitime" in html and "14.5.b" in html and "Numéro RPPS" in html
    decl = (tmp_path / "declaration-data-gouv.txt").read_text(encoding="utf-8")
    assert obligations.url_page() in decl and "Annuaire santé Ameli" in decl
    assert sorted(o["fichiers"]) == sorted(p.name for p in tmp_path.iterdir())


def test_audit_part_par_commune_et_non_clients(tmp_path, monkeypatch, d18):
    """D18.7 : l'audit du fichier clients donne la part du labo par commune et les cabinets non clients (noms
    d'exercice publiés ; jamais pour un centre ; jamais de mobile)."""
    from openpyxl import load_workbook

    from prospection import sous_traitance as st

    monkeypatch.setattr(st, "RACINE", tmp_path / "clients")
    s = [st.Structure(f"S{k}", t, f"Cabinet {k}", None, f"{k} RUE DE LA GARE", "21000", "Dijon", tel, "RPPS",
                      [(f"1000000000{k}", f"PRENOM{k} NOM{k}")], noms=f"Prénom{k} NOM{k}")
         for k, (t, tel) in enumerate([("cabinet individuel", "+33380000000"), ("cabinet individuel", "+33612345678"),
                                       ("centre de santé", "+33380000002"), ("cabinet de groupe", "+33380000003")])]
    reg = st.Registre(s, "2026-12-20")
    liste = tmp_path / "liste.csv"
    liste.write_text("Nom;Adresse;CP\nClient 0;0 rue de la Gare;21000\n")
    st.importer("labo-x", liste)
    r = st.auditer("labo-x", registre=reg)
    assert r["non_clients"] == 3
    wb = load_workbook(r["classeur"])
    assert list(wb["Part par commune"].iter_rows(min_row=2, values_only=True)) == [("21000", "Dijon", 4, 1, 25)]
    nc = list(wb["Cabinets non clients"].iter_rows(min_row=2, values_only=True))
    par_nom = {x[0]: x for x in nc}
    assert par_nom["Cabinet 1"][2] == "Prénom1 NOM1" and par_nom["Cabinet 1"][6] is None       # mobile jamais livré
    assert par_nom["Cabinet 2"][2] is None                                                       # centre : aucun nom
    assert par_nom["Cabinet 3"][6] == "+33380000003"
