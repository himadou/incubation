"""Relances par SMS, tirées du tableur de suivi des conversations.

Prudence (à faire valider par un avocat) : la prospection par SMS relève de l'article L34-5 du code
des postes et des communications électroniques, et le mobile d'un gérant est souvent personnel. On
n'envoie donc **aucun SMS à froid** : pas de SMS pour la relance du premier contact, seulement après
une conversation (suite de l'échange, fiche d'offre, devis), vers un numéro **mobile**, avec
« STOP » pour refuser. Tout refus : ``opposition`` = oui.

Chaque SMS est court (2 segments au plus) ; l'encodage est calculé : un caractère hors de
l'alphabet GSM (ê, â, î, ô, û, ç, guillemets typographiques…) fait passer à 70 caractères par segment.
Envoi à la main depuis votre téléphone ; aucun lien de suivi.
"""

from __future__ import annotations

import csv
import logging
from datetime import date
from pathlib import Path

from . import DATA_DIR
from .enrich.phones import normalise
from .relances import SUIVI, _zone, lire_suivi, type_relance

log = logging.getLogger(__name__)

# Alphabet GSM 03.38 (table de base) et caractères comptant double (table d'extension)
GSM_BASE = set("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZ"
               "ÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà")
GSM_EXT = set("^{}\\[~]|€")
MAX_SEGMENTS = 2
COLONNES_SORTIE = ["n°", "entreprise", "interlocuteur", "telephone", "type", "sms", "caracteres", "encodage",
                   "segments", "remarque"]
TYPES = {
    "apres_conversation": "Suite de la conversation (extrait envoyé)",
    "documentation": "Suite de l'envoi de la fiche d'offre",
    "devis": "Relance du devis",
}


def segments(text: str) -> tuple[str, int, int]:
    """(encodage, longueur comptée, nombre de segments)."""
    if all(c in GSM_BASE or c in GSM_EXT for c in text):
        n = sum(2 if c in GSM_EXT else 1 for c in text)
        return "GSM-7", n, 1 if n <= 160 else -(-n // 153)
    n = len(text.encode("utf-16-le")) // 2
    return "UCS-2", n, 1 if n <= 70 else -(-n // 67)


SANS_GSM = str.maketrans({"ô": "o", "ê": "e", "â": "a", "î": "i", "û": "u", "ç": "c", "ë": "e", "ï": "i",
                          "Ô": "O", "Ê": "E", "Â": "A", "Î": "I", "Û": "U", "œ": "oe", "’": "'", "«": '"', "»": '"'})


def gsm(text: str) -> str:
    """Remplace les rares caractères hors alphabet GSM (« Côte-d'Or » → « Cote-d'Or ») ; é, è, à sont conservés."""
    return text.translate(SANS_GSM).replace("\u00a0", " ")


def texte(kind: str, r: dict, vendeur: dict) -> str:
    return gsm(_texte(kind, r, vendeur))


def _texte(kind: str, r: dict, vendeur: dict) -> str:
    moi = vendeur.get("nom", "[Votre nom]")
    prenom = (r.get("interlocuteur", "").split() or [""])[0]
    bonjour = f"Bonjour {prenom}," if prenom else "Bonjour,"
    prix = r.get("prix_annonce", "")
    stop = "Répondez STOP pour ne plus recevoir de message."   # sans ê : reste en GSM-7
    if kind == "apres_conversation":
        return (f"{bonjour} c'est {moi}. Je vous ai envoyé par mail l'extrait des cabinets dentaires {_zone(r)}. "
                f"Je vous rappelle cette semaine pour en parler ? {stop}")
    if kind == "documentation":
        return (f"{bonjour} c'est {moi}. Je vous ai envoyé par mail la fiche du fichier des cabinets dentaires. "
                f"Des questions ? Je peux aussi vous envoyer un extrait de votre zone. {stop}")
    montant = f" ({prix} € HT)" if prix else ""
    return (f"{bonjour} c'est {moi}. Avez-vous des questions sur le devis{montant} du fichier des cabinets "
            f"dentaires ? Le lien de paiement est dans le mail du devis. {stop}")


def build(suivi: Path | None = None, *, out_dir: Path | None = None) -> Path:
    from .vente import vendeur as charger_vendeur

    path = suivi or SUIVI
    if not path.exists():
        raise FileNotFoundError(f"{path} introuvable : uv run prospection suivi-conversations")
    v = charger_vendeur()["vendeur"]
    out = out_dir or DATA_DIR / "out" / "relances" / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    lignes, blocs = [], []
    for r in lire_suivi(path):
        kind = type_relance(r)
        if kind is None or kind == "premier_contact":     # pas de SMS à froid
            continue
        e164, ok, typ = normalise(r.get("telephone", ""))
        remarque = ""
        if not r.get("telephone"):
            remarque = "téléphone manquant dans le suivi"
        elif not ok or typ != "mobile":
            remarque = "pas un numéro mobile : appeler ou écrire plutôt"
        sms = texte(kind, r, v)
        enc, n, seg = segments(sms)
        if seg > MAX_SEGMENTS:
            remarque = (remarque + " ; " if remarque else "") + f"trop long ({seg} segments) : raccourcir"
        lignes.append({"n°": r.get("n°"), "entreprise": r.get("entreprise"), "interlocuteur": r.get("interlocuteur"),
                       "telephone": e164 or r.get("telephone"), "type": TYPES[kind], "sms": sms, "caracteres": n,
                       "encodage": enc, "segments": seg, "remarque": remarque})
        if remarque.startswith(("pas un numéro", "téléphone manquant")):
            continue
        blocs.append(f"## {r.get('n°')} · {r.get('entreprise') or '—'} · {TYPES[kind]}\n\n"
                     f"À : {e164} · {n} caractères, {enc}, {seg} segment(s)\n\n> {sms}\n")
    with (out / "relances-sms.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLONNES_SORTIE, delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    (out / "relances-sms.md").write_text(
        "# Relances par SMS\n\nSeulement après une conversation, vers un mobile ; aucun SMS à froid "
        "(règle prudente, à faire valider par un avocat). Envoi à la main. Toute réponse « STOP » ou tout refus : "
        "`opposition` = oui dans le suivi, le jour même.\n\n" + "\n---\n\n".join(blocs), encoding="utf-8")
    log.info("%d SMS préparé(s) -> %s", len(blocs), out)
    return out
