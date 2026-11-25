"""Historique quotidien et différentiel complet (dossier §3.5–3.6 ; plan v5, L2).

Deux étages, écrits par le worker seulement :

1. **Snapshots quotidiens** : chaque extraction RPPS archivée est réduite au périmètre (une ligne par
   structure) dans ``data/historique/snapshots/<jour>/structures.parquet``. C'est la partie coûteuse
   (lecture du brut) : elle n'est faite qu'une fois par extraction. Avant d'accepter un jour, les
   **garde-fous** le contrôlent ; un jour bloqué est écarté (il ne compte pas comme une absence).
2. **Version d'historique** : à partir de tous les snapshots acceptés, les tables ``structure``,
   ``praticien_structure``, ``evenement``, ``ids_vus`` et ``snapshot`` sont recalculées en entier
   (quelques secondes : idempotent, sans état intermédiaire à réparer), écrites dans
   ``versions/<horodatage>/`` puis **publiées** en remplaçant atomiquement le pointeur ``COURANT``.
   L'API lit toujours la version courante ; les 3 dernières versions sont gardées.

Événements (encadrés par deux extractions : ``jour_precedent`` → ``jour``) :

- ``apparu`` : structure jamais vue dans l'archive (hors première extraction, qui est le stock) ;
- ``praticien_nouveau`` : décideur (titulaire ou associé libéral) jamais vu nulle part auparavant :
  le meilleur signal d'une primo-installation ;
- ``demenage`` : adresse ou code postal modifiés ;
- ``contact_modifie`` : téléphone ou e-mail RPPS modifiés ;
- ``succession`` : une structure en **reprend** une autre absente depuis peu, qui ne revient pas
  entre-temps (l'ANS change parfois l'identifiant d'un cabinet, scinde un groupe en une structure par
  praticien ou rattache un praticien à la structure d'un confrère à la même adresse, sans que rien ne
  change sur place). Les deux partagent un praticien, décideur d'un côté ou de l'autre (ou n'importe
  lequel si l'ancienne n'a aucun décideur). La structure qui reprend est soit **nouvelle** (première
  présence au plus ``DELAI_DISPARU`` extractions après la dernière présence de l'ancienne ; remplace le
  couple ``apparu`` + ``disparu``), soit **existante à la même adresse** et présente à l'extraction
  suivante (fusion ; remplace ``disparu``). L'événement est porté par la structure qui reprend,
  ``id_precedent`` = l'ancienne, qui prend le statut ``remplacée``. Si l'adresse change (numéro de voie
  ou code postal différents ; une réécriture du nom de voie ne compte pas), un ``demenage`` lié à la
  même ancienne structure s'y ajoute ;
- ``disparu`` : absente de ``DELAI_DISPARU`` extractions consécutives (une absence plus courte est
  traitée comme un aléa de publication) et sans succession ;
- ``reapparu`` : présente à nouveau après avoir été déclarée disparue (``ids_vus`` : un retour n'est
  jamais présenté comme une apparition).
"""

from __future__ import annotations

import json
import logging
import os
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

import duckdb

from . import DATA_DIR
from .diff import meme_adresse_sql, partage_sql
from .ingest import rpps

log = logging.getLogger(__name__)

DELAI_DISPARU = 3            # extractions consécutives d'absence (dossier : 2 à 3 jours ; hypothèse)
SEUIL_CHUTE = 0.10           # chute du nombre de structures qui bloque un jour (hypothèse)
# Alerte quand la dernière extraction RPPS archivée a au moins ce nombre de jours. L'ANS ne publie pas
# tous les jours (dossier v4.8 : 66 jours sur 80, jusqu'à 3 jours sans publication) : le matin qui suit
# un tel trou, la dernière extraction a 4 jours. 5 jours = un trou jamais observé (hypothèse).
SEUIL_SILENCE_JOURS = 5
VERSIONS_GARDEES = 3
COLONNES = ["id_structure", "departement", "type_structure", "raison_sociale", "enseigne", "adresse",
            "complement_adresse", "code_postal", "code_commune", "commune", "siret_rpps", "telephone_rpps",
            "email_rpps", "nb_praticiens", "rpps_decideurs", "rpps_praticiens"]
