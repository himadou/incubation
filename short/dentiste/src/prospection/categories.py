"""Catégories d'événements pour un gérant de laboratoire de prothèse dentaire (01/12/2026).

Le RPPS ne dit pas pourquoi une structure change ; l'historique (``historique.py``) détecte des événements
techniques (apparition, succession, rattachement…). Plus de la moitié n'ont aucune réalité sur le terrain
(identifiant changé par l'ANS, société créée par le même dentiste…). Ce module les regroupe en 6 catégories
qui répondent à la question du labo : « ce dentiste choisit-il ou revoit-il ses fournisseurs ? », plus
« Administratif » (masqué par défaut) et, dans le fichier client, « Établi » (aucun changement récent).

Une seule source pour l'historique (export, API, page) et le fichier client : libellés, priorités,
définitions et exemples. Les exemples sont inventés (aucun vrai nom : le fichier circule chez les clients).
Les priorités sont une **hypothèse** de jugement, pas une mesure. Depuis la v4.13 (plan de classification, étape
K1, décision D2), la priorité d'un événement est celle de son **sous-type** (échelle de la proposition de l'auteur :
1 forte, 2 moyenne, 3 faible) ; celle d'une catégorie est la plus forte de ses sous-types.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace

from . import conservation, renvois


# Durée pendant laquelle un événement justifie un appel : depuis la v5.3 (R1.6, D3), la durée de conservation du
# sous-type (``conservation.toml``) ; au-delà, la structure redevient « Établi » dans le fichier client. Elle remplace
# ``VALIDITE_JOURS`` (v4.13, K4). **Hypothèse**. Absent : jamais dans le fichier client.


@dataclass(frozen=True)
class SousType:
    """Sous-type d'une catégorie (v4.13). ``definition`` et ``exemple`` vides : ceux de la catégorie."""
    code: str
    libelle: str
    priorite: int | None
    definition: str = ""
    exemple: str = ""

    @property
    def validite_jours(self) -> int | None:
        return conservation.duree(self.code)

    @property
    def fenetre_jours(self) -> int | None:
        return conservation.fenetre(self.code)

    def dict(self) -> dict:
        return {**asdict(self), "validite_jours": self.validite_jours, "fenetre_jours": self.fenetre_jours}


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
    par_defaut: bool = True       # affichée par défaut dans l'historique (filtre « Événement », cartes)
    # feuille « Signification » de l'export de l'historique : le RPPS ne donne jamais la raison d'un
    # changement, les causes sont des possibilités à vérifier, pas des constats
    ce_que_montre_le_rpps: str = ""
    causes_possibles: str = ""
    a_verifier: str = ""
    sous_types: tuple[SousType, ...] = ()

    def dict(self) -> dict:
        return {**asdict(self), "sous_types": [s.dict() for s in self.sous_types]}


