"""Traçabilité des livraisons (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R4.7).

- **Journal** : chaque ligne livrée à un client, quel que soit l'export (fichier de zone, signaux, essai), a une ligne
  dans ``envoi_ligne`` (tables de la migration 5) : identifiant de la ligne, structure, SIRET, téléphone livré. Rien
  d'autre : ni nom, ni numéro RPPS.
- **Filigrane** : le destinataire est écrit sur la feuille de garde et dans les propriétés du classeur (``filigraner``).
- **Propagation (art. 19 RGPD)** : une opposition enregistrée donne la liste des clients qui ont reçu une ligne visée
  (``destinataires``) et un brouillon de courriel par client (``brouillons``), **jamais envoyé** par l'outil.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import date
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path
from typing import Iterable

from . import DATA_DIR, store

EXPORTS = ("fichier", "signaux", "concurrents", "tournees", "essai")


def _chiffres(tel: str | None) -> str | None:
    d = re.sub(r"\D", "", tel or "")
    return d[-9:] if len(d) >= 9 else None


def filigraner(wb, destinataire: str | None, commande: str | None = None) -> None:
    """Propriétés du classeur : licence du destinataire (la feuille de garde le dit aussi)."""
    if destinataire:
        wb.properties.description = f"Licence : {destinataire}" + (f", commande {commande}" if commande else "")
        wb.properties.keywords = f"destinataire={destinataire}"


def enregistrer(con: sqlite3.Connection, export: str, *, destinataire: str, fichier: str,
                lignes: Iterable[dict], extraction: str = "", client_id: int | None = None,
                commande_id: int | None = None, commande: str = "", sha256: str = "") -> int:
    """Inscrit une livraison et chacune de ses lignes ({id_ligne, id_structure, siret, telephone}). Renvoie l'id."""
    if export not in EXPORTS:
        raise ValueError(f"export inconnu : {export}")
    if not destinataire.strip():
        raise ValueError("une livraison a toujours un destinataire")
    lignes = list(lignes)
    with store.transaction(con):
        cur = con.execute(
            "INSERT INTO envoi (export, destinataire, client_id, commande_id, commande, extraction, fichier, sha256, "
            "nb_lignes, livre_le) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (export, destinataire.strip(), client_id, commande_id, commande or "", extraction or "", fichier, sha256,
             len(lignes), store.maintenant()))
        eid = cur.lastrowid
        con.executemany("INSERT OR IGNORE INTO envoi_ligne (envoi_id, id_ligne, id_structure, siret, telephone) "
                        "VALUES (?, ?, ?, ?, ?)",
                        [(eid, str(x.get("id_ligne") or x["id_structure"]), x["id_structure"],
                          (x.get("siret") or "").replace(" ", "") or None, _chiffres(x.get("telephone")))
                         for x in lignes])
    return eid


def structures_du_praticien(pseudo: str) -> set[str]:
    """Structures où exerce le praticien de pseudonyme ``pseudo`` (historique courant), pour une opposition par
    numéro RPPS (gardé seulement sous son pseudonyme)."""
    import duckdb

    from . import historique, pseudonyme

    d = historique.courant()
    if not d or not (d / "structure.parquet").exists():
        return set()
    con = duckdb.connect()
    try:
        rows = con.execute(f"SELECT id_structure, rpps_praticiens FROM read_parquet('{d / 'structure.parquet'}')"
                           ).fetchall()
    finally:
        con.close()
    return {i for i, rpps in rows if any(pseudonyme.de(r) == pseudo for r in rpps or [])}


def _lignes_visees(con: sqlite3.Connection, type_: str, valeur: str) -> list[sqlite3.Row]:
    sql = ("SELECT l.*, e.export, e.destinataire, e.client_id, e.commande, e.fichier, e.livre_le "
           "FROM envoi_ligne l JOIN envoi e ON e.id = l.envoi_id WHERE ")
    if type_ == "id_structure":
        return con.execute(sql + "l.id_structure = ?", (valeur,)).fetchall()
    if type_ == "siret":
        return con.execute(sql + "(l.siret = ? OR substr(l.siret, 1, 9) = ?)", (valeur, valeur[:9])).fetchall() \
            if len(valeur) == 9 else con.execute(sql + "l.siret = ?", (valeur,)).fetchall()
    if type_ == "telephone":
        return con.execute(sql + "l.telephone = ?", (_chiffres(valeur),)).fetchall()
    if type_ == "rpps":
        ids = sorted(structures_du_praticien(valeur))
        if not ids:
            return []
        return con.execute(sql + f"l.id_structure IN ({','.join('?' * len(ids))})", ids).fetchall()
    return []


