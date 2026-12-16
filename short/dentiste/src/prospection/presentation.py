"""Dossier de présentation de l'export de l'historique pour un labo (``prospection presentation``, 16/12/2026).

Dans ``data/out/presentation/<date>-<zone>/`` :

- ``1-premier-message.txt`` : le portrait chiffré des mouvements de la zone, **sans aucune donnée personnelle** (des
  comptes et des noms de communes), qui demande de répondre « exemple » — la valeur d'abord (dossier v4.3) ;
- ``2-fiche-mouvements.pdf`` (+ ``.html``) : une page, ce que contient le fichier, d'où il vient, sa justesse mesurée
  et ses limites ;
- ``3-exemple-<zone>.xlsx`` : l'export version client de la zone ;
- ``4-message-envoi.txt`` : le message qui accompagne la fiche et l'exemple, avec trois questions ;
- ``LISEZMOI.html`` : pour l'auteur seul, l'ordre d'emploi et les vérifications avant tout envoi.

Rien n'est envoyé : tout est copié à la main. L'exemple contient des noms et des téléphones : **à faire valider par
un avocat avant le premier envoi** (dossier, section 3.14).
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

from . import DATA_DIR, categories, export_mouvements, mouvements
from .documents import render_html, write_pdf
from .export import date_courte
from .linkedin import REFUS, _commune
from .vente import vendeur

ORDRE = ("installation", "reprise", "nouveau_lieu", "equipe", "depart")
DIT = {"installation": ("nouveau cabinet ouvert", "nouveaux cabinets ouverts"),
       "reprise": ("cabinet repris ou dentiste devenu titulaire", "cabinets repris ou dentistes devenus titulaires"),
       "nouveau_lieu": ("déménagement ou nouveau lieu d'exercice", "déménagements ou nouveaux lieux d'exercice"),
       "equipe": ("dentiste qui rejoint une équipe", "dentistes qui rejoignent une équipe"),
       "depart": ("départ (retraite, fermeture, changement de cabinet)", "départs (retraite, fermeture, changement de cabinet)")}
NB_COMMUNES = 4                 # communes citées : celles d'au moins 2 changements


def _n(x: int) -> str:
    return f"{x:,}".replace(",", " ")


def portrait(code_commune: str, rayon_km: float) -> dict:
    """Comptes de la zone, sur les lignes « À faire » de l'export client : aucune donnée personnelle."""
    config = export_mouvements.ConfigExport(code_commune=code_commune, rayon_km=rayon_km)
    r = mouvements.lister(**config.arguments())
    lignes = [m for m in r["mouvements"] if m["categorie"] not in export_mouvements.HORS_A_FAIRE]
    jours = sorted(str(m["jour"]) for m in r["mouvements"])
    zone = "dans un rayon de " + re.sub(r"\s*\(.*\)$", "", r["zone"] or "")   # « … de 40 km autour de Nanterre »
    communes = Counter(_commune(m["commune"]) for m in lignes if m["commune"])
    return {"zone": zone, "lignes": len(lignes), "par_categorie": Counter(m["categorie"] for m in lignes),
            "communes": [(c, n) for c, n in communes.most_common(NB_COMMUNES) if n >= 2],
            "sur": sum(m["fiabilite"] == "sur" for m in lignes),
            "telephone": sum(bool(m["telephone"] or m["telephone_ancien_cabinet"]) for m in lignes),
            "du": jours[0] if jours else None, "au": jours[-1] if jours else None, "config": config}


def _liste(p: dict) -> list[str]:
    out = []
    for c in ORDRE:
        if n := p["par_categorie"].get(c):
            out.append(f"{_n(n)} {DIT[c][n > 1]}")
    return out


def premier_message(p: dict) -> str:
    communes = ", ".join(f"{nom} ({n})" for nom, n in p["communes"])
    return (
        "Bonjour [Prénom],\n\n"
        "Je suis chaque jour les changements des cabinets dentaires dans le registre public des professionnels de "
        f"santé (RPPS). Avant toute question, voici ce qu'il montre {p['zone']}, du {date_courte(p['du'])} au "
        f"{date_courte(p['au'])} :\n\n" + "\n".join(f"- {x} ;" for x in _liste(p)).rstrip(" ;") + ".\n\n"
        + (f"Les communes où il s'est passé le plus de choses : {communes}.\n\n" if len(p["communes"]) >= 2 else "")
        + "Si cela vous intéresse, répondez simplement « exemple » : je vous envoie le fichier de votre zone (une ligne "
          "par changement, avec ce qu'on peut en faire et le téléphone quand il existe) et une fiche d'une page qui "
          "dit d'où il vient et ce qu'il vaut, sans engagement.\n\n"
          "Et si, après l'avoir regardé, 20 minutes d'échange vous semblent utiles, j'aimerais comprendre comment vous "
          f"repérez aujourd'hui les nouveaux cabinets et les changements autour de vous.\n\n{REFUS}\n")