# Textes écrits avec les renvois de ``renvois.py`` (« <ancien_cabinet> », clauses [avec|sans]) : ``CATEGORIES`` et
# ``ADMINISTRATIF``, plus bas, en sont le rendu avec les noms techniques ; les feuilles « Guide » les rendent pour les
# colonnes livrées.
_MODELES: tuple[Categorie, ...] = (
    Categorie(
        "installation", "Installation", 1,
        "Un dentiste ouvre son propre cabinet à une nouvelle adresse : première installation, ou collaborateur "
        "ou salarié (y compris d'un centre de santé) qui s'installe à son compte.",
        "Il choisit ses fournisseurs maintenant : c'est le meilleur moment pour se présenter.",
        "Se présenter vite, avant qu'il ait choisi son labo. Si le numéro manque, appeler le cabinet où il "
        "exerçait[ (colonne <ancien_cabinet>)].",
        "La Dr A était collaboratrice au cabinet du Dr B à Nîmes ; elle ouvre son cabinet à Alès.",
        "Nouveau cabinet : première installation, collaborateur ou salarié devenu titulaire à une autre adresse",
        sous_types=(
            SousType("nouvelle_adresse", "Nouvelle adresse", 1,
                     "Aucun autre cabinet n'était inscrit à cette adresse à la publication précédente (dans notre "
                     "archive seulement : elle commence le 19/11/2026).",
                     "La Dr A ouvre son cabinet dans un local commercial neuf à Alès."),
            SousType("adresse_occupee", "Adresse déjà occupée", 2,
                     "D'autres dentistes étaient déjà inscrits à cette adresse (cabinet de groupe, maison de santé, "
                     "immeuble médical) : il s'installe à son compte parmi eux. Une reprise par un confrère venu "
                     "d'ailleurs, quand l'ancien cabinet quitte le RPPS, est classée en Reprise.",
                     "La Dr A crée sa société dans le cabinet de groupe où exercent déjà deux confrères.")),
        ce_que_montre_le_rpps="Un cabinet jamais vu dans notre archive dont un praticien devient titulaire libéral "
            "à une adresse où il ne l'était pas, et n'était titulaire nulle part ailleurs : absent du RPPS ou seulement "
            "salarié avant, ou collaborateur ou salarié d'un cabinet situé à une autre adresse[ (<detail> dit "
            "lequel)].",
        causes_possibles="Installation d'un jeune praticien ; collaborateur ou salarié (y compris d'un centre de "
            "santé) qui s'installe à son compte ; ouverture d'un centre de santé ; reprise d'un cabinet par un "
            "confrère qui n'y exerçait pas (l'ancienne structure part alors en « Départ d'un dentiste », souvent à la "
            "même adresse).",
        a_verifier="Le RPPS n'a aucune date d'ouverture : la date est celle de la première publication qui "
            "contient le cabinet. Le RPPS enregistre une société 2 semaines à plusieurs mois après sa création à "
            "l'Insee (mesuré le 26/11/2026). Annuaire des entreprises : date de création du SIREN (pour un cabinet en "
            "nom propre, c'est la première installation du praticien, pas celle du cabinet)."),
    Categorie(
        "reprise", "Reprise d'un cabinet", 2,
        "Un nouveau titulaire dans un cabinet qui existe déjà : le collaborateur ou salarié du cabinet en "
        "devient titulaire ou associé, à la même adresse.",
        "Un nouveau titulaire revoit souvent les fournisseurs de son prédécesseur.",
        "Appeler le cabinet et demander le nouveau titulaire ; vérifier si l'ancien titulaire part (retraite).",
        "Le Dr C, collaborateur du Dr D depuis trois ans, devient titulaire du cabinet ; le Dr D prépare sa "
        "retraite.",
        "Nouveau cabinet : collaborateur ou salarié devenu titulaire à la même adresse",
        sous_types=(
            SousType("reprise", "Reprise", 2,
                     "Un titulaire part, un autre arrive à la même adresse : le collaborateur ou salarié devient "
                     "titulaire et la structure où il exerçait a quitté le RPPS ; ou un confrère venu d'ailleurs "
                     "s'installe à l'adresse d'un cabinet qui quitte le RPPS au même moment.",
                     "Le Dr C reprend le cabinet du Dr D, parti à la retraite."),
            SousType("passage_titulaire", "Passage au statut de titulaire", 2,
                     "Le collaborateur ou salarié devient titulaire à la même adresse et la structure où il exerçait "
                     "est toujours inscrite : le précédent titulaire reste, au moins pour l'instant.",
                     "Le Dr C, collaborateur du Dr D, s'associe avec lui ; le Dr D continue d'exercer.")),
        ce_que_montre_le_rpps="Un cabinet jamais vu dans notre archive dont un titulaire était collaborateur ou "
            "salarié d'un cabinet au même code postal et au même numéro de rue[ (lus à la fin de <detail>)].",
        causes_possibles="Collaborateur qui succède au titulaire (retraite, vente) ; association ; nouvelle société "
            "créée par le collaborateur dans les murs du cabinet.",
        a_verifier="L'ancien titulaire reste-t-il ? Un « Départ d'un dentiste » à la même adresse au même moment "
            "fait penser à une retraite ou une vente. Une adresse réécrite autrement dans le RPPS peut faire classer "
            "une reprise en Installation."),
    Categorie(
        "nouveau_lieu", "Nouveau lieu", 2,
        "Un dentiste déjà installé change d'adresse ou ouvre un second lieu d'exercice (second cabinet, "
        "vacations en clinique).",
        "Il s'équipe souvent à cette occasion (empreinte numérique, par exemple) ; il garde parfois son labo.",
        "Appeler l'ancien cabinet[ (colonne <ancien_cabinet>)] pour avoir le nouveau numéro ; proposer les services "
        "liés à l'installation.",
        "Le Dr E quitte le 10 rue des Lilas pour le 2 avenue de la Gare ; ou il ouvre un second cabinet à "
        "20 km du premier.",
        "Déménagement ; Nouveau cabinet d'un praticien déjà titulaire ailleurs (nouveau site)",
        sous_types=(
            SousType("deuxieme_site", "Deuxième site", 2,
                     "Un dentiste déjà titulaire ouvre un cabinet à une autre adresse ; son premier cabinet est "
                     "toujours inscrit au RPPS.",
                     "Le Dr E, installé à Dijon, ouvre un second cabinet à Beaune."),
            SousType("demenage", "Déménagement", 3,
                     "L'adresse du cabinet change ; ou un titulaire ouvre un cabinet ailleurs et son premier cabinet "
                     "a quitté le RPPS (disparu, remplacé ou détaché).",
                     "Le Dr E quitte le 10 rue des Lilas pour le 2 avenue de la Gare.")),
        ce_que_montre_le_rpps="Le numéro, la voie ou le code postal de la structure a changé[ (<detail> donne "
            "l'adresse précédente)] ; ou un cabinet jamais vu dont un titulaire l'est déjà d'un autre cabinet "
            "(nouveau site).",
        causes_possibles="Déménagement réel ; second cabinet ; vacations en clinique ou à l'hôpital ; déménagement "
            "dont l'ancien site reste ouvert ; correction ou complément d'adresse par le praticien ou l'Ordre.",
        a_verifier="[Comparer avec <detail> : une|Une] simple réécriture de la même adresse n'est pas un déménagement "
            "(un ancien numéro vide est classé Administratif). Un site « en établissement » (clinique, hôpital) est "
            "souvent un lieu de vacations : appeler le cabinet principal."),
    Categorie(
        "equipe", "Équipe qui s'agrandit", 3,
        "Un praticien de plus dans un cabinet existant (associé, collaborateur ou salarié).",
        "Un prescripteur de plus ; il arrive parfois avec son propre labo.",
        "Pour un cabinet client : se présenter au nouveau praticien. Sinon : occasion d'appeler le cabinet.",
        "La SELARL F (deux dentistes) accueille une troisième praticienne.",
        "Nouveau praticien",
        sous_types=(SousType("nouveau_praticien", "Nouveau praticien", 3),
                    SousType("arrivee_ameli", "Arrivée vue aussi dans Ameli", 3,
                             "Un praticien déjà inscrit rejoint un cabinet existant, et l'annuaire santé Ameli le montre "
                             "aussi à cette adresse. Ameli est en partie alimenté par le même registre : c'est un indice "
                             "de plus, pas une confirmation.",
                             "Le Dr K, collaborateur à Mâcon, rejoint la SELARL L à Chalon-sur-Saône ; l'annuaire "
                             "santé Ameli le donne aussi à Chalon.")),
        ce_que_montre_le_rpps="Un titulaire ou associé libéral dont le numéro RPPS n'apparaissait dans "
            "aucune ligne du RPPS auparavant (ni salarié, ni sans structure, ni hors périmètre).",
        causes_possibles="Première inscription au RPPS (jeune diplômé qui s'associe directement) ; arrivée de "
            "l'étranger ; retour après une radiation.",
        a_verifier="Signal fort mais rare. L'archive commence le 19/11/2026 : un praticien inscrit "
            "avant n'est jamais « nouveau »."),
    Categorie(
        "arrivee", "Arrivée dans une équipe (à confirmer)", 3,
        "Un praticien déjà inscrit au RPPS rejoint un cabinet qui existait à la publication précédente (collaborateur, "
        "associé ou salarié) : il venait d'un cabinet à une autre adresse, d'une autre activité (salarié, hôpital) ou "
        "n'était pas inscrit. Choix prudent : sont écartés, en Administratif, les praticiens inscrits "
        "sans cabinet la veille (simple mise à jour du registre, probablement), ceux qui étaient dans un autre cabinet à la même "
        "adresse (réorganisation) et les salariés de centre de santé.",
        "Un prescripteur de plus dans un cabinet connu ; il arrive parfois avec son propre labo.",
        "À confirmer avant d'appeler (site du cabinet, annuaire santé Ameli) : sur 30 cas vérifiés le 04/12/2026, "
        "plus de la moitié n'ont pas pu l'être par des sources publiques.",
        "Le Dr K, collaborateur dans un cabinet de Mâcon, rejoint la SELARL L à Chalon-sur-Saône.",
        "Arrivée (praticien qui rejoint une structure existante)", dans_fichier=False, par_defaut=False,
        ce_que_montre_le_rpps="Le numéro RPPS du praticien apparaît dans un cabinet déjà présent à la publication "
            "précédente, où il n'était pas[ ; <detail> donne son rôle, son mode d'exercice et d'où il vient].",
        causes_possibles="Nouveau collaborateur ou associé ; jeune diplômé ; changement de cabinet ; second lieu "
            "d'exercice ; mise à jour tardive du registre pour un praticien déjà là.",
        a_verifier="Signal faible, encore peu vérifié : masqué par défaut. L'annuaire santé Ameli le montre-t-il à cette adresse depuis peu ?",
        sous_types=(SousType("arrivee", "Arrivée", 3),)),
    Categorie(
        "depart", "Départ d'un dentiste", 3,
        "Un cabinet a quitté le RPPS depuis trois publications : fermeture, retraite, vente, passage au "
        "salariat ou exercice ailleurs.",
        "Un client perd un prescripteur ; s'il exerce ailleurs, le labo peut le suivre.",
        "Si c'est un client : [<detail> dit|chercher] ce qu'il devient (installé ailleurs, salarié, plus "
        "d'activité). Le suivre à sa nouvelle adresse.",
        "Le Dr G ferme son cabinet de Lyon ; il exerce désormais dans un cabinet de Villeurbanne.",
        "Disparu", dans_fichier=False,
        sous_types=(
            SousType("avec_successeur", "Avec successeur", 3,
                     "Un nouveau cabinet apparaît à la même adresse au même moment : "
                     "retraite ou vente probable.",
                     "Le Dr G part à la retraite ; la Dr H s'installe dans ses locaux."),
            SousType("sans_successeur", "Sans successeur", 3,
                     "Aucun nouveau cabinet à cette adresse au même moment : fermeture, passage au salariat, "
                     "départ ou retard du registre.",
                     "Le Dr G ferme son cabinet de Lyon et devient salarié d'un centre de santé."),
            SousType("autre_site", "Ferme ce cabinet, exerce ailleurs", 3,
                     "Le cabinet a quitté le RPPS ; le dentiste continue dans un autre cabinet où il exerçait déjà. Il "
                     "ne s'installe nulle part : l'un de ses sites ferme.",
                     "Le Dr G ferme son cabinet de Lyon et garde celui de Villeurbanne."),
            SousType("hors_zone", "Hors zone", 3,
                     "Le dentiste quitte la zone du labo pour s'installer à une adresse plus lointaine que le rayon "
                     "choisi. N'existe que si une zone est choisie ; sinon, c'est un déménagement.",
                     "Le Dr G quitte Lyon et ouvre son cabinet à Nantes.")),
        ce_que_montre_le_rpps="Cabinet absent de 3 publications de suite, sans autre qui le reprenne et "
            "sans titulaire resté inscrit sans cabinet.",
        causes_possibles="Fermeture ; retraite ; décès ; cessation ou suspension d'activité ; départ à l'étranger ; "
            "passage au salariat (centre de santé, hôpital) ; cabinet vendu à un confrère qui n'y exerçait pas (le "
            "repreneur apparaît en « Installation », souvent à la même adresse) ; retard ou erreur du registre.",
        a_verifier="Le RPPS ne dit pas laquelle[, mais <detail> dit ce que devient chaque titulaire : "
            "installé ou déjà présent ailleurs, devenu salarié, ou sans activité inscrite (retraite, décès, "
            "radiation, départ)]. L'annuaire santé Ameli peut garder l'ancienne adresse quelque temps."),
    Categorie(
        "contact", "Contact mis à jour", 3,
        "Le téléphone du cabinet a changé dans le RPPS.",
        "Rien à prospecter, mais le carnet d'adresses est à corriger.",
        "Mettre à jour le numéro dans votre fichier.",
        "Le cabinet H remplace son ancien numéro par une ligne mobile.",
        "Contact modifié", dans_fichier=False,   # D3 (v4.13) : le nouveau numéro est déjà dans « telephone »
        sous_types=(SousType("contact", "Contact mis à jour", 3),),
        ce_que_montre_le_rpps="Le téléphone inscrit au RPPS pour la structure a changé (ajout, "
            "suppression ou nouvelle valeur).",
        causes_possibles="Nouveau numéro ou nouvelle ligne ; secrétariat ou plateforme de rendez-vous ; correction "
            "d'une erreur ; numéro retiré par le praticien.",
        a_verifier="Ne dit rien sur l'activité du cabinet.[ La valeur actuelle est dans <telephone>.]"),
)
_MODELE_ADMINISTRATIF = Categorie(
    "administratif", "Administratif", None,
    "Changement d'écriture dans le RPPS sans réalité sur le terrain : identifiant changé par le registre, société "
    "créée par le même dentiste à la même adresse, activité existante rattachée à une structure, adresse "
    "complétée, cabinet retiré du RPPS dont le dentiste exerce toujours.",
    "Rien à faire : le cabinet, l'équipe et l'adresse sont les mêmes. Masqué par défaut.",
    "Rien.",
    "Le Dr I crée sa SELARL au même endroit, avec la même équipe : le RPPS lui donne un nouvel identifiant.",
    "Rattachée, Détachée, Succession, Changement administratif, Réapparu, déménagement d'une adresse vide",
    dans_fichier=False,
    sous_types=(SousType("administratif", "Administratif", None),),
    ce_que_montre_le_rpps="Une structure nouvelle dont un titulaire l'était déjà à la même adresse, ou exerçait sans "
        "structure ; une structure qui en reprend une autre avec un praticien commun ; une structure retirée dont le "
        "titulaire exerce toujours sans structure ; un retour après une absence ; une adresse complétée là où le numéro "
        "était vide.",
    causes_possibles="Nouvel identifiant donné par le registre ; cabinet individuel transformé en société d'exercice "
        "(SELARL, SELAS) ; groupe scindé en une structure par praticien ; activité existante rattachée à une structure "
        "; retrait temporaire ou erreur de publication du registre. Rien ne change sur place.",
    a_verifier="Rien à vérifier pour prospecter.[ Le type exact (Rattachée, Détachée, Succession, Changement "
        "administratif, Réapparu) est dans la colonne <changement_rpps>.]")
