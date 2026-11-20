"""Géographie : département, centroïdes de communes, distances.

Le champ « Code Département (structure) » du RPPS est vide : le département est
dérivé du code commune INSEE (2A/2B pour la Corse, 3 caractères pour les DROM),
à défaut du code postal.
"""

from __future__ import annotations

import gzip
import json
import math
from functools import lru_cache
from pathlib import Path

import httpx

from . import DATA_DIR

GEO_API = "https://geo.api.gouv.fr/communes"
FIELDS = "code,nom,centre,codesPostaux,codeDepartement"
REF_PATH = DATA_DIR / "ref" / "communes.json.gz"


def departement(code_commune: str | None, code_postal: str | None = None) -> str | None:
    if code_commune and len(code_commune) == 5:
        return code_commune[:3] if code_commune.startswith("97") else code_commune[:2]
    if code_postal and len(code_postal) == 5:
        if code_postal.startswith("97"):
            return code_postal[:3]
        if code_postal.startswith("20"):
            return "2A" if code_postal < "20200" else "2B"
        return code_postal[:2]
    return None


def departement_sql(commune: str = "code_commune", postal: str = "code_postal") -> str:
    """Même règle que :func:`departement`, en SQL (DuckDB)."""
    return f"""CASE
        WHEN length({commune}) = 5 THEN
            CASE WHEN {commune} LIKE '97%' THEN left({commune}, 3) ELSE left({commune}, 2) END
        WHEN length({postal}) = 5 THEN
            CASE WHEN {postal} LIKE '97%' THEN left({postal}, 3)
                 WHEN {postal} LIKE '20%' THEN CASE WHEN {postal} < '20200' THEN '2A' ELSE '2B' END
                 ELSE left({postal}, 2) END
    END"""


def download_communes(path: Path = REF_PATH) -> Path:
    """Référentiel des communes et arrondissements municipaux (centroïdes)."""
    rows = []
    for params in ({}, {"type": "arrondissement-municipal"}):
        resp = httpx.get(GEO_API, params={"fields": FIELDS, "format": "json", **params}, timeout=120)
        resp.raise_for_status()
        rows += resp.json()
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)
    return path


@lru_cache(maxsize=1)
def communes(path: Path = REF_PATH) -> dict[str, dict]:
    """Code INSEE -> {nom, lat, lon, codes_postaux, departement}."""
    if not path.exists():
        download_communes(path)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        rows = json.load(f)
    out = {}
    for r in rows:
        if not r.get("centre"):
            continue
        lon, lat = r["centre"]["coordinates"]
        out[r["code"]] = {
            "nom": r["nom"], "lat": lat, "lon": lon,
            "codes_postaux": r.get("codesPostaux", []), "departement": r.get("codeDepartement"),
        }
    return out


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
