"""Centres de santé : téléphone et SIRET depuis FINESS (§3.4, priorité 2), et organisme gestionnaire.

Jointure sur le numéro FINESS du site (rempli dans le RPPS pour tous les centres de santé).
Ne concerne pas les cabinets libéraux, absents de FINESS.

Source préférée : « FINESS – Structures » (JSON quotidien de l'ANS, archivé chaque semaine), entités
géographiques ouvertes seulement. À défaut, l'extraction géolocalisée (environ semestrielle).
La date de la publication est portée par chaque valeur.

La table ``centre_gestionnaire`` (id_structure, gestionnaire, telephone_gestionnaire, source) donne
l'entité juridique qui gère chaque centre et son **standard** : ce n'est pas la ligne du centre, il
n'entre jamais dans ``enrichissement`` ni dans la colonne ``telephone``.
"""

from __future__ import annotations

import duckdb

from ..export import date_courte
from ..ingest import finess
from . import add_rows

METHODE = "finess"


def reset_gestionnaires(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE OR REPLACE TABLE centre_gestionnaire (id_structure VARCHAR, gestionnaire VARCHAR, "
                "telephone_gestionnaire VARCHAR, source VARCHAR)")


def enrich(con: duckdb.DuckDBPyConnection, *, table: str = "structures") -> tuple[dict[str, int], str, str]:
    """Ajoute téléphone et SIRET FINESS des centres sans valeur RPPS.

    Renvoie (comptes, date de la publication FINESS, libellé de la source).
    """
    reset_gestionnaires(con)
    try:
        tbl, day = finess.load_structures(con)
        source = f"FINESS – structures du {date_courte(day)}"
        ouvertes = f"(SELECT * FROM {tbl} WHERE date_fermeture IS NULL)"
        con.execute(f"""
            INSERT INTO centre_gestionnaire
            SELECT s.id_structure, any_value(f.gestionnaire), any_value(f.telephone_gestionnaire), ?
            FROM {table} s JOIN {ouvertes} f ON f.nofinesset = s.finess_site
            WHERE s.est_centre AND f.gestionnaire IS NOT NULL
            GROUP BY s.id_structure
        """, [source])
    except FileNotFoundError:
        tbl, day = finess.load_etablissements(con)
        source = f"FINESS – extraction du {date_courte(day)}"
        ouvertes = tbl
    counts = {}
    for champ, col_rpps in (("telephone", "telephone_rpps"), ("siret", "siret_rpps")):
        rows = con.execute(f"""
            SELECT s.id_structure, '{champ}', any_value(f.{champ}), ?, '{METHODE}', DATE '{day}', 'A'
            FROM {table} s JOIN {ouvertes} f ON f.nofinesset = s.finess_site
            WHERE s.est_centre AND s.{col_rpps} IS NULL AND coalesce(f.{champ}, '') <> ''
            GROUP BY s.id_structure
        """, [source]).fetchall()
        counts[champ] = add_rows(con, rows)
    counts["gestionnaire"] = con.execute(
        "SELECT count(*) FROM centre_gestionnaire WHERE telephone_gestionnaire IS NOT NULL").fetchall()[0][0]
    return counts, day, source