ETABLI = Categorie(
    "etabli", "Établi", None,
    "Aucun changement utile au labo dans la période : le cabinet existe et exerce comme avant.",
    "Prospection classique, sans moment particulier.",
    "Prospection habituelle.",
    "Le cabinet du Dr J, à la même adresse depuis des années.",
    "aucun événement (ou seulement administratif)")

_TEXTES = ("definition", "pour_le_labo", "que_faire", "exemple", "ce_que_montre_le_rpps", "causes_possibles", "a_verifier")


def _rendu(c: Categorie, libelles: dict[str, str] | None = None) -> Categorie:
    """La catégorie avec ses renvois à une colonne rendus pour ``libelles`` (``renvois.resoudre``)."""
    return replace(c, **{f: renvois.resoudre(getattr(c, f), libelles) for f in _TEXTES})


CATEGORIES: tuple[Categorie, ...] = tuple(_rendu(c) for c in _MODELES)
ADMINISTRATIF = _rendu(_MODELE_ADMINISTRATIF)
PAR_CODE = {c.code: c for c in (*CATEGORIES, ADMINISTRATIF, ETABLI)}
# sous-types de toutes les catégories d'événement : code -> (catégorie, sous-type) ; les codes sont uniques
SOUS_TYPES: dict[str, tuple[Categorie, SousType]] = {s.code: (c, s) for c in (*CATEGORIES, ADMINISTRATIF)
                                                      for s in c.sous_types}
