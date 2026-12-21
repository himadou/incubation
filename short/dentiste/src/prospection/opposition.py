"""Liste d'opposition : personnes, structures ou numéros à ne plus contacter, appliquée à chaque export.

v5.3 (``plans/plan-conformite-rgpd-v5.md``, R1.8) : **une seule liste, minimale**, la table ``opposition`` de la base
SQLite (saisie dans l'interface ou par l'API). Elle garde le numéro RPPS **pseudonymisé** (``pseudonyme.py``), jamais
en clair, plus l'identifiant de structure, le SIRET ou le téléphone, la date et la source. Les traitements la lisent
par son export CSV (``store.exporter_oppositions``) ; ``data/opposition.csv``, l'ancienne liste commune, est importée
dans la base au premier lancement puis écrite comme un export.

Fichiers CSV « ; », colonnes lues **par leur nom**, toutes facultatives : ``rpps_pseudo``, ``rpps`` (en clair : liste
ancienne ou d'un client ; pseudonymisé au chargement), ``id_structure``, ``siret``, ``telephone``. Une opposition
d'un praticien retire toutes les structures où il exerce ; une opposition d'un **numéro** retire seulement ce numéro
(D5), pas la structure.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import duckdb

from . import DATA_DIR, pseudonyme

COMMUNE = DATA_DIR / "opposition.csv"
COLONNES = ("rpps_pseudo", "rpps", "id_structure", "siret", "telephone")


def load(con: duckdb.DuckDBPyConnection, paths: Iterable[Path | None] = (), table: str = "opposition") -> int:
    """Charge la liste commune et les listes ``paths`` existantes dans ``table`` (rpps_pseudo, id_structure, siret,
    telephone : chiffres seuls, neuf derniers) ; renvoie le nombre de lignes."""
    files = [p for p in (COMMUNE, *paths) if p and Path(p).exists()]
    con.execute(f"CREATE OR REPLACE TABLE {table} (rpps_pseudo VARCHAR, id_structure VARCHAR, siret VARCHAR, "
                "telephone VARCHAR)")
    for f in files:
        p = str(f).replace("'", "''")
        src = f"read_csv('{p}', delim=';', header=true, all_varchar=true, null_padding=true, comment='#')"
        cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()}

        def col(c: str) -> str:
            return f"nullif(trim({c}), '')" if c in cols else "NULL::VARCHAR"
        rpps = (f"coalesce({col('rpps_pseudo')}, CASE WHEN {col('rpps')} IS NOT NULL "
                f"THEN {pseudonyme.sql(col('rpps'))} END)")
        tel = f"nullif(right(regexp_replace({col('telephone')}, '[^0-9]', '', 'g'), 9), '')"
        con.execute(f"""
            INSERT INTO {table}
            SELECT {rpps}, {col('id_structure')}, nullif(replace({col('siret')}, ' ', ''), ''), {tel}
            FROM {src}
        """)
    con.execute(f"DELETE FROM {table} WHERE rpps_pseudo IS NULL AND id_structure IS NULL AND siret IS NULL "
                "AND telephone IS NULL")
    return con.execute(f"SELECT count(*) FROM {table}").fetchall()[0][0]


def excluded_sql(structure: str = "s", contact: str = "c", table: str = "opposition") -> str:
    """Condition SQL vraie si la structure est visée par l'opposition (praticien, structure ou SIRET ; un numéro de
    téléphone ne retire pas la structure : ``telephones_opposes``)."""
    return f"""EXISTS (SELECT 1 FROM {table} o WHERE o.id_structure = {structure}.id_structure
                OR (o.siret IS NOT NULL AND (o.siret = {structure}.siret_rpps OR o.siret = {contact}.siret))
                OR (o.rpps_pseudo IS NOT NULL AND list_contains(
                    list_transform({structure}.rpps_praticiens, lambda x: {pseudonyme.sql('x')}), o.rpps_pseudo)))"""


def cle_telephone(numero: str | None) -> str | None:
    """Neuf derniers chiffres : « 03 80 12 34 56 », « +33380123456 » et « 0380123456 » donnent la même clé."""
    chiffres = "".join(ch for ch in str(numero or "") if ch.isdigit())
    return chiffres[-9:] or None


def telephones_opposes(con: duckdb.DuckDBPyConnection, table: str = "opposition") -> set[str]:
    """Clés (``cle_telephone``) des numéros sous opposition : retirés à la livraison (D5)."""
    return {r[0] for r in con.execute(f"SELECT DISTINCT telephone FROM {table} WHERE telephone IS NOT NULL").fetchall()}
