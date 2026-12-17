"""Vocabulaire simple pour les textes lus sur le terrain (plans/plan-export-terrain.md, lot 2 ; proposition § 8).

Dans « À faire » et le « Lisez-moi » d'un profil en vocabulaire simple, les sigles deviennent des mots : « registre
public des professionnels de santé », « répertoire officiel des entreprises », « annuaire santé de l'Assurance
maladie ». Ne s'applique qu'aux **textes de l'outil** (modèles d'action, aides, sources de numéro), jamais à une phrase
déjà remplie avec des noms de cabinets. Le Guide et le profil Complet gardent les sigles.
"""

from __future__ import annotations

import re

REGISTRE = "registre public des professionnels de santé"
ENTREPRISES = "répertoire officiel des entreprises"
AMELI = "annuaire santé de l'Assurance maladie"

_REGLES = tuple((re.compile(a), b) for a, b in (
    (r"\s*\((?:« )?RPPS(?: »)?\)", ""),                       # « registre (RPPS) » : le sigle entre parenthèses part
    (r"\s*\(CNAM\)", ""),
    (r"[Aa]nnuaire santé Ameli(?: de l'Assurance maladie)?", AMELI),
    (r"\bAmeli\b", AMELI),
    (r"répertoire Sirene", ENTREPRISES),
    (r"\bSirene\b", f"le {ENTREPRISES}"),
    (r"\bRPPS\b", REGISTRE),
    (r"\bextraction du\b", "liste du"),
    (r"\bextractions?\b", "publication"),
))
_REGLE = re.compile(r"\s+–\s+règle\s*:.*$")


def simple(texte: str | None) -> str | None:
    """Le texte sans sigle ni jargon de l'outil."""
    if not texte:
        return texte
    for motif, mot in _REGLES:
        texte = motif.sub(mot, texte)
    # « que si le répertoire » vient de « que si Sirene » ; « le le », « de le » : articles en double après remplacement
    return re.sub(r"\ble le ", "le ", texte).replace("de le ", "du ")


def source(texte: str | None) -> str | None:
    """Source d'un numéro, en clair : « annuaire santé de l'Assurance maladie – liste du 14/12/2026 » ; la règle de
    rapprochement (détail technique) est retirée."""
    if not texte:
        return texte
    return simple(_REGLE.sub("", texte))
