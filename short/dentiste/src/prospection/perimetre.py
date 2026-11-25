"""Périmètre complet v4.1 (§3.3–3.4) : structures, statut, date d'apparition, localisation.

``prepare()`` charge la dernière extraction RPPS archivée dans une connexion DuckDB et construit :

- ``structures`` : une ligne par structure du périmètre (individuels, groupes, sociétés, centres),
  valeurs RPPS d'origine (``*_rpps``), commune reconstituée et centroïde ;
- ``diff`` : statut par rapport à l'extraction précédente (``nouveau``, ``déménagé``, ``existant``) ;
- ``apparitions`` : date de la première extraction archivée qui contient chaque structure, ou la
  structure qu'elle reprend **à la même adresse** (succession : changement d'identifiant RPPS, voir
  ``diff`` ; une reprise ailleurs est un déménagement, donc un site nouveau). Les reprises viennent de
  l'historique publié par le worker (toute l'archive) et du différentiel courant.

Le RPPS n'a aucune date d'installation : la période porte sur « apparu dans nos données »,
depuis le début de l'archive. Avant cette date, les lignes sont du « stock ».
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

from . import DATA_DIR, geo
from .diff import compare
from .ingest import rpps
from .qualify import SECTEURS_PERIMETRE, build_perimetre, load_activites

log = logging.getLogger(__name__)

CACHE_IDS = "ids"  # sous-dossier de data/cache : identifiants de structure par extraction


@dataclass
class Perimetre:
    con: duckdb.DuckDBPyConnection
    snapshot: str                 # date de l'extraction utilisée (AAAA-MM-JJ)
    previous: str | None          # extraction précédente (comparaison), ou None
    archive_start: str            # première extraction archivée
    sources: dict[str, str] = field(default_factory=dict)  # source -> date des données
    correction: tuple | None = None   # empreinte des entrées de la dernière correction hors réseau (aperçu)


def _ids_path(day: str) -> Path:
    return DATA_DIR / "cache" / CACHE_IDS / f"{day}.parquet"


def structure_ids(snapshot: Path) -> Path:
    """Identifiants de structure du périmètre dans une extraction (mis en cache, l'archive est immuable)."""
    out = _ids_path(snapshot.name)
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.register("_d", rpps.dentistes(con, snapshot / "personne-activite.txt.gz"))
    secteurs = ", ".join(f"'{s}'" for s in SECTEURS_PERIMETRE)
    tmp = out.with_suffix(".tmp")
    p = str(tmp).replace("'", "''")
    con.execute(f"""
        COPY (SELECT DISTINCT id_structure FROM _d
              WHERE coalesce(id_structure, '') <> '' AND code_secteur IN ({secteurs}))
        TO '{p}' (FORMAT parquet)
    """)
    tmp.replace(out)
    return out


def load_apparitions(con: duckdb.DuckDBPyConnection, snapshots: list[Path], table: str = "apparitions",
                     successions: list[tuple[str, str]] | None = None) -> str:
    """``apparu_le`` = date de la première extraction archivée qui contient la structure ou l'une des
    structures qu'elle reprend, de proche en proche (``successions`` : paires id_ancien, id_nouveau)."""
    parts = []
    for snap in snapshots:
        p = str(structure_ids(snap)).replace("'", "''")
        parts.append(f"SELECT id_structure, DATE '{snap.name}' AS jour FROM read_parquet('{p}')")
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT id_structure, min(jour) AS apparu_le FROM ({' UNION ALL '.join(parts)}) GROUP BY id_structure
    """)
    if successions:
        con.execute("CREATE OR REPLACE TEMP TABLE _succ (id_ancien VARCHAR, id_nouveau VARCHAR)")
        con.executemany("INSERT INTO _succ VALUES (?, ?)", successions)
        con.execute(f"""
            CREATE OR REPLACE TABLE {table} AS
            WITH RECURSIVE anc(id, ancetre) AS (
                SELECT id_nouveau, id_ancien FROM _succ
                UNION
                SELECT a.id, s.id_ancien FROM anc a JOIN _succ s ON s.id_nouveau = a.ancetre
            )
            SELECT t.id_structure, least(t.apparu_le, min(p.apparu_le)) AS apparu_le
            FROM {table} t LEFT JOIN anc ON anc.id = t.id_structure
            LEFT JOIN {table} p ON p.id_structure = anc.ancetre
            GROUP BY t.id_structure, t.apparu_le
        """)
        con.execute("DROP TABLE _succ")
    return table


def localise(con: duckdb.DuckDBPyConnection, table: str = "structures") -> None:
    """Commune vide -> reconstituée depuis le code postal quand il ne désigne qu'une commune.

    Centroïde de la commune si elle est connue, sinon moyenne des communes du code postal
    (``geocode_niveau`` = « commune » ou « code postal »). Distances à vol d'oiseau seulement.
    """
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        WITH cp AS (
            SELECT code_postal, count(DISTINCT code) AS n, any_value(code) AS code, any_value(nom) AS nom,
                   avg(lat) AS lat, avg(lon) AS lon
            FROM communes_cp GROUP BY code_postal
        ), s AS (
            SELECT s.*,
                   coalesce(s.code_commune, CASE WHEN cp.n = 1 THEN cp.code END) AS _code,
                   s.code_commune IS NULL AND cp.n = 1 AS commune_reconstituee,
                   cp.lat AS _cp_lat, cp.lon AS _cp_lon
            FROM {table} s LEFT JOIN cp USING (code_postal)
        )
        SELECT s.* EXCLUDE (_code, _cp_lat, _cp_lon, code_commune, commune),
               s._code AS code_commune,
               coalesce(s.commune, c.nom) AS commune,
               coalesce(c.lat, s._cp_lat) AS lat,
               coalesce(c.lon, s._cp_lon) AS lon,
               CASE WHEN c.code IS NOT NULL THEN 'commune'
                    WHEN s._cp_lat IS NOT NULL THEN 'code postal' END AS geocode_niveau
        FROM s LEFT JOIN communes c ON c.code = s._code
    """)


def prepare(con: duckdb.DuckDBPyConnection | None = None, *, snapshot: str | None = None) -> Perimetre:
    """Charge l'extraction ``snapshot`` (défaut : la plus récente) et la compare à la précédente."""
    con = con or duckdb.connect()
    snaps = rpps.snapshots()
    if not snaps:
        raise FileNotFoundError("Aucune extraction RPPS archivée : lancer `prospection archive --source rpps`")
    if snapshot:
        names = [s.name for s in snaps]
        if snapshot not in names:
            raise FileNotFoundError(f"Extraction RPPS {snapshot} absente de l'archive ({', '.join(names)})")
        snaps = snaps[: names.index(snapshot) + 1]
    current = snaps[-1]
    load_activites(con, current)
    build_perimetre(con)
    previous = None
    if len(snaps) > 1:
        previous = snaps[-2]
        load_activites(con, previous, "old_activites")
        build_perimetre(con, "old_activites", "old_structures")
        compare(con, "old_structures", "structures")
    from . import historique

    reprises = historique.successions(current.name) or []
    if previous:
        reprises += con.execute("SELECT id_ancien, id_nouveau FROM diff_succession WHERE meme_adresse").fetchall()
    load_apparitions(con, snaps, successions=reprises)
    geo.load_communes(con)
    localise(con)
    log.info("Périmètre : extraction %s, %s structures", current.name,
             con.execute("SELECT count(*) FROM structures").fetchall()[0][0])
    return Perimetre(con, current.name, previous.name if previous else None, snaps[0].name,
                     {"RPPS": current.name})
