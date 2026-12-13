"""Comparaison de deux extractions RPPS archivées.

Le RPPS n'a aucune date d'installation : seule la comparaison d'extractions
successives révèle les nouveaux praticiens (§0 point 5).

**Succession** (dossier v4.9) : l'ANS change parfois l'identifiant d'une structure, la scinde en une
structure par praticien ou rattache un praticien à la structure d'un confrère à la même adresse, sans
que rien ne change sur place. Une structure de l'ancienne extraction absente de la nouvelle est
**reprise** par une structure de la nouvelle quand elles partagent un praticien décideur d'un côté ou
de l'autre (n'importe quel praticien si l'ancienne n'a aucun décideur), et que la structure qui reprend
est inconnue de l'ancienne extraction, ou connue et à la même adresse (``meme_adresse_sql``).
La même règle sert à l'historique (``historique.construire``), sur plusieurs extractions.

Statut d'un site dans l'extraction récente :
- ``nouveau``   : au moins un décideur absent de l'ancienne extraction (primo-installation
                  ou praticien jusque-là non qualifié : salarié devenu libéral, etc.),
                  ou site inconnu sans décideur venu d'ailleurs ni structure reprise (centre de santé) ;
                  un décideur déjà praticien d'une structure reprise n'est pas nouveau ;
- ``déménagé``  : un décideur présent avant, mais sur un autre site (hors structures reprises), ou
                  structure qui en reprend une autre à une autre adresse ;
- ``existant``  : sinon (dont une structure qui reprend une autre à la même adresse).
Les sites de l'ancienne extraction absents de la nouvelle sont ``remplacé`` s'ils sont repris,
``disparu`` sinon.

**Rattachement** (dossier v4.10) : un décideur peut rester plusieurs extractions sans structure avant
d'être rattaché à une nouvelle structure ; l'ancienne n'est alors pas dans l'extraction précédente.
``compare`` accepte les reprises vues par l'historique (``hist_succ`` : id_ancien, id_nouveau,
meme_adresse ; ``hist_prat`` : id_structure, rpps des anciennes) : elles comptent comme des reprises
du différentiel, et le décideur rattaché n'est pas « nouveau ».
"""

from __future__ import annotations

import duckdb

STATUTS = ("nouveau", "déménagé", "existant", "remplacé", "disparu")

# numéro de voie en tête d'adresse (« 225 », « 61A ») : une réécriture du nom de voie n'est pas un déménagement.
# « 4 B », « 4 BIS » et « 4 » donnent le même numéro : l'ANS écrit l'indice de répétition de plusieurs façons.
NUMERO = r"^\s*([0-9]+(?:\s*[AC-PRSU-Z])?)(?:\s*[BTQ])?\b"
_NUMERO = ("replace(regexp_extract(upper(strip_accents(coalesce({a}.adresse, ''))), "
           "'" + NUMERO + "', 1), ' ', '')")
_VOIE = "regexp_replace(upper(strip_accents(coalesce({a}.adresse, ''))), '[^A-Z0-9]', '', 'g')"


def meme_adresse_sql(a: str, b: str) -> str:
    """Même code postal et même numéro de voie (même adresse normalisée si l'une n'a pas de numéro)."""
    na, nb = _NUMERO.format(a=a), _NUMERO.format(a=b)
    return (f"(coalesce({a}.code_postal, '') = coalesce({b}.code_postal, '') AND CASE "
            f"WHEN {na} <> '' AND {nb} <> '' THEN {na} = {nb} "
            f"ELSE {_VOIE.format(a=a)} = {_VOIE.format(a=b)} END)")


def partage_sql(ancien: str, nouveau: str, rpps: str = "rpps") -> str:
    """Le praticien partagé ``rpps`` permet la reprise de ``ancien`` par ``nouveau``."""
    return (f"(list_contains({ancien}.rpps_decideurs, {rpps}) OR list_contains({nouveau}.rpps_decideurs, {rpps}) "
            f"OR len(coalesce({ancien}.rpps_decideurs, [])) = 0)")


