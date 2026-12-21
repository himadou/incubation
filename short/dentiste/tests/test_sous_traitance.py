"""R3 : audit du fichier clients et veille, en sous-traitance (données fictives)."""

import json
from datetime import date
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from prospection import pseudonyme, sous_traitance as st
from prospection.sous_traitance import Registre, Structure

from test_v4 import v4env  # noqa: F401  (fixture)


def S(i, adresse, cp, tel=None, praticiens=(), type_="cabinet individuel", rs=None, enseigne=None, commune="Dijon"):
    return Structure(i, type_, rs, enseigne, adresse, cp, commune, tel, "RPPS" if tel else None, list(praticiens))


def registre():
    return Registre([
        S("S1", "10 RUE DE LA PAIX", "21000", "+33380000001", [("10000000001", "JEANNE FICTIVA")]),
        S("S2", "5 AVENUE FOCH", "21000", "+33380000002", [("10000000002", "PAUL MODELO"), ("10000000003", "ANA MODELO")],
          type_="cabinet de groupe", rs="SELARL DES LILAS"),
        S("S3", "8 RUE HAUTE", "21000", None, [("10000000004", "LUC EXEMPLO")]),
        S("S4", "8 RUE HAUTE", "21000", None, [("10000000005", "ZOE TESTA")]),
        S("S5", "1 PLACE CARNOT", "21200", "+33380000005", [("10000000006", "MARC AILLEURO")]),
    ], "2026-12-20")


LIGNES = [
    {"ligne": 2, "reference": "C1", "nom": "Dr Jeanne Fictiva", "adresse": "10 rue de la Paix", "code_postal": "21000",
     "commune": "Dijon", "telephone": "03 80 00 00 09"},
    {"ligne": 3, "reference": "C2", "nom": "Cabinet des Lilas", "adresse": "", "code_postal": "21000", "commune": "",
     "telephone": ""},
    {"ligne": 4, "reference": "C3", "nom": "Inconnu Total", "adresse": "5 av Foch", "code_postal": "21000", "commune": "",
     "telephone": ""},
    {"ligne": 5, "reference": "C4", "nom": "Nouveau Nom", "adresse": "8 rue Haute", "code_postal": "21000", "commune": "",
     "telephone": ""},
    {"ligne": 6, "reference": "C5", "nom": "Dr Marc Ailleuro", "adresse": "3 rue Vieille", "code_postal": "21000",
     "commune": "", "telephone": ""},
    {"ligne": 7, "reference": "C6", "nom": "Dr Personne", "adresse": "99 rue Nulle", "code_postal": "21000", "commune": "",
     "telephone": ""},
]


def test_rapprochement():
    reg = registre()
    r = [st.rapprocher(x, reg) for x in LIGNES]
    assert [x.statut for x in r] == [st.RETROUVE, st.NOM_SEUL, st.ADRESSE_SEULE, st.PLUSIEURS, st.AILLEURS, st.ABSENT]
    assert r[0].structure.id_structure == "S1" and r[0].rpps == "10000000001"
    assert r[1].structure.id_structure == "S2" and r[1].rpps is None          # deux praticiens : aucun choisi
    assert r[4].structure.id_structure == "S5" and r[4].rpps == "10000000006"
    assert st.constats(LIGNES[0], r[0]) == ["téléphone publié différent du vôtre"]
    assert "code postal différent du vôtre" in st.constats(LIGNES[4], r[4])
    assert st.mesurer(r) == {"lignes": 6, "retrouves": 4, "part": 66.7}


def _arbre(racine: Path) -> dict[str, float]:
    return {str(p.relative_to(racine)): p.stat().st_mtime_ns for p in racine.rglob("*") if p.is_file()}


