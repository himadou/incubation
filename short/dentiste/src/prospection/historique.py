"""Historique quotidien et différentiel complet (dossier §3.5–3.6 ; plan v5, L2).

Deux étages, écrits par le worker seulement :

1. **Snapshots quotidiens** : chaque extraction RPPS archivée est réduite au périmètre (une ligne par
   structure) dans ``data/historique/snapshots/<jour>/structures.parquet``, plus les praticiens qui ont
   une ligne d'activité **sans structure**, libérale ou vide (``sans-structure.parquet`` : rpps, nombre
   de lignes ; l'ANS vide parfois toute la ligne, mode d'exercice compris, avant de la rendre libérale
   sans structure : cas réels CABINET DU DR MANO, Rennes, et SELARL CABINET BENODENTAIRE, 20 -> 22/11).
   Les snapshots d'un format antérieur sont refaits depuis le brut archivé. C'est la partie coûteuse
   (lecture du brut) : elle n'est faite qu'une fois par extraction. Avant d'accepter un jour, les
   **garde-fous** le contrôlent ; un jour bloqué est écarté (il ne compte pas comme une absence).
2. **Version d'historique** : à partir de tous les snapshots acceptés, les tables ``structure``,
   ``praticien_structure``, ``evenement``, ``ids_vus`` et ``snapshot`` sont recalculées en entier
   (quelques secondes : idempotent, sans état intermédiaire à réparer), écrites dans
   ``versions/<horodatage>/`` puis **publiées** en remplaçant atomiquement le pointeur ``COURANT``.
   L'API lit toujours la version courante ; les 3 dernières versions sont gardées.

Événements (encadrés par deux extractions : ``jour_precedent`` → ``jour``) :

- ``apparu`` (« Nouveau cabinet ») : structure jamais vue dans l'archive (hors première extraction, qui
  est le stock) où un décideur devient décideur libéral à une adresse où il ne l'était pas (dossier
  v4.11 ; ``detail`` : première installation, collaborateur ou salarié devenu décideur, nouveau site) ;
- ``rattachee`` (v4.11) : structure jamais vue dont un décideur était inscrit en libéral **sans
  structure** à l'extraction précédente (cette ligne a disparu) : activité existante rattachée par
  l'ANS, inverse de ``detachee`` (cas réels du 20 au 25/11/2026 : SELAS DRS COMPAGNONE ET DURET, société
  de 2009 ; 29 des 45 « apparu » d'alors) ;
- ``administratif`` (v4.11) : structure jamais vue dont un décideur était déjà décideur d'une autre
  structure à la même adresse (``id_precedent``) : société créée ou nouvel identifiant (SELARL DU
  DOCTEUR MIKE MARANGONE). Ordre : rattachement, puis administratif, puis cabinet nouveau ;
- ``praticien_nouveau`` : décideur (titulaire ou associé libéral) jamais vu dans aucune ligne du RPPS
  auparavant (v4.11 : ni salarié, ni sans structure ; 84 -> 5 sur les extractions du 19 au 25/11/2026) :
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
- ``detachee`` (dossier v4.10) : la structure n'est plus dans le RPPS, mais un de ses décideurs y garde
  une ligne d'activité libérale **sans structure** (identifiant, adresse et SIRET vides ; ou ligne
  entièrement vide, étape intermédiaire), apparue à sa place : l'ANS a retiré la structure, le cabinet exerce toujours (cas réels : SELARL MAUD COTRET, Reims ;
  SELARL DOCTEUR AMELIE REIBEL DOMERGUE, Paris 16e ; présents sur l'annuaire santé Ameli). « Sans
  structure » se compare à la dernière présence : le praticien a, à chaque extraction depuis, plus de
  lignes libérales sans structure qu'il n'en avait alors. Événement émis quand ``DELAI_DISPARU``
  extractions sont passées (à la place de ``disparu``), statut ``détachée`` dès la première absence ;
  la structure reste livrée avec son adresse de dernière présence (``perimetre.prepare``). Si le
  décideur est rattaché à une nouvelle structure, c'est une ``succession`` quelle que soit la durée
  (cas réel : Cabinet du Dr CHABBERT -> SELAS DR CHABBERT, Saint-Bauzille-de-Putois, 19 -> 25/11/2026) ;
- ``disparu`` : absente de ``DELAI_DISPARU`` extractions consécutives (une absence plus courte est
  traitée comme un aléa de publication), sans succession ni détachement en cours ; après un
  détachement sans rattachement, à la première extraction où le décideur n'est plus sans structure.
  ``detail`` dit ce que deviennent ses décideurs (ses praticiens s'il n'en a pas) à cette extraction,
  d'après toutes leurs lignes de dentiste : toujours libéral ailleurs, salarié seulement, ou plus
  aucune activité au RPPS (cas réels du 20/11/2026 : CABINET DU DR BITTON, Saint-Maurice, un des deux
  sites du praticien ; CABINET DU DR TRUJILLO, Digne, le praticien ne reste que salarié en centre) ;
- ``reapparu`` : présente à nouveau après avoir été déclarée disparue (``ids_vus`` : un retour n'est
  jamais présenté comme une apparition).
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

import duckdb

from . import DATA_DIR, categories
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
TYPES_EVENEMENT = ("arrivee", "apparu", "rattachee", "administratif", "succession", "praticien_nouveau", "demenage",
                   "contact_modifie", "detachee",
                   "disparu", "reapparu")
TABLES = ("snapshot", "structure", "praticien_structure", "evenement", "ids_vus", "succession",
          "adresse_avant", "lien_evenement", "arrivee")
SANS_STRUCTURE = "sans-structure.parquet"   # absent : snapshot d'avant la v4.10, à refaire
ACTIVITES = "activites.parquet"             # toutes les lignes de dentistes ; absent : snapshot à refaire
FICHIERS_JOUR = (SANS_STRUCTURE, ACTIVITES)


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

def extraire_jour(snapshot_dir: Path) -> tuple[Path, dict[str, Path], int]:
    """Périmètre d'une extraction brute -> parquets temporaires (non publiés) ;
    (structures, {fichier du jour: parquet}, nb structures). Toutes les colonnes du périmètre sont
    gardées : une structure détachée est livrée telle qu'à sa dernière présence. ``activites.parquet``
    garde chaque ligne de dentiste (tous modes et secteurs) : ce que devient le praticien d'une
    structure disparue."""
    from .qualify import MODE_LIBERAL, build_perimetre, load_activites

    con = duckdb.connect()
    load_activites(con, snapshot_dir)          # lève une erreur si une colonne attendue manque
    build_perimetre(con)
    con.register("_d", rpps.dentistes(con, snapshot_dir / "personne-activite.txt.gz"))
    tmp = racine() / "snapshots" / f".{snapshot_dir.name}.tmp.parquet"
    tmp_sans = tmp.with_suffix(".sans.parquet")
    tmp_act = tmp.with_suffix(".act.parquet")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY (SELECT * FROM structures ORDER BY id_structure) TO '{tmp}' (FORMAT parquet)")
    con.execute(f"""
        COPY (SELECT rpps, count(*) AS n FROM _d
              WHERE coalesce(code_mode_exercice, '') IN ('{MODE_LIBERAL}', '') AND coalesce(id_structure, '') = ''
              GROUP BY rpps ORDER BY rpps) TO '{tmp_sans}' (FORMAT parquet)
    """)
    con.execute(f"""
        COPY (SELECT DISTINCT rpps, nullif(trim(concat_ws(' ', prenom, nom)), '') AS nom,
                     nullif(code_mode_exercice, '') AS mode, nullif(code_secteur, '') AS secteur,
                     nullif(id_structure, '') AS id_structure,
                     coalesce(nullif(raison_sociale, ''), nullif(enseigne, '')) AS raison_sociale,
                     nullif(trim(concat_ws(' ', nullif(num_voie, ''), nullif(indice_voie, ''), nullif(type_voie, ''),
                                           nullif(voie, ''))), '') AS adresse,
                     nullif(code_postal, '') AS code_postal, nullif(commune, '') AS commune
              FROM _d ORDER BY rpps) TO '{tmp_act}' (FORMAT parquet)
    """)
    n = con.execute("SELECT count(*) FROM structures").fetchone()[0]
    con.close()
    return tmp, {SANS_STRUCTURE: tmp_sans, ACTIVITES: tmp_act}, n


def _installer(jour: str, tmp: Path, annexes: dict[str, Path]) -> None:
    dest = _snap_path(jour)
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.replace(tmp, dest)
    for nom, chemin in annexes.items():
        os.replace(chemin, dest.parent / nom)


def _a_refaire(jour: str) -> bool:
    return any(not (_snap_path(jour).parent / f).exists() for f in FICHIERS_JOUR)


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
        if jour in journal["acceptes"] and _a_refaire(jour):
            progres(f"Extraction RPPS du {jour} (format à jour)")     # jour déjà accepté : refait, pas recontrôlé
            try:
                tmp, annexes, _ = extraire_jour(snap)
            except Exception as exc:
                log.error("Historique : %s non refait (%s : %s)", jour, type(exc).__name__, exc)
                continue
            _installer(jour, tmp, annexes)
            continue
        if jour in journal["acceptes"] or jour in journal["bloques"]:
            continue
        progres(f"Extraction RPPS du {jour}")
        precedents = [j for j in sorted(journal["acceptes"]) if j < jour]
        n_prec = journal["acceptes"][precedents[-1]] if precedents else None
        try:
            tmp, annexes, n = extraire_jour(snap)
        except Exception as exc:
            journal["bloques"][jour] = f"lecture impossible : {type(exc).__name__} : {exc}"
            log.error("Historique : %s bloqué (%s)", jour, journal["bloques"][jour])
            continue
        motif = controler(n, n_prec)
        if motif:
            for f in (tmp, *annexes.values()):
                f.unlink(missing_ok=True)
            journal["bloques"][jour] = motif
            log.error("Historique : %s bloqué (%s)", jour, motif)
            continue
        _installer(jour, tmp, annexes)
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
    """Crée les tables ``TABLES`` dans ``con`` à partir des snapshots {jour: parquet} acceptés
    (``sans-structure.parquet`` à côté de chacun ; absent : aucun praticien sans structure ce jour-là ;
    ``activites.parquet`` : absent, le devenir des praticiens d'une structure disparue n'est pas décrit)."""
    if not jours:
        raise ValueError("aucun snapshot accepté")
    union = " UNION ALL BY NAME ".join(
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
    sans = [f"SELECT DATE '{j}' AS jour, rpps, n FROM read_parquet('{p.parent / SANS_STRUCTURE}')"
            for j, p in sorted(jours.items()) if (p.parent / SANS_STRUCTURE).exists()]
    con.execute("CREATE OR REPLACE TABLE sans (rang BIGINT, rpps VARCHAR, n BIGINT)")
    if sans:
        con.execute(f"INSERT INTO sans SELECT j.rang, s.rpps, s.n FROM ({' UNION ALL '.join(sans)}) s JOIN jours j USING (jour)")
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
    # détachement : après une dernière présence (id_structure, rang), nombre d'extractions consécutives
    # (jusqu'au retour éventuel de la structure) où un de ses décideurs a plus de lignes libérales sans
    # structure qu'à la dernière présence ; ``rpps`` = ce décideur (le plus long détachement)
    # Les décideurs de chaque dernière présence sont d'abord matérialisés : joindre directement le résultat
    # d'un unnest() déclenche une erreur interne de DuckDB 2.0.0 (« dict-surviving join … build pipeline is
    # not single-source ») à partir de 9 extractions (30/11/2026). Même résultat, plan plus simple.
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE detachement_decideurs AS
        WITH fin AS (
            SELECT id_structure, rang, coalesce(rang_suivant, {max_rang} + 1) AS retour FROM presences
            WHERE rang < {max_rang} AND (rang_suivant IS NULL OR rang_suivant > rang + 1)
        )
        SELECT f.*, unnest(p.rpps_decideurs) AS rpps FROM fin f JOIN pres p USING (id_structure, rang)
    """)
    con.execute("""
        CREATE OR REPLACE TABLE detachement AS
        WITH base AS (
            SELECT d.*, coalesce(s.n, 0) AS n0 FROM detachement_decideurs d
            LEFT JOIN sans s ON s.rpps = d.rpps AND s.rang = d.rang
        ), suite AS (
            SELECT b.id_structure, b.rang, b.rpps, j.rang AS k, coalesce(s.n, 0) > b.n0 AS detache
            FROM base b JOIN jours j ON j.rang > b.rang AND j.rang < b.retour
            LEFT JOIN sans s ON s.rpps = b.rpps AND s.rang = j.rang
        ), par_decideur AS (
            SELECT id_structure, rang, rpps, coalesce(min(k) FILTER (WHERE NOT detache), max(k) + 1) AS fin_k
            FROM suite GROUP BY id_structure, rang, rpps
        )
        SELECT id_structure, rang, max(fin_k - rang - 1) AS duree, first(rpps ORDER BY fin_k DESC, rpps) AS rpps
        FROM par_decideur GROUP BY id_structure, rang HAVING max(fin_k - rang - 1) > 0
    """)
    # devenir : pour une structure absente après sa dernière présence (id_structure, rang), ce que sont
    # ses décideurs (ses praticiens si elle n'en a pas) à chaque extraction k qui suit, d'après toutes
    # leurs lignes de dentiste (``activites.parquet``) ; repris dans le « detail » de « disparu »
    act = [f"SELECT DATE '{j}' AS jour, * FROM read_parquet('{p.parent / ACTIVITES}')"
           for j, p in sorted(jours.items()) if (p.parent / ACTIVITES).exists()]
    con.execute("""CREATE OR REPLACE TABLE act (rang BIGINT, rpps VARCHAR, nom VARCHAR, mode VARCHAR, secteur VARCHAR,
                   id_structure VARCHAR, raison_sociale VARCHAR, adresse VARCHAR, code_postal VARCHAR, commune VARCHAR)""")
    if act:
        con.execute(f"""INSERT INTO act SELECT j.rang, a.rpps, a.nom, a.mode, a.secteur, a.id_structure, a.raison_sociale,
                        a.adresse, a.code_postal, a.commune FROM ({' UNION ALL BY NAME '.join(act)}) a JOIN jours j USING (jour)""")
    con.execute(f"""
        CREATE OR REPLACE TABLE devenir AS
        WITH fin AS (
            SELECT id_structure, rang FROM presences
            WHERE rang < {max_rang} AND (rang_suivant IS NULL OR rang_suivant > rang + 1)
        ), qui AS (
            SELECT f.id_structure, f.rang,
                   unnest(CASE WHEN len(p.rpps_decideurs) > 0 THEN p.rpps_decideurs ELSE p.rpps_praticiens END) AS rpps
            FROM fin f JOIN pres p USING (id_structure, rang)
        ), noms AS (
            SELECT rpps, first(nom ORDER BY rang DESC, nom) AS nom FROM act WHERE nom IS NOT NULL GROUP BY rpps
        ), lieu AS (
            SELECT *, concat_ws(', ', coalesce(raison_sociale, 'structure ' || id_structure), adresse,
                                nullif(concat_ws(' ', code_postal, commune), '')) AS libelle FROM act
        ), par_rpps AS (
            SELECT q.id_structure, q.rang, k.rang AS k, q.rpps,
                   count(l.rpps) AS n,
                   string_agg(DISTINCT l.libelle, ' | ') FILTER (WHERE l.mode = 'L' AND l.id_structure IS NOT NULL) AS liberal,
                   string_agg(DISTINCT l.libelle, ' | ') FILTER (WHERE l.mode = 'S' AND l.id_structure IS NOT NULL) AS salarie,
                   string_agg(DISTINCT l.libelle, ' | ')
                       FILTER (WHERE coalesce(l.mode, '') NOT IN ('L', 'S') AND l.id_structure IS NOT NULL) AS autre
            FROM qui q JOIN (SELECT DISTINCT rang FROM act) k ON k.rang > q.rang
            LEFT JOIN lieu l ON l.rpps = q.rpps AND l.rang = k.rang
            GROUP BY ALL
        )
        SELECT p.id_structure, p.rang, p.k,
               string_agg(coalesce(nm.nom, 'praticien') || ' (RPPS ' || p.rpps || ') : ' || CASE
                   WHEN p.n = 0 THEN 'plus aucune activité de chirurgien-dentiste au RPPS'
                   WHEN p.liberal IS NOT NULL THEN 'toujours libéral, ' || p.liberal
                        || coalesce(' ; salarié, ' || p.salarie, '')
                   WHEN p.salarie IS NOT NULL THEN 'désormais salarié seulement, ' || p.salarie
                   WHEN p.autre IS NOT NULL THEN 'autre mode d''exercice, ' || p.autre
                   ELSE 'inscrit sans structure d''exercice' END, ' ; ' ORDER BY p.rpps) AS texte
        FROM par_rpps p LEFT JOIN noms nm USING (rpps)
        GROUP BY ALL
    """)
    # succession : (ancienne structure, dernière présence) -> structure qui la reprend. Deux cas :
    # « nouvelle » (paraît dans les ``delai`` extractions qui suivent, ou à la fin d'un détachement : le
    # décideur sans structure est rattaché à une nouvelle structure) ou « fusion » (déjà présente, à la
    # même adresse, et présente à l'extraction qui suit la dernière présence de l'ancienne).
    meme = meme_adresse_sql('x', 'y')
    con.execute(f"""
        CREATE OR REPLACE TABLE succession AS
        WITH fin AS (
            SELECT id_structure, rang FROM presences
            WHERE rang < {max_rang} AND (rang_suivant IS NULL OR rang_suivant - rang - 1 >= {delai})
        ), x AS (
            SELECT p.*, greatest({delai}, coalesce(dt.duree, 0) + 1) AS fenetre, unnest(p.rpps_praticiens) AS rpps
            FROM pres p JOIN fin USING (id_structure, rang)
            LEFT JOIN detachement dt USING (id_structure, rang)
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
              AND ((y.rang_avant IS NULL AND y.rang > 1 AND y.rang > x.rang AND y.rang <= x.rang + x.fenetre)
                   OR (y.rang_avant = x.rang AND y.rang = x.rang + 1 AND {meme}))
        )
        SELECT DISTINCT * FROM paires
    """)
    # apparition (v4.11) : nature de chaque structure jamais vue (hors stock et successions), d'après ses
    # décideurs (ses praticiens si elle n'en a pas) à l'extraction précédente, dans cet ordre :
    # « rattachement » si une ligne libérale sans structure d'un décideur a disparu (structure existante
    # rattachée, inverse du détachement) ; « administratif » si un décideur l'était déjà d'une autre
    # structure à la même adresse (société créée, nouvel identifiant) ; sinon « nouveau » (cabinet
    # nouveau : première installation, collaborateur devenu titulaire, nouveau site)
    meme_d = meme_adresse_sql('o', 'd')
    con.execute(f"""
        CREATE OR REPLACE TABLE apparition AS
        WITH n AS (
            SELECT p.id_structure, p.rang, p.adresse, p.code_postal,
                   CASE WHEN len(coalesce(p.rpps_decideurs, [])) > 0 THEN p.rpps_decideurs ELSE p.rpps_praticiens END AS qui
            FROM pres p JOIN presences q USING (id_structure, rang)
            WHERE q.rang_avant IS NULL AND p.rang > 1
              AND NOT EXISTS (SELECT 1 FROM succession s WHERE s.id_nouveau = p.id_structure AND s.rang_nouveau = p.rang)
        ), d AS (
            SELECT n.* EXCLUDE (qui), unnest(n.qui) AS rpps FROM n
        ), o AS (
            SELECT rang, id_structure, adresse, code_postal, rpps_decideurs, rpps_praticiens,
                   concat_ws(', ', coalesce(raison_sociale, id_structure), adresse, code_postal) AS libelle
            FROM pres
        ), r AS (
            SELECT d.id_structure, d.rang, d.rpps,
                   coalesce(s0.n, 0) > coalesce(s1.n, 0) AS rattache,
                   (SELECT min(o.id_structure) FROM o WHERE o.rang = d.rang - 1 AND o.id_structure <> d.id_structure
                      AND list_contains(o.rpps_decideurs, d.rpps) AND {meme_d}) AS meme_site,
                   (SELECT min(o.libelle) FROM o WHERE o.rang = d.rang - 1 AND o.id_structure <> d.id_structure
                      AND list_contains(o.rpps_decideurs, d.rpps)) AS decideur_ailleurs,
                   (SELECT arg_min(o.id_structure, o.libelle) FROM o WHERE o.rang = d.rang - 1
                      AND o.id_structure <> d.id_structure AND list_contains(o.rpps_decideurs, d.rpps)) AS id_ailleurs,
                   (SELECT min(o.libelle) FROM o WHERE o.rang = d.rang - 1 AND list_contains(o.rpps_praticiens, d.rpps)
                      AND NOT list_contains(coalesce(o.rpps_decideurs, []), d.rpps)) AS collaborateur,
                   (SELECT arg_min(o.id_structure, o.libelle) FROM o WHERE o.rang = d.rang - 1
                      AND list_contains(o.rpps_praticiens, d.rpps)
                      AND NOT list_contains(coalesce(o.rpps_decideurs, []), d.rpps)) AS id_collaborateur,
                   EXISTS (SELECT 1 FROM act a WHERE a.rang = d.rang - 1) AS act_connue,
                   EXISTS (SELECT 1 FROM act a WHERE a.rang = d.rang - 1 AND a.rpps = d.rpps) AS au_rpps
            FROM d LEFT JOIN sans s0 ON s0.rpps = d.rpps AND s0.rang = d.rang - 1
            LEFT JOIN sans s1 ON s1.rpps = d.rpps AND s1.rang = d.rang
        ), parcours AS (
            SELECT *, CASE
                WHEN decideur_ailleurs IS NOT NULL THEN 'nouveau site : ' || rpps || ' déjà décideur de ' || decideur_ailleurs
                WHEN collaborateur IS NOT NULL THEN 'collaborateur ou salarié devenu décideur : ' || rpps
                     || ' exerçait à ' || collaborateur
                WHEN act_connue AND NOT au_rpps THEN 'première installation : ' || rpps || ' absent du RPPS à l''extraction précédente'
                WHEN act_connue THEN 'première structure libérale : ' || rpps
                     || ' n''était décideur ni collaborateur d''aucune structure du périmètre'
                ELSE '' END AS texte,
                   -- structure d'origine du parcours cité dans le texte (v4.13, sous-types : deuxième site ou
                   -- déménagement, reprise ou passage au statut de titulaire)
                   CASE WHEN decideur_ailleurs IS NOT NULL THEN id_ailleurs
                        WHEN collaborateur IS NOT NULL THEN id_collaborateur END AS id_origine
            FROM r
        )
        SELECT id_structure, rang,
               CASE WHEN bool_or(rattache) THEN 'rattachement'
                    WHEN bool_or(meme_site IS NOT NULL) THEN 'administratif' ELSE 'nouveau' END AS nature,
               CASE WHEN bool_or(rattache) THEN min(rpps) FILTER (WHERE rattache) END AS rpps,
               CASE WHEN bool_or(rattache) THEN NULL
                    WHEN bool_or(meme_site IS NOT NULL) THEN min(meme_site)
                    ELSE arg_min(id_origine, rpps) FILTER (WHERE id_origine IS NOT NULL) END AS id_precedent,
               CASE WHEN bool_or(rattache)
                      THEN 'le décideur ' || min(rpps) FILTER (WHERE rattache) || ' était inscrit en libéral sans structure '
                           || 'à l''extraction précédente : activité existante rattachée à une structure par l''ANS'
                    WHEN bool_or(meme_site IS NOT NULL)
                      THEN 'même décideur et même adresse que ' || min(meme_site)
                           || ' : changement administratif (société créée, nouvel identifiant)'
                    ELSE string_agg(nullif(texte, ''), ' ; ' ORDER BY rpps) END AS detail
        FROM parcours GROUP BY id_structure, rang
    """)
    # absence de « delai » extractions ou plus après une présence : disparu au delai-ième jour d'absence,
    # sauf si une structure nouvelle lui succède
    con.execute(f"""
        CREATE OR REPLACE TABLE evenement AS
        WITH ev AS (
            SELECT p.jour, CASE a.nature WHEN 'nouveau' THEN 'apparu' WHEN 'rattachement' THEN 'rattachee'
                                ELSE 'administratif' END AS type,
                   p.id_structure, a.rpps::VARCHAR AS rpps, j.precedent AS jour_precedent,
                   p.departement, p.code_postal, coalesce(a.detail, '') AS detail, a.id_precedent::VARCHAR AS id_precedent
            FROM presences p JOIN jours j USING (rang) JOIN apparition a USING (id_structure, rang)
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
            LEFT JOIN detachement dt ON dt.id_structure = p.id_structure AND dt.rang = p.rang_avant
            WHERE p.rang_avant IS NOT NULL
              AND p.rang - p.rang_avant - 1 >= greatest({delai}, coalesce(dt.duree, 0) + 1)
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
            SELECT d.jour, 'detachee', p.id_structure, dt.rpps, p.jour, p.departement, p.code_postal,
                   'dernière présence le ' || strftime(p.jour, '%d/%m/%Y') || ' ; le décideur ' || dt.rpps
                   || ' garde une activité libérale sans structure dans le RPPS', NULL
            FROM presences p JOIN detachement dt USING (id_structure, rang)
            JOIN jours d ON d.rang = p.rang + {delai}
            WHERE dt.duree >= {delai}
              AND NOT EXISTS (SELECT 1 FROM succession s WHERE s.id_ancien = p.id_structure AND s.rang_ancien = p.rang
                              AND s.rang_nouveau <= p.rang + {delai})
            UNION ALL
            SELECT d.jour, 'disparu', p.id_structure, NULL, p.jour, p.departement, p.code_postal,
                   'dernière présence le ' || strftime(p.jour, '%d/%m/%Y')
                   || CASE WHEN dt.duree > 0 THEN ' ; activité libérale sans structure du décideur ' || dt.rpps
                           || ' terminée' ELSE '' END || coalesce('. Devenir : ' || dv.texte, ''), NULL
            FROM presences p LEFT JOIN detachement dt USING (id_structure, rang)
            JOIN jours d ON d.rang = p.rang + greatest({delai}, coalesce(dt.duree, 0) + 1)
            LEFT JOIN devenir dv ON dv.id_structure = p.id_structure AND dv.rang = p.rang AND dv.k = d.rang
            WHERE coalesce(p.rang_suivant, {max_rang} + 1) - p.rang - 1 >= greatest({delai}, coalesce(dt.duree, 0) + 1)
              AND NOT EXISTS (SELECT 1 FROM succession s WHERE s.id_ancien = p.id_structure AND s.rang_ancien = p.rang)
        ), dec AS (
            SELECT jour, rang, precedent, id_structure, departement, code_postal, unnest(rpps_decideurs) AS rpps FROM pres
        ), premier AS (
            SELECT rpps, min(rang) AS rang FROM (
                SELECT rang, unnest(rpps_praticiens) AS rpps FROM pres
                UNION ALL SELECT rang, rpps FROM dec
                UNION ALL SELECT rang, rpps FROM act          -- toute ligne RPPS (v4.11) : salarié, sans structure…
                UNION ALL SELECT rang, rpps FROM sans) GROUP BY rpps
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
                    WHEN f.dernier_rang + dt.duree = {max_rang} THEN 'détachée'
                    WHEN {max_rang} - f.dernier_rang >= {delai} THEN 'disparue'
                    ELSE 'absente' END AS statut,
               CASE WHEN f.dernier_rang < {max_rang} THEN r.remplacee_par END AS remplacee_par,
               CASE WHEN f.dernier_rang < {max_rang} AND f.dernier_rang + dt.duree = {max_rang}
                    THEN dt.rpps END AS rpps_detache
        FROM (SELECT id_structure, min(jour) AS first_seen, max(jour) AS last_seen, count(*) AS nb_extractions,
                     max(rang) AS dernier_rang FROM pres GROUP BY 1) f
        JOIN pres d ON d.id_structure = f.id_structure AND d.rang = f.dernier_rang
        LEFT JOIN detachement dt ON dt.id_structure = f.id_structure AND dt.rang = f.dernier_rang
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
    # v4.13 (K3) : arrivée d'un praticien dans une structure présente à l'extraction précédente, où il n'était pas ;
    # hors structures qui en reprennent une autre ce jour-là (succession, fusion) et hors décideurs absents du RPPS
    # (déjà « praticien_nouveau »). Toutes les arrivées sont gardées avec leur origine ; le filtre est appliqué à la
    # lecture (``_ARRIVEE_RETENUE``), pour être recalibré sans reconstruction.
    meme_x = meme_adresse_sql('o', 'n')
    centre = ("p.est_centre" if "est_centre" in {c[0] for c in con.execute("DESCRIBE pres").fetchall()}
              else "NULL::BOOLEAN AS est_centre")              # snapshots anciens ou fictifs
    con.execute(f"""
        CREATE OR REPLACE TABLE arrivee AS
        WITH n AS (
            SELECT p.jour, p.rang, p.precedent, p.id_structure, p.departement, p.code_postal, p.adresse, {centre},
                   p.rpps_decideurs, unnest(p.rpps_praticiens) AS rpps
            FROM pres p JOIN pres a ON a.id_structure = p.id_structure AND a.rang = p.rang - 1
            WHERE NOT EXISTS (SELECT 1 FROM succession s WHERE s.id_nouveau = p.id_structure AND s.rang_nouveau = p.rang)
        ), x AS (
            SELECT n.*, list_contains(coalesce(n.rpps_decideurs, []), n.rpps) AS decideur,
                   (SELECT string_agg(DISTINCT a.mode, '') FROM act a
                     WHERE a.rang = n.rang AND a.rpps = n.rpps AND a.id_structure = n.id_structure) AS mode,
                   (SELECT min(o.id_structure) FROM pres o WHERE o.rang = n.rang - 1 AND list_contains(o.rpps_praticiens, n.rpps)
                      AND {meme_x}) AS id_meme_adresse,
                   (SELECT arg_min(o.id_structure, o.id_structure) FROM pres o WHERE o.rang = n.rang - 1
                      AND list_contains(o.rpps_praticiens, n.rpps)) AS id_origine,
                   EXISTS (SELECT 1 FROM sans s WHERE s.rang = n.rang - 1 AND s.rpps = n.rpps) AS sans_structure,
                   EXISTS (SELECT 1 FROM act a WHERE a.rang = n.rang - 1) AS act_connue,
                   EXISTS (SELECT 1 FROM act a WHERE a.rang = n.rang - 1 AND a.rpps = n.rpps) AS au_rpps,
                   EXISTS (SELECT 1 FROM pres o WHERE o.rang = n.rang AND o.id_structure <> n.id_structure
                           AND list_contains(o.rpps_praticiens, n.rpps)
                           AND EXISTS (SELECT 1 FROM pres v WHERE v.rang = n.rang - 1 AND v.id_structure = o.id_structure
                                       AND list_contains(v.rpps_praticiens, n.rpps))) AS reste_ailleurs
            FROM n
            WHERE NOT EXISTS (SELECT 1 FROM pres a WHERE a.id_structure = n.id_structure AND a.rang = n.rang - 1
                              AND list_contains(a.rpps_praticiens, n.rpps))
        )
        SELECT jour, rang, precedent, id_structure, departement, code_postal, rpps, decideur, mode, est_centre,
               reste_ailleurs, id_origine,
               CASE WHEN id_meme_adresse IS NOT NULL THEN 'meme_adresse' WHEN id_origine IS NOT NULL THEN 'autre_adresse'
                    WHEN sans_structure THEN 'sans_structure' WHEN NOT act_connue THEN 'inconnue'
                    WHEN au_rpps THEN 'autre_activite' ELSE 'nouveau_rpps' END AS origine
        FROM x
        WHERE NOT (decideur AND act_connue AND NOT au_rpps AND NOT sans_structure AND id_origine IS NULL)
    """)
    con.execute("""
        INSERT INTO evenement
        SELECT a.jour, 'arrivee', a.id_structure, a.rpps, a.precedent, a.departement, a.code_postal,
               'arrivée de ' || a.rpps || ' (' || CASE WHEN a.decideur THEN 'décideur' ELSE 'collaborateur ou salarié' END
               || coalesce(', mode ' || a.mode, '') || ') ; ' || CASE a.origine
                   WHEN 'meme_adresse' THEN 'était dans une autre structure à la même adresse (' || a.id_origine || ')'
                   WHEN 'autre_adresse' THEN 'venait de ' || a.id_origine
                        || CASE WHEN a.reste_ailleurs THEN ', où il reste (second lieu)' ELSE '' END
                   WHEN 'sans_structure' THEN 'était inscrit en libéral sans structure'
                   WHEN 'autre_activite' THEN 'avait une autre activité RPPS hors périmètre (salarié, hôpital…)'
                   WHEN 'nouveau_rpps' THEN 'absent du RPPS à l''extraction précédente'
                   ELSE 'origine inconnue (activités non archivées ce jour-là)' END,
               a.id_origine
        FROM arrivee a
    """)
    # v4.13 (plan de classification, K2.1) : adresse déjà occupée. Pour chaque « Nouveau cabinet », les autres
    # structures présentes à l'extraction précédente à la même adresse (même code postal et même numéro), hors
    # celles d'un de ses décideurs (déjà « administratif »). « Aucun dentiste » ne vaut que pour notre archive.
    meme_n = meme_adresse_sql('o', 'n')
    con.execute(f"""
        CREATE OR REPLACE TABLE adresse_avant AS
        SELECT e.id_structure, e.jour,
               count(DISTINCT o.id_structure) AS nb_structures_adresse_avant,
               count(DISTINCT pr.rpps) AS nb_praticiens_adresse_avant
        FROM evenement e JOIN jours j ON j.jour = e.jour
        JOIN pres n ON n.id_structure = e.id_structure AND n.rang = j.rang
        LEFT JOIN pres o ON o.rang = j.rang - 1 AND o.id_structure <> n.id_structure AND {meme_n}
             AND NOT list_has_any(coalesce(o.rpps_decideurs, []), coalesce(n.rpps_decideurs, []))
        LEFT JOIN (SELECT rang, id_structure, unnest(rpps_praticiens) AS rpps FROM pres) pr
             ON pr.rang = o.rang AND pr.id_structure = o.id_structure
        WHERE e.type = 'apparu'
        GROUP BY 1, 2
    """)
    # K2.2 : un même événement sur le terrain. Une arrivée (« Nouveau cabinet ») et un départ (« Disparu ») à la
    # même adresse, l'arrivée entre {delai} extractions avant la dernière présence du partant
    # et {delai} + 1 après. Un départ lié à plusieurs arrivées garde la première (identifiant le plus petit) ;
    # identifiant d'événement = empreinte de l'arrivée et de son jour : stable d'une reconstruction à l'autre.
    meme_a = meme_adresse_sql('o', 'n')
    con.execute(f"""
        CREATE OR REPLACE TABLE lien_evenement AS
        WITH arr AS (
            SELECT e.id_structure, e.jour, e.type, j.rang FROM evenement e JOIN jours j ON j.jour = e.jour
            WHERE e.type = 'apparu'
        ), dep AS (
            SELECT e.id_structure, e.jour, e.type, j.rang AS rang_dernier
            FROM evenement e JOIN jours j ON j.jour = e.jour_precedent      -- jour_precedent = dernière présence
            WHERE e.type = 'disparu'      -- « Détachée » : le décideur exerce toujours, pas un départ
        ), paires AS (
            SELECT d.id_structure AS id_depart, d.jour AS jour_depart, d.type AS type_depart,
                   arg_min(a.id_structure, a.id_structure) AS id_arrivee,
                   arg_min(a.jour, a.id_structure) AS jour_arrivee
            FROM dep d JOIN pres o ON o.id_structure = d.id_structure AND o.rang = d.rang_dernier
            JOIN arr a ON a.rang BETWEEN d.rang_dernier - {delai} AND d.rang_dernier + 1 + {delai}
            JOIN pres n ON n.id_structure = a.id_structure AND n.rang = a.rang
            WHERE {meme_a}
            GROUP BY 1, 2, 3
        ), ids AS (
            SELECT *, substr(md5(id_arrivee || '|' || jour_arrivee::VARCHAR), 1, 16) AS id_evenement FROM paires
        )
        SELECT id_evenement, id_arrivee AS id_structure, jour_arrivee AS jour, 'apparu' AS type, 'arrivee' AS role,
               min(id_depart) AS id_lie, count(*) AS nb_lies
        FROM ids GROUP BY 1, 2, 3
        UNION ALL
        SELECT id_evenement, id_depart, jour_depart, type_depart, 'depart', id_arrivee, 1 FROM ids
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
        "structures_detachees": con.execute("SELECT count(*) FROM structure WHERE statut = 'détachée'").fetchone()[0],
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


def structure(id_structure: str) -> dict | None:
    """Une structure de la version courante (dernière présence), sans les listes de praticiens."""
    d = courant()
    if not d or not (d / "structure.parquet").exists():
        return None
    con = duckdb.connect()
    try:
        cur = con.execute(f"SELECT id_structure, raison_sociale, enseigne, adresse, code_postal, code_commune, commune, "
                          f"departement, type_structure, statut FROM read_parquet('{d / 'structure.parquet'}') "
                          f"WHERE id_structure = ?", [id_structure])
        cols = [c[0] for c in cur.description]
        rows = cur.fetchall()
        return dict(zip(cols, rows[0])) if rows else None
    finally:
        con.close()


def structures(ids: list[str]) -> dict[str, dict]:
    """Plusieurs structures de la version courante (dernière présence) : raison sociale, adresse, téléphone RPPS,
    statut et dernière présence. Pour l'ancien cabinet du fichier client (K4)."""
    d = courant()
    if not ids or not d or not (d / "structure.parquet").exists():
        return {}
    con = duckdb.connect()
    try:
        cols = {c[0] for c in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{d / 'structure.parquet'}')").fetchall()}
        tel = "telephone_rpps" if "telephone_rpps" in cols else "NULL::VARCHAR AS telephone_rpps"
        rs = "raison_sociale" if "raison_sociale" in cols else "NULL::VARCHAR AS raison_sociale"
        cur = con.execute(f"SELECT id_structure, {rs}, adresse, code_postal, {tel}, statut, last_seen "
                          f"FROM read_parquet('{d / 'structure.parquet'}') WHERE list_contains(?, id_structure)",
                          [list(ids)])
        noms = [c[0] for c in cur.description]
        return {r[0]: dict(zip(noms, r)) for r in cur.fetchall()}
    finally:
        con.close()


def couverture() -> tuple[str, str] | None:
    """(première, dernière) extraction de la version courante (AAAA-MM-JJ) : la période que les événements
    couvrent vraiment. None sans version publiée."""
    d = courant()
    etat = _lire_json(d / "etat.json", None) if d else None
    return (etat["premiere"], etat["derniere"]) if etat and etat.get("premiere") else None


def version_pour(jour: str) -> Path | None:
    """Dossier de la version courante si sa dernière extraction est ``jour`` (AAAA-MM-JJ), sinon None :
    les structures détachées et les successions du jour ne valent que pour l'extraction qui les a vues."""
    d = courant()
    etat = _lire_json(d / "etat.json", None) if d else None
    return d if etat and etat.get("derniere") == jour else None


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


def requalifiees(jusqu_au: str | None = None) -> list[tuple[str, str, str, str | None]]:
    """Structures nouvelles qui ne sont pas des cabinets nouveaux (v4.11), de la version courante, au plus
    tard le ``jusqu_au`` : (jour AAAA-MM-JJ, type « rattachee » ou « administratif », id_structure,
    id_precedent). Liste vide sans version publiée."""
    d = courant()
    if not d or not (d / "evenement.parquet").exists():
        return []
    con = duckdb.connect()
    try:
        filtre = f"AND jour <= DATE '{jusqu_au}'" if jusqu_au else ""
        return [(j.isoformat(), t, i, p) for j, t, i, p in con.execute(
            f"SELECT jour, type, id_structure, id_precedent FROM read_parquet('{d / 'evenement.parquet'}') "
            f"WHERE type IN ('rattachee', 'administratif') {filtre}").fetchall()]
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


def echec_publication(con: sqlite3.Connection) -> dict | None:
    """Reconstructions de l'historique (tâches « historique » du worker) en échec depuis la dernière réussite :
    {depuis, fin, essais, erreur}, ou None. Sans cela, la page garde la dernière version publiée sans rien dire
    (cas du 30/11 au 01/12/2026 : erreur interne de DuckDB, page figée au 28/11)."""
    lignes = con.execute("SELECT statut, fin, erreur FROM tache WHERE type = 'historique' AND statut IN ('termine', 'echec') "
                         "AND id > coalesce((SELECT max(id) FROM tache WHERE type = 'historique' AND statut = 'termine'), 0) "
                         "ORDER BY id").fetchall()
    if not lignes:
        return None
    erreur = next((l for l in (lignes[-1][2] or "").splitlines() if l.strip()), "erreur inconnue")
    return {"depuis": lignes[0][1], "fin": lignes[-1][1], "essais": len(lignes), "erreur": erreur[:300]}


# --- mise à jour à la demande (bouton « Mettre à jour » de la page Historique) --------------------------------

def publication_amont() -> str:
    """Date (AAAA-MM-JJ) de la dernière publication RPPS de l'ANS sur data.gouv.fr : un seul appel à l'API du
    jeu de données, rien n'est téléchargé. C'est aussi le nom du dossier où l'archivage la rangera."""
    from .datagouv import find_resource, list_resources

    return find_resource(list_resources(rpps.DATASET), rpps.FILES[rpps.MAIN_FILE]).date


def besoin_mise_a_jour(con: sqlite3.Connection, *, amont: Callable[[], str] | None = None) -> dict:
    """Ce que le bouton doit faire, vérifié dans l'ordre : {action, raison, avertissement, tache_id}.

    ``action`` : « suivre » (archivage ou reconstruction déjà en file ou en cours : jamais doublé),
    « historique » (une extraction archivée n'est pas publiée, ou la dernière reconstruction a échoué),
    « archive » (l'ANS a publié une extraction que nous n'avons pas : archivage puis reconstruction, comme le
    worker), « aucune » (à jour, ou data.gouv.fr injoignable : rien n'est lancé, la raison le dit)."""
    t = con.execute("SELECT id, type FROM tache WHERE type IN ('archive', 'historique') "
                    "AND statut IN ('en_attente', 'en_cours') ORDER BY id LIMIT 1").fetchone()
    if t:
        quoi = "un archivage" if t[1] == "archive" else "une reconstruction de l'historique"
        return {"action": "suivre", "raison": f"{quoi.capitalize()} est déjà en file ou en cours (tâche {t[0]}).",
                "avertissement": None, "tache_id": t[0]}
    etat = etat_courant() or {}
    publiees = set(etat.get("extractions", []))
    bloquees = _lire_json(racine() / "journal.json", {"bloques": {}}).get("bloques", {})
    archivees = [p.name for p in rpps.snapshots()]
    a_publier = [j for j in archivees if j not in publiees and j not in bloquees]
    echec = echec_publication(con)
    if a_publier or echec:
        if a_publier:
            raison = (f"Extraction{'s' if len(a_publier) > 1 else ''} archivée{'s' if len(a_publier) > 1 else ''} "
                      f"pas encore dans l'historique : {', '.join(a_publier)}.")
        else:
            raison = f"La dernière reconstruction a échoué ({echec['essais']} essai{'s' if echec['essais'] > 1 else ''})."
        avert = None
        if echec and echec["essais"] >= 2:
            avert = (f"Les {echec['essais']} derniers essais ont échoué ({echec['erreur']}) : un nouvel essai ne "
                     "réussira que si la cause a été corrigée entre-temps.")
        return {"action": "historique", "raison": raison, "avertissement": avert, "tache_id": None}
    try:
        jour = (amont or publication_amont)()
    except Exception as exc:  # réseau, API data.gouv.fr : rien n'est lancé
        return {"action": "aucune", "raison": f"Publications de l'ANS non vérifiées (data.gouv.fr : "
                f"{type(exc).__name__}). Le worker réessaie lors de son prochain passage.",
                "avertissement": None, "tache_id": None}
    if jour not in archivees and (not archivees or jour > archivees[-1]):
        return {"action": "archive", "raison": f"L'ANS a publié l'extraction du {jour}, pas encore archivée : "
                "archivage puis reconstruction de l'historique.", "avertissement": None, "tache_id": None}
    return {"action": "aucune", "raison": f"À jour : la dernière publication de l'ANS ({jour}) est déjà dans "
            f"l'historique (dernière extraction : {etat.get('derniere') or '—'}).", "avertissement": None,
            "tache_id": None}


def lancer_mise_a_jour(con: sqlite3.Connection, *, amont: Callable[[], str] | None = None) -> dict:
    """Vérifie (``besoin_mise_a_jour``) puis met en file la tâche nécessaire ; ``tache_id`` = la tâche à suivre."""
    from . import store

    b = besoin_mise_a_jour(con, amont=amont)
    if b["action"] in ("historique", "archive"):
        b["tache_id"] = store.ajouter_tache(con, b["action"])
    return b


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


TRIS_EVENEMENT = ("date", "lieu")
# lieu d'un événement : la commune (code INSEE), sinon le code postal (toujours rempli)
_LIEU = "COALESCE(NULLIF(s.code_commune, ''), e.code_postal)"
# Site dans un établissement de santé (clinique, hôpital…) : souvent des vacations ou un bloc opératoire, pas un
# cabinet ; le standard ne connaît pas toujours le praticien (01/12/2026 : chirurgienne orale à la Clinique de
# l'Atlantique, non confirmée par téléphone). Lu dans le complément d'adresse, ou dans l'adresse quand elle
# commence par l'établissement (« rue de l'Hôpital » n'en est pas un) ; une « clinique dentaire » est un
# cabinet ou un centre de santé, pas un établissement.
ETABLISSEMENT_TEXTE = ("Site dans un établissement de santé (clinique, hôpital) d'après l'adresse RPPS : souvent des "
                       "vacations ou un bloc opératoire, pas un cabinet ; le standard ne connaît pas toujours le "
                       "praticien : appeler plutôt son cabinet principal. Un signal, pas un constat.")
MOTS_ETABLISSEMENT = r"(POLYCLINIQUE|CLINIQUE|HOPITAL|HOPITAUX|CENTRE HOSPITALIER|CHU|CHR|CHI|AP-?HP|GHU)"


def _etablissement_sql(complement: str, adresse: str) -> str:
    """Expression SQL : le libellé de l'établissement de santé du site, sinon NULL."""
    def norm(x: str) -> str:
        return f"strip_accents(upper(coalesce({x}, '')))"
    pas_dentaire = r"'\bCLINIQUES? DENTAIRES?\b'"
    return (f"CASE WHEN regexp_matches({norm(complement)}, '\\b{MOTS_ETABLISSEMENT}\\b') "
            f"AND NOT regexp_matches({norm(complement)}, {pas_dentaire}) THEN {complement} "
            f"WHEN regexp_matches({norm(adresse)}, '^\\s*{MOTS_ETABLISSEMENT}\\b') "
            f"AND NOT regexp_matches({norm(adresse)}, {pas_dentaire}) THEN {adresse} END")


# Catégorie pour un labo (``categories.py``), calculée à la lecture : un « Nouveau cabinet » dont le titulaire
# était collaborateur ou salarié à la même adresse (même code postal et même numéro de voie, lus à la fin du
# ``detail``) est une reprise ; ailleurs, une installation ; « nouveau site », un nouveau lieu.
_ANCIEN = "regexp_extract(e.detail, 'exerçait à .*, ([^,]*), ([^,]*)$', {})"


def _numero(x: str) -> str:
    return f"replace(regexp_extract(upper(strip_accents(coalesce({x}, ''))), '^\\s*([0-9]+\\s*[A-Z]?)\\b', 1), ' ', '')"


def _voie(x: str) -> str:
    return f"regexp_replace(upper(strip_accents(coalesce({x}, ''))), '[^A-Z0-9]', '', 'g')"


_MEME_ADRESSE_COLLABORATEUR = (
    f"({_ANCIEN.format(2)} = coalesce(s.code_postal, e.code_postal) AND CASE "
    f"WHEN {_numero(_ANCIEN.format(1))} <> '' AND {_numero('s.adresse')} <> '' "
    f"THEN {_numero(_ANCIEN.format(1))} = {_numero('s.adresse')} "
    f"ELSE {_voie(_ANCIEN.format(1))} = {_voie('s.adresse')} END)")
# K3 : filtre prudent des arrivées (04/12/2026), à recalibrer sur la vérification K0.3 complétée par les fichiers
# Ameli suivants : écartées (administratif) les arrivées d'un praticien inscrit sans structure la veille
# (rattachement par l'ANS probable), d'un autre cabinet à la même adresse (réorganisation), d'origine inconnue, et
# les salariés de centre de santé. **Hypothèse** : non mesuré.
_ARRIVEE_RETENUE = ("(ar.origine IN ('autre_adresse', 'autre_activite', 'nouveau_rpps') "
                    "AND NOT (coalesce(ar.est_centre, false) AND coalesce(ar.mode, '') = 'S'))")
_CATEGORIE = f"""CASE
    WHEN e.type = 'apparu' AND e.detail LIKE 'nouveau site%' THEN 'nouveau_lieu'
    WHEN e.type = 'apparu' AND e.detail LIKE 'collaborateur%' AND {_MEME_ADRESSE_COLLABORATEUR} THEN 'reprise'
    WHEN e.type = 'apparu' THEN 'installation'
    WHEN e.type = 'demenage' AND e.detail LIKE 'adresse précédente : |%' THEN 'administratif'
    WHEN e.type = 'demenage' THEN 'nouveau_lieu'
    WHEN e.type = 'praticien_nouveau' THEN 'equipe'
    WHEN e.type = 'arrivee' THEN CASE WHEN {_ARRIVEE_RETENUE} THEN 'arrivee' ELSE 'administratif' END
    WHEN e.type = 'disparu' THEN 'depart'
    WHEN e.type = 'contact_modifie' THEN 'contact'
    ELSE 'administratif' END"""
# Sous-type (v4.13, ``categories.SOUS_TYPES``), lu sur la catégorie et sur le statut actuel de la structure d'origine
# (``id_precedent`` de l'apparition : cabinet où le titulaire était collaborateur, ou dont il était déjà décideur).
# Origine retirée (disparue, remplacée, détachée) : reprise, déménagement ; encore inscrite, absente depuis moins de
# DELAI_DISPARU extractions ou inconnue (versions publiées avant le 04/12/2026) : passage au statut de titulaire,
# deuxième site. **Hypothèse** : le RPPS ne dit pas si le précédent titulaire part.
# K2 (04/12/2026) : un « Nouveau cabinet » lié à un départ à la même adresse (``lien_evenement``) est une reprise,
# même par un confrère venu d'ailleurs ; une installation à une adresse où d'autres structures étaient inscrites
# (``adresse_avant``) est « adresse déjà occupée » ; un départ lié a un successeur.
_ORIGINE_RETIREE = "statut_origine IN ('disparue', 'remplacée', 'détachée')"
_CATEGORIE_LIEE = "CASE WHEN categorie = 'installation' AND role_lien = 'arrivee' THEN 'reprise' ELSE categorie END"
_SOUS_TYPE = f"""CASE categorie
    WHEN 'installation' THEN CASE WHEN coalesce(nb_structures_adresse_avant, 0) > 0 THEN 'adresse_occupee'
                                  ELSE 'nouvelle_adresse' END
    WHEN 'reprise' THEN CASE WHEN role_lien = 'arrivee' OR {_ORIGINE_RETIREE} THEN 'reprise' ELSE 'passage_titulaire' END
    WHEN 'nouveau_lieu' THEN CASE WHEN type = 'demenage' OR {_ORIGINE_RETIREE} THEN 'demenage' ELSE 'deuxieme_site' END
    WHEN 'equipe' THEN 'nouveau_praticien'
    WHEN 'arrivee' THEN 'arrivee'
    WHEN 'depart' THEN CASE WHEN role_lien = 'depart' THEN 'avec_successeur' ELSE 'sans_successeur' END
    ELSE categorie END"""
# fiabilité (``categories.FIABILITES``) : déduite dès qu'il y a rapprochement par l'adresse ou par une fenêtre de temps
_FIABILITE = """CASE
    WHEN id_evenement IS NOT NULL THEN 'deduite'
    WHEN sous_type IN ('reprise', 'passage_titulaire', 'adresse_occupee') THEN 'deduite'
    WHEN sous_type = 'nouvelle_adresse' AND detail LIKE 'collaborateur%' THEN 'deduite'
    WHEN type = 'apparu' AND sous_type = 'demenage' THEN 'deduite'
    WHEN type = 'arrivee' THEN 'deduite'
    ELSE 'certaine' END"""


# tables ajoutées par la v4.13 (K2) : absentes des versions publiées avant et des historiques fictifs des tests
_VIDES = {
    "lien_evenement": "SELECT NULL::VARCHAR id_evenement, NULL::VARCHAR id_structure, NULL::DATE jour, "
                      "NULL::VARCHAR type, NULL::VARCHAR role, NULL::VARCHAR id_lie WHERE false",
    "arrivee": "SELECT NULL::VARCHAR id_structure, NULL::DATE jour, NULL::VARCHAR rpps, NULL::VARCHAR origine, "
               "NULL::BOOLEAN est_centre, NULL::VARCHAR mode WHERE false",
    "adresse_avant": "SELECT NULL::VARCHAR id_structure, NULL::DATE jour, NULL::BIGINT nb_structures_adresse_avant, "
                     "NULL::BIGINT nb_praticiens_adresse_avant WHERE false",
}


# praticien concerné (K4) : le RPPS de l'événement, sinon le premier cité dans le « detail » d'un nouveau cabinet
_RPPS_CONCERNE = (r"coalesce(rpps, CASE WHEN type = 'apparu' THEN nullif(regexp_extract(detail, '^[^:;]*: (\S+)', 1), '') END)")


def _noms() -> str:
    """Nom (« PRÉNOM NOM ») de chaque RPPS d'après les activités des extractions archivées ; relation vide sans
    archive (tests). Un nom est livré au client, jamais le numéro RPPS (décision D6)."""
    fichiers = sorted((racine() / "snapshots").glob(f"*/{ACTIVITES}"))
    if not fichiers:
        return "(SELECT NULL::VARCHAR rpps, NULL::VARCHAR nom WHERE false)"
    liste = ", ".join(f"'{p}'" for p in fichiers)
    return f"(SELECT rpps, max(nom) AS nom FROM read_parquet([{liste}], union_by_name = true) GROUP BY rpps)"


def _table_ou_vide(d: Path, table: str) -> str:
    p = d / f"{table}.parquet"
    return f"read_parquet('{p}')" if p.exists() else f"({_VIDES[table]})"


def evenements(*, types: list[str] | None = None, du: date | None = None, au: date | None = None,
               departements: list[str] | None = None, limite: int | None = 500, tri: str = "date",
               categories_: list[str] | None = None, sous_types: list[str] | None = None) -> list[dict]:
    """Événements de la version courante (``limite`` None : tous). ``tri`` « date » : les plus récents d'abord ;
    « lieu » : les communes qui ont le plus d'événements d'abord, puis les plus récents. ``nb_evenements_lieu``
    compte les événements de la même commune sous les mêmes filtres, avant la limite. ``categories_`` :
    catégories pour un labo à garder (``categories.CODES_EVENEMENT``) ; chaque ligne porte ``categorie``,
    ``categorie_libelle``, ``priorite`` et ``que_faire``. ``sous_types`` : sous-types à garder
    (``categories.CODES_SOUS_TYPE``) ; chaque ligne porte ``sous_type`` et ``sous_type_libelle``, et sa ``priorite``
    est celle du sous-type (v4.13)."""
    if tri not in TRIS_EVENEMENT:
        raise ValueError(f"tri inconnu : {tri}")
    inconnues = set(categories_ or []) - set(categories.CODES_EVENEMENT)
    if inconnues:
        raise ValueError(f"catégorie inconnue : {', '.join(sorted(inconnues))}")
    inconnus = set(sous_types or []) - set(categories.CODES_SOUS_TYPE)
    if inconnus:
        raise ValueError(f"sous-type inconnu : {', '.join(sorted(inconnus))}")
    d = courant()
    if not d:
        return []
    where, params = [], []
    if types:
        where.append(f"e.type IN ({', '.join('?' * len(types))})")
        params += types
    if du:
        where.append("e.jour >= ?")
        params.append(du)
    if au:
        where.append("e.jour <= ?")
        params.append(au)
    if departements:
        where.append(f"e.departement IN ({', '.join('?' * len(departements))})")
        params += departements
    filtres = []
    if categories_:
        filtres.append(f"categorie IN ({', '.join('?' * len(categories_))})")
        params += list(categories_)
    if sous_types:
        filtres.append(f"sous_type IN ({', '.join('?' * len(sous_types))})")
        params += list(sous_types)
    filtre_cat = "WHERE " + " AND ".join(filtres) if filtres else ""
    con = duckdb.connect()
    colonnes = {c[0] for c in con.execute(
        f"DESCRIBE SELECT * FROM read_parquet('{d / 'structure.parquet'}')").fetchall()}
    complement = "s.complement_adresse" if "complement_adresse" in colonnes else "NULL::VARCHAR"
    sql = (f"WITH b AS (SELECT e.*, s.raison_sociale, s.enseigne, s.commune, s.code_commune, s.type_structure, "
           f"s.adresse, {complement} AS complement_adresse, "
           f"{_etablissement_sql(complement, 's.adresse')} AS etablissement, "
           f"s.telephone_rpps, s.statut AS statut_structure, {_LIEU} AS lieu, {_CATEGORIE} AS categorie, "
           f"o.statut AS statut_origine, l.id_evenement, l.role AS role_lien, l.id_lie, "
           f"aa.nb_structures_adresse_avant, aa.nb_praticiens_adresse_avant "
           f"FROM read_parquet('{d / 'evenement.parquet'}') e "
           f"LEFT JOIN read_parquet('{d / 'structure.parquet'}') s USING (id_structure) "
           f"LEFT JOIN read_parquet('{d / 'structure.parquet'}') o ON o.id_structure = e.id_precedent "
           f"LEFT JOIN {_table_ou_vide(d, 'lien_evenement')} l "
           f"ON l.id_structure = e.id_structure AND l.jour = e.jour AND l.type = e.type "
           f"LEFT JOIN {_table_ou_vide(d, 'arrivee')} ar "
           f"ON ar.id_structure = e.id_structure AND ar.jour = e.jour AND ar.rpps = e.rpps AND e.type = 'arrivee' "
           f"LEFT JOIN {_table_ou_vide(d, 'adresse_avant')} aa "
           f"ON aa.id_structure = e.id_structure AND aa.jour = e.jour AND e.type = 'apparu' "
           + ("WHERE " + " AND ".join(where) if where else "") + "), "
           f"b1 AS (SELECT * REPLACE ({_CATEGORIE_LIEE} AS categorie) FROM b), "
           f"b2 AS (SELECT * EXCLUDE (statut_origine, role_lien, id_lie), {_SOUS_TYPE} AS sous_type, "
           f"coalesce(id_lie, CASE WHEN type IN ('apparu', 'demenage', 'succession', 'arrivee') THEN id_precedent END) "
           f"AS id_ancien_cabinet FROM b1), "
           f"b3 AS (SELECT *, {_FIABILITE} AS fiabilite, {_RPPS_CONCERNE} AS rpps_concerne FROM b2), "
           f"b4 AS (SELECT b3.*, nm.nom AS praticien_concerne FROM b3 LEFT JOIN {_noms()} nm "
           f"ON nm.rpps = b3.rpps_concerne) "
           f"SELECT *, COUNT(*) OVER (PARTITION BY lieu) AS nb_evenements_lieu FROM b4 {filtre_cat}"
           + (" ORDER BY nb_evenements_lieu DESC, commune, lieu, jour DESC, type, id_structure" if tri == "lieu"
              else " ORDER BY jour DESC, type, id_structure") + (f" LIMIT {int(limite)}" if limite else ""))
    try:
        cur = con.execute(sql, params)
        cols = [c[0] for c in cur.description]
        lignes = [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()
    for e in lignes:
        c, s = categories.SOUS_TYPES[e["sous_type"]]
        e.update(categorie_libelle=c.libelle, sous_type_libelle=s.libelle, priorite=s.priorite, que_faire=c.que_faire)
    return lignes


# --- export XLSX (vérification à la main) -----------------------------------------------------------

LIBELLES = {"arrivee": "Arrivée", "apparu": "Nouveau cabinet", "rattachee": "Rattachée", "administratif": "Changement administratif",
            "succession": "Succession", "praticien_nouveau": "Nouveau praticien",
            "demenage": "Déménagement", "contact_modifie": "Contact modifié", "detachee": "Détachée",
            "disparu": "Disparu",
            "reapparu": "Réapparu"}
COLONNES_EXPORT = [
    ("evenement", "categorie_libelle"), ("sous_type", "sous_type_libelle"), ("priorite", "priorite"),
    ("que_faire", "que_faire"),
    ("entre_le", "jour_precedent"), ("et_le", "jour"), ("changement_rpps", "type"), ("code_changement_rpps", "type"),
    ("id_structure", "id_structure"), ("raison_sociale", "raison_sociale"), ("enseigne", "enseigne"),
    ("type_structure", "type_structure"), ("adresse", "adresse"), ("complement_adresse", "complement_adresse"),
    ("etablissement", "etablissement"), ("code_postal", "code_postal"),
    ("commune", "commune"), ("departement", "departement"), ("nb_evenements_lieu", "nb_evenements_lieu"),
    ("telephone_rpps", "telephone_rpps"),
    ("statut_structure", "statut_structure"), ("rpps", "rpps"), ("id_precedent", "id_precedent"),
    ("detail", "detail"),
]


_I_EVENEMENT = [c for c, _ in COLONNES_EXPORT].index("changement_rpps")


def exporter(*, types: list[str] | None = None, du: date | None = None, au: date | None = None,
             departements: list[str] | None = None, path: Path | None = None, tri: str = "date",
             categories_: list[str] | None = None, sous_types: list[str] | None = None) -> Path:
    """Classeur XLSX des événements filtrés (tous, sans limite) : feuilles « Guide » (catégories pour un labo,
    définitions, exemples), « Lisez-moi », « Événements », « Signification ».
    Adresse, téléphone RPPS et statut sont ceux de la dernière présence de la structure."""
    from openpyxl import Workbook

    from .export import add_cover_sheet, add_table_sheet, date_courte

    lignes = evenements(types=types, du=du, au=au, departements=departements, limite=None, tri=tri,
                        categories_=categories_, sous_types=sous_types)
    etat = etat_courant() or {}
    path = path or DATA_DIR / "out" / "historique" / f"historique-evenements-{date.today().isoformat()}.xlsx"
    path.parent.mkdir(parents=True, exist_ok=True)
    filtres = "; ".join(x for x in (
        "événements : " + ", ".join(categories.PAR_CODE[c].libelle for c in categories_) if categories_ else "",
        "sous-types : " + ", ".join(categories.SOUS_TYPES[s][1].libelle for s in sous_types) if sous_types else "",
        "changements RPPS : " + ", ".join(LIBELLES.get(t, t) for t in types) if types else "",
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
        ("evenement", "Feuille « Guide » : les 6 événements utiles à un labo (Installation, Reprise d'un "
                      "cabinet, Nouveau lieu, Équipe qui s'agrandit, Départ d'un dentiste, Contact mis à jour), "
                      "avec leur définition, ce que le labo peut en faire et un exemple inventé ; « Administratif » "
                      "regroupe les changements d'écriture sans réalité sur le terrain. Priorité 1 : à appeler "
                      "d'abord (hypothèse de jugement, pas une mesure)."),
        ("changement_rpps", "Ce que le RPPS montre (Nouveau cabinet, Déménagement, Succession…), d'où l'événement "
                            "est déduit ; à garder pour vérifier."),
        ("Tri", "par lieu : les communes qui ont le plus d'événements d'abord, puis les plus récents" if tri == "lieu"
                else "par date : les plus récents d'abord"),
        ("nb_evenements_lieu", "Événements de la même commune (sinon du même code postal) sous les mêmes filtres."),
        ("etablissement", ETABLISSEMENT_TEXTE),
        ("entre_le / et_le", "Les deux extractions acceptées qui encadrent l'événement (l'ANS ne publie pas "
                             "tous les jours)."),
        ("Signification", "Feuille « Signification » : pour chaque événement, ce que le RPPS montre, ses causes "
                          "possibles et ce qu'il faut vérifier. Le RPPS ne donne jamais la raison d'un "
                          "changement : un « Départ d'un dentiste » peut être une fermeture, une retraite, une "
                          "vente, un passage au salariat ou un retard de l'ANS."),
        ("adresse, telephone_rpps, statut_structure", "Dernière présence connue de la structure dans "
                                                      "l'archive (présente, absente, détachée, disparue, "
                                                      "remplacée)."),
        ("Source", "RPPS – Annuaire Santé (ANS), extractions archivées."),
    ])
    rows = []
    for e in lignes:
        r = [e.get(cle) for _, cle in COLONNES_EXPORT]
        r[_I_EVENEMENT] = LIBELLES.get(r[_I_EVENEMENT], r[_I_EVENEMENT])
        rows.append([v.isoformat() if isinstance(v, date) else v for v in r])
    add_table_sheet(wb, "Événements", [c for c, _ in COLONNES_EXPORT], rows,
                    widths={"raison_sociale": 36, "adresse": 36, "detail": 60, "evenement": 22,
                            "changement_rpps": 18, "que_faire": 50})
    categories.ajouter_signification(wb)
    categories.ajouter_guide(wb)
    wb.save(path)
    return path
