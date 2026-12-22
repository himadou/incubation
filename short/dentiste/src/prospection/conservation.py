"""Durées de la v5.3 (``plans/plan-conformite-rgpd-v5.md``, R1.6 ; décision D3) : une seule table, ``conservation.toml``.

Deux durées par sous-type d'événement, toutes deux **hypothèses**, non validées juridiquement (D17) :

- la **durée de conservation** : « valable jusqu'au » = jour + durée. Au-delà, l'événement n'est plus livré ni
  publié en production ; il ne reste que dans les agrégats. Elle remplace ``categories.VALIDITE_JOURS`` (v4.13) ;
- la **fenêtre d'opportunité** : « à contacter avant le » = jour + fenêtre.

``PLAFOND_JOURS`` (365) est imposé par le code : une durée plus longue dans le fichier est refusée au chargement, et
la période « apparu dans nos données » d'une commande ne dépasse pas 12 mois.
"""

from __future__ import annotations

import tomllib
from datetime import date, timedelta
from pathlib import Path

FICHIER = Path(__file__).parent / "conservation.toml"
PLAFOND_JOURS = 365


def charger(path: Path = FICHIER) -> tuple[dict[str, int], dict[str, int], int]:
    """(conservation par sous-type, fenêtre par sous-type, fenêtre par défaut). Refuse une durée hors de 1–365."""
    t = tomllib.loads(path.read_text(encoding="utf-8"))
    conservation, fenetre = dict(t["conservation"]), dict(t["fenetre"])
    defaut = fenetre.pop("defaut")
    for nom, d in (*conservation.items(), *fenetre.items(), ("defaut", defaut)):
        if not isinstance(d, int) or not 1 <= d <= PLAFOND_JOURS:
            raise ValueError(f"{path.name} : « {nom} » = {d} ; une durée va de 1 à {PLAFOND_JOURS} jours")
    if inconnus := sorted(set(fenetre) - set(conservation)):
        raise ValueError(f"{path.name} : fenêtre pour un sous-type sans durée de conservation : {', '.join(inconnus)}")
    return conservation, fenetre, defaut


CONSERVATION, FENETRE, FENETRE_DEFAUT = charger()
# la plus longue durée : sans période demandée, aucun événement plus ancien n'est lu
DUREE_MAX = max(CONSERVATION.values())


def duree(sous_type: str | None) -> int | None:
    """Durée de conservation du sous-type ; None : jamais livré."""
    return CONSERVATION.get(sous_type or "")


def fenetre(sous_type: str | None) -> int | None:
    """Fenêtre d'opportunité du sous-type ; None s'il n'est jamais livré."""
    return FENETRE.get(sous_type, FENETRE_DEFAUT) if duree(sous_type) else None


def _plus(jour: date | str, jours: int | None) -> str | None:
    if jours is None or not jour:
        return None
    return ((jour if isinstance(jour, date) else date.fromisoformat(str(jour)[:10])) + timedelta(days=jours)).isoformat()


def valable_jusqu_au(jour: date | str, sous_type: str | None) -> str | None:
    """Jour + durée de conservation (AAAA-MM-JJ) ; None : jamais livré."""
    return _plus(jour, duree(sous_type))


def a_contacter_avant(jour: date | str, sous_type: str | None) -> str | None:
    """Jour + fenêtre d'opportunité (AAAA-MM-JJ) ; None : jamais livré."""
    return _plus(jour, fenetre(sous_type))


def encore_valable(jour: date | str, sous_type: str | None, le: date) -> bool:
    """L'événement est-il encore dans sa durée de conservation à la date ``le`` ?"""
    fin = valable_jusqu_au(jour, sous_type)
    return bool(fin) and le.isoformat() <= fin


def controler_periode(du: date, au: date) -> None:
    """Période « apparu dans nos données » d'une commande : 12 mois au plus (v5.3)."""
    if (au - du).days > PLAFOND_JOURS:
        raise ValueError(f"période de {(au - du).days} jours : 12 mois au plus ({PLAFOND_JOURS} jours) depuis la v5.3")
