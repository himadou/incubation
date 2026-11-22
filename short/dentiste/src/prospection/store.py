"""Base métier locale (SQLite) : prospects, conversations, clients, commandes, livraisons,
abonnements, oppositions et file de tâches (plan v5, étape L1).

Les données RPPS restent dans l'archive brute et les snapshots ; cette base ne contient que ce que
l'opérateur saisit ou produit. Elle contient des données personnelles (prospects) : elle vit sous
``data/`` (non versionné). Le schéma évolue par migrations numérotées (``PRAGMA user_version``) ;
une migration appliquée n'est jamais modifiée, on en ajoute une nouvelle.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from . import DATA_DIR
from .conversations import COLONNES as COLONNES_SUIVI

CHEMIN = DATA_DIR / "app.sqlite"

# Colonnes de la fiche de notes (docs/script-conversations.md §7), stockées telles quelles.
CONVERSATION_COLONNES = [c for c, _ in COLONNES_SUIVI if c != "n°"]

MIGRATIONS: list[str] = [
    # 1 — schéma initial
    """
    CREATE TABLE prospect (
        id INTEGER PRIMARY KEY,
        cle TEXT NOT NULL UNIQUE,              -- segment|prénom|nom|entreprise|zone, normalisés (import idempotent)
        segment TEXT NOT NULL DEFAULT 'labo',
        prenom TEXT NOT NULL DEFAULT '',
        nom TEXT NOT NULL DEFAULT '',
        entreprise TEXT NOT NULL DEFAULT '',
        code_postal TEXT NOT NULL DEFAULT '',
        commune TEXT NOT NULL DEFAULT '',
        zone TEXT NOT NULL DEFAULT '',          -- départements « 21,71 » ou rayon « 21000:40 »
        rayon_km REAL,
        profil_linkedin TEXT NOT NULL DEFAULT '',
        courriel TEXT NOT NULL DEFAULT '',
        telephone TEXT NOT NULL DEFAULT '',
        siret TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT '',        -- d'où vient le prospect (liste à la main, Sirene…)
        opposition INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        cree_le TEXT NOT NULL,
        maj_le TEXT NOT NULL
    );
    CREATE TABLE conversation (
        id INTEGER PRIMARY KEY,
        numero INTEGER NOT NULL UNIQUE,         -- n° de la ligne du tableur de suivi (1 à 30…)
        prospect_id INTEGER REFERENCES prospect(id) ON DELETE SET NULL,
    """ + ",\n".join(f'        "{c}" TEXT NOT NULL DEFAULT \'\'' for c in CONVERSATION_COLONNES) + """,
        maj_le TEXT NOT NULL
    );
    CREATE TABLE client (
        id INTEGER PRIMARY KEY,
        nom TEXT NOT NULL,
        adresse TEXT NOT NULL DEFAULT '',
        code_postal TEXT NOT NULL DEFAULT '',
        commune TEXT NOT NULL DEFAULT '',
        commune_insee TEXT NOT NULL DEFAULT '',
        siret TEXT NOT NULL DEFAULT '',
        courriel TEXT NOT NULL DEFAULT '',
        telephone TEXT NOT NULL DEFAULT '',
        signataire TEXT NOT NULL DEFAULT '',
        prospect_id INTEGER REFERENCES prospect(id) ON DELETE SET NULL,
        cree_le TEXT NOT NULL
    );
    CREATE TABLE commande (
        id INTEGER PRIMARY KEY,
        numero TEXT NOT NULL UNIQUE,
        client_id INTEGER REFERENCES client(id),
        spec TEXT NOT NULL,                     -- spécification de segment (JSON, versionnée)
        mode TEXT NOT NULL DEFAULT 'ponctuel',  -- ponctuel | abonnement | alerte
        statut TEXT NOT NULL DEFAULT 'brouillon',
        prix_ht REAL,
        finalite TEXT NOT NULL DEFAULT '',
        cree_le TEXT NOT NULL,
        maj_le TEXT NOT NULL
    );
    CREATE TABLE livraison (
        id INTEGER PRIMARY KEY,
        commande_id INTEGER NOT NULL REFERENCES commande(id),
        extraction TEXT NOT NULL,               -- date de l'extraction RPPS utilisée
        fichier TEXT NOT NULL,
        sha256 TEXT NOT NULL DEFAULT '',
        nb_lignes INTEGER NOT NULL DEFAULT 0,
        livre_le TEXT NOT NULL
    );
    CREATE TABLE livraison_ligne (
        livraison_id INTEGER NOT NULL REFERENCES livraison(id) ON DELETE CASCADE,
        id_structure TEXT NOT NULL,
        PRIMARY KEY (livraison_id, id_structure)
    );
    CREATE TABLE abonnement (
        id INTEGER PRIMARY KEY,
        client_id INTEGER NOT NULL REFERENCES client(id),
        commande_id INTEGER REFERENCES commande(id),
        spec TEXT NOT NULL,
        mode TEXT NOT NULL,                     -- abonnement | alerte
        frequence TEXT NOT NULL DEFAULT 'mensuelle',
        actif INTEGER NOT NULL DEFAULT 1,
        debut TEXT NOT NULL,
        fin TEXT
    );
    CREATE TABLE opposition (
        id INTEGER PRIMARY KEY,
        type TEXT NOT NULL,                     -- rpps | id_structure | telephone | email | siret
        valeur TEXT NOT NULL,
        source TEXT NOT NULL DEFAULT '',
        recu_le TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        UNIQUE (type, valeur)
    );
    CREATE TABLE tache (
        id INTEGER PRIMARY KEY,
        type TEXT NOT NULL,
        params TEXT NOT NULL DEFAULT '{}',
        statut TEXT NOT NULL DEFAULT 'en_attente',   -- en_attente | en_cours | termine | echec
        progression TEXT NOT NULL DEFAULT '',
        resultat TEXT,
        erreur TEXT,
        cree_le TEXT NOT NULL,
        debut TEXT,
        fin TEXT
    );
    CREATE INDEX tache_statut ON tache (statut, id);
    CREATE TABLE etat (cle TEXT PRIMARY KEY, valeur TEXT NOT NULL, maj_le TEXT NOT NULL);
    """,
]


def maintenant() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: Path | None = None) -> sqlite3.Connection:
    path = Path(path or CHEMIN)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=30, isolation_level=None)   # autocommit ; transactions explicites
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=30000")
    migrate(con)
    return con


def migrate(con: sqlite3.Connection) -> int:
    version = con.execute("PRAGMA user_version").fetchone()[0]
    for i, sql in enumerate(MIGRATIONS[version:], start=version + 1):
        con.execute("BEGIN IMMEDIATE")
        try:
            for stmt in _statements(sql):
                con.execute(stmt)
            con.execute(f"PRAGMA user_version = {i}")
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
    return con.execute("PRAGMA user_version").fetchone()[0]


def _statements(sql: str) -> list[str]:
    return [s.strip() for s in sql.split(";") if s.strip() and not s.strip().startswith("--")]


@contextmanager
def transaction(con: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise


def rows(cur: sqlite3.Cursor) -> list[dict[str, Any]]:
    return [dict(r) for r in cur.fetchall()]


# --- état (clé / valeur) ------------------------------------------------------------------------

def set_etat(con: sqlite3.Connection, cle: str, valeur: Any) -> None:
    con.execute("INSERT INTO etat (cle, valeur, maj_le) VALUES (?, ?, ?) "
                "ON CONFLICT (cle) DO UPDATE SET valeur = excluded.valeur, maj_le = excluded.maj_le",
                (cle, json.dumps(valeur, ensure_ascii=False), maintenant()))


def get_etat(con: sqlite3.Connection, cle: str) -> tuple[Any, str] | None:
    r = con.execute("SELECT valeur, maj_le FROM etat WHERE cle = ?", (cle,)).fetchone()
    return (json.loads(r["valeur"]), r["maj_le"]) if r else None


# --- prospects ----------------------------------------------------------------------------------

PROSPECT_CHAMPS = ["segment", "prenom", "nom", "entreprise", "code_postal", "commune", "zone", "rayon_km",
                   "profil_linkedin", "courriel", "telephone", "siret", "source", "opposition", "notes"]


def cle_prospect(p: dict) -> str:
    zone = p.get("zone") or p.get("code_postal") or ""
    parts = [p.get("segment") or "labo", p.get("prenom", ""), p.get("nom", ""), p.get("entreprise", ""), zone]
    return "|".join(" ".join(str(x).lower().split()) for x in parts)


def upsert_prospect(con: sqlite3.Connection, p: dict) -> tuple[int, bool]:
    """(id, créé). Un prospect déjà présent (même clé) est mis à jour champ par champ, sans effacer
    une valeur existante par une valeur vide."""
    data = {k: p[k] for k in PROSPECT_CHAMPS if k in p and p[k] not in (None, "")}
    if "rayon_km" in data:
        data["rayon_km"] = float(str(data["rayon_km"]).replace(",", "."))
    if "opposition" in data:
        data["opposition"] = 1 if str(data["opposition"]).lower() in ("1", "oui", "o", "x", "true") else 0
    cle = cle_prospect({**p, **data})
    now = maintenant()
    r = con.execute("SELECT id FROM prospect WHERE cle = ?", (cle,)).fetchone()
    if r:
        if data:
            sets = ", ".join(f"{k} = ?" for k in data)
            con.execute(f"UPDATE prospect SET {sets}, maj_le = ? WHERE id = ?", (*data.values(), now, r["id"]))
        return r["id"], False
    cols = ["cle", *data, "cree_le", "maj_le"]
    cur = con.execute(f"INSERT INTO prospect ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                      (cle, *data.values(), now, now))
    return cur.lastrowid, True


# --- tâches -------------------------------------------------------------------------------------

def ajouter_tache(con: sqlite3.Connection, type_: str, params: dict | None = None) -> int:
    cur = con.execute("INSERT INTO tache (type, params, cree_le) VALUES (?, ?, ?)",
                      (type_, json.dumps(params or {}, ensure_ascii=False), maintenant()))
    return cur.lastrowid


def prendre_tache(con: sqlite3.Connection) -> dict | None:
    """Réserve la plus ancienne tâche en attente (sûr avec plusieurs processus)."""
    with transaction(con):
        r = con.execute("SELECT id FROM tache WHERE statut = 'en_attente' ORDER BY id LIMIT 1").fetchone()
        if not r:
            return None
        con.execute("UPDATE tache SET statut = 'en_cours', debut = ? WHERE id = ?", (maintenant(), r["id"]))
    return tache(con, r["id"])


def tache(con: sqlite3.Connection, id_: int) -> dict | None:
    r = con.execute("SELECT * FROM tache WHERE id = ?", (id_,)).fetchone()
    if not r:
        return None
    t = dict(r)
    t["params"] = json.loads(t["params"])
    t["resultat"] = json.loads(t["resultat"]) if t["resultat"] else None
    return t


def finir_tache(con: sqlite3.Connection, id_: int, *, resultat: Any = None, erreur: str | None = None) -> None:
    con.execute("UPDATE tache SET statut = ?, resultat = ?, erreur = ?, fin = ? WHERE id = ?",
                ("echec" if erreur else "termine", json.dumps(resultat, ensure_ascii=False, default=str),
                 erreur, maintenant(), id_))


def progresser(con: sqlite3.Connection, id_: int, texte: str) -> None:
    con.execute("UPDATE tache SET progression = ? WHERE id = ?", (texte, id_))


def reprendre_taches_interrompues(con: sqlite3.Connection) -> int:
    """Au démarrage du worker : une tâche restée « en cours » (arrêt brutal) repasse en attente."""
    return con.execute("UPDATE tache SET statut = 'en_attente', debut = NULL "
                       "WHERE statut = 'en_cours'").rowcount
