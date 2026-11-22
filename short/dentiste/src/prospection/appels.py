"""Relances par téléphone : fiche d'appels tirée du tableur de suivi (docs/script-conversations.md).

Même règle que les courriels (``relances.type_relance``) : le type d'appel découle de l'état de la
ligne, et la relance du premier contact n'a lieu **qu'une fois**, quel que soit le canal
(``relance_envoyee``). Pour chaque appel : l'accroche, la suite selon la réponse, le message à laisser
sur le répondeur (≈ 20 secondes) et ce qu'il faut noter ensuite.

Règles (§3.14) : entre professionnels, le démarchage téléphonique reste possible, mais tout refus est
noté et respecté immédiatement (colonne ``opposition``). Dire qui appelle, pourquoi, d'où vient le
numéro, et qu'on peut refuser. Aucune promesse de résultat, aucun avantage suggéré aux dentistes.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import DATA_DIR
from .relances import SUIVI, _zone, lire_suivi, type_relance

log = logging.getLogger(__name__)

TYPES = {
    "premier_contact": "Relance du premier contact (une seule)",
    "apres_conversation": "Suite de la conversation (extrait envoyé)",
    "documentation": "Suite de l'envoi de la fiche d'offre",
    "devis": "Relance du devis",
}
COLONNES_SORTIE = ["n°", "entreprise", "interlocuteur", "telephone", "type", "a_appeler_le", "accroche",
                   "si_oui", "si_non", "repondeur", "a_noter", "remarque"]
A_NOTER = ("Dans le suivi : `relance_envoyee` = oui (premier contact) ; `prochaine_action` (relancer, envoyer "
           "extrait, envoyer documentation, relancer devis, rien) ; `date_relance` ; `prevente` ; et "
           "`opposition` = oui au moindre refus. Résultat de l'appel (joint, répondeur, pas joint) dans `notes`.")


@dataclass
class Appel:
    accroche: str
    si_oui: str
    si_non: str
    repondeur: str


def _prenom(r: dict) -> str:
    nom = r.get("interlocuteur", "").split()
    return nom[0] if nom else ""


def appel(kind: str, r: dict, vendeur: dict) -> Appel:
    moi, tel = vendeur.get("nom", "[Votre nom]"), vendeur.get("telephone") or "[votre numéro]"
    prenom, zone = _prenom(r), _zone(r)
    sites = r.get("sites_zone", "")
    chiffre = f" ({sites} cabinets)" if sites else ""
    prix = r.get("prix_annonce", "")
    bonjour = f"Bonjour{' ' + prenom if prenom else ''}, {moi} à l'appareil."
    refus = ("« Pas de souci, je note que je ne vous recontacte pas. Bonne journée. » "
             "→ `opposition` = oui, ne plus contacter par aucun canal.")
    if kind == "premier_contact":
        return Appel(
            accroche=(f"{bonjour} Je vous avais écrit au sujet d'un fichier des cabinets dentaires mis à jour chaque "
                      "jour à partir des données officielles. Je vous appelle une seule fois : avez-vous deux "
                      "minutes, ou je vous rappelle à un meilleur moment ?"),
            si_oui=(f"« Je ne vends rien aujourd'hui : je cherche à comprendre comment vous trouvez vos nouveaux "
                    f"cabinets {zone}. Je vous propose 20 minutes cette semaine ; en échange, je vous envoie un "
                    f"extrait de la liste de votre zone{chiffre}. Quel créneau vous arrange ? » S'il a le temps "
                    "tout de suite : dérouler les questions B et C du script. Si on demande d'où vient le "
                    "numéro : le citer (annuaire, site, LinkedIn) et proposer de ne plus appeler."),
            si_non=refus,
            repondeur=(f"Bonjour{' ' + prenom if prenom else ''}, {moi}. Je vous avais écrit au sujet d'un fichier "
                       "des cabinets dentaires de votre zone, mis à jour chaque jour. Je voulais vous proposer "
                       f"vingt minutes d'échange. Vous pouvez me rappeler au {tel} ou répondre à mon message. "
                       "Si le sujet ne vous concerne pas, aucun souci, je ne rappellerai pas. Bonne journée."),
        )
    if kind == "apres_conversation":
        offre = f" Le fichier complet de la zone est à {prix} € HT." if prix else ""
        return Appel(
            accroche=(f"{bonjour} Je vous appelle après notre échange, pour savoir si vous avez reçu l'extrait des "
                      f"cabinets {zone}. Vous avez deux minutes ?"),
            si_oui=("« Qu'en avez-vous pensé ? Qu'est-ce qui vous serait utile, qu'est-ce qui manque ? » Noter mot "
                    f"pour mot.{offre} « Si cela vous convient, je vous envoie le devis et le lien de paiement "
                    "aujourd'hui ; vous recevez le fichier sous un jour ouvré. On fait comme ça ? » Si non : "
                    "« Qu'est-ce qui vous ferait dire oui ? »"),
            si_non=("« Très bien, merci d'avoir pris le temps d'en parler. » → `prochaine_action` = rien. "
                    f"S'il refuse tout contact : {refus}"),
            repondeur=(f"Bonjour{' ' + prenom if prenom else ''}, {moi}. Je voulais savoir si vous aviez bien reçu "
                       "l'extrait des cabinets de votre zone et ce que vous en pensiez. Vous pouvez me rappeler au "
                       f"{tel} ou répondre par courriel. Bonne journée."),
        )
    if kind == "documentation":
        return Appel(
            accroche=(f"{bonjour} Je vous ai envoyé la fiche de présentation du fichier des cabinets dentaires. "
                      "Avez-vous pu la parcourir ? Vous avez deux minutes ?"),
            si_oui=(f"« Avez-vous des questions ? » Puis proposer l'extrait de 20 lignes des cabinets {zone}{chiffre} "
                    "et 20 minutes d'échange (questions B et C du script)."),
            si_non=f"Proposer un autre moment, une seule fois. S'il refuse tout contact : {refus}",
            repondeur=(f"Bonjour{' ' + prenom if prenom else ''}, {moi}. Je voulais savoir si la fiche de "
                       "présentation que je vous ai envoyée répondait à vos questions. Je peux aussi vous envoyer "
                       f"un extrait de la liste de votre zone. Vous pouvez me rappeler au {tel}. Bonne journée."),
        )
    montant = f" de {prix} € HT" if prix else ""
    return Appel(
        accroche=(f"{bonjour} Je vous appelle au sujet du devis{montant} pour le fichier des cabinets dentaires "
                  f"{zone}. Vous avez deux minutes ?"),
        si_oui=("« Avez-vous des questions, ou un point à ajuster : la zone, la période, la formule ? » Si "
                "d'accord : renvoyer le lien de paiement du montant avec la référence du devis. Si le prix "
                "bloque : noter la réaction mot pour mot (`reaction_prix`), sans improviser de remise."),
        si_non=("« Pas de souci, je ne relance pas ; le devis reste valable 30 jours. » → `prochaine_action` = "
                f"rien. S'il refuse tout contact : {refus}"),
        repondeur=(f"Bonjour{' ' + prenom if prenom else ''}, {moi}. Je reviens vers vous au sujet du devis pour le "
                   f"fichier des cabinets dentaires. Si vous avez des questions, vous pouvez me rappeler au {tel}. "
                   "Sinon, pas de souci, je ne relancerai pas. Bonne journée."),
    )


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
        if kind is None:
            continue
        a = appel(kind, r, v)
        quand = r.get("date_relance") or "dès que possible"
        lignes.append({"n°": r.get("n°"), "entreprise": r.get("entreprise"), "interlocuteur": r.get("interlocuteur"),
                       "telephone": r.get("telephone"), "type": TYPES[kind], "a_appeler_le": quand,
                       "accroche": a.accroche, "si_oui": a.si_oui, "si_non": a.si_non, "repondeur": a.repondeur,
                       "a_noter": A_NOTER,
                       "remarque": "" if r.get("telephone") else "téléphone manquant dans le suivi"})
        blocs.append(
            f"## {r.get('n°')} · {r.get('entreprise') or '—'} · {r.get('interlocuteur') or '—'} · {TYPES[kind]}\n\n"
            f"☎ {r.get('telephone') or '(téléphone manquant)'} · à appeler le {quand}\n\n"
            f"**Accroche.** {a.accroche}\n\n**S'il a le temps.** {a.si_oui}\n\n**S'il refuse.** {a.si_non}\n\n"
            f"**Répondeur (≈ 20 s, une seule fois).** {a.repondeur}\n\n**Après l'appel.** {A_NOTER}\n")
    with (out / "relances-telephone.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLONNES_SORTIE, delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    (out / "relances-telephone.md").write_text(
        "# Relances par téléphone\n\n"
        "Dire qui appelle et pourquoi ; citer l'origine du numéro si on le demande ; noter tout refus le jour "
        "même (`opposition` = oui). Un seul message sur répondeur par prospect. Créneaux d'appel : à tester "
        "(hypothèse), et noter ceux où l'on joint le plus de monde.\n\n" + "\n---\n\n".join(blocs),
        encoding="utf-8")
    log.info("%d appel(s) préparé(s) -> %s", len(lignes), out)
    return out
