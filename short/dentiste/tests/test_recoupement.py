"""Ameli comme second avis (plan amélioration v2, C3). Praticiens et adresses inventés."""

from collections import Counter

import pytest

from prospection import recoupement
from prospection.recoupement import Ameli, avis, effet

JOURS = ["2026-11-09", "2026-11-30", "2026-12-07", "2026-12-14"]
ANCIEN = {"adresse": "3 rue des Lilas", "code_postal": "14700"}
NOUVEAU = {"adresse": "8 avenue des Pins", "code_postal": "14700"}


def fiches(*par_jour: set) -> Ameli:
    """Une praticienne fictive, Anne Exemple ; ``par_jour`` : ses adresses dans chaque fichier."""
    return Ameli({"ANNEEXEMPLE": {j: s for j, s in zip(JOURS, par_jour) if s}}, JOURS)


L = ("3 RUE DES LILAS", "14700")          # écrit comme Ameli : majuscules
P = ("8 AV DES PINS", "14700")


@pytest.mark.parametrize("par_jour, jour, code", [
    (({L}, {P}, {P}, {P}), "2026-12-01", "avant_registre"),        # Ameli la donnait le 30/11, le registre le 01/12
    (({P}, {P}, {P}, {P}), "2026-12-01", "avant_registre"),        # dès le premier fichier
    (({L}, {L}, {P}, {P}), "2026-12-01", "aussi_dans_ameli"),      # après le registre : peut-être une copie
    (({L}, {L}, {L}, {L}), "2026-11-20", "ancienne_seule"),
    (({L}, {L}, {L}, set()), "2026-11-20", None),                   # absente du dernier fichier : rien à dire
    ((set(), set(), set(), set()), "2026-11-20", None),             # inconnue d'Ameli
])
def test_avis_demenagement(par_jour, jour, code):
    av = avis(fiches(*par_jour), "Dr Anne EXEMPLE", "demenage", jour, NOUVEAU, ANCIEN)
    assert (av.code if av else None) == code


def test_premier_fichier_dit_changement_ancien():
    av = avis(fiches({P}, {P}, {P}, {P}), "Dr Anne EXEMPLE", "demenage", "2026-12-01", NOUVEAU, ANCIEN)
    assert "premier fichier consulté" in av.texte


def test_depart_encore_la_et_reprise_sans_avis():
    a = fiches({L}, {L}, {L}, {L})
    assert avis(a, "Dr Anne EXEMPLE", "sans_successeur", "2026-12-01", ANCIEN).code == "encore_la"
    assert avis(fiches({L}, {L}, set(), set()), "Dr Anne EXEMPLE", "sans_successeur", "2026-12-01", ANCIEN) is None
    # une reprise sur place : la présence antérieure ne dit rien
    assert avis(a, "Dr Anne EXEMPLE", "reprise", "2026-12-01", ANCIEN) is None


def test_effet_jamais_sur_et_retard_toleré():
    a = recoupement.Avis
    assert effet(a("avant_registre", ""), "probable", 1) == ("probable", 3)
    assert effet(a("aussi_dans_ameli", ""), "probable", 2) == ("probable", 2)
    assert effet(a("encore_la", ""), "sur", 2) == ("a_verifier", 2)
    assert effet(a("ancienne_seule", "", recoupement.FICHIERS_RETARD), "probable", 3) == ("probable", 3)
    assert effet(a("ancienne_seule", "", recoupement.FICHIERS_RETARD + 1), "probable", 3) == ("a_verifier", 3)
    assert effet(None, "sur", 1) == ("sur", 1)


def test_aussi_ailleurs_dans_le_dernier_fichier():
    """Décision de l'auteur (16/12/2026) : déménagement ou installation, le dernier fichier Ameli a la praticienne à la
    nouvelle adresse et à une autre -> peut-être un deuxième site ou une correction, « à vérifier »."""
    av = avis(fiches({L}, {L}, {L, P}, {L, P}), "Dr Anne EXEMPLE", "demenage", "2026-12-01", NOUVEAU, ANCIEN)
    assert av.code == "aussi_ailleurs" and "3 Rue Des Lilas, 14700" in av.texte
    assert effet(av, "sur", 2) == ("a_verifier", 2)
    assert avis(fiches({L, P}, {L, P}, {L, P}, {L, P}), "Dr Anne EXEMPLE", "adresse_occupee", "2026-12-01",
                NOUVEAU).code == "aussi_ailleurs"
    # seulement dans le dernier fichier : une ancienne adresse gardée avant ne compte pas
    assert avis(fiches({L, P}, {L, P}, {P}, {P}), "Dr Anne EXEMPLE", "demenage", "2026-12-01", NOUVEAU,
                ANCIEN).code == "avant_registre"
    # pas à la nouvelle adresse : rien à dire de plus ; un deuxième site déjà dit n'est pas concerné
    assert avis(fiches({L}, {L}, {L}, {L}), "Dr Anne EXEMPLE", "demenage", "2026-11-20", NOUVEAU, ANCIEN).code == "ancienne_seule"
    assert avis(fiches({L, P}, {L, P}, {L, P}, {L, P}), "Dr Anne EXEMPLE", "deuxieme_site", "2026-12-01",
                NOUVEAU).code == "avant_registre"


def test_independance_compte_qui_a_l_adresse_le_premier():
    a = Ameli({"ANNEEXEMPLE": {"2026-11-09": {L}, "2026-11-30": {P}},
               "BRUNOFICTIF": {"2026-11-09": {("1 RUE A", "21000")}, "2026-11-30": {("1 RUE A", "21000")}}},
              ["2026-11-09", "2026-11-30"])
    rpps = {"2026-11-20": {"ANNEEXEMPLE": {("3 rue des Lilas", "14700")}, "BRUNOFICTIF": {("1 rue A", "21000")}},
            "2026-12-02": {"ANNEEXEMPLE": {("8 avenue des Pins", "14700")}, "BRUNOFICTIF": {("1 rue A", "21000")},
                           "CLAIRESEULE": {("2 rue B", "21000")}}}       # inconnue d'Ameli : hors mesure
    r = recoupement.independance(a, rpps, frozenset())
    assert r["rpps"] == Counter({"dans Ameli avant le registre": 1})
    assert r["ameli"] == Counter({"au registre après Ameli": 1})
    assert r["ecriture"] == Counter({"identique": 1, "réécrite": 1})     # « 1 rue A » ; « avenue » / « AV »

