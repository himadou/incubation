"""Base métier locale (SQLite) : prospects, conversations, clients, commandes, livraisons,
abonnements, oppositions et file de tâches (plan v5, étape L1).

Les données RPPS restent dans l'archive brute et les snapshots ; cette base ne contient que ce que
l'opérateur saisit ou produit. Elle contient des données personnelles (prospects) : elle vit sous
``data/`` (non versionné). Le schéma évolue par migrations numérotées (``PRAGMA user_version``) ;
une migration appliquée n'est jamais modifiée, on en ajoute une nouvelle.
"""

from __future__ import annotations

import json
import re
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
    # 2 — laboratoires de prothèse dentaire tirés de Sirene (page « Recrutement », labos.py). Aucun nom
    # de dirigeant : la clé « dirigeants » est retirée du JSON brut avant écriture.
    """
    CREATE TABLE labo (
        siren TEXT PRIMARY KEY,
        nom TEXT NOT NULL,
        nom_commercial TEXT,
        sigle TEXT,
        naf TEXT,
        naf25 TEXT,
        nature_juridique TEXT,
        categorie_entreprise TEXT,
        annee_categorie_entreprise TEXT,
        tranche_effectif TEXT,
        annee_tranche_effectif TEXT,
        date_creation TEXT,
        etat_administratif TEXT,
        date_fermeture TEXT,
        nb_etablissements INTEGER,
        nb_etablissements_ouverts INTEGER,
        idcc TEXT NOT NULL DEFAULT '[]',          -- liste JSON
        trouve_par TEXT NOT NULL DEFAULT '[]',    -- liste JSON : idcc, naf
        est_labo_certain INTEGER NOT NULL DEFAULT 0,
        est_labo_probable INTEGER NOT NULL DEFAULT 0,
        est_groupe INTEGER NOT NULL DEFAULT 0,    -- groupe industriel (orthopédie…) écarté par défaut
        est_ess INTEGER NOT NULL DEFAULT 0,
        est_entrepreneur_individuel INTEGER NOT NULL DEFAULT 0,
        est_organisme_formation INTEGER NOT NULL DEFAULT 0,
        est_qualiopi INTEGER NOT NULL DEFAULT 0,
        ca_dernier REAL,
        ca_annee TEXT,
        resultat_net_dernier REAL,
        a_holding INTEGER NOT NULL DEFAULT 0,
        siren_holding TEXT,
        opposition_diffusion_commerciale INTEGER NOT NULL DEFAULT 0,
        statut_diffusion TEXT,
        date_mise_a_jour_insee TEXT,
        etablissements_complets INTEGER NOT NULL DEFAULT 1,
        present INTEGER NOT NULL DEFAULT 1,       -- vu au dernier import qui couvrait sa zone
        raw_json TEXT NOT NULL,
        source TEXT NOT NULL DEFAULT 'sirene',
        premier_import TEXT NOT NULL,
        fetched_at TEXT NOT NULL
    );
    CREATE TABLE labo_etablissement (
        siret TEXT PRIMARY KEY,
        siren TEXT NOT NULL REFERENCES labo(siren) ON DELETE CASCADE,
        est_siege INTEGER NOT NULL DEFAULT 0,
        adresse TEXT,
        code_postal TEXT,
        code_commune TEXT,
        commune TEXT,
        departement TEXT,
        latitude REAL,
        longitude REAL,
        geocode_niveau TEXT,                      -- sirene | commune | code postal | NULL
        etat_administratif TEXT,
        date_creation TEXT,
        date_debut_activite TEXT,
        tranche_effectif TEXT,
        annee_tranche_effectif TEXT,
        caractere_employeur TEXT,
        nom_commercial TEXT,
        enseignes TEXT NOT NULL DEFAULT '[]',
        idcc TEXT NOT NULL DEFAULT '[]',
        naf TEXT,
        statut_diffusion_etablissement TEXT,
        present INTEGER NOT NULL DEFAULT 1,
        fetched_at TEXT NOT NULL
    );
    CREATE INDEX labo_etablissement_siren ON labo_etablissement (siren);
    CREATE INDEX labo_etablissement_dep ON labo_etablissement (departement);
    CREATE TABLE labo_import (
        id INTEGER PRIMARY KEY,
        debut TEXT NOT NULL,
        fin TEXT,
        perimetre TEXT NOT NULL,                  -- JSON : liste des départements, ou « france »
        requetes INTEGER NOT NULL DEFAULT 0,
        bilan TEXT,
        verifications TEXT
    );
    CREATE TABLE labo_historique (
        siren TEXT NOT NULL,
        import_id INTEGER NOT NULL REFERENCES labo_import(id),
        fetched_at TEXT NOT NULL,
        tranche_effectif TEXT,
        annee_tranche_effectif TEXT,
        etat_administratif TEXT,
        nb_etablissements_ouverts INTEGER,
        nature_juridique TEXT,
        categorie_entreprise TEXT,
        PRIMARY KEY (siren, import_id)
    );
    CREATE TABLE labo_changement (
        import_id INTEGER NOT NULL REFERENCES labo_import(id),
        siren TEXT NOT NULL,
        type TEXT NOT NULL,                       -- nouveau | absent | tranche | forme | etablissements | opposition
        avant TEXT,
        apres TEXT
    );
    CREATE INDEX labo_changement_import ON labo_changement (import_id);
    CREATE TABLE labo_signal (
        id INTEGER PRIMARY KEY,
        siren TEXT NOT NULL REFERENCES labo(siren) ON DELETE CASCADE,
        type TEXT NOT NULL,
        valeur TEXT NOT NULL DEFAULT '',
        url_source TEXT NOT NULL DEFAULT '',
        date TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        cree_le TEXT NOT NULL
    );
    CREATE INDEX labo_signal_siren ON labo_signal (siren);
    """,
    # 3 — un labo recruté depuis la page « Recrutement » devient un prospect, un seul par SIREN
    """
    ALTER TABLE prospect ADD COLUMN siren TEXT;
    ALTER TABLE prospect ADD COLUMN motif_recrutement TEXT NOT NULL DEFAULT '';
    ALTER TABLE prospect ADD COLUMN distance_km REAL;
    ALTER TABLE prospect ADD COLUMN ref_structure TEXT;
    ALTER TABLE prospect ADD COLUMN recrute_le TEXT;
    CREATE UNIQUE INDEX prospect_siren ON prospect (siren) WHERE siren IS NOT NULL;
    """,
    # 4 — profils d'export enregistrés (plans/plan-export-terrain.md, lot 1) ; les profils intégrés sont dans le code
    """
    CREATE TABLE profil_export (
        id INTEGER PRIMARY KEY,
        export TEXT NOT NULL,                   -- mouvements (fichier client : lot 1 bis)
        nom TEXT NOT NULL,
        definition TEXT NOT NULL,               -- JSON validé par le modèle du profil (export_mouvements.Profil)
        cree_le TEXT NOT NULL,
        maj_le TEXT NOT NULL
    );
    CREATE UNIQUE INDEX profil_export_nom ON profil_export (export, lower(nom));
    """,
    # 5 — v5.3 (R4.7) : journal de toute ligne livrée à un client, quel que soit l'export (fichier, signaux, essai),
    # pour propager rectifications et oppositions (art. 19) ; ``livraison`` reste celui des commandes
    """
    CREATE TABLE envoi (
        id INTEGER PRIMARY KEY,
        export TEXT NOT NULL,                   -- fichier | signaux | essai
        destinataire TEXT NOT NULL,             -- nom du client tel qu'écrit sur le classeur (filigrane)
        client_id INTEGER REFERENCES client(id) ON DELETE SET NULL,
        commande_id INTEGER REFERENCES commande(id) ON DELETE SET NULL,
        commande TEXT NOT NULL DEFAULT '',
        extraction TEXT NOT NULL DEFAULT '',
        fichier TEXT NOT NULL,
        sha256 TEXT NOT NULL DEFAULT '',
        nb_lignes INTEGER NOT NULL DEFAULT 0,
        livre_le TEXT NOT NULL
    );
    CREATE TABLE envoi_ligne (
        envoi_id INTEGER NOT NULL REFERENCES envoi(id) ON DELETE CASCADE,
        id_ligne TEXT NOT NULL,                 -- id_structure (fichier) ou id_signal (signaux)
        id_structure TEXT NOT NULL,
        siret TEXT,
        telephone TEXT,                         -- chiffres seuls
        PRIMARY KEY (envoi_id, id_ligne)
    );
    CREATE INDEX envoi_ligne_structure ON envoi_ligne (id_structure);
    CREATE INDEX envoi_ligne_siret ON envoi_ligne (siret);
    CREATE INDEX envoi_ligne_telephone ON envoi_ligne (telephone);
    """,
]


