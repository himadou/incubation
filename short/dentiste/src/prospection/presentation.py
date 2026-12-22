"""Dossier de présentation de la zone d'un labo (``prospection presentation``, 16/12/2026 ; v5.3 le 21/12/2026).

Dans ``data/out/presentation/<date>-<zone>/`` :

- ``1-premier-message.txt`` : le premier courriel (objet + texte), le portrait chiffré des changements de la zone,
  **sans aucune donnée personnelle** (des comptes seulement), qui propose un échange de 20 minutes (réponse « oui »).
  Modèle et règles de l'auteur (18/12/2026) dans ``courriel.py`` ; signature : ``[prospection] signature`` de
  ``data/vendeur.toml``, à défaut les coordonnées de ``[vendeur]`` ;
- ``1-linkedin.txt`` : la version LinkedIn du premier contact, sur le même portrait : note d'invitation (≤ 200
  caractères, limite sans abonnement), message après acceptation, relance unique ;
- ``2-portrait-de-zone.pdf`` (R2, 21/12/2026) : le portrait chiffré de la zone (``portrait.py``), une page, comptes
  seulement au seuil de 3 ; il remplace l'ancien exemple de fichier ;
- ``LISEZMOI.html`` : pour l'auteur seul, l'ordre d'emploi et les vérifications avant tout envoi.

v5.3 (R0.2, 21/12/2026, ``plans/plan-conformite-rgpd-v5.md``) : aucun nom de praticien ne sort de l'outil. Le dossier
ne contient plus l'exemple de fichier (export Terrain), la fiche qui le décrivait, ni les courriels d'évaluation
(5 changements nommés à juger, ``plans/plan-evaluation-labos.md``, suspendu). Rien n'est envoyé : tout est copié à la
main.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

from . import DATA_DIR, agregats, courriel, export_mouvements, geo, historique, mouvements
from .export import date_courte
from .linkedin import REFUS, _commune
from .vente import vendeur

log = logging.getLogger(__name__)

ORDRE = ("installation", "reprise", "nouveau_lieu", "equipe", "depart")
DIT = {"installation": ("nouveau cabinet ouvert", "nouveaux cabinets ouverts"),
       "reprise": ("cabinet repris ou dentiste devenu titulaire", "cabinets repris ou dentistes devenus titulaires"),
       "nouveau_lieu": ("déménagement ou nouveau lieu d'exercice", "déménagements ou nouveaux lieux d'exercice"),
       "equipe": ("dentiste qui rejoint une équipe", "dentistes qui rejoignent une équipe"),
       "depart": ("départ (retraite, fermeture, changement de cabinet)", "départs (retraite, fermeture, changement de cabinet)")}
COMPTEURS = {"installation": "nb_ouvertures", "reprise": "nb_reprises", "nouveau_lieu": "nb_demenagements",
             "equipe": "nb_equipes", "depart": "nb_departs"}      # champs de ``courriel.premier_courriel``
NB_COMMUNES = 4                 # communes citées : celles d'au moins agregats.SEUIL changements (v5.3)
MIN_LIGNES = 8                  # en dessous, l'accroche est faible : élargir le rayon (hypothèse)


def commune_du_code_postal(code_postal: str) -> str:
    """Code INSEE de la commune d'un code postal ; plusieurs communes : erreur qui les liste (choisir ``--commune``)."""
    codes = sorted(c for c, x in geo.communes().items() if code_postal in (x.get("codes_postaux") or []))
    if not codes:
        raise ValueError(f"code postal inconnu : {code_postal}")
    if len(codes) > 1:
        ref = geo.communes()
        raise ValueError(f"le code postal {code_postal} couvre plusieurs communes, choisir avec --commune : "
                         + ", ".join(f"{ref[c]['nom']} ({c})" for c in codes))
    return codes[0]


def _signature() -> str:
    v = vendeur()["vendeur"]
    vide = lambda x: not x or str(x).startswith("[")          # noqa: E731 ; « [SIRET] » : modèle non rempli
    return "\n".join(x for x in (v.get("nom"), v.get("email"), v.get("telephone"),
                                 "" if vide(v.get("siret")) else f"SIRET {v['siret']}") if not vide(x))


def _n(x: int) -> str:
    return f"{x:,}".replace(",", " ")


