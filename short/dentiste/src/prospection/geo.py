"""Géographie : département, centroïdes de communes, distances.

Le champ « Code Département (structure) » du RPPS est vide : le département est
dérivé du code commune INSEE (2A/2B pour la Corse, 3 caractères pour les DROM),
à défaut du code postal.
"""

from __future__ import annotations

import gzip
import json
import math
import re
from functools import lru_cache
from pathlib import Path

import duckdb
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


EPCI_PATH = DATA_DIR / "ref" / "epci.json.gz"
# arrondissements municipaux : l'EPCI est celui de la commune (Paris, Marseille, Lyon)
_PARENTS = (("751", "75056"), ("132", "13055"), ("6938", "69123"))


def download_epci(path: Path = EPCI_PATH) -> Path:
    """Intercommunalités (EPCI à fiscalité propre) : commune -> EPCI, et nom de chaque EPCI (geo.api.gouv.fr, même
    source que les communes). Quelques îles mono-communales n'en ont pas : leur indice remonte au département."""
    r = httpx.get(GEO_API, params={"fields": "code,codeEpci", "format": "json"}, timeout=120)
    r.raise_for_status()
    e = httpx.get(GEO_API.replace("/communes", "/epcis"), params={"fields": "code,nom", "format": "json"}, timeout=120)
    e.raise_for_status()
    ref = {"communes": {x["code"]: x["codeEpci"] for x in r.json() if x.get("codeEpci")},
           "epcis": {x["code"]: x["nom"] for x in e.json()}}
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(ref, f, ensure_ascii=False)
    return path


@lru_cache(maxsize=1)
def epci(path: Path = EPCI_PATH) -> dict[str, dict[str, str]]:
    """{"communes": code INSEE -> code EPCI, "epcis": code EPCI -> nom} ; téléchargé au premier appel."""
    if not path.exists():
        download_epci(path)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def epci_de(code_commune: str | None) -> str | None:
    """Code de l'EPCI de la commune (arrondissement municipal : celui de sa commune) ; None s'il n'y en a pas."""
    if not code_commune:
        return None
    for prefixe, parent in _PARENTS:
        if code_commune.startswith(prefixe) and code_commune != parent:
            code_commune = parent
            break
    return epci()["communes"].get(code_commune)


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


# Arrondissements municipaux (Paris, Lyon, Marseille) : exclus de la correspondance code postal -> commune
ARRONDISSEMENTS = r"^(751[0-2][0-9]|6938[1-9]|132[0-1][0-9])$"


def load_communes(con: duckdb.DuckDBPyConnection, path: Path | None = None) -> None:
    """Tables ``communes`` (code INSEE, nom, centroïde, département) et ``communes_cp`` (code postal -> commune)."""
    path = path or REF_PATH
    if not path.exists():
        download_communes(path)
    p = str(path).replace("'", "''")
    con.execute(f"""
        CREATE OR REPLACE TABLE communes AS
        SELECT code, nom, centre.coordinates[2]::DOUBLE AS lat, centre.coordinates[1]::DOUBLE AS lon,
               codeDepartement AS departement, coalesce(codesPostaux, []) AS codes_postaux
        FROM read_json('{p}', columns={{code: 'VARCHAR', nom: 'VARCHAR',
                                       centre: 'STRUCT(type VARCHAR, coordinates DOUBLE[])',
                                       codesPostaux: 'VARCHAR[]', codeDepartement: 'VARCHAR'}})
        WHERE centre IS NOT NULL
    """)
    con.execute(f"""
        CREATE OR REPLACE TABLE communes_cp AS
        SELECT unnest(codes_postaux) AS code_postal, code, nom, lat, lon FROM communes
        WHERE NOT regexp_matches(code, '{ARRONDISSEMENTS}')
    """)