def maintenant() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: Path | None = None) -> sqlite3.Connection:
    path = Path(path or CHEMIN)
    path.parent.mkdir(parents=True, exist_ok=True)
    # autocommit, transactions explicites ; check_same_thread=False : FastAPI peut ouvrir la connexion
    # (dépendance) et l'utiliser (route) dans deux threads différents ; elle n'est jamais partagée entre requêtes.
    con = sqlite3.connect(path, timeout=30, isolation_level=None, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=30000")
    migrate(con)
    pseudonymiser_oppositions(con)          # v5.3 (R1.8) : aucun numéro RPPS en clair dans la liste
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


# --- conversations (la base est la seule source ; le tableur XLSX n'est qu'un export) ------------

class ValeurInvalide(ValueError):
    pass


def lignes_conversations(con: sqlite3.Connection) -> list[dict[str, str]]:
    """Les conversations au format d'une ligne du tableur (clé « n° » comprise), pour les relances."""
    out = []
    for r in con.execute("SELECT * FROM conversation ORDER BY numero"):
        d = {"n°": str(r["numero"]), "_id": r["id"], "_prospect_id": r["prospect_id"]}
        d.update({c: r[c] or "" for c in CONVERSATION_COLONNES})
        out.append(d)
    return out


def _valider_champs(champs: dict[str, Any]) -> dict[str, str]:
    from .conversations import CHOIX

    inconnus = [k for k in champs if k not in CONVERSATION_COLONNES]
    if inconnus:
        raise ValeurInvalide(f"champ(s) inconnu(s) : {', '.join(inconnus)}")
    out = {}
    for k, v in champs.items():
        v = "" if v is None else str(v).strip()
        if v and k in CHOIX and v not in CHOIX[k]:
            raise ValeurInvalide(f"{k} : « {v} » n'est pas une valeur permise ({', '.join(CHOIX[k])})")
        out[k] = v
    return out


def creer_conversation(con: sqlite3.Connection, champs: dict[str, Any] | None = None,
                       prospect_id: int | None = None) -> int:
    data = _valider_champs(champs or {})
    if prospect_id is not None:
        p = con.execute("SELECT * FROM prospect WHERE id = ?", (prospect_id,)).fetchone()
        if not p:
            raise ValeurInvalide(f"prospect {prospect_id} introuvable")
        prefill = {"segment": p["segment"], "entreprise": p["entreprise"],
                   "interlocuteur": f"{p['prenom']} {p['nom']}".strip(), "courriel": p["courriel"],
                   "telephone": p["telephone"], "zone": p["zone"] or (
                       f"{p['code_postal']}:{p['rayon_km'] or 40:g}" if p["code_postal"] else ""),
                   "opposition": "oui" if p["opposition"] else ""}
        data = {**{k: v for k, v in prefill.items() if v}, **data}
    with transaction(con):
        numero = (con.execute("SELECT max(numero) FROM conversation").fetchone()[0] or 0) + 1
        cols = ["numero", "prospect_id", *data, "maj_le"]
        cur = con.execute(f"INSERT INTO conversation ({', '.join(chr(34) + c + chr(34) for c in cols)}) "
                          f"VALUES ({', '.join('?' * len(cols))})", (numero, prospect_id, *data.values(), maintenant()))
    return cur.lastrowid


def maj_conversation(con: sqlite3.Connection, id_: int, champs: dict[str, Any]) -> None:
    data = _valider_champs(champs)
    if not con.execute("SELECT 1 FROM conversation WHERE id = ?", (id_,)).fetchone():
        raise KeyError(id_)
    if data:
        sets = ", ".join(f'"{k}" = ?' for k in data)
        con.execute(f"UPDATE conversation SET {sets}, maj_le = ? WHERE id = ?", (*data.values(), maintenant(), id_))


def synthese(con: sqlite3.Connection) -> dict[str, Any]:
    """Les mêmes indicateurs que l'onglet « Synthèse » du tableur, et la décision du test."""
    from .conversations import OBJECTIF, OBJECTIONS, PREVENTE_COMPTEE, SEGMENTS, SEUIL_GO

    lignes = lignes_conversations(con)
    tenues = [r for r in lignes if r["date"]]
    prevendues = [r for r in lignes if r["prevente"] in PREVENTE_COMPTEE]

    def montant(r):
        try:
            return float(r["montant"].replace(",", ".") or 0)
        except ValueError:
            return 0.0

    n_prev = len(prevendues)
    decision = ("GO" if n_prev >= SEUIL_GO else "AJUSTER" if n_prev >= 1
                else "STOP" if len(tenues) >= OBJECTIF else "en cours")
    return {
        "objectif": OBJECTIF, "seuil_go": SEUIL_GO,
        "prospects_suivis": len(lignes),
        "conversations_tenues": len(tenues),
        "preventes": n_prev,
        "montant_prevendu_ht": round(sum(montant(r) for r in prevendues), 2),
        "devis_envoyes_sans_reponse": sum(r["prevente"] == "devis envoyé" for r in lignes),
        "oppositions": sum(r["opposition"] == "oui" for r in lignes),
        "interet_alerte_cessions": sum(r["interet_alerte_cessions"] == "oui" for r in lignes),
        "interet_licence": sum(r["interet_licence"] == "oui" for r in lignes),
        "decision": decision,
        "par_segment": [{"segment": s, "objectif": o, "suivis": sum(r["segment"] == s for r in lignes),
                         "tenues": sum(r["segment"] == s for r in tenues),
                         "preventes": sum(r["segment"] == s for r in prevendues)} for s, o in SEGMENTS.items()],
        "objections": {o: sum(r["objection_principale"] == o for r in lignes) for o in OBJECTIONS},
    }


# --- oppositions, numéros ------------------------------------------------------------------------

# v5.3 (R1.8) : la liste unique et minimale. Type « rpps » : la valeur est le **pseudonyme** du numéro
# (``pseudonyme.de``), jamais le numéro ; « telephone » : le numéro seul est retiré, pas la structure.
TYPES_OPPOSITION = ("rpps", "id_structure", "siret", "telephone")
_COLONNE_EXPORT = {"rpps": "rpps_pseudo", "id_structure": "id_structure", "siret": "siret", "telephone": "telephone"}


def valeur_opposition(type_: str, valeur: str) -> str:
    """Ce que la base garde : pseudonyme d'un numéro RPPS (déjà pseudonymisé : inchangé), SIRET sans espace,
    téléphone en chiffres seuls."""
    from . import pseudonyme

    v = valeur.strip()
    if type_ == "rpps":
        return v.lower() if re.fullmatch(r"[0-9a-fA-F]{64}", v) else pseudonyme.de(v)
    if type_ in ("siret", "telephone"):
        return re.sub(r"\D", "", v) if type_ == "telephone" else v.replace(" ", "")
    return v


def pseudonymiser_oppositions(con: sqlite3.Connection) -> int:
    """Remplace les numéros RPPS en clair encore présents (saisis avant la v5.3) par leur pseudonyme ; idempotent."""
    n = 0
    for r in con.execute("SELECT id, valeur FROM opposition WHERE type = 'rpps'").fetchall():
        v = valeur_opposition("rpps", r["valeur"])
        if v != r["valeur"]:
            if con.execute("SELECT 1 FROM opposition WHERE type = 'rpps' AND valeur = ?", (v,)).fetchone():
                con.execute("DELETE FROM opposition WHERE id = ?", (r["id"],))
            else:
                con.execute("UPDATE opposition SET valeur = ? WHERE id = ?", (v, r["id"]))
            n += 1
    return n


def exporter_oppositions(con: sqlite3.Connection, path: Path) -> Path:
    """La liste d'opposition de la base au format lu par ``opposition.load``
    (rpps_pseudo;id_structure;siret;telephone). Les anciennes oppositions par e-mail ne sont plus exportées (v5.3 :
    aucun e-mail n'est livré)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lignes = [";".join(_COLONNE_EXPORT.values())]
    for r in con.execute("SELECT type, valeur FROM opposition ORDER BY id"):
        if r["type"] not in _COLONNE_EXPORT:
            continue
        valeur = valeur_opposition(r["type"], r["valeur"]) or ""
        lignes.append(";".join(valeur.replace(";", "") if t == r["type"] else "" for t in TYPES_OPPOSITION))
    path.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return path


def prochain_numero(con: sqlite3.Connection, prefixe: str, annee: int | None = None) -> str:
    """« C2026-001 », « C2026-002 »… : premier numéro libre de l'année dans la table commande."""
    annee = annee or datetime.now().year
    base = f"{prefixe}{annee}-"
    nums = [int(r[0][len(base):]) for r in con.execute("SELECT numero FROM commande WHERE numero LIKE ?", (base + "%",))
            if r[0][len(base):].isdigit()]
    return f"{base}{(max(nums) if nums else 0) + 1:03d}"



# --- commandes et livraisons ----------------------------------------------------------------------

STATUTS_COMMANDE = ("brouillon", "devis_envoye", "payee", "livree", "annulee")


def enregistrer_livraison(con: sqlite3.Connection, commande_id: int, *, fichier: str, extraction: str,
                          ids: list[str], sha256: str = "") -> int:
    """Journal des livraisons : fichier produit, empreinte, structures livrées (anti-doublon des alertes)."""
    with transaction(con):
        cur = con.execute("INSERT INTO livraison (commande_id, extraction, fichier, sha256, nb_lignes, livre_le) "
                          "VALUES (?, ?, ?, ?, ?, ?)", (commande_id, extraction, fichier, sha256, len(ids), maintenant()))
        lid = cur.lastrowid
        con.executemany("INSERT OR IGNORE INTO livraison_ligne (livraison_id, id_structure) VALUES (?, ?)",
                        [(lid, i) for i in ids])
        con.execute("UPDATE commande SET maj_le = ? WHERE id = ?", (maintenant(), commande_id))
    return lid
