"""Schémas de l'API ``/v1`` : ils forment le contrat OpenAPI dont le frontend génère ses types."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from ..export_mouvements import FiltresMouvements


class Source(BaseModel):
    extractions: int
    premiere: str | None = None
    derniere: str | None = None


class Base(BaseModel):
    prospects: int
    conversations: int
    clients: int
    commandes: int


class Worker(BaseModel):
    actif: bool
    dernier_signe: str | None = None


class Couverture(BaseModel):
    """Publications RPPS archivées sur publications réelles (historique d'activité data.gouv.fr)."""
    depuis: str
    publiees: int
    archivees: int
    manquees: list[str] = Field(description="Jours publiés par l'ANS mais non archivés (machine éteinte) : perdus")
    mesuree_le: str | None = None


class Etat(BaseModel):
    version_api: str
    rpps: Source
    bodacc: Source
    finess: Source
    ameli: Source
    base: Base
    taches: dict[str, int]
    worker: Worker
    couverture: Couverture | None = None
    alertes: list[str] = Field(description="Jours bloqués, extraction RPPS trop ancienne, dernier archivage en échec")


class Departement(BaseModel):
    code: str
    nom: str
    locatif: str = Field(description="Forme usuelle dans une phrase : « en Côte-d'Or », « dans le Rhône »")


class Region(BaseModel):
    code: str
    nom: str
    departements: list[str]


class Zones(BaseModel):
    departements: list[Departement]
    regions: list[Region]


class Commune(BaseModel):
    code_insee: str
    nom: str
    departement: str | None
    lat: float
    lon: float


class NouvelleTache(BaseModel):
    type: str = Field(examples=["extrait"])
    params: dict[str, Any] = Field(default_factory=dict, examples=[{"rayon": "71850:40"}])


class Tache(BaseModel):
    id: int
    type: str
    params: dict[str, Any]
    statut: Literal["en_attente", "en_cours", "termine", "echec"]
    progression: str
    resultat: Any = None
    erreur: str | None = None
    cree_le: str
    debut: str | None = None
    fin: str | None = None


class BilanImport(BaseModel):
    prospects_crees: int
    prospects_maj: int
    conversations_creees: int
    conversations_maj: int
    fichiers: list[str]


class Prospect(BaseModel):
    id: int
    segment: str
    prenom: str
    nom: str
    entreprise: str
    code_postal: str
    commune: str
    zone: str
    rayon_km: float | None
    profil_linkedin: str
    courriel: str
    telephone: str
    siret: str
    source: str
    opposition: int
    notes: str
    cree_le: str
    maj_le: str
    siren: str | None = Field(None, description="labo recruté depuis la page Recrutement (un prospect par SIREN)")
    motif_recrutement: str = ""
    distance_km: float | None = None
    ref_structure: str | None = None
    recrute_le: str | None = None


class Conversation(BaseModel):
    id: int
    numero: int
    prospect_id: int | None
    champs: dict[str, str] = Field(description="Colonnes de la fiche de notes (docs/script-conversations.md §7)")
    maj_le: str


class EchecPublication(BaseModel):
    depuis: str = Field(description="fin du premier essai en échec")
    fin: str = Field(description="fin du dernier essai en échec")
    essais: int
    erreur: str = Field(description="première ligne de l'erreur du dernier essai")


class MiseAJourHistorique(BaseModel):
    action: Literal["suivre", "historique", "archive", "aucune"] = Field(
        description="suivre : tâche déjà en file ou en cours ; historique : reconstruction lancée ; archive : "
                    "archivage puis reconstruction lancés ; aucune : rien à faire ou vérification impossible")
    raison: str
    avertissement: str | None = Field(None, description="par exemple : plusieurs reconstructions en échec d'affilée")
    tache_id: int | None = Field(None, description="tâche à suivre par /v1/taches/{id}")


class EtatHistorique(BaseModel):
    version: str
    publiee_le: str
    extractions: list[str]
    premiere: str
    derniere: str
    bloquees: dict[str, str]
    alertes: list[str]
    structures_presentes: int
    structures_detachees: int = 0     # versions publiées avant la v4.10 : absent
    evenements: dict[str, int] = Field(description="par changement RPPS (type technique)")
    par_categorie: dict[str, int] = Field(default_factory=dict, description="par événement pour un labo (categories.py)")
    delai_disparu: int
    echec_publication: EchecPublication | None = Field(
        None, description="reconstructions en échec depuis la dernière réussite : la page montre une version ancienne")


CategorieEvenement = Literal["installation", "reprise", "nouveau_lieu", "equipe", "arrivee", "depart", "contact",
                             "administratif"]
Fiabilite = Literal["sur", "probable", "a_verifier"]
SousTypeEvenement = Literal["nouvelle_adresse", "adresse_occupee", "reprise", "passage_titulaire", "deuxieme_site",
                            "demenage", "nouveau_praticien", "arrivee", "arrivee_ameli", "avec_successeur", "sans_successeur", "autre_site",
                            "hors_zone", "contact", "administratif"]


class SousTypeLabo(BaseModel):
    """Sous-type d'une catégorie (v4.13) : sa priorité est celle des événements qu'il classe."""
    code: str
    libelle: str
    priorite: int | None = Field(None, description="1 forte, 2 moyenne, 3 faible ; vide = rien à prospecter")
    definition: str = Field("", description="vide : celle de la catégorie")
    exemple: str = Field("", description="vide : celui de la catégorie")
    validite_jours: int | None = Field(None, description="durée de conservation (v5.3, conservation.toml) : « valable "
                                       "jusqu'au » = jour + durée (hypothèse) ; vide : jamais livré")
    fenetre_jours: int | None = Field(None, description="fenêtre d'opportunité : « à contacter avant le » = jour + "
                                      "fenêtre (hypothèse) ; vide : jamais livré")


class CategorieLabo(BaseModel):
    """Catégorie d'événement pour un labo (``categories.py``) : définition et exemple inventé."""
    code: str
    libelle: str
    priorite: int | None = Field(None, description="la plus forte de ses sous-types (1 = à appeler d'abord ; vide = "
                                                    "rien à prospecter)")
    definition: str
    pour_le_labo: str
    que_faire: str
    exemple: str
    origine: str
    dans_fichier: bool
    ce_que_montre_le_rpps: str
    causes_possibles: str
    a_verifier: str
    sous_types: list[SousTypeLabo]
    par_defaut: bool = Field(description="affichée par défaut dans l'historique (l'administratif est masqué)")


class Evenement(BaseModel):
    jour: date
    type: str
    id_structure: str
    rpps: str | None = None
    jour_precedent: date | None = None
    departement: str | None = None
    code_postal: str | None = None
    detail: str = ""
    id_precedent: str | None = Field(None, description="succession ou déménagement lié : structure reprise ; nouveau "
                                     "cabinet : structure d'origine du titulaire (v4.13)")
    raison_sociale: str | None = None
    enseigne: str | None = None
    commune: str | None = None
    type_structure: str | None = None
    lieu: str | None = Field(None, description="commune (code INSEE), sinon code postal : clé du tri par lieu")
    nb_evenements_lieu: int | None = Field(None, description="événements du même lieu sous les mêmes filtres (avant la limite)")
    complement_adresse: str | None = None
    categorie: CategorieEvenement = Field("administratif", description="catégorie pour un labo")
    categorie_libelle: str = ""
    sous_type: SousTypeEvenement = Field("administratif", description="sous-type (v4.13), lu sur la catégorie et le "
                                         "statut de la structure d'origine")
    sous_type_libelle: str = ""
    id_evenement: str | None = Field(None, description="v4.13 : même événement sur le terrain (arrivée et départ à la "
                                     "même adresse) ; stable d'une reconstruction à l'autre")
    id_ancien_cabinet: str | None = Field(None, description="cabinet précédent : départ lié, structure d'origine du "
                                          "titulaire ou structure reprise")
    fiabilite: Fiabilite = Field("sur", description="sur : lu tel quel dans le RPPS ; probable : rapprochement ; "
                                 "a_verifier : indice faible (categories.FIABILITES)")
    nb_structures_adresse_avant: int | None = Field(None, description="nouveau cabinet : autres structures à la même "
                                                    "adresse à l'extraction précédente")
    priorite: int | None = Field(None, description="priorité du sous-type : 1 forte, 2 moyenne, 3 faible")
    que_faire: str = ""
    etablissement: str | None = Field(None, description="établissement de santé (clinique, hôpital) d'après l'adresse "
                                      "RPPS : vacations ou bloc plutôt qu'un cabinet ; signal, pas constat")


class Mouvement(BaseModel):
    """Événement rendu lisible pour un labo (``mouvements.py``)."""
    jour: date
    jour_precedent: date | None = None
    type: str
    changement_rpps: str
    id_structure: str
    id_precedent: str | None = None
    rpps: str | None = None
    praticien: str | None = Field(None, description="« Dr Prénom NOM » : praticien concerné, sinon les titulaires du cabinet")
    raison_sociale: str | None = None
    enseigne: str | None = None
    type_structure: str | None = None
    adresse: str | None = None
    complement_adresse: str | None = None
    code_postal: str | None = None
    commune: str | None = None
    code_commune: str | None = None
    commune_source: str | None = Field(None, description="RPPS, ou comment la commune a été reconstituée")
    departement: str | None = None
    lieu: str | None = Field(None, description="commune (code INSEE), sinon code postal : clé du tri par lieu")
    nb_evenements_lieu: int
    distance_km: int | None = Field(None, description="à vol d'oiseau, entre centres de communes ; None sans zone")
    dans_zone: bool | None = Field(None, description="l'adresse actuelle est dans la zone (sinon, l'ancienne l'est)")
    distance_source: str | None = Field(None, description="commune, code postal (approximatif) ou inconnue")
    telephone: str | None = None
    telephone_source: str | None = Field(None, description="« RPPS », sinon la source du numéro complété (annuaire santé "
                                                           "Ameli, vérification manuelle…) et sa date")
    telephone_info: str | None = Field(None, description="pourquoi le téléphone manque")
    ancien_cabinet: str | None = None
    telephone_ancien_cabinet: str | None = None
    telephone_ancien_cabinet_source: str | None = Field(None, description="« RPPS », sinon la source du numéro complété "
                                                                          "de l'ancien cabinet et sa date")
    detail: str = ""
    categorie: CategorieEvenement
    categorie_libelle: str
    sous_type: SousTypeEvenement
    sous_type_libelle: str
    priorite: int | None = None
    que_faire: str = ""
    action: str = Field("", description="ce que le labo peut faire pour cette ligne, client ou non")
    fiabilite: Fiabilite
    fiabilite_libelle: str
    id_mouvement: str = Field(description="identifiant stable, même si le mouvement est complété plus tard")
    complete_le: date | None = Field(None, description="dernier événement rattaché, s'il est postérieur à ``jour``")
    entrant: bool = Field(False, description="vient de l'extérieur de la zone : un nouveau prospect")
    etablissement: str | None = None
    statut_structure: str | None = None
    opposition: bool = Field(False, description="praticien ou cabinet dans la liste d'opposition : ne pas contacter")
    regle_classement: str | None = Field(None, description="règle d'adresse d'un déménagement (adresses.REGLES) : "
                                         "correction, à vérifier ou déménagement")
    distance_adresses_m: int | None = Field(None, description="déménagement : distance entre les deux adresses trouvées "
                                            "par la BAN, en mètres ; une information, jamais un critère")
    ameli: str | None = Field(None, description="second avis de l'annuaire santé Ameli")
    siret: str | None = Field(None, description="SIRET du cabinet : celui du RPPS, sinon celui retrouvé par la correction")
    sirene: str | None = Field(None, description="ce que dit le répertoire Sirene de l'établissement (créé le, fermé, "
                                                 "encore actif) ; une confirmation fait passer « probable » en « sûr »")
    sirene_avis: str | None = Field(None, description="cree, ferme, actif, ancien")
    ameli_avis: str | None = Field(None, description="avant_registre, aussi_dans_ameli, ancienne_seule ou encore_la")


class RequeteMouvements(FiltresMouvements):
    limite: int = Field(1000, ge=1, le=5000)


class Mouvements(BaseModel):
    zone: str | None = Field(None, description="zone en clair ; None : France entière")
    total: int = Field(description="lignes après filtres, avant la limite")
    mouvements: list[Mouvement]


class Signal(BaseModel):
    """Un signal de structure (v5.3, R4.1) : aucun nom de praticien, aucun numéro RPPS."""
    id_signal: str
    jour: str
    signal: str = Field(description="libellé du signal")
    evenement: str = Field(description="libellé neutre : signal, dénomination, adresse, date du registre")
    type_structure: str | None = None
    structure: str | None = Field(None, description="dénomination publiée")
    enseigne: str | None = None
    adresse: str | None = None
    complement_adresse: str | None = None
    code_postal: str | None = None
    commune: str | None = None
    code_commune: str | None = None
    departement: str | None = None
    distance_km: float | None = None
    telephone: str | None = Field(None, description="numéro fixe ; un mobile n'est jamais livré")
    telephone_source: str | None = None
    telephone_info: str | None = None
    nb_praticiens: str | None = Field(None, description="ordre de grandeur : 1, 2 à 3, 4 à 9, 10 et plus")
    fiabilite: str = Field(description="confirmé par Sirene, lu au registre ou à confirmer")
    a_contacter_avant: str | None = None
    valable_jusqu_au: str | None = None
    que_faire: str
    siret: str | None = None
    finess: str | None = None
    premiere_apparition: str | None = None
    sous_type: str
    id_structure: str


class CaseIndice(BaseModel):
    niveau: str = Field(description="commune, epci ou departement")
    code: str
    nom: str
    nombre: int | None = Field(None, description="None : moins de 3")
    libelle: str


class MoisIndices(BaseModel):
    mois: str
    cases: list[CaseIndice]


class RequeteSignaux(BaseModel):
    model_config = ConfigDict(extra="forbid")
    commune: str | None = Field(None, pattern=r"^[0-9][0-9AB][0-9]{3}$", description="code INSEE du centre de la zone")
    rayon_km: float = Field(40, gt=0, le=300)
    departement: list[str] | None = None
    du: date | None = None
    au: date | None = None


class Signaux(BaseModel):
    signaux: list[Signal]
    indices: list[MoisIndices]
    ecartes: dict[str, int] = Field(description="lignes écartées par motif (comptes seulement)")


class AlerteConcurrent(BaseModel):
    id_alerte: str
    jour: str
    type: str
    alerte: str
    labo: str | None = None
    siren: str
    commune: str | None = None
    code_postal: str | None = None
    departement: str | None = None
    distance_km: float | None = None
    source: str
    lien: str | None = None
    que_faire: str
    valable_jusqu_au: str


class Concurrents(BaseModel):
    alertes: list[AlerteConcurrent]
    indices: list[MoisIndices]
    ecartes: dict[str, int] = Field(description="alertes écartées par motif (comptes seulement)")


class ColonneSignaux(BaseModel):
    code: str
    libelle: str
    aide: str
    terrain: bool
    obligatoire: bool
    zone: bool
    masquee: bool


class LivraisonVisee(BaseModel):
    envoi_id: int
    export: str = Field(description="fichier, signaux ou essai")
    fichier: str
    commande: str
    livre_le: str


class Destinataire(BaseModel):
    """Un client qui a reçu une ligne visée par une opposition (art. 19, R4.7)."""
    destinataire: str
    client_id: int | None = None
    courriel: str | None = None
    livraisons: list[LivraisonVisee]
    lignes: list[str] = Field(description="identifiants des lignes à retirer (id_structure ou id_signal)")


class Brouillons(BaseModel):
    fichiers: list[str] = Field(description="brouillons .eml, chemins relatifs à data/ ; jamais envoyés")


class RequetePortrait(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code_commune: str = Field(pattern=r"^[0-9][0-9AB][0-9]{3}$", description="commune du labo (code INSEE)")
    rayon_km: float = Field(40, gt=0, le=300, description="rayon à vol d'oiseau, entre centres de communes")
    code_postal: str | None = Field(None, pattern=r"^\d{5}$", description="code postal du labo, cité dans le courriel ; "
                                    "vide : celui de la commune si elle n'en a qu'un")


class RequeteMessageTest(RequetePortrait):
    """Zone du message : mêmes paramètres que le portrait, et l'étape."""
    etape: Literal["test", "complet"] = Field("test", description="test : sans nom ; complet : cabinets nommés")


class RequeteRapportZone(BaseModel):
    """Rapport de zone mensuel (R5), en aperçu : comptes seulement, aucune livraison. Les rapports livrés partent des
    abonnements, par le worker, au début du mois."""
    model_config = ConfigDict(extra="forbid")

    commune: str | None = Field(None, pattern=r"^[0-9][0-9AB][0-9]{3}$", description="centre de la zone (code INSEE)")
    code_postal: str | None = Field(None, pattern=r"^\d{5}$", description="sans commune : code postal d'une seule commune")
    rayon_km: float = Field(40, gt=0, le=300, description="rayon à vol d'oiseau, entre centres de communes")
    departements: list[str] | None = Field(None, description="départements, à la place d'une commune")
    mois: str | None = Field(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
                             description="AAAA-MM ; défaut : le dernier mois terminé que l'historique couvre")


class Case(BaseModel):
    """Un compte publié : ``nombre`` vaut None sous le seuil (« moins de 3 ») ou pour un total qui permettrait de
    retrouver une petite case par soustraction (« non publié »)."""
    nombre: int | None
    libelle: str


class CaseNommee(Case):
    code: str
    nom: str


class MoisSignaux(BaseModel):
    mois: str = Field(description="AAAA-MM")
    nom: str = Field(description="« déc. 2026 »")
    cases: list[Case] = Field(description="une case par type de signal, dans l'ordre de ``signaux.categories``")


class SignauxPortrait(BaseModel):
    categories: list[CaseNommee] = Field(description="total de l'année par type de signal positif")
    total: Case
    mois: list[MoisSignaux]


class TelephonePortrait(BaseModel):
    sites: Case = Field(description="lieux d'exercice distincts")
    avec_telephone: Case = Field(description="lieux avec un numéro livré (fixe ; jamais un mobile)")
    pct: float | None


class RegionCouverture(BaseModel):
    nom: str
    taux_pour_mille: float = Field(description="signaux positifs pour 1 000 structures, sur la période suivie")
    degradee: bool


class CouverturePortrait(BaseModel):
    seuil_degrade: float = Field(description="hypothèse : région signalée sous cette part du taux national")
    france_pour_mille: float
    regions_zone: list[RegionCouverture]
    regions_degradees: list[str]


class PortraitZone(BaseModel):
    """Portrait chiffré d'une zone (``portrait.py``, R2) : comptes seulement, aucune case de 1 ou 2."""
    zone: str
    extraction: str
    du: str
    au: str
    seuil: int
    structures: list[CaseNommee]
    total_structures: Case
    odf: Case = Field(description="structures où exerce un orthodontiste (qualification ODF)")
    signaux: SignauxPortrait
    telephone: TelephonePortrait | None
    couverture: CouverturePortrait


class NombreCommune(BaseModel):
    nom: str
    nombre: int


class Courriel(BaseModel):
    objet: str
    corps: str = Field(description="texte brut ; prêt à envoyer ; un compte inconnu garderait son repère entre accolades")


class TextesLinkedin(BaseModel):
    invitation: str = Field(description="note d'invitation, 200 caractères au plus")
    message: str = Field(description="message après acceptation")
    relance: str = Field(description="relance unique")


class PortraitLabo(BaseModel):
    """Portrait de la zone d'un labo et textes du premier contact (page Historique) : comptes seulement, au seuil de 3,
    sans fiabilité, téléphone ni donnée personnelle. Mêmes chiffres que ``prospection presentation``."""
    portrait: PortraitZone
    communes: list[NombreCommune] = Field(description="communes d'au moins 3 changements, les plus actives d'abord")
    faible: bool = Field(description="moins de seuil_faible changements : accroche faible, élargir le rayon")
    seuil_faible: int
    courriel: Courriel | None = Field(description="premier courriel, à copier ; None sans changement")
    linkedin: TextesLinkedin | None = Field(description="la même chose pour LinkedIn ; None sans changement")


class LigneTest(BaseModel):
    lettre: str
    signal: str
    cabinet: str = Field(description="tel qu'écrit dans le message : sans nom à l'étape test")
    nom: str = Field(description="pour l'auteur seul : le cabinet avec son nom, pour vérifier la ligne")
    fiabilite: str = Field(description="pour l'auteur seul : absente du message")
    id_signal: str


class MessageTest(BaseModel):
    """Message qui accompagne le classeur des signaux : test sans nom (étape 3) ou fichier complet (étape 4)."""
    courriel: Courriel | None = Field(description="None : moins de min_lignes changements à juger")
    linkedin: str | None
    lignes: list[LigneTest]
    nb_signaux: int = Field(description="signaux de la zone, ceux du classeur joint")
    complet: bool = Field(description="5 changements trouvés")
    min_lignes: int
    page_publiee: bool = Field(description="page d'information en ligne (data/vendeur.toml, [bon_usage] url)")


class SourceContact(BaseModel):
    source: str
    sites: int
    pct_sites: float


class Remplissage(BaseModel):
    sites: int
    pct_sites: float
    par_source: list[SourceContact]


class Prix(BaseModel):
    palier: str | None
    fichier_ht: float | None
    mensuel_ht: float | None
    regle: str


class Apercu(BaseModel):
    extraction: str
    archive_depuis: str
    zone: str
    structures: int
    sites: int
    nouveaux: int
    en_indice: int = Field(0, description="structures de la zone comptées seulement dans « Indices par commune » (cabinets individuels, cabinets de groupe sans société retrouvée)")
    retirees_opposition: int
    retirees_filtres: int
    contacts: dict[str, Remplissage]
    prix: Prix
    licence_requise: bool
    colonnes: list[str]
    version_spec: int


# --- L3 : objets métier ----------------------------------------------------------------------------

Segment = Literal["labo", "agent", "freelance", "prestataire RDV", "agence"]


class ProspectEntree(BaseModel):
    segment: Segment = "labo"
    prenom: str = ""
    nom: str = ""
    entreprise: str = ""
    code_postal: str = Field("", pattern=r"^(\d{5})?$")
    commune: str = ""
    zone: str = Field("", description="départements « 21,71 » ou rayon « 21000:40 » ; vide : rayon autour du code postal")
    rayon_km: float | None = Field(None, gt=0, le=200)
    profil_linkedin: str = ""
    courriel: str = ""
    telephone: str = ""
    siret: str = ""
    source: str = ""
    opposition: bool = False
    notes: str = ""


class ProspectMaj(BaseModel):
    segment: Segment | None = None
    prenom: str | None = None
    nom: str | None = None
    entreprise: str | None = None
    code_postal: str | None = Field(None, pattern=r"^(\d{5})?$")
    commune: str | None = None
    zone: str | None = None
    rayon_km: float | None = Field(None, gt=0, le=200)
    profil_linkedin: str | None = None
    courriel: str | None = None
    telephone: str | None = None
    siret: str | None = None
    source: str | None = None
    opposition: bool | None = None
    notes: str | None = None


class MessagesProspect(BaseModel):
    prospect_id: int
    zone: str | None = None
    sites: int | None = None
    apparus_depuis_archive: int | None = None
    pct_sites_telephone: str | None = Field(None, description="préparation seulement, à ne pas annoncer")
    invitation: str | None = None
    nb_caracteres_invitation: int | None = None
    message: str | None = None
    relance: str | None = None
    extraction: str | None = None
    remarque: str = ""


class ConversationEntree(BaseModel):
    prospect_id: int | None = None
    champs: dict[str, str | None] = Field(default_factory=dict)


class ConversationMaj(BaseModel):
    champs: dict[str, str | None]


class SegmentSynthese(BaseModel):
    segment: str
    objectif: int
    suivis: int
    tenues: int
    preventes: int


class Synthese(BaseModel):
    objectif: int
    seuil_go: int
    prospects_suivis: int
    conversations_tenues: int
    preventes: int
    montant_prevendu_ht: float
    devis_envoyes_sans_reponse: int
    oppositions: int
    interet_alerte_cessions: int
    interet_licence: int
    decision: Literal["GO", "AJUSTER", "STOP", "en cours"]
    par_segment: list[SegmentSynthese]
    objections: dict[str, int]


class ClientEntree(BaseModel):
    nom: str = Field(min_length=1)
    adresse: str = ""
    code_postal: str = ""
    commune: str = ""
    commune_insee: str = ""
    siret: str = ""
    courriel: str = ""
    telephone: str = ""
    signataire: str = ""
    prospect_id: int | None = None


class ClientMaj(BaseModel):
    nom: str | None = Field(None, min_length=1)
    adresse: str | None = None
    code_postal: str | None = None
    commune: str | None = None
    commune_insee: str | None = None
    siret: str | None = None
    courriel: str | None = None
    telephone: str | None = None
    signataire: str | None = None


class Client(ClientEntree):
    id: int
    cree_le: str


StatutCommande = Literal["brouillon", "devis_envoye", "payee", "livree", "annulee"]


class CommandeEntree(BaseModel):
    client_id: int
    spec: dict[str, Any] = Field(description="spécification de segment (voir /v1/segments/valider)")
    finalite: str = Field("", description="finalité déclarée par le client (prospection en rapport avec la profession)")
    prix_ht: float | None = Field(None, ge=0, description="imposé (licence) ; sinon calculé par l'aperçu")


class CommandeMaj(BaseModel):
    statut: StatutCommande | None = None
    prix_ht: float | None = Field(None, ge=0)
    finalite: str | None = None


class Livraison(BaseModel):
    id: int
    extraction: str
    fichier: str
    sha256: str
    nb_lignes: int
    livre_le: str


class Commande(BaseModel):
    id: int
    numero: str
    client_id: int | None
    client_nom: str | None = None
    spec: dict[str, Any]
    mode: str
    statut: StatutCommande
    prix_ht: float | None
    finalite: str
    cree_le: str
    maj_le: str
    devis: str | None = Field(None, description="chemin du devis PDF (sous data/out), s'il a été produit")
    livraisons: list[Livraison] = Field(default_factory=list)


class Fichier(BaseModel):
    fichier: str


class OppositionEntree(BaseModel):
    type: Literal["rpps", "id_structure", "siret", "telephone"]
    valeur: str = Field(min_length=1, description="rpps : le numéro reçu, gardé sous son pseudonyme (v5.3) ; "
                        "telephone : ce numéro seul est retiré")
    source: str = Field("", description="qui l'a reçue : client, courriel, téléphone…")
    notes: str = ""


class Opposition(OppositionEntree):
    id: int
    recu_le: str


class Choix(BaseModel):
    valeur: str
    libelle: str


class ChampConversation(BaseModel):
    nom: str
    choix: list[str] | None = None


class ColonneExport(BaseModel):
    code: str
    libelle: str
    aide: str
    obligatoire: bool = Field(description="dans tout profil, impossible à retirer")
    zone: bool = Field(description="seulement quand une zone est choisie")
    masquee: bool = Field(description="colonne masquée dans le classeur")


class ColonnesExport(BaseModel):
    """Colonnes de l'export de l'historique, par feuille, pour l'éditeur de profils."""
    a_faire: list[ColonneExport]
    detail: list[ColonneExport]


class ColonnesFichier(BaseModel):
    """Colonnes du fichier client (feuille « Cabinets »), pour l'éditeur de profils (plan export terrain, lot 1 bis)."""
    cabinets: list[ColonneExport]


class Referentiels(BaseModel):
    """Listes de valeurs pour l'interface : une seule source, le backend."""
    champs_conversation: list[ChampConversation]
    objectif_conversations: int
    seuil_go: int
    objectifs_segment: dict[str, int]
    types_structure: list[Choix]
    statuts: list[Choix]
    colonnes: list[str]
    colonnes_essentielles: list[str]
    types_evenement: list[str]
    categories_evenement: list[CategorieLabo]
    prix: dict[str, float]
    labos: ReferentielsLabos
    export_mouvements: ColonnesExport
    export_fichier: ColonnesFichier
    export_signaux: list[ColonneSignaux]


# --- labos (page « Recrutement ») ----------------------------------------------------------------------

class CritereScore(BaseModel):
    critere: str
    libelle: str
    points: int


class Facette(BaseModel):
    valeur: str
    libelle: str
    nombre: int


class PointReference(BaseModel):
    type: Literal["structure", "code_postal", "commune", "coordonnees"]
    libelle: str
    lat: float
    lon: float
    niveau: str = Field(description="précision du placement : commune, code postal ou coordonnées")
    rayon_km: float
    id_structure: str | None = None


class SourceLabos(BaseModel):
    libelle: str
    date: str | None = Field(None, description="date des données (dernier import ou fiche)")


class LaboResume(BaseModel):
    siren: str
    nom: str
    nom_commercial: str | None = None
    univers: Literal["certain", "probable", "a_revoir"]
    est_groupe: bool
    siret_proche: str | None = Field(None, description="établissement le plus proche du point (sinon le siège)")
    commune: str | None = None
    code_postal: str | None = None
    departement: str | None = None
    distance_km: float | None = None
    tranche_effectif: str | None = None
    annee_tranche_effectif: str | None = None
    tranche_libelle: str | None = None
    nature_juridique: str | None = None
    nature_libelle: str | None = None
    nature_courte: str | None = Field(None, description="libellé court (SARL, SAS…) pour le tableau")
    est_entrepreneur_individuel: bool
    date_creation: str | None = None
    anciennete_ans: float | None = None
    nb_etablissements_ouverts: int | None = None
    score: int
    score_detail: list[CritereScore]
    nb_evenements_proches: int | None = Field(
        None, description="zone active : cabinets nouveaux, déménagés ou repris à moins du rayon d'un établissement, "
                          "sur la période (None : pas d'historique publié)")
    tendance: Literal["hausse", "baisse", "stable", "inconnue"] = Field(
        "inconnue", description="tranche d'effectif entre les deux derniers imports")
    signaux: list[str]
    statut_recrutement: Literal["nouveau", "prospect", "conversation", "refus"]
    prospect_id: int | None = None


class ZoneActiveInfo(BaseModel):
    disponible: bool = Field(description="false : aucun historique RPPS publié, la zone active n'est pas calculée")
    rayon_km: float
    du: str | None = None
    au: str | None = None
    couvert_du: str | None = Field(None, description="première extraction de l'historique : avant, rien n'est connu")
    couvert_au: str | None = None
    evenements: int | None = Field(None, description="événements de la période (France)")
    non_places: int | None = Field(None, description="événements sans commune ni code postal connus")
    types: list[Choix]


class CompteCommune(BaseModel):
    commune: str
    nombre: int


class ZoneActiveLabo(ZoneActiveInfo):
    par_type: list[Facette]
    communes: list[CompteCommune] = Field(description="noms de communes et nombres seulement (portrait de zone)")


class ListeLabos(BaseModel):
    total: int
    page: int
    taille: int
    labos: list[LaboResume]
    facettes: dict[str, list[Facette]]
    exclus_opposition: int = Field(description="entreprises opposées à la diffusion commerciale qui répondraient "
                                               "aux filtres : jamais affichées")
    reference: PointReference | None = None
    zone_active: ZoneActiveInfo
    source: SourceLabos


class EtablissementLabo(BaseModel):
    siret: str
    est_siege: bool
    adresse: str | None = None
    code_postal: str | None = None
    code_commune: str | None = None
    commune: str | None = None
    departement: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    geocode_niveau: str | None = None
    date_creation: str | None = None
    date_debut_activite: str | None = None
    tranche_effectif: str | None = None
    annee_tranche_effectif: str | None = None
    caractere_employeur: str | None = None
    nom_commercial: str | None = None
    enseignes: list[str]
    distance_km: float | None = None


class SignalLabo(BaseModel):
    id: int
    type: str
    valeur: str
    url_source: str
    date: str
    note: str
    cree_le: str


class HistoriqueLabo(BaseModel):
    import_id: int
    fetched_at: str
    tranche_effectif: str | None = None
    annee_tranche_effectif: str | None = None
    etat_administratif: str | None = None
    nb_etablissements_ouverts: int | None = None
    nature_juridique: str | None = None
    categorie_entreprise: str | None = None


class ChangementLabo(BaseModel):
    import_id: int
    date: str
    type: str
    avant: str | None = None
    apres: str | None = None


class FraicheurSource(BaseModel):
    """Fraîcheur d'une source archivée (R6.5) ; ``statut`` : a_jour, en_retard, absente."""
    source: str
    libelle: str
    rythme: str
    derniere: str | None = None
    age_jours: int | None = None
    alerte_jours: int
    statut: Literal["a_jour", "en_retard", "absente"]
    automatique: bool


class AlerteCarte(BaseModel):
    type: str
    alerte: str
    jour: str
    lien: str | None = None


class PointCarte(BaseModel):
    siren: str
    nom: str
    lat: float
    lon: float
    commune: str | None = None
    distance_km: float | None = None
    score: int | None = None
    univers: str | None = None
    statut_recrutement: str | None = None
    ferme: bool = Field(description="labo absent de l'import (fermé) montré pour son alerte")
    alertes: list[AlerteCarte]


class CarteLabos(BaseModel):
    points: list[PointCarte]
    sans_coordonnees: int = Field(description="labos retenus sans coordonnées, absents de la carte")
    tronque: int = Field(description="labos retenus au-delà du maximum de la carte (les derniers selon le tri)")
    reference: PointReference | None = None
    alertes: int


class AnnonceBodaccLabo(BaseModel):
    """Annonce BODACC d'un labo (R6.4) : jour, famille et type comme le BODACC les nomme, lien vers l'annonce."""
    id: str
    date: str | None = None
    famille: str | None = None
    type: str | None = None
    lien: str | None = None


class FicheLabo(LaboResume):
    sigle: str | None = None
    naf: str | None = None
    naf25: str | None = None
    categorie_entreprise: str | None = None
    annee_categorie_entreprise: str | None = None
    etat_administratif: str | None = None
    nb_etablissements: int | None = None
    idcc: list[str]
    trouve_par: list[str]
    est_ess: bool
    est_organisme_formation: bool
    est_qualiopi: bool
    ca_dernier: float | None = None
    ca_annee: str | None = None
    resultat_net_dernier: float | None = None
    a_holding: bool
    siren_holding: str | None = None
    etablissements_complets: bool
    fetched_at: str
    etablissements: list[EtablissementLabo]
    signaux_saisis: list[SignalLabo]
    historique: list[HistoriqueLabo]
    changements: list[ChangementLabo]
    annonces_bodacc: list[AnnonceBodaccLabo] = []
    reference: PointReference | None = None
    zone_active: ZoneActiveLabo
    source: SourceLabos


class ImportLabos(BaseModel):
    id: int
    debut: str
    fin: str | None = None
    perimetre: list[str] | str
    requetes: int
    verifications: dict[str, str]


class StatsLabos(BaseModel):
    labos: int
    certains: int
    probables: int
    a_revoir: int
    groupes: int
    opposition: int
    coeur_de_cible: int
    crees_depuis_2022: int
    tranches_certains: dict[str, int]
    etablissements: int
    coordonnees_sirene: int
    sans_coordonnees: int


class EchecImportLabos(BaseModel):
    fin: str
    erreur: str


class EtatImportLabos(BaseModel):
    dernier_import: ImportLabos | None = None
    tache_en_cours: int | None = Field(None, description="tâche labos_import en attente ou en cours (à suivre par /v1/taches/{id})")
    prochain_import: str = Field(description="import France planifié par le worker (une semaine après le dernier)")
    dernier_echec: EchecImportLabos | None = Field(None, description="dernier import en échec, si aucun n'a réussi depuis")
    intervalle_jours: int
    stats: StatsLabos
    source: SourceLabos


class Taille(BaseModel):
    id: str
    libelle: str
    tranches: list[str]


class Prereglage(BaseModel):
    id: str
    libelle: str
    description: str
    filtres: dict[str, Any]


class Rayon(BaseModel):
    defaut: float
    min: float
    max: float


class ReferentielsLabos(BaseModel):
    univers: list[Choix]
    tranches: list[Choix]
    tailles: list[Taille]
    reseau: list[Choix]
    types_signal: list[Choix]
    prereglages: list[Prereglage]
    rayon: Rayon
    tris: list[str]
    statuts: list[Choix]
    tendances: list[Choix]
    periode: Rayon = Field(description="zone active : période en jours (défaut, min, max)")
    bareme: dict[str, Any] = Field(description="poids du score (labos_score.toml, hypothèses)")


class RecrutementEntree(BaseModel):
    motif: str = Field("", max_length=2000, description="pourquoi ce labo (zone, cabinet nouveau proche, profil…)")
    siret: str | None = Field(None, description="établissement retenu (le plus proche du point) ; défaut : le siège")
    distance_km: float | None = Field(None, ge=0)
    ref_structure: str | None = Field(None, description="structure RPPS de référence (cabinet d'un événement)")


class Recrutement(BaseModel):
    prospect: Prospect
    cree: bool = Field(description="false : le labo était déjà dans les prospects, rien n'a été modifié")


class LaboARecruter(BaseModel):
    siren: str
    siret: str | None = None
    distance_km: float | None = Field(None, ge=0)


class RecrutementLotEntree(BaseModel):
    labos: list[LaboARecruter] = Field(min_length=1, max_length=500)
    motif: str = Field("", max_length=2000)
    ref_structure: str | None = None


class RecrutementLotLigne(BaseModel):
    siren: str
    prospect_id: int | None = None
    cree: bool
    erreur: str | None = None


class SignalEntree(BaseModel):
    type: str
    source: str = Field(min_length=1, max_length=1000, description="URL ou description de la source (obligatoire)")
    constate_le: date | None = Field(None, description="date du constat ; défaut : aujourd'hui")
    valeur: str = Field("", max_length=500)
    note: str = Field("", max_length=2000)
