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
  et ses limites (elle porte les prix : à envoyer avec l'offre, pas avant) ;
- ``3-exemple-<zone>.xlsx`` : l'export version client de la zone ;
- ``4-message-envoi.txt`` : cinq changements écrits dans le courriel, à juger en répondant avec leurs numéros (« À
  contacter », « Déjà connu », « Faux »), avec une remarque facultative sur le fichier ; l'exemple est joint, l'évaluation n'en dépend pas
  (``plans/plan-evaluation-labos.md``) ;
- ``5-relance.txt`` : la relance unique, une semaine après, avec les mêmes cinq lignes ;
- ``6-merci.txt`` : le merci après sa réponse et une question, l'envoi chaque mois. Le prix ne vient qu'à
  l'appel ;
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
NB_JUGEES = 5                   # changements à juger dans le courriel 2
QUOTAS = (("sur", 3), ("probable", 2))       # complétés par l'autre fiabilité ; jamais « à vérifier »
MAX_PAR_TYPE = 2                # par catégorie d'événement, pour varier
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
            "au": couvert[1] if couvert else (jours[-1] if jours else None), "config": config,
            "jugees": choisir_lignes(lignes)}


def choisir_lignes(lignes: list[dict]) -> list[dict]:
    """Les changements à faire juger, même règle pour tous les labos : 3 « sûr » et 2 « probable » (l'un complète
    l'autre), au plus ``MAX_PAR_TYPE`` par catégorie, les plus proches d'abord. Seulement des lignes jugeables : dans la
    zone, avec un praticien et une adresse ; un praticien ou un lieu n'est cité qu'une fois."""
    candidats = sorted((m for m in lignes if m["fiabilite"] in dict(QUOTAS) and m["dans_zone"] and m["praticien"]
                        and m["commune"] and m["adresse"]),
                       key=lambda m: (m["_distance_km"], -m["jour"].toordinal(), m["id_mouvement"]))
    choisies: list[dict] = []

    def prendre(fiabilites: tuple[str, ...], nombre: int) -> None:
        for m in candidats:
            if nombre <= 0:
                return
            if (m["fiabilite"] in fiabilites
                    and sum(x["categorie"] == m["categorie"] for x in choisies) < MAX_PAR_TYPE
                    and not any(x["praticien"] == m["praticien"]
                                or (x["adresse"], x["code_postal"]) == (m["adresse"], m["code_postal"]) for x in choisies)):
                choisies.append(m)
                nombre -= 1
    for fiabilite, nombre in QUOTAS:
        prendre((fiabilite,), nombre)
    prendre(tuple(dict(QUOTAS)), NB_JUGEES - len(choisies))
    return sorted(choisies, key=candidats.index)       # par distance : l'ordre ne dit rien de la fiabilité


def ligne_jugee(m: dict) -> str:
    """Un changement en une phrase : qui, où, quoi, à quelle adresse, vu quand. Jamais la fiabilité, qui
    influencerait la réponse."""
    km = round(m["_distance_km"])
    quoi = m["evenement_base"]
    quoi = quoi[:1].lower() + quoi[1:]
    if "→" not in quoi:                                # un déménagement dit déjà ses deux adresses
        quoi += f", {m['adresse']}"
    return (f"{m['praticien']}, {_commune(m['commune'])} ({f'{km} km' if km else 'votre commune'}) : {quoi} "
            f"(vu le {m['jour']:%d/%m})")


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


REPONDRE = """Répondez à ce courriel avec les numéros, sur trois lignes :

À contacter : ceux qui vous donnent envie d'appeler le cabinet
Déjà connu : ceux que vous saviez déjà
Faux : ceux qui ne correspondent pas à ce que vous savez

Par exemple :

À contacter : 1, 2, 4
Déjà connu : 4
Faux : 5

Dans cet exemple, le gérant veut appeler les cabinets 1, 2 et 4, il connaissait déjà le 4, et il pense que le 5 est une erreur. Il n'a pas d'avis sur le 3 : il ne le cite pas."""


def _a_juger(p: dict) -> str:
    return "\n\n".join(f"{i}. {ligne_jugee(m)}" for i, m in enumerate(p["jugees"], 1)) + f"\n\n{REPONDRE}\n\n"


def message_envoi(p: dict) -> str:
    return (
        f"Objet : votre zone : {NB_JUGEES} changements, votre avis en 3 minutes\n\n"
        "Bonjour [Prénom],\n\n"
        f"Merci de votre réponse. Voici {NB_JUGEES} changements repérés près de votre labo :\n\n"
        f"{_a_juger(p)}"
        "Un même numéro peut aller sur deux lignes. Si vous ne savez pas, ne citez pas le numéro. Le registre public "
        "se trompe parfois : me signaler une erreur m'aide beaucoup.\n\n"
        "Le fichier complet de votre zone est joint, si vous voulez voir les autres changements.\n\n"
        "Avez-vous une remarque sur le fichier ? (facultatif)\n\n"
        f"{CONDITIONS}\n\n{STOP}\n\n" + _signature() + "\n")


