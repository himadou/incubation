"""FINESS : archivage de l'extraction des établissements géolocalisés (centres de santé).

Publication environ semestrielle sur data.gouv.fr (CSV « ; », sans ligne d'en-tête :
voir la notice etalab_cs1100507.pdf). Le parsing viendra en phase 1.
"""

from __future__ import annotations

from .. import RAW_DIR
from ..archive import ArchivedFile, archive_url
from ..datagouv import find_resource, list_resources

DATASET = "finess-extraction-du-fichier-des-etablissements"
RESOURCE_PREFIX = "Extraction Finess des Etablissements géolocalisés"
NAME = "etablissements-geolocalises.csv"


def archive(*, force: bool = False) -> list[ArchivedFile]:
    res = find_resource(list_resources(DATASET), RESOURCE_PREFIX)
    rec = archive_url(
        RAW_DIR / "finess" / res.date, NAME, res.url,
        upstream_id=res.id, upstream_modified=res.last_modified, force=force, resumable=True,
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
