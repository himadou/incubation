"""FINESS : deux publications sur data.gouv.fr.

- Extraction des établissements géolocalisés (CSV « ; », sans ligne d'en-tête : notice
  etalab_cs1100507.pdf), environ semestrielle : ``archive`` / ``load_etablissements``.
- « FINESS – Structures », flux nouvelle génération de l'ANS (JSON, Licence Ouverte 2.0,
  quotidien) : entités juridiques (PMEJ) et leurs entités géographiques (EGE), avec le téléphone
  de chacune. Archivé chaque semaine : ``archive_structures`` / ``load_structures``. Le téléphone
  de la PMEJ est le standard de l'organisme gestionnaire, pas la ligne de l'établissement.
"""

from __future__ import annotations

import csv
import gzip
import json
from datetime import date
from pathlib import Path
from typing import Iterator

from .. import DATA_DIR, RAW_DIR
from ..archive import CHUNK, ArchivedFile, archive_url
from ..datagouv import find_resource, list_resources

DATASET = "finess-extraction-du-fichier-des-etablissements"
RESOURCE_PREFIX = "Extraction Finess des Etablissements géolocalisés"
NAME = "etablissements-geolocalises.csv"


def archive(*, force: bool = False) -> list[ArchivedFile]:
    res = find_resource(list_resources(DATASET), RESOURCE_PREFIX)
    rec = archive_url(
        RAW_DIR / "finess" / res.date, NAME, res.url,
        upstream_id=res.id, upstream_modified=res.last_modified, force=force, resumable=True,
        expected_size=res.filesize, expected_checksum=res.checksum,
    )
    return [rec] if rec else []


# Colonnes des lignes « structureet » (notice etalab cs1100507 ; fichier sans ligne d'en-tête)
STRUCTUREET_COLUMNS = [
    "section", "nofinesset", "nofinessej", "rs", "rslongue", "complrs", "compldistrib", "numvoie", "typvoie",
    "voie", "compvoie", "lieuditbp", "commune", "departement", "libdepartement", "ligneacheminement",
    "telephone", "telecopie", "categetab", "libcategetab", "categagretab", "libcategagretab", "siret",
    "codeape", "codemft", "libmft", "codesph", "libsph", "dateouv", "dateautor", "datemaj", "numuai",
]


def snapshots(root=None) -> list:
    base = root or RAW_DIR / "finess"
    return sorted(p for p in base.glob("????-??-??") if (p / f"{NAME}.gz").exists())