def distance_sql(lat1: str, lon1: str, lat2: str, lon2: str) -> str:
    """Distance à vol d'oiseau (km), formule de haversine, en SQL."""
    return (f"2 * 6371 * asin(sqrt(pow(sin(radians({lat2} - {lat1}) / 2), 2) + "
            f"cos(radians({lat1})) * cos(radians({lat2})) * pow(sin(radians({lon2} - {lon1}) / 2), 2)))")


def centre_code_postal(con: duckdb.DuckDBPyConnection, code_postal: str) -> tuple[float, float]:
    """Centre d'un code postal : moyenne des centroïdes des communes qui le portent (``load_communes`` d'abord)."""
    row = con.execute("SELECT avg(lat), avg(lon) FROM communes_cp WHERE code_postal = ?", [code_postal]).fetchall()[0]
    if not row or row[0] is None:
        raise KeyError(f"Code postal inconnu : {code_postal}")
    return row[0], row[1]


# Départements : la forme locative usuelle (« en Côte-d'Or », « dans le Rhône », « à Paris »), pour les messages.
DEPARTEMENTS_LOCATIF = {
    "01": "dans l'Ain", "02": "dans l'Aisne", "03": "dans l'Allier", "04": "dans les Alpes-de-Haute-Provence",
    "05": "dans les Hautes-Alpes", "06": "dans les Alpes-Maritimes", "07": "en Ardèche", "08": "dans les Ardennes",
    "09": "en Ariège", "10": "dans l'Aube", "11": "dans l'Aude", "12": "dans l'Aveyron",
    "13": "dans les Bouches-du-Rhône", "14": "dans le Calvados", "15": "dans le Cantal", "16": "en Charente",
    "17": "en Charente-Maritime", "18": "dans le Cher", "19": "en Corrèze", "2A": "en Corse-du-Sud",
    "2B": "en Haute-Corse", "21": "en Côte-d'Or", "22": "dans les Côtes-d'Armor", "23": "dans la Creuse",
    "24": "en Dordogne", "25": "dans le Doubs", "26": "dans la Drôme", "27": "dans l'Eure", "28": "en Eure-et-Loir",
    "29": "dans le Finistère", "30": "dans le Gard", "31": "en Haute-Garonne", "32": "dans le Gers",
    "33": "en Gironde", "34": "dans l'Hérault", "35": "en Ille-et-Vilaine", "36": "dans l'Indre",
    "37": "en Indre-et-Loire", "38": "en Isère", "39": "dans le Jura", "40": "dans les Landes",
    "41": "dans le Loir-et-Cher", "42": "dans la Loire", "43": "en Haute-Loire", "44": "en Loire-Atlantique",
    "45": "dans le Loiret", "46": "dans le Lot", "47": "dans le Lot-et-Garonne", "48": "en Lozère",
    "49": "en Maine-et-Loire", "50": "dans la Manche", "51": "dans la Marne", "52": "en Haute-Marne",
    "53": "en Mayenne", "54": "en Meurthe-et-Moselle", "55": "dans la Meuse", "56": "dans le Morbihan",
    "57": "en Moselle", "58": "dans la Nièvre", "59": "dans le Nord", "60": "dans l'Oise", "61": "dans l'Orne",
    "62": "dans le Pas-de-Calais", "63": "dans le Puy-de-Dôme", "64": "dans les Pyrénées-Atlantiques",
    "65": "dans les Hautes-Pyrénées", "66": "dans les Pyrénées-Orientales", "67": "dans le Bas-Rhin",
    "68": "dans le Haut-Rhin", "69": "dans le Rhône", "70": "en Haute-Saône", "71": "en Saône-et-Loire",
    "72": "dans la Sarthe", "73": "en Savoie", "74": "en Haute-Savoie", "75": "à Paris", "76": "en Seine-Maritime",
    "77": "en Seine-et-Marne", "78": "dans les Yvelines", "79": "dans les Deux-Sèvres", "80": "dans la Somme",
    "81": "dans le Tarn", "82": "dans le Tarn-et-Garonne", "83": "dans le Var", "84": "dans le Vaucluse",
    "85": "en Vendée", "86": "dans la Vienne", "87": "en Haute-Vienne", "88": "dans les Vosges",
    "89": "dans l'Yonne", "90": "dans le Territoire de Belfort", "91": "dans l'Essonne",
    "92": "dans les Hauts-de-Seine", "93": "en Seine-Saint-Denis", "94": "dans le Val-de-Marne",
    "95": "dans le Val-d'Oise", "971": "en Guadeloupe", "972": "en Martinique", "973": "en Guyane",
    "974": "à La Réunion", "975": "à Saint-Pierre-et-Miquelon", "976": "à Mayotte",
}
_PREPOSITION = re.compile(r"^(?:dans les |dans le |dans la |dans l'|en |à )")


