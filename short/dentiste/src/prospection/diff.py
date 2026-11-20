"""Comparaison de deux extractions RPPS archivées.

Le RPPS n'a aucune date d'installation : seule la comparaison d'extractions
successives révèle les nouveaux praticiens (§0 point 5).

Statut d'un site dans l'extraction récente :
- ``nouveau``   : au moins un décideur absent de l'ancienne extraction (primo-installation
                  ou praticien jusque-là non qualifié : salarié devenu libéral, etc.),
                  ou site inconnu sans décideur venu d'ailleurs (centre de santé) ;
- ``déménagé``  : un décideur présent avant, mais sur un autre site ;
- ``existant``  : sinon.
Les sites de l'ancienne extraction absents de la nouvelle sont ``disparu``.
"""

from __future__ import annotations

import duckdb

STATUTS = ("nouveau", "déménagé", "existant", "disparu")


def compare(con: duckdb.DuckDBPyConnection, old_sites: str, new_sites: str, table: str = "diff") -> str:
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        WITH old_dec AS (
            SELECT id_structure, unnest(rpps_decideurs) AS rpps FROM {old_sites}
        ), new_dec AS (
            SELECT id_structure, unnest(rpps_decideurs) AS rpps FROM {new_sites}
        ), per_dec AS (
            SELECT n.id_structure,
                   CASE
                     WHEN NOT EXISTS (SELECT 1 FROM old_dec o WHERE o.rpps = n.rpps) THEN 2
                     WHEN NOT EXISTS (SELECT 1 FROM old_dec o WHERE o.rpps = n.rpps
                                      AND o.id_structure = n.id_structure) THEN 1
                     ELSE 0
                   END AS rang
            FROM new_dec n
        ), per_site AS (
            SELECT id_structure, max(rang) AS rang FROM per_dec GROUP BY id_structure
        )
        SELECT s.id_structure,
               CASE
                 WHEN p.rang = 2 THEN 'nouveau'
                 WHEN p.rang = 1 THEN 'déménagé'
                 WHEN o.id_structure IS NULL THEN 'nouveau'
                 ELSE 'existant'
               END AS statut
        FROM {new_sites} s
        LEFT JOIN {old_sites} o USING (id_structure)
        LEFT JOIN per_site p USING (id_structure)
        UNION ALL
        SELECT o.id_structure, 'disparu' FROM {old_sites} o
        WHERE NOT EXISTS (SELECT 1 FROM {new_sites} s WHERE s.id_structure = o.id_structure)
    """)
    return table
