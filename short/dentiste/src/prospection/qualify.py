"""Qualification RPPS des chirurgiens-dentistes (§3.3 du dossier).

Unité de prospection : le **site d'exercice** (« Identifiant technique de la structure »).
Un site est retenu s'il a au moins un décideur libéral (titulaire ou associé, activité
standard de soin, hors remplaçants) ou s'il s'agit d'un centre de santé.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from .geo import departement_sql
from .ingest import rpps

MODE_LIBERAL = "L"
GENRE_SOIN = "GENR01"
GENRE_REMPLACEMENT = "GENR03"
ROLES_DECIDEURS = ("FON-01", "FON-02")  # titulaire de cabinet, associé
ROLE_COLLABORATEUR = "FON-17"
SECTEUR_CENTRE = "SA05"
TYPES_STRUCTURE = {
    "SA05": "centre de santé",
    "SA07": "cabinet individuel",
    "SA08": "cabinet de groupe",
    "SA09": "société d'exercice",
}


def load_activites(con: duckdb.DuckDBPyConnection, snapshot: Path, table: str = "activites") -> str:
    """Matérialise les activités de dentistes d'une extraction, avec champs dérivés."""
    rel = rpps.dentistes(con, snapshot / "personne-activite.txt.gz")
    con.register("_raw", rel)
    roles = ", ".join(f"'{r}'" for r in ROLES_DECIDEURS)
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT *,
            {departement_sql()} AS departement,
            (code_mode_exercice = '{MODE_LIBERAL}' AND code_genre_activite = '{GENRE_SOIN}'
             AND code_role IN ({roles})) AS decideur,
            (code_mode_exercice = '{MODE_LIBERAL}' AND code_genre_activite = '{GENRE_SOIN}'
             AND code_role = '{ROLE_COLLABORATEUR}') AS collaborateur,
            (code_secteur = '{SECTEUR_CENTRE}') AS centre
        FROM _raw
        WHERE coalesce(id_structure, '') <> ''
          AND coalesce(code_genre_activite, '') <> '{GENRE_REMPLACEMENT}'
    """)
    con.unregister("_raw")
    return table


def build_sites(con: duckdb.DuckDBPyConnection, activites: str = "activites", table: str = "sites") -> str:
    """Un enregistrement par site qualifié."""
    cases = " ".join(f"WHEN '{k}' THEN '{v.replace(chr(39), chr(39) * 2)}'" for k, v in TYPES_STRUCTURE.items())
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT
            id_structure,
            any_value(departement) AS departement,
            any_value(CASE code_secteur {cases} ELSE coalesce(secteur, 'autre') END) AS type_structure,
            bool_or(centre) AS centre,
            any_value(nullif(raison_sociale, '')) AS raison_sociale,
            any_value(nullif(enseigne, '')) AS enseigne,
            any_value(trim(concat_ws(' ', nullif(num_voie, ''), nullif(indice_voie, ''),
                                     nullif(type_voie, ''), nullif(voie, '')))) AS adresse,
            any_value(nullif(complement_geo, '')) AS complement_adresse,
            any_value(code_postal) AS code_postal,
            any_value(code_commune) AS code_commune,
            any_value(commune) AS commune,
            any_value(nullif(siret, '')) AS siret,
            any_value(coalesce(nullif(siren, ''), left(nullif(siret, ''), 9))) AS siren,
            any_value(nullif(finess_site, '')) AS finess_site,
            any_value(nullif(telephone, '')) AS telephone,
            any_value(nullif(email, '')) AS email,
            count(DISTINCT rpps) FILTER (WHERE decideur) AS nb_decideurs,
            count(DISTINCT rpps) FILTER (WHERE collaborateur) AS nb_collaborateurs,
            count(DISTINCT rpps) AS nb_praticiens,
            string_agg(DISTINCT CASE WHEN decideur THEN concat_ws(' ', prenom, nom) END, ', ') AS decideurs,
            list(DISTINCT rpps) FILTER (WHERE decideur) AS rpps_decideurs,
            list(DISTINCT rpps) AS rpps_praticiens,
            string_agg(DISTINCT nullif(savoir_faire, ''), ', ') AS specialites
        FROM {activites}
        GROUP BY id_structure
        HAVING count(DISTINCT rpps) FILTER (WHERE decideur) > 0 OR bool_or(centre)
    """)
    return table