CODES_SOUS_TYPE = tuple(SOUS_TYPES)

# Fiabilité d'un événement, trois valeurs (plan export historique, H4 ; deux valeurs en v4.13, K2.3). « sûr » veut dire
# **lu tel quel dans le RPPS**, pas vérifié sur place. Ne pas confondre avec ``confiance_contact`` (A/B/C, contacts).
FIABILITES = {
    "sur": ("sûr", "Lu tel quel dans le registre (RPPS), sans rapprochement, ou confirmé par le répertoire Sirene de "
                   "l'Insee (établissement créé à la même adresse, ou fermé). Un départ n'est « sûr » que si Sirene "
                   "montre l'établissement fermé. Le registre peut être en retard ou se tromper : ce n'est pas une "
                   "vérification sur place."),
    "probable": ("probable", "Déduit d'un rapprochement, par l'adresse ou par une fenêtre de temps : la lecture la plus "
                             "vraisemblable, pas un constat."),
    "a_verifier": ("à vérifier", "Indice faible ou information manquante (arrivée dans une équipe, autre numéro dans la "
                                 "même rue, commune ou lieu d'exercice inconnu) : à vérifier avant d'en parler."),
}
# Justesse mesurée des mouvements (export de l'historique), sur les cas neufs vérifiés par l'auteur le 16/12/2026
# (``plans/mesure-mouvements.md``, dossier v4.15 point 9). À mettre à jour à chaque nouvelle mesure indépendante.
_JUSTESSE_MODELE = (
    "Vérification à la main, le 16/12/2026, de 21 mouvements que l'outil n'avait jamais vus (petit échantillon : ordres "
    "de grandeur seulement). « sûr » confirmé par le répertoire Sirene (établissement créé ou "
    "fermé[, colonne <sirene>]) : juste 6 fois sur 7. « sûr » lu dans le registre seul : 3 fois sur 5. « probable » : environ une fois sur "
    "deux (4 sur 9). Une ligne « probable » ou « à vérifier » est une piste à vérifier avant d'en parler, pas un fait.")