TYPES_EVENEMENT = ("apparu", "succession", "praticien_nouveau", "demenage", "contact_modifie", "disparu", "reapparu")
TABLES = ("snapshot", "structure", "praticien_structure", "evenement", "ids_vus", "succession")


def racine() -> Path:
    return DATA_DIR / "historique"


def _snap_path(jour: str) -> Path:
    return racine() / "snapshots" / jour / "structures.parquet"


def _ecrire_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, path)


def _lire_json(path: Path, defaut):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else defaut


# --- étage 1 : snapshots et garde-fous -------------------------------------------------------------

def extraire_jour(snapshot_dir: Path) -> tuple[Path, int]:
    """Périmètre d'une extraction brute -> parquet temporaire (non publié) ; (chemin, nb structures)."""
    from .qualify import build_perimetre, load_activites

    con = duckdb.connect()
    load_activites(con, snapshot_dir)          # lève une erreur si une colonne attendue manque
    build_perimetre(con)
    cols = [c for c in COLONNES if c in {r[0] for r in con.execute("DESCRIBE structures").fetchall()}]
    tmp = racine() / "snapshots" / f".{snapshot_dir.name}.tmp.parquet"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY (SELECT {', '.join(cols)} FROM structures ORDER BY id_structure) TO '{tmp}' (FORMAT parquet)")
    n = con.execute("SELECT count(*) FROM structures").fetchone()[0]
    con.close()
    return tmp, n


def controler(n: int, precedent: int | None) -> str | None:
    """Motif de blocage d'un jour, ou None s'il est accepté."""
    if n == 0:
        return "aucune structure dans le périmètre"
    if precedent and n < precedent * (1 - SEUIL_CHUTE):
        return (f"chute anormale : {n} structures contre {precedent} à l'extraction précédente "
                f"(seuil {SEUIL_CHUTE:.0%})")
    return None


def mettre_a_jour_snapshots(progres=lambda _: None) -> dict:
    """Traite les extractions archivées non encore vues. Renvoie le journal (acceptés, bloqués)."""
    journal_path = racine() / "journal.json"
    journal = _lire_json(journal_path, {"acceptes": {}, "bloques": {}})
    nouveaux = []
    for snap in rpps.snapshots():
        jour = snap.name
        if jour in journal["acceptes"] or jour in journal["bloques"]:
            continue
        progres(f"Extraction RPPS du {jour}")
        precedents = [j for j in sorted(journal["acceptes"]) if j < jour]
        n_prec = journal["acceptes"][precedents[-1]] if precedents else None
        try:
            tmp, n = extraire_jour(snap)
        except Exception as exc:
            journal["bloques"][jour] = f"lecture impossible : {type(exc).__name__} : {exc}"
            log.error("Historique : %s bloqué (%s)", jour, journal["bloques"][jour])
            continue
        motif = controler(n, n_prec)
        if motif:
            tmp.unlink(missing_ok=True)
            journal["bloques"][jour] = motif
            log.error("Historique : %s bloqué (%s)", jour, motif)
            continue
        dest = _snap_path(jour)
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.replace(tmp, dest)
        journal["acceptes"][jour] = n
        nouveaux.append(jour)
    _ecrire_json(journal_path, journal)
    return {**journal, "nouveaux": nouveaux}


def debloquer(jour: str) -> None:
    """Après vérification manuelle d'un jour bloqué : il sera relu au prochain traitement."""
    path = racine() / "journal.json"
    journal = _lire_json(path, {"acceptes": {}, "bloques": {}})
    journal["bloques"].pop(jour, None)
    _ecrire_json(path, journal)


# --- étage 2 : tables d'historique -------------------------------------------------------------------