def relance(p: dict) -> str:
    return (
        f"Objet : les {NB_JUGEES} changements de votre zone\n\n"
        "Bonjour [Prénom],\n\n"
        f"Avez-vous 3 minutes pour les {NB_JUGEES} changements de votre zone ? Je les remets ci-dessous. Même un seul "
        "numéro m'est utile.\n\n"
        f"{_a_juger(p)}{STOP}\n\n" + _signature() + "\n")


def merci() -> str:
    return (
        "Objet : merci pour votre avis\n\n"
        "Bonjour [Prénom],\n\n"
        "Merci, c'est très utile. [Pour la ligne N : ce que vous avez vérifié.]\n\n"
        "Une seule question pour finir : aimeriez-vous recevoir ces changements chaque mois ? Oui, non, ou "
        "« oui si… »\n\n"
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
    assez = len(p["jugees"]) == NB_JUGEES
    if not assez:
        faible += (f'<div class="alerte"><p><strong>Évaluation impossible :</strong> {len(p["jugees"])} changement(s) '
                   f"à faire juger au lieu de {NB_JUGEES}. Les courriels 4 à 6 n'ont pas été écrits : élargissez le rayon "
                   "ou choisissez un autre labo.</p></div>")
    jugees = "".join(f"<tr><td>{i}</td><td>{escape(ligne_jugee(m))}</td><td>{escape(m['fiabilite_libelle'])}</td>"
                     f"<td><code>{m['id_mouvement']}</code></td></tr>" for i, m in enumerate(p["jugees"], 1))
    jugees = f"""<h2>Les {NB_JUGEES} lignes à juger</h2>
<p>Gardez ce tableau : il dit à quels changements correspondent les numéros de sa réponse. La fiabilité n'est pas dans le
courriel, pour ne pas influencer le labo. Un numéro non cité se note « sans avis ».</p>
<table><tr><th>N°</th><th>Changement</th><th>Fiabilité</th><th>id_mouvement</th></tr>{jugees}</table>""" if assez else ""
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
<li>Seulement si le labo répond « exemple » : envoyez <code>4-message-envoi.txt</code> avec l'exemple XLSX.
Régénérez le dossier le jour même pour que les lignes soient à jour, et gardez-le : les numéros en dépendent.</li>
<li>Sans réponse une semaine après : envoyez <code>5-relance.txt</code> (une seule relance), tiré du même dossier.</li>
<li>Il a répondu : vérifiez les lignes « Faux », puis envoyez <code>6-merci.txt</code> sous 2 jours, en remplaçant le
passage entre crochets. Notez ses réponses dans la page Conversations.</li>
<li>Il veut un envoi chaque mois (« oui » ou « oui si… ») : appelez-le 10 minutes, et parlez du prix à ce moment-là
seulement. La fiche PDF porte les prix : envoyez-la avec l'offre, pas avant. C'est l'accord écrit qui compte pour la
décision (3 préventes sur 30 conversations).</li>
<li>Une réponse « STOP » ou un refus : ajoutez le labo à la liste d'opposition et ne le relancez plus. Sans réponse au
premier courriel : une relance au plus.</li></ol>
{jugees}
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
    evaluation = {"4-message-envoi.txt": message_envoi, "5-relance.txt": relance, "6-merci.txt": lambda _: merci()}
    assez = len(p["jugees"]) == NB_JUGEES
    if not assez:
        log.warning("Évaluation impossible : %d changements à faire juger au lieu de %d ; élargir le rayon ou choisir un "
                    "autre labo", len(p["jugees"]), NB_JUGEES)
    for nom, texte in evaluation.items():
        if assez:
            (dossier / nom).write_text(texte(p), encoding="utf-8")
        else:
            (dossier / nom).unlink(missing_ok=True)        # d'une génération précédente, le même jour
    fichiers = {"1-premier-message.txt": "premier contact : des comptes seulement, aucune donnée personnelle",
                "1-linkedin.txt": "la même chose pour LinkedIn : note d'invitation, message après acceptation, relance",
                "2-fiche-mouvements.pdf": "la fiche d'une page (aussi en .html) ; elle porte les prix : à envoyer avec l'offre",
                exemple: "l'exemple, version client (personnes opposées retirées)"}
    if assez:
        fichiers |= {"4-message-envoi.txt": f"les {NB_JUGEES} changements à juger par numéros ; joindre l'exemple",
                     "5-relance.txt": "une semaine après, sans réponse : les mêmes lignes",
                     "6-merci.txt": "après sa réponse : le merci et une question"}
    (dossier / "LISEZMOI.html").write_text(_lisezmoi(p, fichiers), encoding="utf-8")
    return dossier
