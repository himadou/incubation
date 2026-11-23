"""Corrections manuelles sourcées : ``data/contacts-manuels.csv`` (tenu à la main, jamais écrasé).

Chaque ligne est un fait vérifié par une personne : un contact à **ajouter** (site de l'organisme
gestionnaire d'un centre, fichier transmis par un gestionnaire avec autorisation écrite, retour ou
appel d'un client) ou une valeur à **invalider** (numéro signalé faux). Règles :

- contrôles : structure connue (``id_structure``, ou ``finess`` pour toutes les structures du site),
  champ, action et motif connus, téléphone valide, e-mail bien formé, date présente et pas future ;
  ``source_url`` obligatoire pour un site (domaines d'annuaires et de plateformes refusés),
  ``reference_autorisation`` obligatoire pour un fichier de gestionnaire. Les refus vont dans
  ``manuel_rejets`` avec leur motif ; rien n'est livré en silence ;
- une valeur ajoutée est une ligne d'``enrichissement`` (méthode ``manuel``, confiance B), de
  priorité la plus basse : une valeur officielle (RPPS, FINESS, Ameli) passe toujours avant, et
  un désaccord est noté dans ``manuel_conflits`` ;
- ``invalider`` retire la valeur livrée (``manuel_invalides``, appliqué par ``correction.resolve``) ;
  les colonnes ``*_rpps`` ne changent jamais ;
- une vérification plus vieille que ``EXPIRATION_MOIS`` (hypothèse) n'est plus livrée.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import duckdb

from .. import DATA_DIR
from ..export import date_courte
from . import add_rows, phones
from .email import syntax_ok

METHODE = "manuel"
FICHIER = DATA_DIR / "contacts-manuels.csv"
COLONNES = ["id_structure", "finess", "champ", "valeur", "action", "motif", "source_url",
            "reference_autorisation", "date_verification", "auteur", "commentaire"]
CHAMPS = ("telephone", "email")
ACTIONS = ("ajouter", "invalider")
MOTIF_SITE = "site de l'organisme gestionnaire"
MOTIF_FICHIER = "fichier de l'organisme gestionnaire (autorisation écrite)"
MOTIF_AMELI = "annuaire santé Ameli (rapprochement vérifié à la main)"
MOTIFS = (MOTIF_SITE, MOTIF_FICHIER, MOTIF_AMELI, "retour client", "appel du client")
EXPIRATION_MOIS = 6           # hypothèse : durée de validité d'une vérification manuelle
DOMAINES_EXCLUS = ("google.", "goo.gl", "pagesjaunes.", "doctolib.", "ordre-chirurgiens-dentistes.",
                   "oncd.", "facebook.", "linkedin.")


def ensure_file(path: Path | None = None) -> Path:
    """Crée le fichier vide (en-tête seulement) s'il n'existe pas ; ne le réécrit jamais."""
    path = path or FICHIER
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, delimiter=";").writerow(COLONNES)
    return path


def lire(path: Path | None = None) -> list[dict[str, str]]:
    path = ensure_file(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in csv.DictReader(f, delimiter=";")]


def cle(champ: str, valeur: str | None) -> str:
    """Clé de comparaison : 9 derniers chiffres d'un téléphone, e-mail en minuscules."""
    if not valeur:
        return ""
    if champ == "telephone":
        return "".join(c for c in valeur if c.isdigit())[-9:]
    return valeur.strip().lower()