def construire(con: duckdb.DuckDBPyConnection, jours: dict[str, Path], *, delai: int = DELAI_DISPARU) -> None:
    """Crée les tables ``TABLES`` dans ``con`` à partir des snapshots {jour: parquet} acceptés."""
    if not jours:
        raise ValueError("aucun snapshot accepté")
    union = " UNION ALL ".join(
        f"SELECT DATE '{j}' AS jour, * FROM read_parquet('{p}')" for j, p in sorted(jours.items()))
    con.execute(f"CREATE OR REPLACE TEMP VIEW brut AS {union}")
    con.execute("""
        CREATE OR REPLACE TABLE jours AS
        SELECT jour, row_number() OVER (ORDER BY jour) AS rang, lag(jour) OVER (ORDER BY jour) AS precedent
        FROM (SELECT DISTINCT jour FROM brut)
    """)
    con.execute("""
        CREATE OR REPLACE TABLE pres AS
        SELECT b.*, j.rang, j.precedent,
               lower(trim(coalesce(b.adresse, '') || '|' || coalesce(b.code_postal, ''))) AS cle_adresse,
               coalesce(b.telephone_rpps, '') || '|' || coalesce(b.email_rpps, '') AS cle_contact
        FROM brut b JOIN jours j USING (jour)
    """)
    max_rang = con.execute("SELECT max(rang) FROM jours").fetchone()[0]
    con.execute(f"""
        CREATE OR REPLACE TABLE presences AS
        SELECT id_structure, rang, jour,
               lead(rang) OVER w AS rang_suivant,
               lag(rang) OVER w AS rang_avant,
               lag(cle_adresse) OVER w AS adresse_avant, cle_adresse,
               lag(cle_contact) OVER w AS contact_avant, cle_contact,
               departement, code_postal
        FROM pres WINDOW w AS (PARTITION BY id_structure ORDER BY rang)
    """)
    # succession : (ancienne structure, dernière présence) -> structure qui la reprend. Deux cas :
    # « nouvelle » (paraît dans les ``delai`` extractions qui suivent) ou « fusion » (déjà présente, à la
    # même adresse, et présente à l'extraction qui suit la dernière présence de l'ancienne).
    meme = meme_adresse_sql('x', 'y')
    con.execute(f"""
        CREATE OR REPLACE TABLE succession AS
        WITH fin AS (
            SELECT id_structure, rang FROM presences
            WHERE rang < {max_rang} AND (rang_suivant IS NULL OR rang_suivant - rang - 1 >= {delai})
        ), x AS (
            SELECT p.*, unnest(p.rpps_praticiens) AS rpps FROM pres p JOIN fin USING (id_structure, rang)
        ), y AS (
            SELECT p.*, q.rang_avant, unnest(p.rpps_praticiens) AS rpps
            FROM pres p JOIN presences q USING (id_structure, rang)
        ), paires AS (
            SELECT x.id_structure AS id_ancien, x.rang AS rang_ancien, x.jour AS jour_ancien, y.jour AS jour_nouveau,
                   x.cle_adresse AS adresse_ancienne, y.id_structure AS id_nouveau, y.rang AS rang_nouveau,
                   CASE WHEN y.rang_avant IS NULL THEN 'nouvelle' ELSE 'fusion' END AS nature,
                   {meme} AS meme_adresse
            FROM x JOIN y ON x.rpps = y.rpps AND x.id_structure <> y.id_structure
            WHERE {partage_sql('x', 'y', 'x.rpps')}
              AND ((y.rang_avant IS NULL AND y.rang > 1 AND y.rang > x.rang AND y.rang <= x.rang + {delai})
                   OR (y.rang_avant = x.rang AND y.rang = x.rang + 1 AND {meme}))
        )
        SELECT DISTINCT * FROM paires
    """)
    # absence de « delai » extractions ou plus après une présence : disparu au delai-ième jour d'absence,
    # sauf si une structure nouvelle lui succède
    con.execute(f"""
        CREATE OR REPLACE TABLE evenement AS
        WITH ev AS (
            SELECT p.jour, 'apparu' AS type, p.id_structure, NULL::VARCHAR AS rpps, j.precedent AS jour_precedent,
                   p.departement, p.code_postal, '' AS detail, NULL::VARCHAR AS id_precedent
            FROM presences p JOIN jours j USING (rang)
            WHERE p.rang_avant IS NULL AND p.rang > 1
              AND NOT EXISTS (SELECT 1 FROM succession s WHERE s.id_nouveau = p.id_structure AND s.rang_nouveau = p.rang)
            UNION ALL
            SELECT p.jour, 'succession', p.id_structure, NULL, j.precedent, p.departement, p.code_postal,
                   'reprend ' || s.id_ancien || ' (dernière présence le ' || strftime(s.jour_ancien, '%d/%m/%Y')
                   || ', ' || CASE WHEN s.nature = 'fusion' THEN 'fusion avec une structure existante, même adresse'
                                   WHEN s.meme_adresse THEN 'même adresse' ELSE 'autre adresse' END || ')',
                   s.id_ancien
            FROM succession s JOIN presences p ON p.id_structure = s.id_nouveau AND p.rang = s.rang_nouveau
            JOIN jours j ON j.rang = p.rang
            UNION ALL
            SELECT p.jour, 'demenage', p.id_structure, NULL, j.precedent, p.departement, p.code_postal,
                   'adresse précédente : ' || s.adresse_ancienne || ' (' || s.id_ancien || ')', s.id_ancien
            FROM succession s JOIN presences p ON p.id_structure = s.id_nouveau AND p.rang = s.rang_nouveau
            JOIN jours j ON j.rang = p.rang
            WHERE NOT s.meme_adresse
            UNION ALL
            SELECT p.jour, 'reapparu', p.id_structure, NULL, j.precedent, p.departement, p.code_postal,
                   'absente de ' || (p.rang - p.rang_avant - 1) || ' extraction(s)', NULL
            FROM presences p JOIN jours j USING (rang)
            WHERE p.rang_avant IS NOT NULL AND p.rang - p.rang_avant - 1 >= {delai}
            UNION ALL
            SELECT p.jour, 'demenage', p.id_structure, NULL, j.precedent, p.departement, p.code_postal,
                   'adresse précédente : ' || p.adresse_avant, NULL
            FROM presences p JOIN jours j USING (rang)
            WHERE p.rang_avant = p.rang - 1 AND p.cle_adresse <> p.adresse_avant
            UNION ALL
            SELECT p.jour, 'contact_modifie', p.id_structure, NULL, j.precedent, p.departement, p.code_postal, '', NULL
            FROM presences p JOIN jours j USING (rang)
            WHERE p.rang_avant = p.rang - 1 AND p.cle_contact <> p.contact_avant
            UNION ALL
            SELECT d.jour, 'disparu', p.id_structure, NULL, p.jour, p.departement, p.code_postal,
                   'dernière présence le ' || strftime(p.jour, '%d/%m/%Y'), NULL
            FROM presences p JOIN jours d ON d.rang = p.rang + {delai}
            WHERE coalesce(p.rang_suivant, {max_rang} + 1) - p.rang - 1 >= {delai}
              AND NOT EXISTS (SELECT 1 FROM succession s WHERE s.id_ancien = p.id_structure AND s.rang_ancien = p.rang)
        ), dec AS (
            SELECT jour, rang, precedent, id_structure, departement, code_postal, unnest(rpps_decideurs) AS rpps FROM pres
        ), premier AS (
            SELECT rpps, min(rang) AS rang FROM (
                SELECT rang, unnest(rpps_praticiens) AS rpps FROM pres
                UNION ALL SELECT rang, rpps FROM dec) GROUP BY rpps
        )
        SELECT * FROM ev
        UNION ALL
        SELECT d.jour, 'praticien_nouveau', d.id_structure, d.rpps, d.precedent, d.departement, d.code_postal, '', NULL
        FROM dec d JOIN premier f ON f.rpps = d.rpps AND f.rang = d.rang
        WHERE d.rang > 1
        ORDER BY 1, 2, 3
    """)
    con.execute(f"""
        CREATE OR REPLACE TABLE structure AS
        SELECT d.* EXCLUDE (rang, precedent, cle_adresse, cle_contact, jour),
               f.first_seen, f.last_seen, f.nb_extractions,
               CASE WHEN f.dernier_rang = {max_rang} THEN 'présente'
                    WHEN r.remplacee_par IS NOT NULL THEN 'remplacée'
                    WHEN {max_rang} - f.dernier_rang >= {delai} THEN 'disparue'
                    ELSE 'absente' END AS statut,
               CASE WHEN f.dernier_rang < {max_rang} THEN r.remplacee_par END AS remplacee_par
        FROM (SELECT id_structure, min(jour) AS first_seen, max(jour) AS last_seen, count(*) AS nb_extractions,
                     max(rang) AS dernier_rang FROM pres GROUP BY 1) f
        JOIN pres d ON d.id_structure = f.id_structure AND d.rang = f.dernier_rang
        LEFT JOIN (SELECT id_ancien, rang_ancien, list(DISTINCT id_nouveau ORDER BY id_nouveau) AS remplacee_par
                   FROM succession GROUP BY 1, 2) r
               ON r.id_ancien = f.id_structure AND r.rang_ancien = f.dernier_rang
    """)
    con.execute("""
        CREATE OR REPLACE TABLE praticien_structure AS
        SELECT rpps, id_structure, min(jour) AS first_seen, max(jour) AS last_seen
        FROM (SELECT jour, id_structure, unnest(rpps_praticiens) AS rpps FROM pres) GROUP BY 1, 2
    """)
    con.execute("""
        CREATE OR REPLACE TABLE ids_vus AS
        SELECT 'structure' AS type, id_structure AS id, min(jour) AS first_seen FROM pres GROUP BY 2
        UNION ALL
        SELECT 'praticien', rpps, min(first_seen) FROM praticien_structure GROUP BY 2
    """)
    con.execute("""
        CREATE OR REPLACE TABLE snapshot AS
        SELECT jour, count(*) AS nb_structures FROM pres GROUP BY jour ORDER BY jour
    """)


