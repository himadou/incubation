"""Centres de santé : téléphone et SIRET depuis FINESS (§3.4, priorité 2).

Jointure sur le numéro FINESS du site (rempli dans le RPPS pour tous les centres de santé).
Ne concerne pas les cabinets libéraux, absents de FINESS. Extraction environ semestrielle :
la date de l'extraction est portée par chaque valeur.
"""

from __future__ import annotations

import duckdb

from ..export import date_courte
from ..ingest import finess
from . import add_rows

METHODE = "finess"


def enrich(con: duckdb.DuckDBPyConnection, *, table: str = "structures") -> tuple[dict[str, int], str]:
    """Ajoute téléphone et SIRET FINESS des centres sans valeur RPPS. Renvoie (comptes, date FINESS)."""
    tbl, day = finess.load_etablissements(con)
    source = f"FINESS – extraction du {date_courte(day)}"
    counts = {}
    for champ, col_rpps, col_finess in (("telephone", "telephone_rpps", "telephone"),
                                        ("siret", "siret_rpps", "siret")):
        rows = con.execute(f"""
            SELECT s.id_structure, '{champ}', f.{col_finess}, ?, '{METHODE}', DATE '{day}', 'A'
            FROM {table} s JOIN {tbl} f ON f.nofinesset = s.finess_site
            WHERE s.est_centre AND s.{col_rpps} IS NULL AND coalesce(f.{col_finess}, '') <> ''
        """, [source]).fetchall()
        counts[champ] = add_rows(con, rows)
    return counts, day
