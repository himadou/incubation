"""Dossier de présentation de l'export de l'historique pour un labo (``prospection presentation``, 16/12/2026).

Dans ``data/out/presentation/<date>-<zone>/`` :

- ``1-premier-message.txt`` : le premier courriel (objet + texte), le portrait chiffré des mouvements de la zone,
  **sans aucune donnée personnelle** (des comptes seulement), qui demande de répondre « exemple » — la valeur d'abord
  (dossier v4.3). Modèle et règles de l'auteur (18/12/2026) dans ``courriel.py`` ; signature : ``[prospection]
  signature`` de ``data/vendeur.toml``, à défaut les coordonnées de ``[vendeur]`` ;
- ``1-linkedin.txt`` : la version LinkedIn du premier contact, sur le même portrait : note d'invitation (≤ 200
  caractères, limite sans abonnement), message après acceptation (demande « exemple » et une adresse courriel : le
  fichier part par courriel), relance unique ;
- ``2-fiche-mouvements.pdf`` (+ ``.html``) : une page, ce que contient le fichier, d'où il vient, sa justesse mesurée
  et ses limites ;
- ``3-exemple-<zone>.xlsx`` : l'export version client de la zone ;
- ``4-message-envoi.txt`` : le message qui accompagne la fiche et l'exemple : conditions d'usage de l'exemple, trois
  questions ;
- ``5-relance.txt`` : la relance une semaine après l'envoi, qui demande 20 minutes et pose la question du prix (sans
  elle, l'envoi ne fait pas avancer le critère des préventes) ;
- ``LISEZMOI.html`` : pour l'auteur seul, l'ordre d'emploi et les vérifications avant tout envoi.

Rien n'est envoyé : tout est copié à la main. L'exemple contient des noms et des téléphones : **à faire valider par
un avocat avant le premier envoi** (dossier, section 3.14).
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

from . import DATA_DIR, categories, courriel, export_mouvements, geo, historique, mouvements
from .documents import render_html, write_pdf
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
NB_COMMUNES = 4                 # communes citées : celles d'au moins 2 changements
MIN_LIGNES = 8                  # en dessous, l'accroche est faible : élargir le rayon (hypothèse)
CONDITIONS = ("Ce fichier est un exemple, confié pour votre seul usage : votre propre prospection, sans le revendre "
              "ni le transmettre. Je vous demande de l'effacer si vous n'y donnez pas suite, ou dès qu'une personne "
              "citée le demande.")
STOP = "Si vous ne souhaitez pas être recontacté(e), répondez simplement « STOP » : je ne vous écrirai plus."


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
            "communes": [(c, n) for c, n in communes.most_common(NB_COMMUNES) if n >= 2],
            "sur": sum(m["fiabilite"] == "sur" for m in lignes),
            "telephone": sum(bool(m["telephone"] or m["telephone_ancien_cabinet"]) for m in lignes),
            "du": couvert[0] if couvert else (jours[0] if jours else None),
            "au": couvert[1] if couvert else (jours[-1] if jours else None), "config": config}


def _liste(p: dict) -> list[str]:
    out = []
    for c in ORDRE:
        if n := p["par_categorie"].get(c):
            out.append(f"{_n(n)} {DIT[c][n > 1]}")
    return out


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


def message_envoi(p: dict) -> str:
    return (
        "Objet : votre zone – le fichier et sa fiche\n\n"
        "Bonjour [Prénom],\n\n"
        f"Merci de votre réponse. Voici le fichier des changements {p['zone']} ({_n(p['lignes'])} lignes à regarder) "
        "et sa fiche d'une page.\n\n"
        "La feuille « À faire » donne une ligne par changement, avec ce que vous pouvez en faire et le téléphone quand "
        "il existe, avec sa source. Je vous le dis d'emblée : seules les lignes « sûr » confirmées par le répertoire "
        "Sirene sont presque toujours justes ; une ligne « probable » est une piste, juste environ une fois sur deux. "
        "La fiche et la feuille « Guide » détaillent.\n\n"
        f"{CONDITIONS}\n\n"
        "Trois questions, si vous avez deux minutes :\n"
        "1. Combien de ces lignes vous auraient servi ce mois-ci ?\n"
        "2. La part de lignes « sûr » vous suffit-elle pour appeler, ou faut-il plus de vérifications ?\n"
        "3. Le préféreriez-vous une fois, chaque mois, ou en alerte dès qu'un changement arrive ?\n\n"
        "Je me permettrai de revenir vers vous dans une semaine pour en parler 20 minutes, si vous le voulez bien.\n\n"
        f"Merci d'avance. {STOP}\n\n" + _signature() + "\n")


def relance(p: dict) -> str:
    prix = vendeur()["prix"]
    return (
        "Objet : votre avis sur le fichier de votre zone\n\n"
        "Bonjour [Prénom],\n\n"
        f"Il y a une semaine, je vous ai envoyé le fichier des changements {p['zone']}. Avez-vous pu le regarder ?\n\n"
        "Auriez-vous 20 minutes cette semaine ou la suivante, au téléphone ? J'aimerais comprendre :\n"
        "- ce que vous avez fait des lignes (appelé, gardé pour plus tard, ignoré) et pourquoi ;\n"
        "- comment vous repérez aujourd'hui les nouveaux cabinets et les changements autour de vous ;\n"
        f"- si un suivi de votre zone à {prix['abonnement']} € HT par mois (ou {prix['alerte_rapide']} € HT chaque "
        "semaine ou dès qu'un changement arrive), sans engagement, vous paraît juste, trop cher, ou sans intérêt.\n\n"
        "Donnez-moi deux ou trois créneaux, je m'adapte. Une réponse courte par courriel me va aussi.\n\n"
        f"{STOP}\n\n" + _signature() + "\n")


# --- LinkedIn : même portrait, ton plus court ; copié à la main, jamais envoyé automatiquement --------------------
LIMITE_INVITATION = 200         # note d'invitation : 300 caractères avec abonnement, 200 sans (on vise le plus court)
PRENOM = "[Prénom]"             # compté comme un prénom de 8 lettres


def _pres(p: dict) -> str:
    """« dans un rayon de 40 km autour de Nanterre » → « à moins de 40 km de Nanterre » (textes courts)."""
    return re.sub(r"^dans un rayon de (.+?) autour de ", r"à moins de \1 de ", p["zone"])


def invitation_linkedin(p: dict) -> str:
    """Note d'invitation : une accroche chiffrée, sans rien demander d'autre qu'une mise en relation."""
    du = date_courte(p["du"])
    n = p["lignes"]
    variantes = [
        f"Bonjour {PRENOM}, {_n(n)} changement{'s' if n > 1 else ''} dans les cabinets dentaires {_pres(p)} depuis "
        f"le {du} (ouvertures, reprises, départs…). Je cherche quelques labos pour juger ce suivi. On échange ?",
        f"Bonjour {PRENOM}, {_n(n)} changement{'s' if n > 1 else ''} dans les cabinets dentaires {_pres(p)} depuis "
        f"le {du}. Je cherche quelques labos pour juger ce suivi. On échange ?",
        f"Bonjour {PRENOM}, je suis les ouvertures, reprises et départs de cabinets dentaires autour des labos. "
        "Je cherche quelques labos pour juger ce suivi sur leur zone. On échange ?"]
    return next(v for v in variantes if len(v) <= LIMITE_INVITATION or v is variantes[-1])


