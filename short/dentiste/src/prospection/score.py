"""Cabinets à prospecter autour d'un laboratoire, avec score de priorité.

Unité : le **cabinet physique** (même adresse et même commune). Un même cabinet apparaît
souvent sous plusieurs sites RPPS (« Cabinet du Dr X » et « SELARL X »).

Le score est une **hypothèse** (le dossier ne le définit pas) : poids réglables dans
``WEIGHTS``, à ajuster avec les résultats des campagnes.
"""

from __future__ import annotations

import duckdb

from .geo import REF_PATH, download_communes

WEIGHTS = {
    "statut": {"nouveau": 40, "déménagé": 30, "existant": 0, "non comparé": 0},
    # dernière annonce BODACC (12 mois) d'une société du cabinet
    "bodacc": {"creation": 25, "immatriculation": 25, "vente": 25, "modification": 10,
               "collective": 5, "radiation": -40},
    "distance_max": 30,      # points à 0 km, décroissance linéaire jusqu'au rayon
    "par_decideur": 3,       # plus de décideurs = plus de volume de prothèse
    "decideurs_plafond": 5,
    "odf_seulement": -20,    # orthodontistes : laboratoires d'orthodontie, peu de prothèse
    "chirurgie_orale": 5,    # implantologie
}
BODACC_MONTHS = 12


def load_communes(con: duckdb.DuckDBPyConnection) -> None:
    if not REF_PATH.exists():
        download_communes()
    path = str(REF_PATH).replace("'", "''")
    con.execute(f"""
        CREATE OR REPLACE TABLE communes AS
        SELECT code, centre.coordinates[2]::DOUBLE AS lat, centre.coordinates[1]::DOUBLE AS lon, nom
        FROM read_json('{path}', columns={{code: 'VARCHAR', nom: 'VARCHAR',
                                         centre: 'STRUCT(type VARCHAR, coordinates DOUBLE[])'}})
        WHERE centre IS NOT NULL
    """)


def _distance_sql(lat1: str, lon1: str, lat2: str, lon2: str) -> str:
    return (f"2 * 6371 * asin(sqrt(pow(sin(radians({lat2} - {lat1}) / 2), 2) + "
            f"cos(radians({lat1})) * cos(radians({lat2})) * pow(sin(radians({lon2} - {lon1}) / 2), 2)))")


def cabinets(
    con: duckdb.DuckDBPyConnection, *, lab_commune: str, rayon_km: float,
    statut_table: str | None = "diff", opposition: str | None = None, table: str = "cabinets",
) -> str:
    """Construit ``table`` : cabinets à moins de ``rayon_km`` de la commune du labo, triés par score.

    ``opposition`` : table (rpps, id_structure, siret) des cabinets à ne plus contacter.
    """
    load_communes(con)
    lab = con.execute("SELECT lat, lon FROM communes WHERE code = ?", [lab_commune]).fetchone()
    if not lab:
        raise KeyError(f"Commune INSEE inconnue : {lab_commune}")
    lat0, lon0 = lab
    w = WEIGHTS
    statut_join = f"LEFT JOIN {statut_table} st USING (id_structure)" if statut_table else ""
    statut_expr = "coalesce(st.statut, 'non comparé')" if statut_table else "'non comparé'"
    statut_rank = "CASE statut WHEN 'nouveau' THEN 3 WHEN 'déménagé' THEN 2 WHEN 'existant' THEN 1 ELSE 0 END"
    statut_case = " ".join(f"WHEN '{k}' THEN {v}" for k, v in w["statut"].items())
    bodacc_case = " ".join(f"WHEN '{k}' THEN {v}" for k, v in w["bodacc"].items())
    opp = ""
    if opposition:
        opp = f"""AND NOT EXISTS (SELECT 1 FROM {opposition} o WHERE
                    o.id_structure = s.id_structure OR (o.siret IS NOT NULL AND o.siret = s.siret)
                    OR list_contains(s.rpps_praticiens, o.rpps))"""
    dist = _distance_sql(str(lat0), str(lon0), "c.lat", "c.lon")
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        WITH s AS (
            SELECT s.*, {statut_expr} AS statut, round({dist}, 1) AS distance_km,
                   upper(regexp_replace(coalesce(s.adresse, s.id_structure), '[^A-Za-z0-9]', '', 'g'))
                     || '|' || coalesce(s.code_commune, '') AS cle_adresse
            FROM sites s {statut_join}
            JOIN communes c ON c.code = s.code_commune
            WHERE {dist} <= {rayon_km} {opp}
        ), b AS (
            SELECT unnest(sirens) AS siren, familleavis, dateparution, commercant FROM bodacc
            WHERE cible = 'cabinet' AND dateparution >= current_date - INTERVAL {BODACC_MONTHS} MONTH
        ), sb AS (
            SELECT s.id_structure, b.familleavis, b.dateparution
            FROM s JOIN b ON b.siren = s.siren
            QUALIFY row_number() OVER (PARTITION BY s.id_structure ORDER BY b.dateparution DESC) = 1
        ), u AS (
            SELECT
                cle_adresse,
                min(id_structure) AS id_cabinet,
                list(DISTINCT id_structure) AS ids_structure,
                arg_max(statut, {statut_rank}) AS statut,
                bool_or(centre) AS centre,
                string_agg(DISTINCT type_structure, ' / ') AS type_structure,
                coalesce(min(enseigne), min(raison_sociale)) AS nom_cabinet,
                string_agg(DISTINCT raison_sociale, ' / ') AS raisons_sociales,
                any_value(adresse) AS adresse, any_value(complement_adresse) AS complement_adresse,
                any_value(code_postal) AS code_postal, any_value(code_commune) AS code_commune,
                any_value(commune) AS commune, any_value(departement) AS departement,
                min(distance_km) AS distance_km,
                list_distinct(flatten(list(rpps_decideurs))) AS rpps_decideurs,
                list_distinct(flatten(list(rpps_praticiens))) AS rpps_praticiens,
                string_agg(DISTINCT decideurs, ', ') AS decideurs,
                max(nb_collaborateurs) AS nb_collaborateurs,
                string_agg(DISTINCT specialites, ', ') AS specialites,
                any_value(telephone) AS telephone, any_value(email) AS email,
                string_agg(DISTINCT siret, ', ') AS siret,
                any_value(finess_site) AS finess_site,
                arg_max(sb.familleavis, sb.dateparution) AS bodacc_signal,
                max(sb.dateparution) AS bodacc_date
            FROM s LEFT JOIN sb USING (id_structure)
            GROUP BY cle_adresse
        )
        SELECT *,
            len(rpps_decideurs) AS nb_decideurs,
            (CASE statut {statut_case} ELSE 0 END)
            + coalesce(CASE bodacc_signal {bodacc_case} END, 0)
            + {w['distance_max']} * greatest(0, 1 - distance_km / {rayon_km})
            + {w['par_decideur']} * least(len(rpps_decideurs), {w['decideurs_plafond']})
            + CASE WHEN specialites ILIKE '%Orthopédie%' AND len(rpps_decideurs) <= 1 THEN {w['odf_seulement']} ELSE 0 END
            + CASE WHEN specialites ILIKE '%Chirurgie Orale%' THEN {w['chirurgie_orale']} ELSE 0 END
            AS score
        FROM u
        ORDER BY score DESC, distance_km
    """)
    con.execute(f"ALTER TABLE {table} ALTER score TYPE INTEGER USING round(score)")
    return table