def portrait(code_commune: str, rayon_km: float, code_postal: str | None = None) -> dict:
    """Comptes de la zone, sur les lignes « À faire » de l'export client : aucune donnée personnelle. ``code_postal`` :
    celui du labo ; à défaut celui de la commune si elle n'en a qu'un, sinon inconnu."""
    codes = geo.communes().get(code_commune, {}).get("codes_postaux") or []
    code_postal = code_postal or (codes[0] if len(codes) == 1 else None)
    config = export_mouvements.ConfigExport(code_commune=code_commune, rayon_km=rayon_km)
    r = mouvements.lister(**config.arguments())
    lignes = [m for m in r["mouvements"] if m["categorie"] not in export_mouvements.HORS_A_FAIRE]
    jours = sorted(str(m["jour"]) for m in r["mouvements"])
    couvert = historique.couverture()          # la période suivie, pas celle des lignes trouvées
    zone = "dans un rayon de " + re.sub(r"\s*\(.*\)$", "", r["zone"] or "")   # « … de 40 km autour de Nanterre »
    communes = Counter(_commune(m["commune"]) for m in lignes if m["commune"])
    # entre centres de communes ; un lieu introuvable n'est pas compté parmi les proches
    distances = [m["_distance_km"] for m in lignes if m["_distance_km"] is not None]
    return {"zone": zone, "code_postal": code_postal, "distances": distances if distances or not lignes else None,
            "lignes": len(lignes), "par_categorie": Counter(m["categorie"] for m in lignes),
            "communes": [(c, n) for c, n in communes.most_common(NB_COMMUNES) if n >= agregats.SEUIL],
            "du": couvert[0] if couvert else (jours[0] if jours else None),
            "au": couvert[1] if couvert else (jours[-1] if jours else None), "config": config}


def _liste(p: dict) -> list[str]:
    out = []
    for c in ORDRE:
        if n := p["par_categorie"].get(c):
            out.append(f"{_compte(n)} {DIT[c][1]}")         # 1 n'est jamais publié : toujours le pluriel
    return out


def _compte(n: int) -> str:
    """Le compte, ou « moins de 3 » (v5.3, seuil ``agregats.SEUIL``)."""
    return _n(n) if agregats.publiable(n) else agregats.MOINS.format(seuil=agregats.SEUIL)


def _total(p: dict) -> str:
    """Le nombre de changements, ou « plusieurs » s'il permettrait de retrouver un petit compte par soustraction."""
    t = agregats.total_sur(list(p["par_categorie"].values()), p["lignes"])
    return t["libelle"] if t["nombre"] is not None else "plusieurs"


def courriel_zone(p: dict) -> dict[str, str]:
    """Premier courriel {objet, corps} : modèle et règles dans ``courriel.py``, chiffres du portrait. Le prénom et
    l'origine de l'adresse restent à remplir à la main."""
    return courriel.premier_courriel(
        {"code_postal": p["code_postal"], "date_debut": p["du"], "date_fin": p["au"], "rayon_zone": p["config"].rayon_km,
         "distances_km": p["distances"], **{champ: p["par_categorie"].get(c, 0) for c, champ in COMPTEURS.items()}},
        vendeur().get("prospection", {}).get("signature") or _signature())


def premier_message(p: dict) -> str:
    c = courriel_zone(p)
    return f"Objet : {c['objet']}\n\n{c['corps']}\n"


# --- LinkedIn : même portrait, ton plus court ; copié à la main, jamais envoyé automatiquement --------------------
LIMITE_INVITATION = 200         # note d'invitation : 300 caractères avec abonnement, 200 sans (on vise le plus court)
PRENOM = "[Prénom]"             # compté comme un prénom de 8 lettres


def _pres(p: dict) -> str:
    """« dans un rayon de 40 km autour de Nanterre » → « à moins de 40 km de Nanterre » (textes courts)."""
    return re.sub(r"^dans un rayon de (.+?) autour de ", r"à moins de \1 de ", p["zone"])


def invitation_linkedin(p: dict) -> str:
    """Note d'invitation : une accroche chiffrée, sans rien demander d'autre qu'une mise en relation."""
    du = date_courte(p["du"])
    t = _total(p)
    variantes = [
        f"Bonjour {PRENOM}, {t} changements dans les cabinets dentaires {_pres(p)} depuis "
        f"le {du} (ouvertures, reprises, départs…). Je cherche quelques labos pour juger ce suivi. On échange ?",
        f"Bonjour {PRENOM}, {t} changements dans les cabinets dentaires {_pres(p)} depuis "
        f"le {du}. Je cherche quelques labos pour juger ce suivi. On échange ?",
        f"Bonjour {PRENOM}, je suis les ouvertures, reprises et départs de cabinets dentaires autour des labos. "
        "Je cherche quelques labos pour juger ce suivi sur leur zone. On échange ?"]
    return next(v for v in variantes if len(v) <= LIMITE_INVITATION or v is variantes[-1])


