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


class Etat(BaseModel):
    version_api: str
    rpps: Source
    bodacc: Source
    finess: Source
    base: Base
    taches: dict[str, int]
    worker: Worker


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
