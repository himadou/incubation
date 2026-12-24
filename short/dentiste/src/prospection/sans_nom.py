"""Signaux sans nom, pour la phase de test (étape 3 de ``plans/plan-prospection-labos.md``, choix de l'auteur du
24/12/2026) : le labo voit quoi, où et quand, jamais le nom d'un praticien ni celui d'un cabinet.

Le traitement n'est pas changé : ``signaux.lister`` garde les noms, l'auteur les voit et le journal des livraisons retrouve
la structure ; seul ce qui sort est réduit. Tous les noms de structure sont remplacés, y compris ceux des sociétés : on ne
sait pas reconnaître sûrement un nom de personne dans une dénomination (« SELARL Dr X », « SELARL X ET Y »). L'adresse et le
téléphone fixe restent : ils peuvent encore mener au praticien, donc la page d'information reste nécessaire."""

from __future__ import annotations

CABINET, CENTRE = "Cabinet dentaire", "Centre de santé dentaire"
# champs qui nomment la structure ou un praticien, ou qui les retrouvent directement dans un registre
RETIRES = ("praticiens", "enseigne", "evenement", "complement_adresse", "siret", "finess")


def libelle(s: dict) -> str:
    return CENTRE if s.get("type_structure") == "centre de santé" else CABINET


def signal(s: dict) -> dict:
    """Copie du signal sans aucun nom ; l'original n'est pas modifié."""
    return {**s, **{c: None for c in RETIRES if c in s}, "structure": libelle(s)}