JUSTESSE_MESUREE = renvois.resoudre(_JUSTESSE_MODELE)


def justesse_mesuree(libelles: dict[str, str] | None = None) -> str:
    """``JUSTESSE_MESUREE`` pour les colonnes livrées (renvoi à « sirene »)."""
    return renvois.resoudre(_JUSTESSE_MODELE, libelles)

_FIABILITE_SOUS_TYPE = {
    "nouvelle_adresse": "sur", "deuxieme_site": "sur", "nouveau_praticien": "sur", "contact": "sur", "administratif": "sur",
    "autre_site": "sur", "hors_zone": "sur", "adresse_occupee": "probable", "reprise": "probable",
    "passage_titulaire": "probable", "demenage": "probable", "avec_successeur": "probable", "sans_successeur": "probable",
    "arrivee": "a_verifier", "arrivee_ameli": "a_verifier"}


def fiabilite(sous_type: str, type_: str, detail: str | None = "") -> str:
    """Fiabilité d'un événement d'après son sous-type. Un collaborateur qui s'installe ailleurs est « probable » : sa
    nouvelle adresse a été comparée à l'ancienne. ``mouvements.py`` la précise (devenir, comparaison des adresses, commune)."""
    if type_ == "arrivee":
        return "a_verifier"
    if sous_type == "nouvelle_adresse" and (detail or "").startswith("collaborateur"):
        return "probable"
    return _FIABILITE_SOUS_TYPE[sous_type]


