"""Catégories d'événements pour un gérant de laboratoire de prothèse dentaire (01/12/2026).

Le RPPS ne dit pas pourquoi une structure change ; l'historique (``historique.py``) détecte des événements
techniques (apparition, succession, rattachement…). Plus de la moitié n'ont aucune réalité sur le terrain
(identifiant changé par l'ANS, société créée par le même dentiste…). Ce module les regroupe en 6 catégories
qui répondent à la question du labo : « ce dentiste choisit-il ou revoit-il ses fournisseurs ? », plus
« Administratif » (masqué par défaut) et, dans le fichier client, « Établi » (aucun changement récent).

Une seule source pour l'historique (export, API, page) et le fichier client : libellés, priorités,
définitions et exemples. Les exemples sont inventés (aucun vrai nom : le fichier circule chez les clients).
Les priorités sont une **hypothèse** de jugement, pas une mesure.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Categorie:
    code: str
    libelle: str
    priorite: int | None          # 1 = à appeler d'abord ; None = rien à prospecter
    definition: str
    pour_le_labo: str
    que_faire: str
    exemple: str
    origine: str                  # événements RPPS regroupés (historique)
    dans_fichier: bool = True     # présente dans le fichier client (une ligne = une structure présente)

    def dict(self) -> dict:
        return asdict(self)


CATEGORIES: tuple[Categorie, ...] = (
    Categorie(
        "installation", "Installation", 1,
        "Un dentiste ouvre son propre cabinet à une nouvelle adresse : première installation, ou collaborateur "
        "ou salarié (y compris d'un centre de santé) qui s'installe à son compte.",
        "Il choisit ses fournisseurs maintenant : c'est le meilleur moment pour se présenter.",
        "Se présenter vite, avant qu'il ait choisi son labo. Si le numéro manque, appeler le cabinet où il "
        "exerçait (cité dans le détail).",
        "La Dr A était collaboratrice au cabinet du Dr B à Nîmes ; elle ouvre son cabinet à Alès.",
        "Nouveau cabinet : première installation, collaborateur ou salarié devenu titulaire à une autre adresse"),
    Categorie(
        "reprise", "Reprise d'un cabinet", 1,
        "Un nouveau titulaire dans un cabinet qui existe déjà : le collaborateur ou salarié du cabinet en "
        "devient titulaire ou associé, à la même adresse.",
        "Un nouveau décideur revoit souvent les fournisseurs de son prédécesseur.",
        "Appeler le cabinet et demander le nouveau titulaire ; vérifier si l'ancien titulaire part (retraite).",
        "Le Dr C, collaborateur du Dr D depuis trois ans, devient titulaire du cabinet ; le Dr D prépare sa "
        "retraite.",
        "Nouveau cabinet : collaborateur ou salarié devenu titulaire à la même adresse"),
    Categorie(
        "nouveau_lieu", "Nouveau lieu", 2,
        "Un dentiste déjà installé change d'adresse ou ouvre un second lieu d'exercice (second cabinet, "
        "vacations en clinique).",
        "Il s'équipe souvent à cette occasion (empreinte numérique, par exemple) ; il garde parfois son labo.",
        "Appeler l'ancien cabinet (cité dans le détail) pour avoir le nouveau numéro ; proposer les services "
        "liés à l'installation.",
        "Le Dr E quitte le 10 rue des Lilas pour le 2 avenue de la Gare ; ou il ouvre un second cabinet à "
        "20 km du premier.",
        "Déménagement ; Nouveau cabinet d'un praticien déjà titulaire ailleurs (nouveau site)"),
    Categorie(
        "equipe", "Équipe qui s'agrandit", 2,
        "Un praticien de plus dans un cabinet existant (associé, collaborateur ou salarié).",
        "Un prescripteur de plus ; il arrive parfois avec son propre labo.",
        "Pour un cabinet client : se présenter au nouveau praticien. Sinon : occasion d'appeler le cabinet.",
        "La SELARL F (deux dentistes) accueille une troisième praticienne.",
        "Nouveau praticien"),
    Categorie(
        "depart", "Départ d'un dentiste", 3,
        "Une structure a quitté le RPPS depuis trois extractions : fermeture, retraite, vente, passage au "
        "salariat ou exercice ailleurs.",
        "Un client perd un prescripteur ; s'il exerce ailleurs, le labo peut le suivre.",
        "Si c'est un client : le détail dit ce qu'il devient (toujours libéral ailleurs, salarié, plus "
        "d'activité). Le suivre à sa nouvelle adresse.",
        "Le Dr G ferme son cabinet de Lyon ; il exerce désormais dans un cabinet de Villeurbanne.",
        "Disparu", dans_fichier=False),
    Categorie(
        "contact", "Contact mis à jour", 3,
        "Le téléphone ou l'e-mail du cabinet a changé dans le RPPS.",
        "Rien à prospecter, mais le carnet d'adresses est à corriger.",
        "Mettre à jour le numéro dans votre fichier.",
        "Le cabinet H remplace son ancien numéro par une ligne mobile.",
        "Contact modifié"),
)
ADMINISTRATIF = Categorie(
    "administratif", "Administratif", None,
    "Changement d'écriture dans le RPPS sans réalité sur le terrain : identifiant changé par l'ANS, société "
    "créée par le même dentiste à la même adresse, activité existante rattachée à une structure, adresse "
    "complétée, cabinet retiré du RPPS dont le dentiste exerce toujours.",
    "Rien à faire : le cabinet, l'équipe et l'adresse sont les mêmes. Masqué par défaut.",
    "Rien.",
    "Le Dr I crée sa SELARL au même endroit, avec la même équipe : le RPPS lui donne un nouvel identifiant.",
    "Rattachée, Détachée, Succession, Changement administratif, Réapparu, déménagement d'une adresse vide",
    dans_fichier=False)
ETABLI = Categorie(
    "etabli", "Établi", None,
    "Aucun changement utile au labo dans la période : le cabinet existe et exerce comme avant.",
    "Prospection classique, sans moment particulier.",
    "Prospection habituelle.",
    "Le cabinet du Dr J, à la même adresse depuis des années.",
    "aucun événement (ou seulement administratif)")

PAR_CODE = {c.code: c for c in (*CATEGORIES, ADMINISTRATIF, ETABLI)}
CODES_EVENEMENT = tuple(c.code for c in (*CATEGORIES, ADMINISTRATIF))
# catégories affichées par défaut dans l'historique (l'administratif est masqué)
CODES_PAR_DEFAUT = tuple(c.code for c in CATEGORIES)


def guide(*, fichier_client: bool = False) -> tuple[list[str], list[list]]:
    """Feuille « Guide » d'un classeur : en-têtes et une ligne par catégorie."""
    entetes = ["categorie", "priorite", "definition", "pour_le_labo", "que_faire", "exemple_invente"]
    if fichier_client:
        liste = [c for c in CATEGORIES if c.dans_fichier] + [ETABLI]
    else:
        entetes.append("evenements_rpps_regroupes")
        liste = [*CATEGORIES, ADMINISTRATIF]
    lignes = []
    for c in liste:
        l = [c.libelle, c.priorite if c.priorite is not None else "—", c.definition, c.pour_le_labo, c.que_faire,
             c.exemple]
        if not fichier_client:
            l.append(c.origine)
        lignes.append(l)
    return entetes, lignes


def ajouter_guide(wb, *, fichier_client: bool = False, index: int = 0):
    """Ajoute la feuille « Guide » au classeur ``wb`` (en première position par défaut), texte renvoyé à la
    ligne."""
    from openpyxl.styles import Alignment

    from .export import add_table_sheet
    entetes, lignes = guide(fichier_client=fichier_client)
    ws = add_table_sheet(wb, "Guide", entetes, lignes,
                         widths={"categorie": 22, "priorite": 9, "definition": 55, "pour_le_labo": 45,
                                 "que_faire": 50, "exemple_invente": 50, "evenements_rpps_regroupes": 45})
    for ligne in ws.iter_rows(min_row=2):
        for cell in ligne:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    wb.move_sheet(ws, offset=index - wb.index(ws))
    wb.active = wb.index(ws)
    return ws
