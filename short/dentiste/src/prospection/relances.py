"""Relances par courriel, à partir du tableur de suivi des conversations (docs/script-conversations.md).

Pour chaque ligne du tableur, le type de courriel découle de son état :

- ``opposition`` = oui, prévente signée ou payée, ou ``prochaine_action`` = rien : aucun courriel ;
- ``prevente`` = devis envoyé : relance du devis ;
- ``prochaine_action`` = envoyer documentation : fiche d'offre ;
- conversation tenue (``date`` remplie) : suivi de l'échange, avec l'extrait promis ;
- pas encore de conversation : relance du premier contact, **une seule** (``relance_envoyee`` = oui
  l'empêche, y compris si la relance a été faite sur LinkedIn).

Sortie : un brouillon ``.eml`` par courriel (à ouvrir dans le logiciel de messagerie, relire, joindre
les pièces et envoyer à la main), plus un CSV et un Markdown récapitulatifs. Aucun envoi automatique,
aucun pixel ni lien de suivi. Chaque courriel porte l'origine du contact et un moyen de refuser.
"""

from __future__ import annotations

import csv
import logging
from datetime import date, datetime
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from openpyxl import load_workbook

from . import DATA_DIR
from .conversations import CHEMIN as SUIVI
from .geo import dans_departements

log = logging.getLogger(__name__)

TYPES = {
    "premier_contact": "Relance du premier contact (une seule)",
    "apres_conversation": "Suivi de la conversation, avec l'extrait promis",
    "documentation": "Envoi de la fiche d'offre",
    "devis": "Relance du devis",
}
PIECES = {
    "premier_contact": "",
    "apres_conversation": "Extrait : uv run prospection gratuit --depts <zone> (ou --rayon CP:KM)",
    "documentation": "Fiche d'offre : uv run prospection fiche-offre (data/out/fiche-offre.pdf)",
    "devis": "Devis PDF déjà envoyé + lien de paiement Stripe du montant (docs/liens-paiement-stripe.md)",
}
COLONNES_SORTIE = ["n°", "entreprise", "interlocuteur", "courriel", "type", "a_envoyer_le", "objet", "pieces_jointes",
                   "fichier_eml", "remarque"]


def _txt(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (datetime, date)):
        return v.strftime("%d/%m/%Y")
    return str(v).strip()


def type_relance(r: dict) -> str | None:
    if r.get("opposition", "").lower() == "oui":
        return None
    prevente, action = r.get("prevente", "").lower(), r.get("prochaine_action", "").lower()
    if prevente in ("devis signé", "payé") or action == "rien":
        return None
    if prevente == "devis envoyé" or action == "relancer devis":
        return "devis"
    if action == "envoyer documentation":
        return "documentation"
    if r.get("date") or action == "envoyer extrait":
        return "apres_conversation"
    if r.get("relance_envoyee", "").lower() == "oui":
        return None
    return "premier_contact"


def _bonjour(r: dict) -> str:
    nom = r.get("interlocuteur", "").split()
    return f"Bonjour {nom[0]}," if nom else "Bonjour,"


def _zone(r: dict) -> str:
    z = r.get("zone", "")
    if not z:
        return "dans votre zone"
    if ":" in z:
        cp, km = z.split(":", 1)
        return f"dans un rayon de {km.strip()} km autour de {cp.strip()}"
    return dans_departements([x.strip() for x in z.split(",") if x.strip()])


def contenu(kind: str, r: dict, vendeur: dict) -> tuple[str, str]:
    zone, sites = _zone(r), r.get("sites_zone", "")
    chiffre = f" ({sites} cabinets distincts)" if sites else ""
    prix = r.get("prix_annonce", "")
    if kind == "premier_contact":
        objet = f"Cabinets dentaires {zone} : 20 minutes d'échange ?"
        corps = (
            f"{_bonjour(r)}\n\n"
            "Je me permets une seule relance après mon premier message. Je prépare un fichier des cabinets "
            "dentaires mis à jour chaque jour à partir des données officielles (RPPS – Annuaire Santé) : on voit "
            "quels cabinets apparaissent ou déménagent, avec leur adresse, leur type et leur SIRET.\n\n"
            f"Avant de le lancer, je cherche à comprendre comment vous trouvez vos nouveaux cabinets {zone}"
            f"{chiffre}. Auriez-vous 20 minutes cette semaine ou la suivante ? En échange, je vous envoie un "
            "extrait de la liste de votre zone, sans engagement.\n\n"
            "Si le sujet ne vous concerne pas, pas de souci : je ne vous recontacterai pas."
        )
    elif kind == "apres_conversation":
        objet = f"Suite à notre échange : les cabinets dentaires {zone}"
        offre = (f"Le fichier complet de cette zone est à {prix} € HT, livré sous un jour ouvré après paiement ; "
                 "les mises à jour ou l'alerte sont en option à 19 € par mois. " if prix else "")
        corps = (
            f"{_bonjour(r)}\n\n"
            "Merci pour notre échange. Comme convenu, vous trouverez en pièce jointe un extrait de 20 lignes des "
            f"cabinets dentaires {zone}{chiffre}, avec la feuille de remplissage qui indique, pour chaque "
            "champ, la part renseignée et sa source.\n\n"
            f"{offre}Si cela vous convient, je vous envoie le devis et le lien de paiement.\n\n"
            "Et si quelqu'un de votre réseau pourrait être concerné, je suis preneur de son nom."
        )
    elif kind == "documentation":
        objet = "La présentation du fichier des cabinets dentaires"
        corps = (
            f"{_bonjour(r)}\n\n"
            "Comme convenu, voici la fiche de présentation du fichier des cabinets dentaires (en pièce jointe) : "
            "ce qu'il contient, d'où viennent les données, les prix et ce que je ne fais pas.\n\n"
            f"Pour les cabinets {zone}{chiffre}, je peux aussi vous envoyer un extrait de 20 lignes pour juger sur pièce. "
            "Je vous propose d'en reparler quelques minutes la semaine prochaine : quel moment vous arrange ?"
        )
    else:
        objet = f"Votre devis pour le fichier des cabinets dentaires {zone}"
        montant = f" ({prix} € HT)" if prix else ""
        corps = (
            f"{_bonjour(r)}\n\n"
            f"Je reviens vers vous au sujet du devis{montant} envoyé pour le fichier des cabinets dentaires "
            f"{zone}. Avez-vous des questions, ou un point à ajuster (zone, période, formule) ?\n\n"
            "Si cela vous convient, le paiement se fait par le lien joint au devis ; le fichier vous est envoyé "
            "sous un jour ouvré. Le devis reste valable 30 jours.\n\n"
            "Si ce n'est pas le bon moment, dites-le-moi simplement : je ne relancerai pas."
        )
    v = vendeur
    signature = "\n".join(x for x in [
        v.get("nom", ""), v.get("email", ""), v.get("telephone", ""),
    ] if x)
    pied = (
        f"{v.get('nom', '')} traite vos coordonnées professionnelles pour vous présenter ce service (intérêt "
        "légitime). Elles proviennent de votre profil professionnel ou de notre échange. Vous pouvez vous opposer "
        f"à tout nouveau contact, et accéder à vos données ou les faire effacer, en répondant à ce message "
        f"ou en écrivant à {v.get('email', '')}. Réclamation possible auprès de la CNIL (cnil.fr)."
    )
    return objet, f"{corps}\n\nBien cordialement,\n\n{signature}\n\n--\n{pied}\n"


