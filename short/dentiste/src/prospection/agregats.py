"""Seuils d'anonymat de la v5.3 (``plans/plan-conformite-rgpd-v5.md``, R1.7 ; décision D4).

Un seul seuil, ``SEUIL`` = 3, pour tout compte de personnes physiques (installations individuelles, praticiens d'une
commune) : un compte de 1 ou 2 n'est jamais publié. Zéro l'est (il ne désigne personne). En dessous du seuil, la
commune est **regroupée** avec les autres communes sous le seuil de son intercommunalité (EPCI), puis de son
département ; ce qui reste sous le seuil au département s'écrit « moins de 3 ». Les cases publiées ne se recouvrent
jamais : une commune publiée seule n'entre pas dans le total de son EPCI, ce qui empêche de retrouver un petit compte
par soustraction.

Les agrégats repris tels quels d'une source qui applique son propre seuil (CNAM : 5) le gardent (``SEUIL_CNAM``).
Seuils : **hypothèse**, non validée juridiquement (D17). Servira au portrait (R2), aux indices par commune (R4), au
rapport de zone (R5) et à la newsletter (R8).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

from . import geo

SEUIL = 3
SEUIL_CNAM = 5
MOINS = "moins de {seuil}"


def publiable(n: int, seuil: int = SEUIL) -> bool:
    """Un compte peut-il être publié tel quel ? 0 oui ; 1 à ``seuil`` - 1 non."""
    return n == 0 or n >= seuil


def compte_publiable(n: int, seuil: int = SEUIL) -> int | str:
    """Le compte, ou « moins de 3 »."""
    return n if publiable(n, seuil) else MOINS.format(seuil=seuil)


NON_PUBLIE = "non publié"


def total_sur(parties: Iterable[int], total: int | None = None) -> dict:
    """{nombre, libelle} d'un total dont les ``parties`` sont publiées à côté : publié seulement si toutes les parties
    le sont (sinon une partie sous le seuil se retrouverait par soustraction) ; « non publié » autrement."""
    parties = list(parties)
    n = sum(parties) if total is None else total
    if all(publiable(x) for x in parties) and publiable(n):
        return {"nombre": n, "libelle": f"{n:,}".replace(",", " ")}
    if not publiable(n):
        return {"nombre": None, "libelle": MOINS.format(seuil=SEUIL)}
    return {"nombre": None, "libelle": NON_PUBLIE}


@dataclass(frozen=True)
class Case:
    """Une case publiée : niveau (``commune``, ``epci``, ``departement``), code, nom, nombre (None sous le seuil)."""
    niveau: str
    code: str
    nom: str
    nombre: int | None
    communes: tuple[str, ...]          # codes des communes comptées dans la case

    @property
    def libelle(self) -> str:
        return str(self.nombre) if self.nombre is not None else MOINS.format(seuil=SEUIL)

    def dict(self) -> dict:
        return {"niveau": self.niveau, "code": self.code, "nom": self.nom, "nombre": self.nombre,
                "libelle": self.libelle, "communes": list(self.communes)}


def _nom_commune(code: str) -> str:
    return geo.communes().get(code, {}).get("nom", code)


def regrouper(comptes: dict[str, int] | Iterable[tuple[str, int]], seuil: int = SEUIL) -> list[Case]:
    """Cases publiables d'un compte par commune (code INSEE -> nombre ; zéros ignorés) : commune si elle atteint le
    seuil, sinon EPCI (communes sous le seuil de l'EPCI réunies), sinon département ; « moins de 3 » au département
    en dernier recours. Une commune sans code INSEE (vide) compte au département de son code postal : la passer sous
    la clé ``"dep:<code>"``."""
    comptes = dict(comptes)
    cases: list[Case] = []
    reste: dict[str, int] = {}
    for code, n in sorted(comptes.items()):
        if n <= 0:
            continue
        if not code.startswith("dep:") and n >= seuil:
            cases.append(Case("commune", code, _nom_commune(code), n, (code,)))
        else:
            reste[code] = n
    par_epci: dict[str, list[str]] = defaultdict(list)
    sans_epci: list[str] = []
    for code in reste:
        if not code.startswith("dep:") and (e := geo.epci_de(code)):
            par_epci[e].append(code)
        else:
            sans_epci.append(code)
    noms_epci = geo.epci()["epcis"] if par_epci else {}
    au_departement: dict[str, list[str]] = defaultdict(list)
    for e, codes in sorted(par_epci.items()):
        n = sum(reste[c] for c in codes)
        if n >= seuil:
            cases.append(Case("epci", e, noms_epci.get(e, e), n, tuple(sorted(codes))))
        else:
            for c in codes:
                au_departement[geo.departement(c)].append(c)
    for c in sans_epci:
        au_departement[c[4:] if c.startswith("dep:") else geo.departement(c)].append(c)
    for d, codes in sorted(au_departement.items(), key=lambda x: x[0] or ""):
        n = sum(reste[c] for c in codes)
        cases.append(Case("departement", d or "", geo.nom_departement(d) if d else "département inconnu",
                          n if n >= seuil else None, tuple(sorted(codes))))
    return cases