# Une phrase d'action par ligne de mouvement (plan export historique, H5), remplie par ``mouvements.py`` : {joindre} est
# un appel s'il y a un numéro, sinon une visite. Deux branches quand la ligne peut concerner un client du labo.
ACTIONS = {
    "nouvelle_adresse": "Se présenter vite, avant le choix d'un labo : {joindre}.",
    "adresse_occupee": "Se présenter : {joindre}.",
    "reprise": "Si le cabinet est votre client : se présenter au nouveau titulaire. Sinon, c'est l'occasion : {joindre}.",
    "passage_titulaire": "Si le cabinet est votre client : se présenter au nouveau titulaire. Sinon, c'est l'occasion : "
                         "{joindre}.",
    "deuxieme_site": "Si c'est votre client : proposer de travailler aussi avec ce second cabinet. Sinon : {joindre}.",
    "demenage": "Si c'est votre client : le suivre {au_adresse}. Sinon : {joindre}.",
    "entrant": "Nouveau prospect dans votre zone : {joindre}.",
    "nouveau_praticien": "Si le cabinet est votre client : se présenter au nouveau praticien. Sinon, c'est l'occasion : "
                         "{joindre}.",
    "arrivee": "À confirmer d'abord (site du cabinet, annuaire santé Ameli). Ensuite : {joindre}.",
    "arrivee_ameli": "À confirmer d'abord (site du cabinet). Si le cabinet est votre client : se présenter au nouveau "
                     "praticien. Sinon : {joindre}.",
    "avec_successeur": "Si c'est votre client : faire le point sur les travaux en cours. Dans tous les cas, se présenter à "
                       "{successeur}, {au_adresse}.",
    "sans_successeur": "Si c'est votre client : faire le point sur les travaux en cours. Sinon : rien à faire.",
    "suivi": "Si c'est votre client : faire le point sur les travaux en cours, puis le retrouver à {destination}. Sinon : "
             "rien à faire.",
    # la destination est hors du rayon choisi (proposition amelioration-v3, § 7) : ne pas proposer de le suivre
    "suivi_hors_zone": "Si c'est votre client : faire le point sur les travaux en cours ; il part exercer hors de votre "
                       "zone ({hors_zone}). Sinon : rien à faire.",
    "hors_zone": "Si c'est votre client : lui demander si son labo change ; nouvelle adresse : {adresse}. Sinon : rien à "
                 "faire, départ de votre zone.",
    "contact": "Mettre à jour le numéro dans votre fichier.",
    "administratif": "Rien à faire.",
}
ACTION_OPPOSITION = "Opposition : ne pas contacter."
ACTION_VOISINE = "Vérifier d'abord : c'est peut-être une simple correction d'adresse. "