def test_espace_etanche_audit_et_veille(tmp_path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setattr(st, "RACINE", data / "clients")
    (data / "app.sqlite").parent.mkdir(parents=True)
    (data / "app.sqlite").write_text("base maître")
    (data / "contacts-manuels.csv").write_text("x")
    (data / "opposition.csv").write_text("y")
    liste = tmp_path / "liste-du-labo.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(["Référence", "Nom", "Adresse", "CP", "Téléphone"])
    for x in LIGNES:
        ws.append([x["reference"], x["nom"], x["adresse"], x["code_postal"], x["telephone"]])
    wb.save(liste)
    avant = _arbre(data)

    e = st.importer("labo-test", liste, abonnement=True, aujourd_hui=date(2026, 12, 21))
    assert e.supprimer_le == "2027-01-20" and e.dossier == data / "clients" / "labo-test" / "sous-traitance"
    r = st.auditer("labo-test", registre=registre(), aujourd_hui=date(2026, 12, 21))
    assert r["lignes"] == 6 and r["retrouves"] == 4
    # R3.1 : rien n'a changé hors de l'espace du client
    apres = _arbre(data)
    assert {k: v for k, v in apres.items() if not k.startswith("clients/")} == avant
    with pytest.raises(st.HorsEspace):
        e.chemin("../../app.sqlite")

    # R3.2 / D6 : aucun nom tiré du registre dans le classeur ni dans le suivi
    textes = " ".join(str(c) for row in load_workbook(r["classeur"])["Audit"].iter_rows(values_only=True) for c in row)
    assert "Fictiva" in textes                                                 # le nom fourni par le labo
    for nom in ("FICTIVA", "MODELO", "EXEMPLO", "TESTA", "AILLEURO", "LILAS", "10000000001"):
        assert nom not in textes
    suivi = e.chemin("suivi.json").read_text()
    for nom in ("FICTIVA", "MODELO", "10000000001", "S1"):
        assert nom not in suivi
    assert pseudonyme.de("S1") in suivi and pseudonyme.de("10000000001") in suivi
    assert (e.dossier / "guide-audit.html").exists()

    # R3.4 : veille
    reg = registre()
    reg.structures["S2"].telephone = "+33380000099"                          # coordonnées changées
    del reg.structures["S1"]                                                    # C1 : cabinet individuel fermé…
    reg = Registre([*reg.structures.values(),
                    S("S9", "2 RUE NEUVE", "21000", "+33380000010", [("10000000001", "JEANNE FICTIVA")])], "2026-12-27")
    del reg.structures["S5"]                                                    # C5 : plus retrouvé, rien ailleurs
    reg = Registre(list(reg.structures.values()), "2026-12-27")
    v = st.veiller("labo-test", registre=reg, aujourd_hui=date(2026, 12, 27))
    par_ref = {a["reference"]: a for a in v["alertes"]}
    assert par_ref["C1"]["alerte"] == st.A_DEMENAGE and par_ref["C1"]["adresse au registre"] == "2 RUE NEUVE"
    assert par_ref["C2"]["alerte"] == st.A_COORDONNEES and par_ref["C2"]["téléphone publié"] == "+33380000099"
    assert par_ref["C5"]["alerte"] == st.A_ABSENT
    assert par_ref["C3"]["alerte"] == st.A_COORDONNEES                         # même cabinet que C2
    assert set(par_ref) == {"C1", "C2", "C3", "C5"} and v["classeur"].exists()
    # suivi mis à jour : seule la structure toujours introuvable revient
    assert {a["reference"] for a in st.veiller("labo-test", registre=reg)["alertes"]} == {"C5"}
    assert {k: v for k, v in _arbre(data).items() if not k.startswith("clients/")} == avant

    # clôture avec abonnement : liste et suivi gardés ; sans abonnement : supprimés
    assert st.clore("labo-test").liste == "liste.xlsx"
    st.importer("labo-gratuit", liste, aujourd_hui=date(2026, 12, 21))
    st.auditer("labo-gratuit", registre=registre())
    g = st.clore("labo-gratuit")
    assert not list(g.dossier.glob("liste*")) and not list(g.dossier.glob("suivi*"))
    with pytest.raises(PermissionError):
        st.veiller("labo-gratuit", registre=registre())
    with pytest.raises(FileNotFoundError):
        st.auditer("labo-gratuit", registre=registre())

    # suppression à la date enregistrée
    assert st.purger(date(2027, 1, 20)) == []
    assert sorted(st.purger(date(2027, 1, 21))) == ["labo-gratuit", "labo-test"]
    assert not (data / "clients" / "labo-test" / "sous-traitance").exists()


def test_lecture_csv_et_identifiant(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "RACINE", tmp_path / "clients")
    p = tmp_path / "l.csv"
    p.write_text("Nom;Adresse;Ville;Tel\nDr A;12 rue X 21000 Dijon;Dijon;0380\n", encoding="utf-8")
    assert st.lire_liste(p)[0]["code_postal"] == "21000"
    q = tmp_path / "vide.csv"
    q.write_text("Colonne;Autre\n1;2\n")
    with pytest.raises(ValueError, match="colonne de nom"):
        st.lire_liste(q)
    with pytest.raises(ValueError, match="identifiant"):
        st.creer("../evasion")


def test_contrat(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "RACINE", tmp_path / "clients")
    st.creer("labo-c")
    for formule in ("gratuit", "abonnement"):
        assert st.contrat("labo-c", labo={"nom": "Labo Fictif", "siret": None, "adresse": None},
                          formule=formule).read_bytes().startswith(b"%PDF")


def test_registre_depuis_le_perimetre(v4env):  # noqa: F811
    reg = st.charger_registre(["21"])
    assert reg.structures and any(s.praticiens for s in reg.structures.values())
    assert all(s.telephone is None or not s.telephone.startswith(("+336", "+337")) for s in reg.structures.values())
    json.dumps([s.id_structure for s in reg.structures.values()])


def test_jeu_d_essai_et_mesure():
    reg = registre()
    jeu = st.jeu_essai(reg, 10)
    assert {v for _, _, v in jeu} <= set(st.VARIANTES) and len(jeu) == 4     # S1, S3, S4, S5 : un praticien
    m = st.mesurer_jeu(reg, jeu)
    assert m["total"]["lignes"] == 4 and m["total"]["fausses"] == 0
