"""Schémas de l'API ``/v1`` : ils forment le contrat OpenAPI dont le frontend génère ses types."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field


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


class Conversation(BaseModel):
    id: int
    numero: int
    prospect_id: int | None
    champs: dict[str, str] = Field(description="Colonnes de la fiche de notes (docs/script-conversations.md §7)")
    maj_le: str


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
    evenements: dict[str, int]
    delai_disparu: int


class Evenement(BaseModel):
    jour: date
    type: str
    id_structure: str
    rpps: str | None = None
    jour_precedent: date | None = None
    departement: str | None = None
    code_postal: str | None = None
    detail: str = ""
    id_precedent: str | None = Field(None, description="succession ou déménagement lié : structure reprise")
    raison_sociale: str | None = None
    enseigne: str | None = None
    commune: str | None = None
    type_structure: str | None = None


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
    type: Literal["rpps", "id_structure", "siret"]
    valeur: str = Field(min_length=1)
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
    prix: dict[str, float]
