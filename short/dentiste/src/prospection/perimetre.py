"""Périmètre complet v4.1 (§3.3–3.4) : structures, statut, date d'apparition, localisation.

``prepare()`` charge la dernière extraction RPPS archivée dans une connexion DuckDB et construit :

- ``structures`` : une ligne par structure du périmètre (individuels, groupes, sociétés, centres),
  valeurs RPPS d'origine (``*_rpps``), commune reconstituée et centroïde ;
- ``diff`` : statut par rapport à l'extraction précédente (``nouveau``, ``déménagé``, ``existant``) ;
- structures **détachées** (dossier v4.10) : retirées du RPPS alors qu'un décideur y garde une activité
  libérale sans structure ; ajoutées à ``structures`` telles qu'à leur dernière présence
  (``detachee`` = vrai, ``derniere_presence_rpps`` = date de cette extraction), d'après l'historique
  publié pour la même extraction (sinon aucune, avec un avertissement) ;
- ``apparitions`` : date de la première extraction archivée qui contient chaque structure, ou la
  structure qu'elle reprend **à la même adresse** (succession : changement d'identifiant RPPS, voir
  ``diff`` ; une reprise ailleurs est un déménagement, donc un site nouveau). Les reprises viennent de
  l'historique publié par le worker (toute l'archive) et du différentiel courant.
- **cabinets nouveaux** (dossier v4.11) : une structure que l'historique classe « rattachée » (un
  décideur était libéral sans structure la veille) ou « changement administratif » (même décideur, même
  adresse qu'une autre structure) n'est pas « nouveau » mais « existant » ; sa date d'apparition est
  « stock » (rattachée) ou celle de la structure d'origine (changement administratif). Une structure
  déjà présente dans l'extraction précédente où arrive un décideur reste « existant » (``diff.compare``
  la dit « nouveau » ; règle gardée pour le code v2).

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
    controle_tel: tuple | None = None  # (jour Ameli, contrôle des numéros, structures) : ``fichier._controle``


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
                     successions: list[tuple[str, str]] | None = None, stock: list[str] | None = None) -> str:
    """``apparu_le`` = date de la première extraction archivée qui contient la structure ou l'une des
    structures qu'elle reprend, de proche en proche (``successions`` : paires id_ancien, id_nouveau).
    ``stock`` : structures rattachées (v4.11), qui existaient avant d'entrer dans l'archive : date de la
    première extraction (« stock »)."""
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
    if stock and snapshots:
        con.execute("CREATE OR REPLACE TEMP TABLE _stock (id_structure VARCHAR)")
        con.executemany("INSERT INTO _stock VALUES (?)", [(i,) for i in stock])
        con.execute(f"UPDATE {table} SET apparu_le = DATE '{snapshots[0].name}' "
                    "WHERE id_structure IN (SELECT id_structure FROM _stock)")
        con.execute("DROP TABLE _stock")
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


def _charger_historique(con: duckdb.DuckDBPyConnection, version: Path | None, jour: str) -> dict:
    """Reprises vues par l'historique pour l'extraction ``jour`` (rattachement après un détachement),
    au format attendu par ``diff.compare``."""
    if version is None or not (version / "succession.parquet").exists():
        return {}
    con.execute(f"""
        CREATE OR REPLACE TABLE hist_succ AS
        SELECT DISTINCT id_ancien, id_nouveau, meme_adresse FROM read_parquet('{version / 'succession.parquet'}')
        WHERE jour_nouveau = DATE '{jour}'
    """)
    con.execute(f"""
        CREATE OR REPLACE TABLE hist_prat AS
        SELECT DISTINCT id_structure, rpps FROM read_parquet('{version / 'praticien_structure.parquet'}')
        WHERE id_structure IN (SELECT id_ancien FROM hist_succ)
    """)
    return {"hist_succ": "hist_succ", "hist_prat": "hist_prat"}


def ajouter_detachees(con: duckdb.DuckDBPyConnection, version: Path | None, jour: str,
                      table: str = "structures") -> int:
    """Ajoute à ``table`` les structures détachées de la version d'historique, telles qu'à leur dernière
    présence. Colonnes ``detachee`` et ``derniere_presence_rpps`` ajoutées à toutes les lignes."""
    con.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS detachee BOOLEAN DEFAULT false")
    con.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS derniere_presence_rpps DATE DEFAULT DATE '{jour}'")
    if version is None or not (version / "structure.parquet").exists():
        return 0
    src = f"read_parquet('{version / 'structure.parquet'}')"
    dispo = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()}
    cols = [r[0] for r in con.execute(f"DESCRIBE {table}").fetchall()
            if r[0] in dispo and r[0] not in ("detachee", "derniere_presence_rpps")]
    liste = ", ".join(f'"{c}"' for c in cols)
    con.execute(f"""
        INSERT INTO {table} ({liste}, detachee, derniere_presence_rpps)
        SELECT {liste}, true, last_seen FROM {src} h
        WHERE statut = 'détachée' AND NOT EXISTS (SELECT 1 FROM {table} t WHERE t.id_structure = h.id_structure)
    """)
    n = con.execute(f"SELECT count(*) FROM {table} WHERE detachee").fetchall()[0][0]
    log.info("Périmètre : %s structure(s) détachée(s) ajoutée(s) (adresse de dernière présence)", n)
    return n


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
    from . import historique

    version = historique.version_pour(current.name)
    if version is None:
        log.warning("Historique non publié pour l'extraction %s : structures détachées et rattachements "
                    "non pris en compte", current.name)
    hist = _charger_historique(con, version, current.name)
    previous = None
    if len(snaps) > 1:
        previous = snaps[-2]
        load_activites(con, previous, "old_activites")
        build_perimetre(con, "old_activites", "old_structures")
        compare(con, "old_structures", "structures", **hist)
    requal = historique.requalifiees(current.name)
    du_jour = [i for j, _, i, _ in requal if j == current.name]
    if previous:                 # structure connue où arrive un décideur : pas un cabinet nouveau (v4.11)
        con.execute("UPDATE diff SET statut = 'existant' WHERE statut = 'nouveau' "
                    "AND id_structure IN (SELECT id_structure FROM old_structures)")
    if previous and du_jour:     # rattachement ou changement administratif : pas un cabinet nouveau (v4.11)
        con.execute("CREATE OR REPLACE TEMP TABLE _requal (id_structure VARCHAR)")
        con.executemany("INSERT INTO _requal VALUES (?)", [(i,) for i in du_jour])
        con.execute("UPDATE diff SET statut = 'existant' WHERE statut IN ('nouveau', 'déménagé') "
                    "AND id_structure IN (SELECT id_structure FROM _requal)")
    ajouter_detachees(con, version, current.name)

    reprises = historique.successions(current.name) or []
    reprises += [(p, i) for _, t, i, p in requal if t == "administratif" and p]
    if previous:
        reprises += con.execute("SELECT id_ancien, id_nouveau FROM diff_succession WHERE meme_adresse").fetchall()
    load_apparitions(con, snaps, successions=reprises, stock=[i for _, t, i, _ in requal if t == "rattachee"])
    geo.load_communes(con)
    localise(con)
    log.info("Périmètre : extraction %s, %s structures", current.name,
             con.execute("SELECT count(*) FROM structures").fetchall()[0][0])
    return Perimetre(con, current.name, previous.name if previous else None, snaps[0].name,
                     {"RPPS": current.name})