def message_linkedin(p: dict) -> str:
    """Après acceptation : le portrait de la zone, puis « exemple » et une adresse courriel (l'Excel part par courriel)."""
    communes = ", ".join(f"{nom} ({n})" for nom, n in p["communes"])
    return (
        f"Merci {PRENOM} d'avoir accepté. Je prépare un service pour les laboratoires de prothèse : suivre dans le "
        "registre public des professionnels de santé (RPPS) les cabinets qui s'ouvrent, sont repris, déménagent ou "
        "ferment autour d'eux.\n\n"
        f"Voici ce qu'il montre {p['zone']}, du {date_courte(p['du'])} au {date_courte(p['au'])} :\n"
        + "\n".join(f"- {x}" for x in _liste(p)) + "\n"
        + (f"Là où ça bouge le plus : {communes}.\n" if len(p["communes"]) >= 2 else "")
        + "\nSi vous voulez voir votre zone en détail, répondez « exemple » avec l'adresse courriel où vous "
          "l'envoyer : le fichier (une ligne par changement, avec ce qu'on peut en faire) et une fiche d'une page. "
          "C'est gratuit et sans engagement ; en échange, j'aimerais votre avis franc, y compris sur le prix.\n\n"
          f"{REFUS}")


def relance_linkedin(p: dict) -> str:
    n = p["lignes"]
    return (f"Bonjour {PRENOM}, une seule relance de ma part : {_n(n)} changement{'s' if n > 1 else ''} dans les "
            f"cabinets dentaires {_pres(p)} depuis le {date_courte(p['du'])}. Si vous voulez le fichier de votre "
            "zone, répondez « exemple » et je vous l'envoie, sans engagement. Sinon, pas de souci : je ne vous "
            "recontacterai pas.")


