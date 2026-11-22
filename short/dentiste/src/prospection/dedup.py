"""Regroupement des structures par site physique et propagation des contacts (§3.4, priorité 1).

Un même cabinet apparaît souvent sous plusieurs structures RPPS (« Cabinet du Dr X » et
« SELARL X », ou une société par associé dans un cabinet de groupe). Deux partitions :

- **site** (``groupe_id``, compte des *sites distincts*) : même SIRET de site, ou même adresse
  normalisée **avec numéro de voie** (voie + code postal). Une adresse sans numéro ne regroupe pas.
- **lien strict** (``lien_id``) : même SIRET, ou même adresse **et** au moins un praticien commun.
  Seul ce lien autorise la propagation des contacts : dans un immeuble médical, deux cabinets
  indépendants à la même adresse n'ont pas le même téléphone.

Ces règles sont des **hypothèses** à vérifier sur le département pilote.

Propagation : si un lien strict ne porte qu'**une** valeur de téléphone (ou d'e-mail), elle est
recopiée sur ses structures qui n'en ont pas. Plusieurs valeurs différentes : rien n'est propagé
(valeur douteuse = non livrée).
"""

from __future__ import annotations

import duckdb

from .enrich import add_rows

MAX_ITERATIONS = 50


def adresse_cle_sql(adresse: str = "adresse", code_postal: str = "code_postal") -> str:
    """Clé d'adresse (voie normalisée | code postal), seulement si l'adresse commence par un numéro."""
    norm = f"regexp_replace(upper(strip_accents(coalesce({adresse}, ''))), '[^A-Z0-9]', '', 'g')"
    return (f"CASE WHEN regexp_matches({norm}, '^[0-9]') AND coalesce({code_postal}, '') <> '' "
            f"THEN {norm} || '|' || {code_postal} END")


def _components(con: duckdb.DuckDBPyConnection, edges: str, nodes: str) -> str:
    """Composantes connexes par propagation du plus petit identifiant ; renvoie une table (id_structure, label)."""
    con.execute(f"CREATE OR REPLACE TEMP TABLE _lab AS SELECT id_structure, id_structure AS label FROM {nodes}")
    for _ in range(MAX_ITERATIONS):
        con.execute(f"""
            CREATE OR REPLACE TEMP TABLE _new AS
            WITH nb AS (
                SELECT e.a AS id_structure, l.label FROM {edges} e JOIN _lab l ON l.id_structure = e.b
                UNION ALL
                SELECT e.b, l.label FROM {edges} e JOIN _lab l ON l.id_structure = e.a
                UNION ALL
                SELECT id_structure, label FROM _lab
            )
            SELECT id_structure, min(label) AS label FROM nb GROUP BY id_structure
        """)
        changed = con.execute(
            "SELECT count(*) FROM _new n JOIN _lab l USING (id_structure) WHERE n.label <> l.label"
        ).fetchall()[0][0]
        con.execute("CREATE OR REPLACE TEMP TABLE _lab AS SELECT * FROM _new")
        if not changed:
            return "_lab"
    raise RuntimeError("Regroupement des sites : pas de convergence")


def group_sites(con: duckdb.DuckDBPyConnection, table: str = "structures", out: str = "groupes") -> str:
    """Table ``out`` (id_structure, groupe_id, lien_id, nb_structures_site) ; ids = plus petit id du groupe."""
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _st AS
        SELECT id_structure, CASE WHEN length(siret_rpps) = 14 THEN siret_rpps END AS siret,
               {adresse_cle_sql()} AS cle, rpps_praticiens
        FROM {table}
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _e_siret AS
        SELECT a.id_structure AS a, b.id_structure AS b FROM _st a JOIN _st b
          ON a.siret = b.siret AND a.id_structure < b.id_structure
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _e_site AS
        SELECT a, b FROM _e_siret
        UNION
        SELECT a.id_structure, b.id_structure FROM _st a JOIN _st b
          ON a.cle = b.cle AND a.id_structure < b.id_structure
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _e_lien AS
        WITH pr AS (SELECT id_structure, cle, unnest(rpps_praticiens) AS rpps FROM _st WHERE cle IS NOT NULL)
        SELECT a, b FROM _e_siret
        UNION
        SELECT DISTINCT a.id_structure, b.id_structure FROM pr a JOIN pr b
          ON a.cle = b.cle AND a.rpps = b.rpps AND a.id_structure < b.id_structure
    """)
    _components(con, "_e_site", "_st")
    con.execute("CREATE OR REPLACE TEMP TABLE _site AS SELECT * FROM _lab")
    _components(con, "_e_lien", "_st")
    con.execute(f"""
        CREATE OR REPLACE TABLE {out} AS
        SELECT s.id_structure, s.label AS groupe_id, l.label AS lien_id,
               count(*) OVER (PARTITION BY s.label) AS nb_structures_site
        FROM _site s JOIN _lab l USING (id_structure)
    """)
    for t in ("_st", "_e_siret", "_e_site", "_e_lien", "_lab", "_new", "_site"):
        con.execute(f"DROP TABLE IF EXISTS {t}")
    return out


def _digits_sql(col: str) -> str:
    """Téléphone réduit à ses chiffres, préfixe +33 (0) ramené à 0 : comparaison seulement."""
    d = f"regexp_replace(coalesce({col}, ''), '[^0-9]', '', 'g')"
    return (f"CASE WHEN {d} LIKE '330%' AND length({d}) = 12 THEN '0' || {d}[4:] "
            f"WHEN {d} LIKE '33%' AND length({d}) = 11 THEN '0' || {d}[3:] ELSE nullif({d}, '') END")


def propagate_contacts(con: duckdb.DuckDBPyConnection, day: str, *, table: str = "structures",
                       groupes: str = "groupes") -> dict[str, int]:
    """Ajoute à ``enrichissement`` les contacts propagés par lien strict ; renvoie le nombre par champ."""
    counts = {}
    for champ, col, key in (("telephone", "telephone_rpps", _digits_sql("telephone_rpps")),
                            ("email", "email_rpps", "nullif(lower(trim(email_rpps)), '')")):
        rows = con.execute(f"""
            WITH s AS (
                SELECT s.id_structure, g.lien_id, s.{col} AS valeur, {key} AS cle
                FROM {table} s JOIN {groupes} g USING (id_structure)
            ), uniques AS (
                SELECT lien_id, any_value(valeur) AS valeur, min(id_structure) AS depuis
                FROM s WHERE cle IS NOT NULL GROUP BY lien_id HAVING count(DISTINCT cle) = 1
            )
            SELECT s.id_structure, '{champ}', u.valeur, 'RPPS – même site (' || u.depuis || ')',
                   'propagation', DATE '{day}', 'A'
            FROM s JOIN uniques u USING (lien_id) WHERE s.cle IS NULL
        """).fetchall()
        counts[champ] = add_rows(con, rows)
    return counts