def successions(con: duckdb.DuckDBPyConnection, old_sites: str, new_sites: str, table: str = "succession") -> str:
    """Paires (id_ancien, id_nouveau, meme_adresse) entre deux extractions consécutives."""
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        WITH x AS (
            SELECT o.*, unnest(o.rpps_praticiens) AS rpps FROM {old_sites} o
            WHERE NOT EXISTS (SELECT 1 FROM {new_sites} n WHERE n.id_structure = o.id_structure)
        ), y AS (
            SELECT n.*, unnest(n.rpps_praticiens) AS rpps,
                   EXISTS (SELECT 1 FROM {old_sites} o WHERE o.id_structure = n.id_structure) AS connue
            FROM {new_sites} n
        )
        SELECT DISTINCT x.id_structure AS id_ancien, y.id_structure AS id_nouveau,
               {meme_adresse_sql('x', 'y')} AS meme_adresse
        FROM x JOIN y ON x.rpps = y.rpps
        WHERE {partage_sql('x', 'y', 'x.rpps')} AND (NOT y.connue OR {meme_adresse_sql('x', 'y')})
    """)
    return table


def compare(con: duckdb.DuckDBPyConnection, old_sites: str, new_sites: str, table: str = "diff", *,
            hist_succ: str | None = None, hist_prat: str | None = None) -> str:
    succ = successions(con, old_sites, new_sites, f"{table}_succession")
    if hist_succ:
        con.execute(f"""
            INSERT INTO {succ}
            SELECT DISTINCT h.id_ancien, h.id_nouveau, h.meme_adresse FROM {hist_succ} h
            WHERE EXISTS (SELECT 1 FROM {new_sites} n WHERE n.id_structure = h.id_nouveau)
              AND NOT EXISTS (SELECT 1 FROM {old_sites} o WHERE o.id_structure = h.id_ancien)
              AND NOT EXISTS (SELECT 1 FROM {succ} s WHERE s.id_ancien = h.id_ancien AND s.id_nouveau = h.id_nouveau)
        """)
    prat_hist = f"UNION SELECT id_structure, rpps FROM {hist_prat}" if hist_prat else ""
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        WITH old_dec AS (
            SELECT id_structure, unnest(rpps_decideurs) AS rpps FROM {old_sites}
        ), old_prat AS (
            SELECT id_structure, unnest(rpps_praticiens) AS rpps FROM {old_sites}
            {prat_hist}
        ), new_dec AS (
            SELECT id_structure, unnest(rpps_decideurs) AS rpps FROM {new_sites}
        ), origine AS (     -- la structure elle-même et celles qu'elle reprend
            SELECT id_structure, id_structure AS id_origine FROM {new_sites}
            UNION SELECT id_nouveau, id_ancien FROM {succ}
        ), per_dec AS (
            SELECT n.id_structure,
                   CASE
                     WHEN EXISTS (SELECT 1 FROM old_prat p JOIN {succ} s ON s.id_ancien = p.id_structure
                                  WHERE s.id_nouveau = n.id_structure AND p.rpps = n.rpps) THEN 0
                     WHEN NOT EXISTS (SELECT 1 FROM old_dec o WHERE o.rpps = n.rpps) THEN 2
                     WHEN NOT EXISTS (SELECT 1 FROM old_dec o JOIN origine g ON g.id_origine = o.id_structure
                                      WHERE o.rpps = n.rpps AND g.id_structure = n.id_structure) THEN 1
                     ELSE 0
                   END AS rang
            FROM new_dec n
        ), per_site AS (
            SELECT id_structure, max(rang) AS rang FROM per_dec GROUP BY id_structure
        ), repris AS (
            SELECT id_nouveau AS id_structure, bool_or(meme_adresse) AS meme_adresse FROM {succ} GROUP BY 1
        )
        SELECT s.id_structure,
               CASE
                 WHEN p.rang = 2 THEN 'nouveau'
                 WHEN p.rang = 1 THEN 'déménagé'
                 WHEN r.id_structure IS NOT NULL AND o.id_structure IS NULL AND NOT r.meme_adresse THEN 'déménagé'
                 WHEN o.id_structure IS NULL AND r.id_structure IS NULL THEN 'nouveau'
                 ELSE 'existant'
               END AS statut
        FROM {new_sites} s
        LEFT JOIN {old_sites} o USING (id_structure)
        LEFT JOIN per_site p USING (id_structure)
        LEFT JOIN repris r USING (id_structure)
        UNION ALL
        SELECT o.id_structure,
               CASE WHEN EXISTS (SELECT 1 FROM {succ} s WHERE s.id_ancien = o.id_structure) THEN 'remplacé'
                    ELSE 'disparu' END
        FROM {old_sites} o
        WHERE NOT EXISTS (SELECT 1 FROM {new_sites} s WHERE s.id_structure = o.id_structure)
    """)
    return table
