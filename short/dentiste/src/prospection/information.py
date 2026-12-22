"""Page publique d'information et déclaration de réutilisation (décision D18, 22/12/2026, dossier v5.6).

D18 livre les cabinets individuels et de groupe avec leurs données élémentaires (nom d'exercice des praticiens, adresse
et téléphone fixe du cabinet) sur la base de l'intérêt légitime, comme la CNIL le décrit pour les annuaires construits
à partir de données ouvertes (recommandations aux réutilisateurs de données publiées sur Internet, juin 2024). Sans
e-mail des praticiens, l'information individuelle n'est pas faite (art. 14.5.b) : une **information publique**
complète, distincte des conditions de vente, la remplace, avec une déclaration de la réutilisation sur data.gouv.fr.

``produire`` écrit dans ``data/out/page-information/`` :

- ``index.html`` : la page « Réglementation et bon usage des données », autonome (un seul fichier, styles intégrés),
  à publier telle quelle sur n'importe quel hébergement statique ; son adresse va ensuite dans ``data/vendeur.toml``
  (``[bon_usage] url``), ce qui active D18 (``obligations.individuels_livres``) ;
- ``declaration-data-gouv.txt`` : le texte à coller dans la déclaration de réutilisation sur data.gouv.fr ;
- ``LISEZMOI.txt`` : les étapes.

Rien n'est publié par l'outil. Texte rédigé par l'auteur, non validé juridiquement (risque accepté, D17 et D18).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import DATA_DIR, conformite, conservation, obligations

SORTIE_DIR = DATA_DIR / "out" / "page-information"
SOURCES = (
    ("Annuaire Santé – extractions en libre accès (RPPS)", "Agence du numérique en santé, Licence Ouverte",
     "https://www.data.gouv.fr/datasets/annuaire-sante-extractions-des-donnees-en-libre-acces-des-professionnels-"
     "intervenant-dans-le-systeme-de-sante-rpps"),
    ("Annuaire santé Ameli", "Caisse nationale de l'Assurance Maladie, Licence Ouverte 2.0",
     "https://www.data.gouv.fr/datasets/68e51e04c4258097a201a3cc"),
    ("Base Sirene des entreprises et de leurs établissements", "Insee, Licence Ouverte",
     "https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret"),
    ("FINESS – Structures", "Agence du numérique en santé, Licence Ouverte",
     "https://www.data.gouv.fr/datasets/69fb10fd3d405934d1077e01"),
    ("BODACC", "Direction de l'information légale et administrative, Licence Ouverte",
     "https://bodacc-datadila.opendatasoft.com/"),
)


def contexte(le: date | None = None) -> dict:
    from .vente import vendeur

    from .documents import date_fr

    v = vendeur().get("vendeur") or {}
    return {"vendeur": v, "courriel": obligations.courriel_vendeur(), "le_fr": date_fr(le or date.today()),
            "sources": SOURCES, "plafond_jours": conservation.PLAFOND_JOURS,
            "delai_opposition": obligations.DELAI_OPPOSITION_HEURES, "plages": obligations.PLAGES_APPEL,
            "url": obligations.url_page()}


def page(le: date | None = None) -> str:
    from . import documents

    return documents.render_html("page-information.html.j2", **contexte(le))


def declaration(le: date | None = None) -> str:
    c = contexte(le)
    url = c["url"] or "[adresse de la page une fois publiée]"
    jeux = "\n".join(f"- {t} ({p}) : {u}" for t, p, u in SOURCES)
    return (
        "Titre : Veille commerciale de zone pour laboratoires de prothèse dentaire\n\n"
        "Type : application / service\n\n"
        "Description : service de veille destiné aux laboratoires de prothèse dentaire. À partir des données ouvertes "
        "ci-dessous, il signale chaque mois les cabinets dentaires qui s'installent, déménagent ou changent de "
        "titulaire dans la zone d'un laboratoire, et tient à jour la liste des cabinets de cette zone (nom d'exercice "
        "des praticiens, adresse et téléphone fixe du cabinet, tels que publiés). Aucun numéro RPPS, aucune adresse "
        "électronique, aucun numéro mobile et aucune donnée de santé ne sont diffusés. Toute personne peut s'opposer "
        f"à figurer dans le service : {url}\n\n"
        f"Jeux de données réutilisés :\n{jeux}\n\n"
        f"Lien : {url}\n"
    )


def produire(*, sortie: Path | None = None, le: date | None = None) -> dict:
    """Écrit la page, la déclaration et le Lisez-moi ; les textes passent par ``conformite.controler``."""
    sortie = sortie or SORTIE_DIR
    sortie.mkdir(parents=True, exist_ok=True)
    html, decl = page(le), declaration(le)
    conformite.controler([html, decl], quoi="page d'information")
    (sortie / "index.html").write_text(html, encoding="utf-8")
    (sortie / "declaration-data-gouv.txt").write_text(decl, encoding="utf-8")
    (sortie / "LISEZMOI.txt").write_text(
        "Page d'information publique (décision D18)\n\n"
        "1. Relire index.html (nom, courriel) ; compléter data/vendeur.toml [vendeur] si besoin, puis relancer.\n"
        "2. Publier index.html tel quel sur un hébergement statique (un seul fichier).\n"
        "3. Mettre son adresse dans data/vendeur.toml : [bon_usage] url = \"https://…\". À partir de là, les livrables "
        "contiennent les cabinets individuels et de groupe avec le nom d'exercice de leurs praticiens.\n"
        "4. Relancer cette commande (l'adresse apparaît dans la déclaration), puis déclarer la réutilisation sur "
        "data.gouv.fr avec declaration-data-gouv.txt.\n", encoding="utf-8")
    return {"dossier": sortie, "fichiers": ["index.html", "declaration-data-gouv.txt", "LISEZMOI.txt"]}