def destinataires(con: sqlite3.Connection, opposition_id: int) -> list[dict]:
    """Clients qui ont reçu au moins une ligne visée par l'opposition : un élément par destinataire, avec ses
    livraisons et les identifiants de lignes à retirer."""
    o = con.execute("SELECT * FROM opposition WHERE id = ?", (opposition_id,)).fetchone()
    if o is None:
        raise LookupError(f"opposition {opposition_id} inconnue")
    par: dict[tuple, dict] = {}
    for r in _lignes_visees(con, o["type"], o["valeur"]):
        cle = (r["client_id"], r["destinataire"])
        d = par.setdefault(cle, {"destinataire": r["destinataire"], "client_id": r["client_id"], "courriel": None,
                                 "livraisons": {}, "lignes": set()})
        d["livraisons"][r["envoi_id"]] = {"envoi_id": r["envoi_id"], "export": r["export"], "fichier": r["fichier"],
                                          "commande": r["commande"], "livre_le": r["livre_le"]}
        d["lignes"].add(r["id_ligne"])
    out = []
    for d in par.values():
        if d["client_id"]:
            c = con.execute("SELECT courriel FROM client WHERE id = ?", (d["client_id"],)).fetchone()
            d["courriel"] = (c["courriel"] or None) if c else None
        out.append({**d, "livraisons": sorted(d["livraisons"].values(), key=lambda x: x["envoi_id"]),
                    "lignes": sorted(d["lignes"])})
    return sorted(out, key=lambda d: d["destinataire"].lower())


def brouillons(con: sqlite3.Connection, opposition_id: int, *, dossier: Path | None = None) -> list[Path]:
    """Un brouillon ``.eml`` par destinataire dans ``data/out/propagation/opposition-<id>/`` : à relire et envoyer à
    la main. Neutre : la ligne à retirer est désignée par son identifiant et le fichier, jamais par un nom."""
    from .vente import vendeur

    v = vendeur()["vendeur"]
    dests = destinataires(con, opposition_id)
    out = dossier or DATA_DIR / "out" / "propagation" / f"opposition-{opposition_id}"
    out.mkdir(parents=True, exist_ok=True)
    chemins = []
    for k, d in enumerate(dests, start=1):
        fichiers = "\n".join(f"- {x['fichier'].rsplit('/', 1)[-1]} (livré le {x['livre_le'][:10]}"
                             + (f", commande {x['commande']}" if x["commande"] else "") + ")" for x in d["livraisons"])
        corps = (
            "Bonjour,\n\n"
            "Une structure qui figure dans un fichier que nous vous avons livré a demandé à ne plus être contactée.\n\n"
            f"Fichier(s) concerné(s) :\n{fichiers}\n\n"
            "Identifiant(s) de la ligne à retirer (colonne masquée « id_structure » ou « id_signal ») :\n"
            + "\n".join(f"- {x}" for x in d["lignes"]) + "\n\n"
            "Merci de retirer cette ligne de vos fichiers et de vos outils, et de ne plus contacter cette structure. "
            "Elle n'apparaîtra plus dans les prochaines livraisons.\n\n"
            f"Bien cordialement,\n{v.get('nom', '')}\n")
        msg = EmailMessage()
        msg["From"] = formataddr((v.get("nom", ""), v.get("email", "")))
        if d["courriel"]:
            msg["To"] = formataddr((d["destinataire"], d["courriel"]))
        msg["Subject"] = "Opposition à retirer de vos fichiers"
        msg["X-Unsent"] = "1"
        msg.set_content(corps)
        slug = re.sub(r"[^a-z0-9]+", "-", d["destinataire"].lower()).strip("-")[:40] or "client"
        p = out / f"{k:02d}-{slug}-{date.today().isoformat()}.eml"
        p.write_bytes(bytes(msg))
        chemins.append(p)
    return chemins