def _domaine_exclu(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(d in host for d in DOMAINES_EXCLUS)


def _mois_entre(debut: date, fin: date) -> int:
    return (fin.year - debut.year) * 12 + fin.month - debut.month - (fin.day < debut.day)


def controler(row: dict[str, str], today: date) -> str | None:
    """Motif de rejet, ou None si la ligne est recevable (hors existence de la structure)."""
    if not row.get("id_structure") and not row.get("finess"):
        return "ni id_structure ni finess"
    champ, action, motif = row.get("champ"), row.get("action"), row.get("motif")
    if champ not in CHAMPS:
        return f"champ inconnu : {champ!r}"
    if action not in ACTIONS:
        return f"action inconnue : {action!r}"
    if motif not in MOTIFS:
        return f"motif inconnu : {motif!r}"
    try:
        jour = date.fromisoformat(row.get("date_verification", ""))
    except ValueError:
        return "date_verification absente ou invalide (AAAA-MM-JJ)"
    if jour > today:
        return "date_verification dans le futur"
    if _mois_entre(jour, today) >= EXPIRATION_MOIS:
        return f"vérification de plus de {EXPIRATION_MOIS} mois : à refaire"
    url = row.get("source_url", "")
    if url and _domaine_exclu(url):
        return "source exclue (annuaire, plateforme ou moteur de recherche)"
    if motif == MOTIF_SITE and not url:
        return "source_url obligatoire pour un site"
    if motif == MOTIF_FICHIER and not row.get("reference_autorisation"):
        return "reference_autorisation obligatoire pour un fichier de gestionnaire"
    valeur = row.get("valeur", "")
    if action == "ajouter":
        if not valeur:
            return "valeur absente"
        if champ == "telephone" and not phones.normalise(valeur)[1]:
            return "téléphone invalide"
        if champ == "email" and not syntax_ok(valeur):
            return "e-mail mal formé"
    return None


def source(row: dict[str, str]) -> str:
    detail = row.get("source_url") or row.get("reference_autorisation")
    return (f"Vérification manuelle – {row['motif']} – vérifié le {date_courte(row['date_verification'])}"
            + (f" ({detail})" if detail else ""))


def reset(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE OR REPLACE TABLE manuel_rejets (ligne INTEGER, id_structure VARCHAR, motif VARCHAR)")
    con.execute("CREATE OR REPLACE TABLE manuel_conflits (id_structure VARCHAR, champ VARCHAR, valeur_manuelle VARCHAR, "
                "valeur_officielle VARCHAR, source_officielle VARCHAR)")
    con.execute("CREATE OR REPLACE TABLE manuel_invalides (id_structure VARCHAR, champ VARCHAR, cle VARCHAR)")


def enrich(con: duckdb.DuckDBPyConnection, *, table: str = "structures", path: Path | None = None,
           today: date | None = None) -> dict[str, int]:
    """Applique le fichier manuel ; renvoie les comptes (ajoutés, invalidés, rejetés, conflits)."""
    reset(con)
    today = today or date.today()
    rows = lire(path)
    par_finess: dict[str, list[str]] = {}
    for sid, f in con.execute(f"SELECT id_structure, finess_site FROM {table} WHERE finess_site IS NOT NULL").fetchall():
        par_finess.setdefault(f, []).append(sid)
    connues = {r[0] for r in con.execute(f"SELECT id_structure FROM {table}").fetchall()}
    ajouts, invalides, rejets = [], [], []
    for n, row in enumerate(rows, start=2):                       # n = numéro de ligne dans le fichier
        motif = controler(row, today)
        ids = [row["id_structure"]] if row.get("id_structure") else par_finess.get(row.get("finess", ""), [])
        ids = [i for i in ids if i in connues]
        if motif is None and not ids:
            motif = "structure inconnue dans l'extraction RPPS courante"
        if motif:
            rejets.append((n, row.get("id_structure") or row.get("finess"), motif))
            continue
        for sid in ids:
            if row["action"] == "ajouter":
                ajouts.append((sid, row["champ"], row["valeur"], source(row), METHODE,
                               date.fromisoformat(row["date_verification"]), "B"))
            else:
                invalides.append((sid, row["champ"], cle(row["champ"], row.get("valeur"))))
    if rejets:
        con.executemany("INSERT INTO manuel_rejets VALUES (?, ?, ?)", rejets)
    if invalides:
        con.executemany("INSERT INTO manuel_invalides VALUES (?, ?, ?)", invalides)
    # désaccords avec une valeur officielle (qui reste prioritaire)
    officielles = {}
    for sid, champ, valeur, src in con.execute(f"""
        SELECT id_structure, 'telephone', telephone_rpps, 'RPPS' FROM {table} WHERE telephone_rpps IS NOT NULL
        UNION ALL SELECT id_structure, 'email', email_rpps, 'RPPS' FROM {table} WHERE email_rpps IS NOT NULL
        UNION ALL SELECT id_structure, champ, valeur, source FROM enrichissement
                  WHERE champ IN ('telephone', 'email') AND methode <> '{METHODE}'
    """).fetchall():
        officielles.setdefault((sid, champ), []).append((valeur, src))
    conflits = [(sid, champ, v, ov, osrc)
                for sid, champ, v, *_ in ajouts
                for ov, osrc in officielles.get((sid, champ), [])
                if cle(champ, ov) != cle(champ, v)]
    if conflits:
        con.executemany("INSERT INTO manuel_conflits VALUES (?, ?, ?, ?, ?)", conflits)
    return {"ajoutes": add_rows(con, ajouts), "invalides": len(invalides), "rejetes": len(rejets),
            "conflits": len(conflits)}
