"""Diffusion Sirene des structures livrées (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R1.3).

Une unité légale ou un établissement Sirene en **diffusion partielle** (statut « P ») ou opposé à la **diffusion
commerciale** de ses données ne doit jamais être livré : la structure est **exclue** de tous les livrables, pas
seulement son SIRET (la v4.2 masquait le SIRET et livrait le cabinet). Contrôlé à chaque production, sur ce que l'outil
connaît de Sirene :

- les réponses en cache de l'API Recherche d'entreprises (``data/cache/recherche-entreprises/``, recherche des SIRET
  manquants) et les fiches Sirene des mouvements (``data/cache/sirene-mouvements/``) ;
- le stock Sirene mensuel archivé (R1.2 : ``archive --source sirene-stock``) : diffusion partielle des unités et
  des établissements dentaires et des SCM.

Une structure dont le SIRET est inconnu de ces sources n'est pas exclue : le tableau de remplissage le compte
(« diffusion non vérifiée »). L'API Recherche d'entreprises ne renvoie que des unités diffusibles (constat du
21/12/2026 sur 1 535 réponses en cache : toutes « O ») : la vérification complète viendra du stock.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

from . import DATA_DIR

log = logging.getLogger(__name__)

CACHES = ("recherche-entreprises", "sirene-mouvements")
MOTIF_PARTIELLE = "diffusion partielle (Sirene)"
MOTIF_OPPOSITION = "opposition à la diffusion commerciale (Sirene)"


def _empreinte() -> tuple:
    from .ingest import sirene_stock
    out = [sirene_stock.date_stock()]
    for nom in CACHES:
        d = DATA_DIR / "cache" / nom
        out.append(d.stat().st_mtime if d.exists() else 0.0)
    return (str(DATA_DIR), *out)


def _lire(path: Path, siren: dict, siret: dict) -> None:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    for r in d.get("results") or []:
        if not r.get("siren"):
            continue
        motif = (MOTIF_OPPOSITION if r.get("opposition_diffusion_commerciale")
                 else MOTIF_PARTIELLE if r.get("statut_diffusion") == "P" else None)
        siren.setdefault(r["siren"], motif)
        if motif:
            siren[r["siren"]] = motif
        for e in (*(r.get("matching_etablissements") or []), r.get("siege") or {}):
            if e.get("siret"):
                m = MOTIF_PARTIELLE if e.get("statut_diffusion_etablissement") == "P" else None
                siret[e["siret"]] = m or siret.get(e["siret"])


@lru_cache(maxsize=2)
def _index(_cle: tuple) -> tuple[dict[str, str | None], dict[str, str | None]]:
    siren: dict[str, str | None] = {}
    siret: dict[str, str | None] = {}
    for nom in CACHES:
        for p in sorted((DATA_DIR / "cache" / nom).glob("*.json")):
            _lire(p, siren, siret)
    unites, etabs = stock()
    for unite, motif in unites.items():
        siren[unite] = motif or siren.get(unite)
    for s, motif in etabs.items():
        siret[s] = motif or siret.get(s)
    return siren, siret


def stock() -> tuple[dict[str, str | None], dict[str, str | None]]:
    """({siren : motif}, {siret : motif}) du dernier stock Sirene archivé (R1.2) ; vides tant qu'il n'y en a pas."""
    from .ingest import sirene_stock
    return sirene_stock.diffusion()


def verifier(sirets: list[str | None]) -> dict[str, str | None]:
    """{siret : motif d'exclusion, None si diffusible, absent si inconnu de Sirene ici}."""
    siren, siret = _index(_empreinte())
    out: dict[str, str | None] = {}
    for s in {x for x in sirets if x}:
        if s in siret or s[:9] in siren:
            out[s] = siret.get(s) or siren.get(s[:9])
    return out