def load_etablissements(con, snapshot=None, table: str = "finess") -> tuple[str, str]:
    """Charge les établissements (lignes ``structureet``) de l'extraction archivée la plus récente.

    Renvoie (nom de table, date de l'extraction). Les lignes de géolocalisation sont ignorées.
    """
    snap = snapshot or (snapshots() or [None])[-1]
    if snap is None:
        raise FileNotFoundError("Aucune extraction FINESS archivée : lancer `prospection archive --source finess`")
    path = str(snap / f"{NAME}.gz").replace("'", "''")
    cols = ", ".join(f"'{c}': 'VARCHAR'" for c in STRUCTUREET_COLUMNS)
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT * EXCLUDE (section) FROM read_csv('{path}', delim=';', header=false, quote='', escape='',
                                                 columns={{{cols}}}, null_padding=true, strict_mode=false,
                                                 ignore_errors=true)
        WHERE section = 'structureet'
    """)
    return table, snap.name


# ---------------------------------------------------------------- FINESS – Structures (JSON quotidien)

DATASET_STRUCTURES = "69fb10fd3d405934d1077e01"          # « FINESS - Structures » (ANS)
PREFIX_STRUCTURES = "finess-structures-journalier"
NAME_STRUCTURES = "finess-structures.json"
SOURCE_STRUCTURES = "finess-structures"
# Champs attendus (noms du schéma v1.0.0) : un champ absent lève une erreur
CHAMPS_PMEJ = ("denominationPm", "siren", "numFinessPm")
CHAMPS_EGE = ("numFinessEge", "siret", "dateFermeture")


def _gunzip(path: Path) -> Iterator[bytes]:
    with gzip.open(path, "rb") as f:
        while chunk := f.read(CHUNK):
            yield chunk


CACHE_DIR = DATA_DIR / "cache" / "finess-ege"   # table réduite par copie (le JSON fait ≈ 770 Mo décompressé)
INTERVALLE_JOURS = 7     # une copie par semaine suffit (≈ 52 Mo compressé par copie)


def archive_structures(*, force: bool = False) -> list[ArchivedFile]:
    """Archive le dernier fichier quotidien (JSON décompressé puis recompressé, comme les autres sources).

    Rien n'est téléchargé si la dernière copie archivée a moins de ``INTERVALLE_JOURS`` jours (sauf ``force``).
    """
    snaps = snapshots_structures()
    if snaps and not force and (date.today() - date.fromisoformat(snaps[-1].name)).days < INTERVALLE_JOURS:
        return []
    res = find_resource(list_resources(DATASET_STRUCTURES), PREFIX_STRUCTURES)
    rec = archive_url(
        RAW_DIR / SOURCE_STRUCTURES / res.date, NAME_STRUCTURES, res.url,
        upstream_id=res.id, upstream_modified=res.last_modified, force=force, resumable=True,
        expected_size=res.filesize, expected_checksum=res.checksum,
        transform=_gunzip if res.url.endswith(".gz") else None,
    )
    return [rec] if rec else []


def snapshots_structures(root: Path | None = None) -> list[Path]:
    base = root or RAW_DIR / SOURCE_STRUCTURES
    return sorted(p for p in base.glob("????-??-??") if (p / f"{NAME_STRUCTURES}.gz").exists())


def _telephone(objet: dict) -> str | None:
    for c in objet.get("contact") or []:
        tel = ((c or {}).get("telecom") or {}).get("telephone")
        if tel and tel.strip():
            return tel.strip()
    return None


def _verifier(info: dict, champs: tuple[str, ...], quoi: str) -> None:
    manquants = [c for c in champs if c not in info]
    if manquants:
        raise KeyError(f"Champs absents de FINESS – Structures ({quoi}) : {manquants}")


def load_structures(con, snapshot: Path | None = None, table: str = "finess_ege") -> tuple[str, str]:
    """Une ligne par entité géographique (EGE) : FINESS, SIRET, téléphone, fermeture, et le gestionnaire
    (dénomination, SIREN, standard de l'entité juridique). Renvoie (table, date de publication)."""
    snap = snapshot or (snapshots_structures() or [None])[-1]
    if snap is None:
        raise FileNotFoundError("Aucun fichier FINESS – Structures archivé : "
                                "lancer `prospection archive --source finess-structures`")
    cache = CACHE_DIR / f"{snap.name}.parquet"
    if cache.exists():                               # l'archive est immuable : le cache reste valable
        p = str(cache).replace("'", "''")
        con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_parquet('{p}')")
        return table, snap.name
    with gzip.open(snap / f"{NAME_STRUCTURES}.gz", "rt", encoding="utf-8") as f:
        data = json.load(f)
    rows = []
    for pm in data.get("pmej") or []:
        info = pm.get("informationsGeneralesPMEJ") or {}
        _verifier(info, CHAMPS_PMEJ, "PMEJ")
        tel_pm = _telephone(pm)
        for ege in pm.get("ege") or []:
            g = ege.get("informationsGeneralesEGE") or {}
            _verifier(g, CHAMPS_EGE, "EGE")
            rows.append((g["numFinessEge"], g["siret"], _telephone(ege), g["dateFermeture"],
                         info["denominationPm"], info["siren"], info["numFinessPm"], tel_pm))
    del data
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    noms = ["nofinesset", "siret", "telephone", "date_fermeture", "gestionnaire", "siren_gestionnaire",
            "finess_gestionnaire", "telephone_gestionnaire"]
    tmp_csv = cache.with_suffix(".csv.tmp")          # chargement en bloc (executemany est trop lent ici)
    with tmp_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(noms)
        w.writerows(rows)
    cols = ", ".join(f"'{n}': 'VARCHAR'" for n in noms)
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT * FROM read_csv('{str(tmp_csv).replace(chr(39), chr(39) * 2)}', header=true, columns={{{cols}}})
    """)
    tmp_csv.unlink()
    tmp = cache.with_suffix(".tmp")
    con.execute(f"COPY {table} TO '{str(tmp).replace(chr(39), chr(39) * 2)}' (FORMAT parquet)")
    tmp.replace(cache)
    return table, snap.name