def publier(progres=lambda _: None) -> dict:
    """Snapshots manquants, garde-fous, nouvelle version d'historique et pointeur ``COURANT``."""
    journal = mettre_a_jour_snapshots(progres)
    jours = {j: _snap_path(j) for j in sorted(journal["acceptes"]) if _snap_path(j).exists()}
    if not jours:
        raise RuntimeError("aucune extraction RPPS acceptée : rien à publier")
    progres(f"Différentiel sur {len(jours)} extraction(s)")
    con = duckdb.connect()
    construire(con, jours)
    nom = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = racine() / "versions" / nom
    dest.mkdir(parents=True, exist_ok=False)
    for t in TABLES:
        con.execute(f"COPY {t} TO '{dest / (t + '.parquet')}' (FORMAT parquet)")
    derniere = max(jours)
    alertes = [f"{j} bloquée : {m}" for j, m in sorted(journal["bloques"].items())]   # silence : etat_courant
    etat = {
        "version": nom,
        "publiee_le": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "extractions": list(jours), "premiere": min(jours), "derniere": derniere,
        "bloquees": journal["bloques"], "alertes": alertes,
        "structures_presentes": con.execute("SELECT count(*) FROM structure WHERE statut = 'présente'").fetchone()[0],
        "evenements": dict(con.execute("SELECT type, count(*) FROM evenement GROUP BY 1 ORDER BY 1").fetchall()),
        "delai_disparu": DELAI_DISPARU,
    }
    _ecrire_json(dest / "etat.json", etat)
    con.close()
    tmp = racine() / "COURANT.tmp"
    tmp.write_text(nom, encoding="utf-8")
    os.replace(tmp, racine() / "COURANT")                # publication atomique
    for vieille in sorted((racine() / "versions").iterdir())[:-VERSIONS_GARDEES]:
        shutil.rmtree(vieille, ignore_errors=True)
    log.info("Historique publié : %s (%s)", nom, etat["evenements"])
    return etat


