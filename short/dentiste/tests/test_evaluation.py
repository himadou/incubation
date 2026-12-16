"""Jeu de référence des mouvements (plan amélioration v2, C1). Données fictives."""

import json

import pytest
from openpyxl import load_workbook

from prospection import evaluation as ev


def ligne(verdict=None, hypothese=None, ids=("a",)):
    return {"n": 1, "verdict": verdict, "hypothese": hypothese, "cles": [(i, "R1", "2026-12-01") for i in ids],
            "source_verification": None, "type_zone": "ville", "mouvement": "déménagement"}


def pred(i, classe, fiabilite="probable"):
    return {"id_mouvement": i, "id_structure": "R1", "jour": "2026-12-01", "classe": classe, "fiabilite": fiabilite}


def test_erreur_affirmee_seulement_si_sur_ou_probable():
    ref = [ligne("correction d'adresse", ids=("a", "b")), ligne("déménagement", ids=("c",)),
           ligne("aucun changement", ids=("d",)), ligne("incertain", ids=("e",)), ligne(None, ids=("f",))]
    r = ev.evaluer(ref, [pred("a", "déménagement"), pred("b", "déménagement"), pred("c", "déménagement"),
                         pred("d", "départ", "a_verifier")], "verdict")
    assert (r["paires"], r["lignes"], r["incertains"]) == (3, 4, 1)               # vide et incertain : hors des taux
    assert (r["paires_justes"], r["paires_affirmees"], r["lignes_affirmees"], r["paires_a_verifier"]) == (1, 1, 2, 1)
    assert r["matrice"][ev.RIEN, "déménagement"] == 1 and r["matrice"][ev.RIEN, "départ"] == 1


def test_ferme_ce_cabinet_exerce_ailleurs_vaut_demenagement():
    """Décision de l'auteur (16/12/2026) : verdict « déménagement » juste pour un départ « autre_site » ; prédictions
    figées sans sous-type : celui affiché quand le jeu a été écrit."""
    p = {**pred("a", "départ", "sur"), "sous_type": "autre_site"}
    r = ev.evaluer([ligne("déménagement")], [p], "verdict")
    assert (r["paires_justes"], r["paires_affirmees"]) == (1, 0) and r["matrice"]["déménagement", "déménagement"] == 1
    assert ev.evaluer([ligne("déménagement")], [{**p, "sous_type": "sans_successeur"}], "verdict")["paires_affirmees"] == 1
    fige = {**ligne("déménagement"), "classement_depart": "Ferme ce cabinet, exerce ailleurs (sûr)"}
    assert ev.evaluer([fige], [pred("a", "départ", "sur")], "verdict")["paires_justes"] == 1
    assert ev.evaluer([ligne("déménagement")], [pred("a", "départ", "sur")], "verdict")["paires_justes"] == 0
    assert ev.evaluer([ligne("aucun changement")], [p], "verdict")["paires_affirmees"] == 1


def test_mouvement_retire_vaut_aucun_changement():
    """Une correction retirée est juste ; un vrai déménagement retiré est une erreur affirmée (le labo ne voit rien)."""
    assert ev.evaluer([ligne("correction d'adresse")], [], "verdict")["paires_justes"] == 1
    assert ev.evaluer([ligne("déménagement")], [], "verdict")["paires_affirmees"] == 1


def test_comparer_adresses():
    c = ev.comparer_adresses
    assert c("5 route de Lyon", "21000", "5 ROUTE DE LYON", "21100") == "correction d'adresse"
    assert c("8 rue Dupond", "21000", "8 rue Dupont", "21000") == "correction d'adresse"
    assert c("8 rue Dupont", "21000", "31 avenue des Tilleuls", "21000") == "déménagement"
    assert c("8 rue Dupont", "21000", "8 bis rue Dupont", "21000") is None          # à l'humain de trancher
    assert c("8 rue Dupont", "21000", "12 rue Dupont", "21000") is None
    assert c(None, None, "12 rue Dupont", "21000") is None