def lire_suivi(path: Path) -> list[dict]:
    ws = load_workbook(path, data_only=True)["Conversations"]
    rows = ws.iter_rows(values_only=True)
    header = [str(h) for h in next(rows)]
    out = []
    for values in rows:
        r = {h: _txt(v) for h, v in zip(header, values)}
        if any(r.get(k) for k in ("entreprise", "interlocuteur", "courriel", "telephone")):
            out.append(r)
    return out


def charger_suivi(suivi: Path | None = None) -> list[dict]:
    """Les lignes du suivi : depuis la base locale (source unique, plan v5) ; depuis un tableur XLSX
    seulement si son chemin est donné explicitement."""
    if suivi is not None:
        if not Path(suivi).exists():
            raise FileNotFoundError(f"{suivi} introuvable")
        return lire_suivi(Path(suivi))
    from . import store

    con = store.connect()
    try:
        return store.lignes_conversations(con)
    finally:
        con.close()


def build(suivi: Path | None = None, *, out_dir: Path | None = None) -> Path:
    from .vente import vendeur as charger_vendeur

    lignes_suivi = charger_suivi(suivi)
    v = charger_vendeur()["vendeur"]
    out = out_dir or DATA_DIR / "out" / "relances" / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    lignes, blocs = [], []
    for r in lignes_suivi:
        kind = type_relance(r)
        base = {"n°": r.get("n°"), "entreprise": r.get("entreprise"), "interlocuteur": r.get("interlocuteur"),
                "courriel": r.get("courriel")}
        if kind is None:
            continue
        objet, corps = contenu(kind, r, v)
        remarque = "" if r.get("courriel") else "courriel manquant dans le suivi"
        msg = EmailMessage()
        msg["From"] = formataddr((v.get("nom", ""), v.get("email", "")))
        if r.get("courriel"):
            msg["To"] = formataddr((r.get("interlocuteur", ""), r["courriel"]))
        msg["Subject"] = objet
        msg["X-Unsent"] = "1"                       # ouvert comme brouillon par Outlook ; ignoré ailleurs
        msg.set_content(corps)
        eml = out / f"{int(float(r.get('n°') or 0)):02d}-{kind}.eml"
        eml.write_bytes(bytes(msg))
        lignes.append({**base, "type": TYPES[kind], "a_envoyer_le": r.get("date_relance") or "dès que possible",
                       "objet": objet, "pieces_jointes": PIECES[kind], "fichier_eml": eml.name, "remarque": remarque})
        blocs.append(f"## {r.get('n°')} · {r.get('entreprise') or '—'} · {TYPES[kind]}\n\n"
                     f"À : {r.get('courriel') or '(courriel manquant)'} · à envoyer le "
                     f"{r.get('date_relance') or 'dès que possible'}\n\n"
                     + (f"Pièce jointe : {PIECES[kind]}\n\n" if PIECES[kind] else "")
                     + f"**Objet : {objet}**\n\n{corps}")
    with (out / "relances-courriel.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLONNES_SORTIE, delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    (out / "relances-courriel.md").write_text(
        "# Relances par courriel\n\nBrouillons à relire, compléter (pièces jointes) et envoyer à la main. "
        "Après l'envoi : mettre `relance_envoyee` à « oui » dans le suivi.\n\n" + "\n---\n\n".join(blocs),
        encoding="utf-8")
    log.info("%d courriel(s) préparé(s) -> %s", len(lignes), out)
    return out