def textes_linkedin(p: dict) -> str:
    inv = invitation_linkedin(p)
    return (f"=== 1. Note d'invitation ({len(inv)} caractères ; limite {LIMITE_INVITATION} sans abonnement) ===\n"
            f"{inv}\n\n=== 2. Message après acceptation ===\n{message_linkedin(p)}\n\n"
            "=== 3. Relance unique (une semaine sans réponse) ===\n" + relance_linkedin(p) + "\n")


def resume(code_commune: str, rayon_km: float, code_postal: str | None = None) -> dict:
    """Synthèse de la zone d'un labo pour la page Historique : ce qui bouge, où, sur quelle période, et le texte du
    premier courriel. Pour éveiller la curiosité : ni fiabilité ni téléphones, aucune donnée personnelle."""
    p = portrait(code_commune, rayon_km, code_postal)
    return {"zone": p["zone"], "du": p["du"], "au": p["au"], "total": p["lignes"],
            "par_categorie": [{"categorie": c, "libelle": DIT[c][n > 1], "nombre": n}
                              for c in ORDRE if (n := p["par_categorie"].get(c))],
            "communes": [{"nom": nom, "nombre": n} for nom, n in p["communes"]],
            "faible": p["lignes"] < MIN_LIGNES, "seuil_faible": MIN_LIGNES,
            "courriel": courriel_zone(p) if p["lignes"] else None,
            "linkedin": {"invitation": invitation_linkedin(p), "message": message_linkedin(p),
                         "relance": relance_linkedin(p)} if p["lignes"] else None}


def fiche_html(p: dict) -> str:
    return render_html("presentation-fiche.html.j2", p=p, liste=_liste(p), lignes=_n(p["lignes"]),
                       sur=_n(p["sur"]), telephone=_n(p["telephone"]), justesse=categories.JUSTESSE_MESUREE,
                       du=date_courte(p["du"]), au=date_courte(p["au"]), vendeur=vendeur()["vendeur"],
                       prix=vendeur()["prix"])


