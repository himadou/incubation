"""Import de l'existant dans la base métier (plan v5, L1) : listes de prospects (CSV tenus à la main)
et tableur de suivi des conversations. Idempotent : relancer l'import met à jour sans dupliquer ;
une valeur déjà saisie n'est jamais effacée par une cellule vide.
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from . import DATA_DIR, store

log = logging.getLogger(__name__)

LISTES = {
    DATA_DIR / "linkedin" / "prospects.csv": "liste tenue à la main",
    DATA_DIR / "linkedin" / "prospects-candidats.csv": "Sirene (API Recherche d'entreprises, NAF 32.50A)",
}
PLACEHOLDER_PRENOM = "[Prénom]"


@dataclass
class Bilan:
    prospects_crees: int = 0
    prospects_maj: int = 0
    conversations_creees: int = 0
    conversations_maj: int = 0
    fichiers: list[str] = field(default_factory=list)


def importer_prospects(con: sqlite3.Connection, path: Path, source: str, bilan: Bilan) -> None:
    from .linkedin import lire_prospects

    for p in lire_prospects(path):
        if p.get("prenom") == PLACEHOLDER_PRENOM:          # contact pas encore trouvé sur LinkedIn
            p["prenom"] = ""
        p.setdefault("source", source)
        _, cree = store.upsert_prospect(con, p)
        if cree:
            bilan.prospects_crees += 1
        else:
            bilan.prospects_maj += 1
    bilan.fichiers.append(str(path))


def _prospect_de(con: sqlite3.Connection, r: dict) -> int | None:
    """Rattache une ligne du suivi à un prospect : même nom complet, sinon même entreprise (unique)."""
    nom = " ".join(r.get("interlocuteur", "").lower().split())
    if nom:
        hit = con.execute("SELECT id FROM prospect WHERE lower(trim(prenom || ' ' || nom)) = ?", (nom,)).fetchall()
        if len(hit) == 1:
            return hit[0]["id"]
    ent = r.get("entreprise", "").strip().lower()
    if ent:
        hit = con.execute("SELECT id FROM prospect WHERE lower(entreprise) = ?", (ent,)).fetchall()
        if len(hit) == 1:
            return hit[0]["id"]
    return None


def importer_suivi(con: sqlite3.Connection, path: Path, bilan: Bilan) -> None:
    from .relances import lire_suivi

    for r in lire_suivi(path):
        numero = int(float(r.get("n°") or 0))
        if not numero:
            continue
        data = {c: r[c] for c in store.CONVERSATION_COLONNES if r.get(c)}
        pid = _prospect_de(con, r)
        now = store.maintenant()
        exist = con.execute("SELECT id FROM conversation WHERE numero = ?", (numero,)).fetchone()
        if exist:
            sets = ", ".join(f'"{k}" = ?' for k in data)
            con.execute(f"UPDATE conversation SET {sets + ', ' if sets else ''}"
                        "prospect_id = coalesce(prospect_id, ?), maj_le = ? WHERE id = ?",
                        (*data.values(), pid, now, exist["id"]))
            bilan.conversations_maj += 1
        else:
            cols = ["numero", "prospect_id", *data, "maj_le"]
            con.execute(f"INSERT INTO conversation ({', '.join(chr(34) + c + chr(34) for c in cols)}) "
                        f"VALUES ({', '.join('?' * len(cols))})", (numero, pid, *data.values(), now))
            bilan.conversations_creees += 1
    bilan.fichiers.append(str(path))


def run(con: sqlite3.Connection | None = None, *, listes: dict[Path, str] | None = None,
        suivi: Path | None = None) -> Bilan:
    con = con or store.connect()
    bilan = Bilan()
    with store.transaction(con):
        for path, source in (listes if listes is not None else LISTES).items():
            if Path(path).exists():
                importer_prospects(con, Path(path), source, bilan)
        # La base est la seule source des conversations (plan v5) : un tableur n'est relu que si son
        # chemin est donné explicitement (reprise unique), pour ne pas écraser les saisies de l'interface.
        if suivi is not None:
            if not Path(suivi).exists():
                raise FileNotFoundError(f"{suivi} introuvable")
            importer_suivi(con, Path(suivi), bilan)
    log.info("Import : %s", bilan)
    return bilan