def test_indice_ameli_muet_quand_le_numero_est_le_meme():
    m = {"categorie": "nouveau_lieu", "sous_type": "demenage", "adresse": "11 bis rue Dupont", "code_postal": "21000",
         "ancienne_adresse": "11 rue Dupont", "ancien_code_postal": "21000"}
    jours = ("2026-11-09", "2026-12-14")
    fiche = [("11 RUE DUPONT", "21000")]
    assert "avant le début" not in ev.hypothese(m, fiche, fiche, jours)[1]
    m["ancienne_adresse"] = "40 rue Dupont"
    assert "avant le début" in ev.hypothese(m, fiche, fiche, jours)[1]


def mouvement(i, **k):
    return {"id_mouvement": i, "id_structure": "R1", "jour": "2026-12-01", "categorie": "nouveau_lieu", "sous_type": "demenage",
            "sous_type_libelle": "Déménagement", "fiabilite": "probable", "fiabilite_libelle": "probable", "praticien": f"Dr {i} FICTIF",
            "adresse": "8 rue Dupont", "code_postal": "21000", "commune": "Dijon", "code_commune": "21231", "raison_sociale": "X",
            "ancienne_adresse": "8 rue Dupond", "ancien_code_postal": "21000", **k}


@pytest.fixture
def env(tmp_path, monkeypatch):
    import duckdb
    monkeypatch.setattr(ev, "DATA_DIR", tmp_path)
    monkeypatch.setattr(ev, "NOTE", tmp_path / "note.md")
    duckdb.execute(f"COPY (SELECT '21231' AS code_commune) TO '{tmp_path / 'structure.parquet'}' (FORMAT parquet)")
    monkeypatch.setattr(ev.historique, "courant", lambda: tmp_path)
    monkeypatch.setattr(ev.historique, "etat_courant", lambda: {"premiere": "2026-11-19", "derniere": "2026-12-14"})
    monkeypatch.setattr(ev, "ameli_jours", lambda: ["2026-11-09", "2026-12-14"])
    monkeypatch.setattr(ev, "ameli_par_nom", lambda j: {})
    monkeypatch.setattr(ev.mouvements, "lister", lambda **k: {"mouvements": [] if k.get("zone") else [mouvement("a"), mouvement("b")]})
    return tmp_path


def test_verdict_humain_juge_aussi_le_classement_fige(env, monkeypatch):
    ev.run(prepare=True, fige="depart")
    ref = ev.lire_reference(ev.reference())
    assert len(ref) == 1 and len(ref[0]["cles"]) == 2                               # même déplacement : une seule ligne
    assert ref[0]["verdict"] is None and ref[0]["hypothese"] == "correction d'adresse"
    note = (env / "note.md").read_text()
    assert "pas encore mesurée" in note and "FICTIF" not in note and "Dupon" not in note   # comptages seulement
    with pytest.raises(FileExistsError):
        ev.run(prepare=True)
    with pytest.raises(FileExistsError):
        ev.run(fige="depart")

    wb = load_workbook(ev.reference())
    wb[ev.FEUILLE].cell(2, ev.COLONNES.index("verdict") + 1).value = "Correction d’adresse"
    wb.save(ev.reference())
    monkeypatch.setattr(ev.mouvements, "lister", lambda **k: {"mouvements": []})    # le code corrigé ne sort plus la ligne
    ev.run()
    note = (env / "note.md").read_text()
    avant, apres = (next(l for l in note.splitlines() if l.startswith(f"| {n}")) for n in ("depart", "code actuel"))
    assert "0 sur 1" in avant and "1 sur 1" in apres


def test_verdict_inconnu_refuse(env):
    ev.run(prepare=True)
    wb = load_workbook(ev.reference())
    wb[ev.FEUILLE].cell(2, ev.COLONNES.index("verdict") + 1).value = "peut-être"
    wb.save(ev.reference())
    with pytest.raises(ValueError, match="peut-être"):
        ev.lire_reference(ev.reference())
    assert json.loads(load_workbook(ev.reference())[ev.FEUILLE].cell(2, len(ev.COLONNES)).value)[0][0] == "a"