def message_linkedin(p: dict) -> str:
    """Après acceptation : le portrait de la zone, puis la demande d'un échange de 20 minutes (réponse « oui »)."""
    communes = ", ".join(f"{nom} ({n})" for nom, n in p["communes"])
    return (
        f"Merci {PRENOM} d'avoir accepté. Je prépare un service pour les laboratoires de prothèse : suivre dans le "
        "registre public des professionnels de santé (RPPS) les cabinets qui s'ouvrent, sont repris, déménagent ou "
        "ferment autour d'eux.\n\n"
        f"Voici ce qu'il montre {p['zone']}, du {date_courte(p['du'])} au {date_courte(p['au'])} :\n"
        + "\n".join(f"- {x}" for x in _liste(p)) + "\n"
        + (f"Là où ça bouge le plus : {communes}.\n" if len(p["communes"]) >= 2 else "")
        + "\nSi ce suivi vous intéresse, répondez « oui » : je vous appelle 20 minutes, au moment qui vous arrange, "
          "pour vous présenter le service. En échange, j'aimerais votre avis franc, y compris sur le prix.\n\n"
          f"{REFUS}")


def relance_linkedin(p: dict) -> str:
    return (f"Bonjour {PRENOM}, une seule relance de ma part : {_total(p)} changements dans les "
            f"cabinets dentaires {_pres(p)} depuis le {date_courte(p['du'])}. Si 20 minutes d'échange sur ce suivi "
            "vous intéressent, répondez « oui ». Sinon, pas de souci : je ne vous recontacterai pas.")


def textes_linkedin(p: dict) -> str:
    inv = invitation_linkedin(p)
    return (f"=== 1. Note d'invitation ({len(inv)} caractères ; limite {LIMITE_INVITATION} sans abonnement) ===\n"
            f"{inv}\n\n=== 2. Message après acceptation ===\n{message_linkedin(p)}\n\n"
            "=== 3. Relance unique (une semaine sans réponse) ===\n" + relance_linkedin(p) + "\n")


def resume(code_commune: str, rayon_km: float, code_postal: str | None = None, *, pr=None,
           memoriser: bool = False) -> dict:
    """Portrait chiffré de la zone d'un labo (``portrait.py``, R2) et textes du premier contact, pour la page Historique
    et l'API. Comptes seulement, au seuil de ``agregats`` ; ni fiabilité ni téléphone ni donnée personnelle."""
    from . import portrait as portrait_zone

    p = portrait(code_commune, rayon_km, code_postal)
    return {"portrait": portrait_zone.calculer(portrait_zone.ZonePortrait(code_commune, rayon_km), pr=pr,
                                               memoriser=memoriser),
            "communes": [{"nom": nom, "nombre": n} for nom, n in p["communes"]],
            "faible": p["lignes"] < MIN_LIGNES, "seuil_faible": MIN_LIGNES,
            "courriel": courriel_zone(p) if p["lignes"] else None,
            "linkedin": {"invitation": invitation_linkedin(p), "message": message_linkedin(p),
                         "relance": relance_linkedin(p)} if p["lignes"] else None}