def nom_departement(code: str) -> str:
    """« Côte-d'Or » ; code inconnu : « département <code> »."""
    loc = DEPARTEMENTS_LOCATIF.get(code.upper())
    return _PREPOSITION.sub("", loc) if loc else f"département {code}"


def dans_departements(codes: list[str], *, max_noms: int = 3) -> str:
    """« en Côte-d'Or », « en Côte-d'Or, en Saône-et-Loire et dans l'Yonne » ; au-delà de ``max_noms`` ou pour un
    code inconnu : « dans les départements 75, 92, 93 et 94 »."""
    codes = [c.upper() for c in codes]
    if len(codes) <= max_noms and all(c in DEPARTEMENTS_LOCATIF for c in codes):
        locs = [DEPARTEMENTS_LOCATIF[c] for c in codes]
        return locs[0] if len(locs) == 1 else f"{', '.join(locs[:-1])} et {locs[-1]}"
    if len(codes) == 1:
        return f"dans le département {codes[0]}"
    return f"dans les départements {', '.join(codes[:-1])} et {codes[-1]}"


def de_lieu(lieu: str) -> str:
    """« de Dijon », « du Creusot », « des Mureaux », « d'Ahuy »."""
    if lieu.startswith("Le "):
        return f"du {lieu[3:]}"
    if lieu.startswith("Les "):
        return f"des {lieu[4:]}"
    if lieu[:1].upper() in "AEIOUYÉÈÊH" and not lieu[:1].isdigit():
        return f"d'{lieu}"
    return f"de {lieu}"


# Régions (code INSEE, nom, départements) : zone « région » du configurateur.
REGIONS = {
    "84": ("Auvergne-Rhône-Alpes", ["01", "03", "07", "15", "26", "38", "42", "43", "63", "69", "73", "74"]),
    "27": ("Bourgogne-Franche-Comté", ["21", "25", "39", "58", "70", "71", "89", "90"]),
    "53": ("Bretagne", ["22", "29", "35", "56"]),
    "24": ("Centre-Val de Loire", ["18", "28", "36", "37", "41", "45"]),
    "94": ("Corse", ["2A", "2B"]),
    "44": ("Grand Est", ["08", "10", "51", "52", "54", "55", "57", "67", "68", "88"]),
    "32": ("Hauts-de-France", ["02", "59", "60", "62", "80"]),
    "11": ("Île-de-France", ["75", "77", "78", "91", "92", "93", "94", "95"]),
    "28": ("Normandie", ["14", "27", "50", "61", "76"]),
    "75": ("Nouvelle-Aquitaine", ["16", "17", "19", "23", "24", "33", "40", "47", "64", "79", "86", "87"]),
    "76": ("Occitanie", ["09", "11", "12", "30", "31", "32", "34", "46", "48", "65", "66", "81", "82"]),
    "52": ("Pays de la Loire", ["44", "49", "53", "72", "85"]),
    "93": ("Provence-Alpes-Côte d'Azur", ["04", "05", "06", "13", "83", "84"]),
    "01": ("Guadeloupe", ["971"]),
    "02": ("Martinique", ["972"]),
    "03": ("Guyane", ["973"]),
    "04": ("La Réunion", ["974"]),
    "06": ("Mayotte", ["976"]),
}