def qualify(con: duckdb.DuckDBPyConnection, snapshot: Path, prefix: str = "") -> str:
    act = load_activites(con, snapshot, f"{prefix}activites")
    return build_sites(con, act, f"{prefix}sites")


# Périmètre livré en v4.1 (§3.3) : individuels, groupes, sociétés d'exercice, centres de santé.
SECTEURS_PERIMETRE = ("SA05", "SA07", "SA08", "SA09")


def build_perimetre(con: duckdb.DuckDBPyConnection, activites: str = "activites", table: str = "structures") -> str:
    """Une ligne par structure du périmètre complet (v4.1), avec colonnes indicatrices.

    Contrairement à :func:`build_sites` (v2), toutes les structures sont gardées, avec ou sans
    décideur libéral ; ``a_decideur_liberal`` le signale. Les valeurs RPPS d'origine sont suffixées
    ``_rpps`` : les valeurs enrichies vivent ailleurs (table ``enrichissement``).
    """
    cases = " ".join(f"WHEN '{k}' THEN '{v.replace(chr(39), chr(39) * 2)}'" for k, v in TYPES_STRUCTURE.items())
    secteurs = ", ".join(f"'{s}'" for s in SECTEURS_PERIMETRE)
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT
            id_structure,
            any_value(departement) AS departement,
            any_value(code_secteur) AS code_secteur,
            any_value(CASE code_secteur {cases} END) AS type_structure,
            bool_or(centre) AS est_centre,
            any_value(nullif(raison_sociale, '')) AS raison_sociale,
            any_value(nullif(enseigne, '')) AS enseigne,
            any_value(nullif(trim(concat_ws(' ', nullif(num_voie, ''), nullif(indice_voie, ''),
                                            nullif(type_voie, ''), nullif(voie, ''))), '')) AS adresse,
            any_value(nullif(complement_geo, '')) AS complement_adresse,
            any_value(nullif(code_postal, '')) AS code_postal,
            any_value(nullif(code_commune, '')) AS code_commune,
            any_value(nullif(commune, '')) AS commune,
            any_value(nullif(siret, '')) AS siret_rpps,
            any_value(nullif(finess_site, '')) AS finess_site,
            mode(nullif(trim(telephone), '')) AS telephone_rpps,
            mode(nullif(trim(email), '')) AS email_rpps,
            count(DISTINCT rpps) AS nb_praticiens,
            count(DISTINCT rpps) FILTER (WHERE decideur) AS nb_decideurs,
            count(DISTINCT rpps) FILTER (WHERE code_mode_exercice = '{MODE_LIBERAL}') AS nb_liberaux,
            count(DISTINCT rpps) FILTER (WHERE code_mode_exercice = 'S') AS nb_salaries,
            count(DISTINCT rpps) FILTER (WHERE decideur) > 0 AS a_decideur_liberal,
            coalesce(list(DISTINCT rpps) FILTER (WHERE decideur), []) AS rpps_decideurs,
            list(DISTINCT rpps) AS rpps_praticiens,
            list(DISTINCT {{'prenom': prenom, 'nom': nom}}) AS praticiens_liste,
            coalesce(list(DISTINCT {{'prenom': prenom, 'nom': nom}}) FILTER (WHERE decideur), []) AS decideurs_liste,
            string_agg(DISTINCT nullif(savoir_faire, ''), ', ') AS specialites
        FROM {activites}
        WHERE code_secteur IN ({secteurs})
        GROUP BY id_structure
    """)
    return table