# --- lecture (API) ---------------------------------------------------------------------------------

def courant() -> Path | None:
    p = racine() / "COURANT"
    if not p.exists():
        return None
    d = racine() / "versions" / p.read_text(encoding="utf-8").strip()
    return d if d.exists() else None


def successions(jusqu_au: str | None = None) -> list[tuple[str, str]] | None:
    """Paires (id_ancien, id_nouveau) **à la même adresse** de la version courante, reprises au plus tard le
    ``jusqu_au`` (AAAA-MM-JJ) ; None sans version publiée (ou publiée avant la v4.9). Une reprise à une
    autre adresse est un déménagement : la structure d'arrivée est un site nouveau."""
    d = courant()
    if not d or not (d / "succession.parquet").exists():
        return None
    con = duckdb.connect()
    try:
        filtre = f"AND jour_nouveau <= DATE '{jusqu_au}'" if jusqu_au else ""
        return con.execute(f"SELECT DISTINCT id_ancien, id_nouveau FROM read_parquet('{d / 'succession.parquet'}') "
                           f"WHERE meme_adresse {filtre}").fetchall()
    finally:
        con.close()


def alerte_silence(aujourd_hui: date | None = None) -> str | None:
    """Alerte si la dernière extraction RPPS **archivée** est trop ancienne (worker arrêté, échecs répétés
    ou ANS silencieuse). Calculée à la lecture : une alerte figée à la publication ne verrait jamais un
    worker arrêté. Une publication non archivée est perdue (data.gouv.fr ne garde pas les versions)."""
    snaps = rpps.snapshots()
    if not snaps:
        return None
    derniere = snaps[-1].name
    age = ((aujourd_hui or date.today()) - date.fromisoformat(derniere)).days
    if age < SEUIL_SILENCE_JOURS:
        return None
    return (f"aucune nouvelle extraction RPPS archivée depuis {age} jours (dernière : {derniere}) : "
            "vérifier que le worker tourne et la page data.gouv.fr du RPPS")