def test_second_jeu_departs_et_reprises(env, monkeypatch):
    """Départs et reprises absents du premier jeu, hypothèse tirée de Sirene seulement ; les verdicts comptent avec
    ceux du premier jeu ; jamais réécrit."""
    ev.run(prepare=True)
    autres = dict(detail="Dr X FICTIF n'exerce plus", sirene=None, sirene_avis=None, siret=None, ameli=None)
    lignes = [mouvement("a", **autres), mouvement("b", **autres),
              mouvement("d1", **{**autres, "categorie": "depart", "sous_type": "sans_successeur", "sirene_avis": "ferme",
                                 "sirene": "établissement fermé le 30/11/2026", "siret": "12345678900011"}),
              mouvement("d2", **{**autres, "categorie": "depart", "sous_type": "sans_successeur"}),
              mouvement("r1", **{**autres, "categorie": "reprise", "sous_type": "passage_titulaire"})]
    monkeypatch.setattr(ev.mouvements, "lister", lambda **k: {"mouvements": [] if k.get("zone") else lignes})
    ev.run(departs=True)
    ref = ev.lire_reference(ev.reference_departs())
    assert [(r["mouvement"], r["hypothese"], r["cles"][0][0]) for r in ref] == [
        ("départ", None, "d2"), ("reprise", None, "r1"), ("départ", "départ", "d1")]   # sans hypothèse d'abord
    wb = load_workbook(ev.reference_departs())
    entetes = [c.value for c in wb[ev.FEUILLE][1]]
    assert entetes == list(ev.COLONNES_DEPARTS)
    assert wb[ev.FEUILLE].cell(4, entetes.index("fiche_entreprise") + 1).hyperlink.target.endswith("12345678900011")
    wb[ev.FEUILLE].cell(2, entetes.index("verdict") + 1).value = "aucun changement"
    wb.save(ev.reference_departs())
    assert len(ev.lire_references()) == 4                                    # 1 paire + 3, sans doublon
    ev.run()
    note = (env / "note.md").read_text()
    assert "**4 paires**" in note and "Vérifiées à la main : **1**" in note and "FICTIF" not in note
    with pytest.raises(FileExistsError):
        ev.run(departs=True)
    assert (env / "eval" / "LISEZMOI-departs-reprises.html").exists()


def test_troisieme_jeu_cas_neufs(env, monkeypatch):
    """Cas jamais vus par les deux premiers jeux, sans hypothèse ; tous les déménagements, une paire par strate
    ailleurs ; compté avec les autres jeux ; jamais réécrit."""
    ev.run(prepare=True)                                                     # a et b : déjà dans le premier jeu
    autres = dict(detail="Dr X FICTIF", sirene=None, sirene_avis=None, siret=None, ameli=None)
    lignes = [mouvement("a", **autres), mouvement("b", **autres),
              mouvement("c", **{**autres, "adresse": "40 avenue Foch", "ancienne_adresse": "3 rue Haute"}),
              mouvement("i1", **{**autres, "categorie": "installation", "sous_type": "nouvelle_adresse"}),
              mouvement("i2", **{**autres, "categorie": "installation", "sous_type": "nouvelle_adresse"}),
              mouvement("x", **{**autres, "categorie": "administratif", "sous_type": "administratif"})]
    monkeypatch.setattr(ev.mouvements, "lister", lambda **k: {"mouvements": [] if k.get("zone") else lignes})
    ev.run(neufs=True)
    ref = ev.lire_reference(ev.reference_neufs())
    assert sorted(r["mouvement"] for r in ref) == ["déménagement", "installation"]   # i1 ou i2, jamais a, b ni x
    assert all(r["hypothese"] is None for r in ref)
    assert len(ev.lire_references()) == 3
    assert (env / "eval" / "LISEZMOI-cas-neufs.html").exists()
    with pytest.raises(FileExistsError):
        ev.run(neufs=True)