def message_envoi(p: dict) -> str:
    return (
        "Bonjour [Prénom],\n\n"
        f"Comme promis, voici le fichier des changements {p['zone']} ({_n(p['lignes'])} lignes à regarder) et sa fiche "
        "d'une page.\n\n"
        "La feuille « À faire » donne une ligne par changement, avec ce que vous pouvez en faire et le téléphone quand "
        "il existe, avec sa source. Je vous le dis d'emblée : seules les lignes « sûr » confirmées par le répertoire "
        "Sirene sont presque toujours justes ; une ligne « probable » est une piste, juste environ une fois sur deux. "
        "La fiche et la feuille « Guide » détaillent.\n\n"
        "Trois questions, si vous avez deux minutes :\n"
        "1. Combien de ces lignes vous auraient servi ce mois-ci ?\n"
        "2. La part de lignes « sûr » vous suffit-elle pour appeler, ou faut-il plus de vérifications ?\n"
        "3. Le préféreriez-vous une fois, chaque mois, ou en alerte dès qu'un changement arrive ?\n\n"
        f"Merci d'avance pour votre retour. {REFUS}\n")


def fiche_html(p: dict) -> str:
    return render_html("presentation-fiche.html.j2", p=p, liste=_liste(p), lignes=_n(p["lignes"]),
                       sur=_n(p["sur"]), telephone=_n(p["telephone"]), justesse=categories.JUSTESSE_MESUREE,
                       du=date_courte(p["du"]), au=date_courte(p["au"]), vendeur=vendeur()["vendeur"],
                       prix=vendeur()["prix"])


def _lisezmoi(p: dict, fichiers: dict[str, str]) -> str:
    lignes = "".join(f"<tr><td><code>{escape(f)}</code></td><td>{escape(t)}</td></tr>" for f, t in fichiers.items())
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dossier de présentation – {escape(p['zone'])}</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:46em;margin:2em auto;padding:0 1em;color:#1a1a1a;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.4em .6em;text-align:left;vertical-align:top}}
code{{background:#f1f1f1;padding:0 .25em}}.alerte{{background:#fff6d6;padding:.6em 1em;border-left:4px solid #c9a227}}</style></head><body>
<h1>Dossier de présentation – {escape(p['zone'])}</h1>
<p>Pour vous seul. Rien n'a été envoyé : tout se copie à la main.</p>
<div class="alerte"><p><strong>Avant le premier envoi de l'exemple :</strong> il contient des noms et des téléphones de
praticiens. L'envoyer à un labo est une réutilisation à faire valider par un avocat (dossier, section 3.14 ; numéros
Ameli et question 27 bis). Le premier message, lui, ne contient que des comptes et des noms de communes.</p></div>
<h2>Contenu</h2><table><tr><th>Fichier</th><th>À quoi il sert</th></tr>{lignes}</table>
<h2>Dans quel ordre</h2>
<ol><li>Envoyez <code>1-premier-message.txt</code> (remplacez [Prénom]). Il ne contient aucune donnée personnelle.</li>
<li>Seulement si le labo répond « exemple » : envoyez <code>4-message-envoi.txt</code> avec la fiche PDF et l'exemple
XLSX. Régénérez le dossier le jour même pour que l'exemple soit à jour.</li>
<li>Notez sa réponse et ses trois réponses dans le suivi des conversations.</li></ol>
<h2>À vérifier avant d'envoyer</h2>
<ul><li>Le labo est bien dans la zone choisie (rayon autour de sa commune).</li>
<li>La liste d'opposition est à jour : l'exemple en retire les personnes opposées.</li>
<li>Ouvrez l'exemple : « À faire » a {_n(p['lignes'])} lignes, dont {_n(p['sur'])} « sûr », et {_n(p['telephone'])}
avec un téléphone (cabinet actuel ou ancien).</li></ul>
<p>Régénérer : <code>uv run prospection presentation --commune CODE_INSEE --rayon KM</code>.</p>
</body></html>
"""


def preparer(code_commune: str, rayon_km: float, *, out_dir: Path | None = None) -> Path:
    p = portrait(code_commune, rayon_km)
    if not p["lignes"]:
        raise ValueError(f"aucune ligne « À faire » dans {p['zone']} : rien à présenter")
    dossier = out_dir or DATA_DIR / "out" / "presentation" / f"{date.today().isoformat()}-{code_commune}-{rayon_km:g}km"
    dossier.mkdir(parents=True, exist_ok=True)
    exemple = f"3-exemple-{code_commune}-{rayon_km:g}km.xlsx"
    (dossier / "1-premier-message.txt").write_text(premier_message(p), encoding="utf-8")
    html = fiche_html(p)
    (dossier / "2-fiche-mouvements.html").write_text(html, encoding="utf-8")
    write_pdf(html, dossier / "2-fiche-mouvements.pdf")
    export_mouvements.exporter(p["config"], path=dossier / exemple)
    (dossier / "4-message-envoi.txt").write_text(message_envoi(p), encoding="utf-8")
    fichiers = {"1-premier-message.txt": "premier contact : comptes et communes, aucune donnée personnelle",
                "2-fiche-mouvements.pdf": "la fiche d'une page (aussi en .html)",
                exemple: "l'exemple, version client (personnes opposées retirées)",
                "4-message-envoi.txt": "accompagne la fiche et l'exemple, avec trois questions"}
    (dossier / "LISEZMOI.html").write_text(_lisezmoi(p, fichiers), encoding="utf-8")
    return dossier