CODES_EVENEMENT = tuple(c.code for c in (*CATEGORIES, ADMINISTRATIF))
# catégories affichées par défaut dans l'historique (l'administratif est masqué)
CODES_PAR_DEFAUT = tuple(c.code for c in CATEGORIES if c.par_defaut)


# en-têtes lisibles du Guide du fichier client (v5.3)
ENTETES_GUIDE_CLIENT = {"evenement": "Événement", "sous_type": "Précision", "priorite": "Priorité",
                        "definition": "Définition", "pour_le_labo": "Pour le labo", "que_faire": "Que faire",
                        "exemple_invente": "Exemple (inventé)"}


def guide(libelles: dict[str, str] | None = None, *,
          que_faire: dict[str, str] | None = None) -> tuple[list[str], list[list]]:
    """Feuille « Guide » du fichier client : en-têtes et une ligne par sous-type des catégories livrées. ``libelles`` :
    colonnes livrées (code -> en-tête), pour les renvois ; absent : toutes, sous leur nom technique. ``que_faire`` :
    textes à la place de ceux de la catégorie, par code (v5.3 : ``fichier.QUE_FAIRE_CLIENT``)."""
    que_faire = que_faire or {}
    entetes = ["evenement", "sous_type", "priorite", "definition", "pour_le_labo", "que_faire", "exemple_invente"]
    return entetes, [[*_tete(c, s), c.pour_le_labo, que_faire.get(c.code, c.que_faire), s.exemple or c.exemple]
                     for c in (*(_rendu(m, libelles) for m in _MODELES if m.dans_fichier), ETABLI)
                     for s in c.sous_types or (SousType("", "", c.priorite),)]