def etat_courant(aujourd_hui: date | None = None) -> dict | None:
    d = courant()
    etat = _lire_json(d / "etat.json", None) if d else None
    if etat is None:
        return None
    # les versions publiées avant le calcul à la lecture ont pu figer une alerte de silence
    etat["alertes"] = [a for a in etat.get("alertes", []) if not a.startswith("aucune nouvelle extraction")]
    if a := alerte_silence(aujourd_hui):
        etat["alertes"].append(a)
    return etat


def evenements(*, types: list[str] | None = None, du: date | None = None, au: date | None = None,
               departements: list[str] | None = None, limite: int | None = 500) -> list[dict]:
    """Événements de la version courante, les plus récents d'abord (``limite`` None : tous)."""
    d = courant()
    if not d:
        return []
    where, params = [], []
    if types:
        where.append(f"type IN ({', '.join('?' * len(types))})")
        params += types
    if du:
        where.append("jour >= ?")
        params.append(du)
    if au:
        where.append("jour <= ?")
        params.append(au)
    if departements:
        where.append(f"departement IN ({', '.join('?' * len(departements))})")
        params += departements
    sql = (f"SELECT e.*, s.raison_sociale, s.enseigne, s.commune, s.type_structure, s.adresse, "
           f"s.telephone_rpps, s.statut AS statut_structure "
           f"FROM read_parquet('{d / 'evenement.parquet'}') e "
           f"LEFT JOIN read_parquet('{d / 'structure.parquet'}') s USING (id_structure) "
           + ("WHERE " + " AND ".join(f"e.{w}" for w in where) if where else "")
           + " ORDER BY jour DESC, type, id_structure" + (f" LIMIT {int(limite)}" if limite else ""))
    con = duckdb.connect()
    try:
        cur = con.execute(sql, params)
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()


