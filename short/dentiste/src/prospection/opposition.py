"""Liste d'opposition : personnes ou structures à ne plus contacter, appliquée à chaque export.

Fichiers CSV « ; » avec les colonnes ``rpps``, ``id_structure``, ``siret`` (une seule remplie par
ligne suffit). La liste commune est ``data/opposition.csv`` ; une liste propre à un client peut
s'y ajouter. Une opposition d'un praticien retire toutes les structures où il exerce.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import duckdb

from . import DATA_DIR

COMMUNE = DATA_DIR / "opposition.csv"


def load(con: duckdb.DuckDBPyConnection, paths: Iterable[Path | None] = (), table: str = "opposition") -> int:
    """Charge la liste commune et les listes ``paths`` existantes ; renvoie le nombre de lignes."""
    files = [p for p in (COMMUNE, *paths) if p and Path(p).exists()]
    con.execute(f"CREATE OR REPLACE TABLE {table} (rpps VARCHAR, id_structure VARCHAR, siret VARCHAR)")
    for f in files:
        p = str(f).replace("'", "''")
        con.execute(f"""
            INSERT INTO {table}
            SELECT nullif(trim(rpps), ''), nullif(trim(id_structure), ''),
                   nullif(replace(trim(siret), ' ', ''), '')
            FROM read_csv('{p}', delim=';', header=true, all_varchar=true,
                          columns={{'rpps': 'VARCHAR', 'id_structure': 'VARCHAR', 'siret': 'VARCHAR'}},
                          null_padding=true, comment='#')
        """)
    con.execute(f"DELETE FROM {table} WHERE rpps IS NULL AND id_structure IS NULL AND siret IS NULL")
    return con.execute(f"SELECT count(*) FROM {table}").fetchall()[0][0]


def excluded_sql(structure: str = "s", contact: str = "c", table: str = "opposition") -> str:
    """Condition SQL vraie si la structure est visée par l'opposition."""
    return f"""EXISTS (SELECT 1 FROM {table} o WHERE o.id_structure = {structure}.id_structure
                OR (o.siret IS NOT NULL AND (o.siret = {structure}.siret_rpps OR o.siret = {contact}.siret))
                OR (o.rpps IS NOT NULL AND list_contains({structure}.rpps_praticiens, o.rpps)))"""