def _lisezmoi(p: dict, fichiers: dict[str, str]) -> str:
    lignes = "".join(f"<tr><td><code>{escape(f)}</code></td><td>{escape(t)}</td></tr>" for f, t in fichiers.items())
    faible = ("" if p["lignes"] >= MIN_LIGNES else f'<div class="alerte"><p><strong>Accroche faible :</strong> '
              f'{_n(p["lignes"])} lignes seulement. Élargissez le rayon ou choisissez un autre labo.</p></div>')
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dossier de présentation – {escape(p['zone'])}</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:46em;margin:2em auto;padding:0 1em;color:#1a1a1a;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.4em .6em;text-align:left;vertical-align:top}}
code{{background:#f1f1f1;padding:0 .25em}}.alerte{{background:#fff6d6;padding:.6em 1em;border-left:4px solid #c9a227}}</style></head><body>
<h1>Dossier de présentation – {escape(p['zone'])}</h1>
<p>Pour vous seul. Rien n'a été envoyé : tout se copie à la main, depuis votre messagerie, en texte simple, sans pièce
jointe ni suivi d'ouverture au premier courriel, quelques envois par jour.</p>
{faible}
<div class="alerte"><p><strong>Avant le premier envoi de l'exemple :</strong> il contient des noms et des téléphones de
praticiens. L'envoyer à un labo est une réutilisation à faire valider par un avocat (dossier, section 3.14 ; numéros
Ameli et question 27 bis). Le premier courriel, lui, ne contient que des comptes.</p></div>
<h2>Contenu</h2><table><tr><th>Fichier</th><th>À quoi il sert</th></tr>{lignes}</table>
<h2>Dans quel ordre</h2>
<ol><li>Par LinkedIn plutôt que par courriel : <code>1-linkedin.txt</code> (invitation, puis le message une fois
acceptée ; remplacez [Prénom]). La suite est la même, par courriel, à l'adresse qu'il vous donne.</li>
<li>Par courriel : envoyez <code>1-premier-message.txt</code> : la première ligne est l'objet ; remplacez {{prenom}} et
{{source_adresse}} (site du labo, annuaire), et tout autre repère entre accolades. « À moins de … km de votre labo » est
mesuré entre centres de communes : vérifiez-le pour un labo d'une grande ville. Il ne contient aucune donnée personnelle. Notez l'envoi dans le suivi des
conversations (page Prospects).</li>
<li>Seulement si le labo répond « exemple » : envoyez <code>4-message-envoi.txt</code> avec la fiche PDF et l'exemple
XLSX. Régénérez le dossier le jour même pour que l'exemple soit à jour.</li>
<li>Une semaine après, sans nouvelles ou après ses réponses : envoyez <code>5-relance.txt</code> (une seule relance).
Notez ses réponses, surtout celle sur le prix : c'est elle qui compte pour la décision (3 préventes sur 30
conversations).</li>
<li>Une réponse « STOP » ou un refus : ajoutez le labo à la liste d'opposition et ne le relancez plus. Sans réponse au
premier courriel : une relance au plus.</li></ol>
<h2>À vérifier avant d'envoyer</h2>
<ul><li>Le labo est bien dans la zone choisie (rayon autour de sa commune).</li>
<li>La liste d'opposition est à jour : l'exemple en retire les personnes opposées.</li>
<li>L'exemple est la version client, profil Terrain : pas de numéro RPPS (contradiction avec la décision D6 non
résolue). Ne le remplacez pas par le profil Complet.</li>
<li>Votre nom, votre courriel et votre SIRET figurent en signature (<code>data/vendeur.toml</code>).</li>
<li>Ouvrez l'exemple : « À faire » a {_n(p['lignes'])} lignes, dont {_n(p['sur'])} « sûr », et {_n(p['telephone'])}
avec un téléphone (cabinet actuel ou ancien).</li></ul>
<p>Régénérer : <code>uv run prospection presentation --code-postal CP --rayon KM</code> (ou
<code>--commune CODE_INSEE</code> quand le code postal couvre plusieurs communes).</p>
</body></html>
"""


def preparer(code_commune: str, rayon_km: float, *, code_postal: str | None = None, out_dir: Path | None = None) -> Path:
    p = portrait(code_commune, rayon_km, code_postal)
    if not p["lignes"]:
        raise ValueError(f"aucune ligne « À faire » dans {p['zone']} : rien à présenter")
    if p["lignes"] < MIN_LIGNES:
        log.warning("Accroche faible : %d lignes %s ; élargir le rayon ou choisir un autre labo", p["lignes"], p["zone"])
    dossier = out_dir or DATA_DIR / "out" / "presentation" / f"{date.today().isoformat()}-{code_commune}-{rayon_km:g}km"
    dossier.mkdir(parents=True, exist_ok=True)
    exemple = f"3-exemple-{code_commune}-{rayon_km:g}km.xlsx"
    (dossier / "1-premier-message.txt").write_text(premier_message(p), encoding="utf-8")
    (dossier / "1-linkedin.txt").write_text(textes_linkedin(p), encoding="utf-8")
    html = fiche_html(p)
    (dossier / "2-fiche-mouvements.html").write_text(html, encoding="utf-8")
    write_pdf(html, dossier / "2-fiche-mouvements.pdf")
    export_mouvements.exporter(p["config"], path=dossier / exemple)
    (dossier / "4-message-envoi.txt").write_text(message_envoi(p), encoding="utf-8")
    (dossier / "5-relance.txt").write_text(relance(p), encoding="utf-8")
    fichiers = {"1-premier-message.txt": "premier contact : des comptes seulement, aucune donnée personnelle",
                "1-linkedin.txt": "la même chose pour LinkedIn : note d'invitation, message après acceptation, relance",
                "2-fiche-mouvements.pdf": "la fiche d'une page (aussi en .html)",
                exemple: "l'exemple, version client (personnes opposées retirées)",
                "4-message-envoi.txt": "accompagne la fiche et l'exemple : conditions d'usage, trois questions",
                "5-relance.txt": "une semaine après : 20 minutes d'échange et la question du prix"}
    (dossier / "LISEZMOI.html").write_text(_lisezmoi(p, fichiers), encoding="utf-8")
    return dossier