# --- export XLSX (vérification à la main) -----------------------------------------------------------

LIBELLES = {"apparu": "Nouveau cabinet", "succession": "Succession", "praticien_nouveau": "Nouveau praticien",
            "demenage": "Déménagement", "contact_modifie": "Contact modifié", "disparu": "Disparu",
            "reapparu": "Réapparu"}
COLONNES_EXPORT = [
    ("entre_le", "jour_precedent"), ("et_le", "jour"), ("evenement", "type"), ("type_evenement", "type"),
    ("id_structure", "id_structure"), ("raison_sociale", "raison_sociale"), ("enseigne", "enseigne"),
    ("type_structure", "type_structure"), ("adresse", "adresse"), ("code_postal", "code_postal"),
    ("commune", "commune"), ("departement", "departement"), ("telephone_rpps", "telephone_rpps"),
    ("statut_structure", "statut_structure"), ("rpps", "rpps"), ("id_precedent", "id_precedent"),
    ("detail", "detail"),
]


def exporter(*, types: list[str] | None = None, du: date | None = None, au: date | None = None,
             departements: list[str] | None = None, path: Path | None = None) -> Path:
    """Classeur XLSX des événements filtrés (tous, sans limite) avec une feuille « Lisez-moi ».
    Adresse, téléphone RPPS et statut sont ceux de la dernière présence de la structure."""
    from openpyxl import Workbook

    from .export import add_cover_sheet, add_table_sheet, date_courte

    lignes = evenements(types=types, du=du, au=au, departements=departements, limite=None)
    etat = etat_courant() or {}
    path = path or DATA_DIR / "out" / "historique" / f"historique-evenements-{date.today().isoformat()}.xlsx"
    path.parent.mkdir(parents=True, exist_ok=True)
    filtres = "; ".join(x for x in (
        "événements : " + ", ".join(LIBELLES.get(t, t) for t in types) if types else "",
        "départements : " + ", ".join(departements) if departements else "",
        f"du {date_courte(du.isoformat())}" if du else "", f"au {date_courte(au.isoformat())}" if au else "",
    ) if x) or "aucun (tous les événements)"
    wb = Workbook()
    add_cover_sheet(wb, "Lisez-moi", [
        ("Historique RPPS", "Événements détectés en comparant les extractions RPPS archivées ; usage interne."),
        ("Version", etat.get("version", "aucune version publiée")),
        ("Extractions", f"{len(etat.get('extractions', []))}, du {date_courte(etat['premiere'])} au "
                        f"{date_courte(etat['derniere'])}" if etat.get("premiere") else "aucune"),
        ("Filtres", filtres),
        ("Lignes", str(len(lignes))),
        ("entre_le / et_le", "Les deux extractions acceptées qui encadrent l'événement (l'ANS ne publie pas "
                             "tous les jours)."),
        ("Disparu", f"Absente de {etat.get('delai_disparu', DELAI_DISPARU)} extractions consécutives, sans "
                    "structure qui la reprenne."),
        ("Succession", "La structure reprend « id_precedent » (même praticien) : changement d'identifiant "
                       "RPPS, scission ou rattachement à la même adresse. Un déménagement s'y ajoute si "
                       "l'adresse change."),
        ("adresse, telephone_rpps, statut_structure", "Dernière présence connue de la structure dans "
                                                      "l'archive (présente, absente, disparue, remplacée)."),
        ("Source", "RPPS – Annuaire Santé (ANS), extractions archivées."),
    ])
    rows = []
    for e in lignes:
        r = [e.get(cle) for _, cle in COLONNES_EXPORT]
        r[2] = LIBELLES.get(r[2], r[2])
        rows.append([v.isoformat() if isinstance(v, date) else v for v in r])
    add_table_sheet(wb, "Événements", [c for c, _ in COLONNES_EXPORT], rows,
                    widths={"raison_sociale": 36, "adresse": 36, "detail": 60, "evenement": 18})
    wb.save(path)
    return path
