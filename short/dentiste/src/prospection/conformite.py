"""Règles de livraison de la v5.3 (``plans/plan-conformite-rgpd-v5.md``).

R0.2 (21/12/2026) : aucun nom de praticien ne sort plus de l'outil vers un labo. Les sorties nominatives de l'auteur
(extrait gratuit de 20 lignes, exemple de fichier joint au dossier de présentation, courriels d'évaluation) sont
arrêtées ; ce qui reste servi à l'auteur seul (aperçu marqué « NE PAS ENVOYER », page Historique) n'est pas une sortie.
Le lot R1 complétera ce module : colonnes interdites, structures livrables, mobiles, vocabulaire banni.
"""

from __future__ import annotations

SUSPENDU = ("suspendu depuis la v5.3 (21/12/2026) : aucun nom de praticien ne sort de l'outil "
            "(plans/plan-conformite-rgpd-v5.md, R0.2)")


class SortieSuspendue(RuntimeError):
    """Une sortie nominative arrêtée par la v5.3."""


def suspendre(quoi: str) -> None:
    """Refuse la sortie ``quoi`` (« l'extrait gratuit de 20 lignes ») avec le motif commun."""
    raise SortieSuspendue(f"{quoi} : {SUSPENDU}")