def _lisezmoi(p: dict, fichiers: dict[str, str]) -> str:
    lignes = "".join(f"<tr><td><code>{escape(f)}</code></td><td>{escape(t)}</td></tr>" for f, t in fichiers.items())
    faible = ("" if p["lignes"] >= MIN_LIGNES else f'<div class="alerte"><p><strong>Accroche faible :</strong> '
              f'{_n(p["lignes"])} changements seulement. Élargissez le rayon ou choisissez un autre labo.</p></div>')
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dossier de présentation – {escape(p['zone'])}</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:46em;margin:2em auto;padding:0 1em;color:#1a1a1a;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.4em .6em;text-align:left;vertical-align:top}}
code{{background:#f1f1f1;padding:0 .25em}}.alerte{{background:#fff6d6;padding:.6em 1em;border-left:4px solid #c9a227}}</style></head><body>
<h1>Dossier de présentation – {escape(p['zone'])}</h1>
<p>Pour vous seul. Rien n'a été envoyé : tout se copie à la main, depuis votre messagerie, en texte simple, sans pièce
jointe ni suivi d'ouverture, quelques envois par jour.</p>
{faible}
<div class="alerte"><p><strong>Règles de livraison :</strong> n'envoyez ni export de l'historique, ni capture de la page
Historique, même sur demande : seuls les livrables de l'outil partent (signaux, fichier de zone, rapport), inscrits au
journal. Les noms d'exercice des cabinets n'y figurent qu'une fois la page d'information publiée (D18) ; avant, parlez
de la zone en chiffres seulement.</p></div>
<h2>Contenu</h2><table><tr><th>Fichier</th><th>À quoi il sert</th></tr>{lignes}</table>
<h2>Dans quel ordre</h2>
<ol><li>Par LinkedIn plutôt que par courriel : <code>1-linkedin.txt</code> (invitation, puis le message une fois
acceptée ; remplacez [Prénom]).</li>
<li>Par courriel : envoyez <code>1-premier-message.txt</code> : la première ligne est l'objet ; remplacez {{prenom}} et
{{source_adresse}} (site du labo, annuaire), et tout autre repère entre accolades. « À moins de … km de votre labo » est
mesuré entre centres de communes : vérifiez-le pour un labo d'une grande ville. Notez l'envoi dans le suivi des
conversations (page Prospects).</li>
<li>Sans réponse une semaine après : une seule relance (celle de <code>1-linkedin.txt</code>, ou quelques lignes par
courriel).</li>
<li>Il répond « oui » : proposez deux créneaux de 20 minutes. Pendant l'appel, posez les questions des
30 conversations (dossier, feuille de route) et parlez du prix. C'est l'accord écrit qui compte pour la décision
(3 préventes sur 30 conversations).</li>
<li>Une réponse « STOP » ou un refus : ajoutez le labo à la liste d'opposition et ne le relancez plus.</li></ol>
<h2>À vérifier avant d'envoyer</h2>
<ul><li>Le labo est bien dans la zone choisie (rayon autour de sa commune).</li>
<li>Votre nom, votre courriel et votre SIRET figurent en signature (<code>data/vendeur.toml</code>).</li></ul>
<p>Régénérer : <code>uv run prospection presentation --code-postal CP --rayon KM</code> (ou
<code>--commune CODE_INSEE</code> quand le code postal couvre plusieurs communes).</p>
</body></html>
"""


ANCIENS = ("2-fiche-mouvements.pdf", "2-fiche-mouvements.html", "4-message-envoi.txt", "5-relance.txt", "6-merci.txt")


def preparer(code_commune: str, rayon_km: float, *, code_postal: str | None = None, out_dir: Path | None = None,
             avec_portrait: bool = True) -> Path:
    p = portrait(code_commune, rayon_km, code_postal)
    if not p["lignes"]:
        raise ValueError(f"aucun changement dans {p['zone']} : rien à présenter")
    if p["lignes"] < MIN_LIGNES:
        log.warning("Accroche faible : %d changements %s ; élargir le rayon ou choisir un autre labo", p["lignes"],
                    p["zone"])
    dossier = out_dir or DATA_DIR / "out" / "presentation" / f"{date.today().isoformat()}-{code_commune}-{rayon_km:g}km"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in ANCIENS:                                    # d'une génération d'avant la v5.3, le même jour
        (dossier / nom).unlink(missing_ok=True)
    for vieux in dossier.glob("3-exemple-*.xlsx"):
        vieux.unlink()
    (dossier / "1-premier-message.txt").write_text(premier_message(p), encoding="utf-8")
    (dossier / "1-linkedin.txt").write_text(textes_linkedin(p), encoding="utf-8")
    fichiers = {"1-premier-message.txt": "premier contact : des comptes seulement, aucune donnée personnelle",
                "1-linkedin.txt": "la même chose pour LinkedIn : note d'invitation, message après acceptation, relance"}
    if avec_portrait:
        from . import portrait as portrait_zone

        pz = portrait_zone.calculer(portrait_zone.ZonePortrait(code_commune, rayon_km))
        portrait_zone.ecrire_pdf(pz, dossier / "2-portrait-de-zone.pdf")
        fichiers["2-portrait-de-zone.pdf"] = ("portrait chiffré de la zone (une page, comptes seulement) : à joindre "
                                              "à la réponse d'un labo qui dit « oui », ou à apporter à l'échange")
    (dossier / "LISEZMOI.html").write_text(_lisezmoi(p, fichiers), encoding="utf-8")
    return dossier