def _tete(c: Categorie, s: SousType) -> list:
    """Événement, sous-type (vide quand il est seul : il porte le nom de la catégorie), priorité, définition."""
    return [c.libelle, s.libelle if len(c.sous_types) > 1 else "", s.priorite if s.priorite is not None else "—",
            s.definition or c.definition]


def guide_mouvements(*, administratif: bool = False, libelles: dict[str, str] | None = None) -> tuple[list[str], list[list]]:
    """Feuille « Guide » de l'export de l'historique (ancien « Guide » et ancienne « Signification » réunis) : à gauche
    ce que le labo peut en faire, à droite ce que montre le registre ; puis les trois fiabilités. ``libelles`` : colonnes
    livrées (code -> en-tête), pour les renvois ; absent : toutes, sous leur nom technique."""
    entetes = ["evenement", "sous_type", "priorite", "ce_que_ca_veut_dire", "ce_que_vous_pouvez_en_faire",
               "exemple_invente", "ce_que_montre_le_registre", "causes_possibles", "a_verifier"]
    lignes = [[*_tete(c, s), f"{c.pour_le_labo} {c.que_faire}", s.exemple or c.exemple, c.ce_que_montre_le_rpps,
               c.causes_possibles, c.a_verifier]
              for c in (_rendu(m, libelles) for m in (*_MODELES, *((_MODELE_ADMINISTRATIF,) if administratif else ())))
              for s in c.sous_types]
    lignes += [[f"Fiabilité : {lib}", "", "", texte, "", "", "", "", ""] for lib, texte in FIABILITES.values()]
    lignes.append(["Fiabilité : justesse mesurée", "", "", justesse_mesuree(libelles), "", "", "", "", ""])
    return entetes, lignes


def ajouter_guide(wb, contenu: tuple[list[str], list[list]] | None = None, *, index: int = 0):
    """Ajoute la feuille « Guide » au classeur ``wb`` (en première position par défaut), texte renvoyé à la
    ligne. ``contenu`` : en-têtes et lignes, par défaut le guide du fichier client."""
    from openpyxl.styles import Alignment

    from .export import add_table_sheet
    entetes, lignes = contenu or guide()
    ws = add_table_sheet(wb, "Guide", entetes, lignes,
                         widths={"evenement": 22, "sous_type": 22, "priorite": 9, "definition": 55, "pour_le_labo": 45,
                                 "que_faire": 50, "exemple_invente": 50, "ce_que_ca_veut_dire": 55,
                                 "ce_que_vous_pouvez_en_faire": 55, "ce_que_montre_le_registre": 55,
                                 "causes_possibles": 60, "a_verifier": 60,
                                 **{ENTETES_GUIDE_CLIENT[k]: v for k, v in (("evenement", 22), ("sous_type", 22),
                                    ("priorite", 9), ("definition", 55), ("pour_le_labo", 45), ("que_faire", 50),
                                    ("exemple_invente", 50))}})
    for ligne in ws.iter_rows(min_row=2):
        for cell in ligne:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    wb.move_sheet(ws, offset=index - wb.index(ws))
    wb.active = index
    return ws
