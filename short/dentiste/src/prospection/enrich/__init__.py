"""Correction gratuite de la qualité des contacts (§3.4, garde-fou 8 du §3.6).

Chaque valeur ajoutée à une structure est une ligne de la table ``enrichissement`` :
champ, valeur, **source**, méthode, date, confiance (A : source officielle ; B : site du cabinet ;
C : autre). Les colonnes RPPS d'origine (``*_rpps`` de ``structures``) ne sont jamais modifiées.

Méthodes (dans l'ordre des étapes mesurées par ``prospection mesure``) :
``propagation`` (même site), ``api_recherche_entreprises`` (SIRET), ``finess`` (centres de santé).
La normalisation des téléphones et le contrôle MX des e-mails retirent des valeurs, n'en ajoutent pas.
"""

from __future__ import annotations

from typing import Iterable, Sequence

import duckdb

COLUMNS = ("id_structure", "champ", "valeur", "source", "methode", "date_verification", "confiance")


def ensure_table(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE TABLE IF NOT EXISTS enrichissement (
            id_structure VARCHAR, champ VARCHAR, valeur VARCHAR, source VARCHAR,
            methode VARCHAR, date_verification DATE, confiance VARCHAR
        )
    """)


def add_rows(con: duckdb.DuckDBPyConnection, rows: Iterable[Sequence]) -> int:
    ensure_table(con)
    rows = list(rows)
    if rows:
        con.executemany("INSERT INTO enrichissement VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    return len(rows)


def reset(con: duckdb.DuckDBPyConnection, methode: str | None = None) -> None:
    ensure_table(con)
    if methode:
        con.execute("DELETE FROM enrichissement WHERE methode = ?", [methode])
    else:
        con.execute("DELETE FROM enrichissement")
