"""Export XLSX des mouvements de cabinets pour un labo (plans/plan-export-historique-labo.md, lot 3 : H5 et H6).

``ConfigExport`` est la seule source des réglages : API, page Historique et commande ``historique-export``. Quatre
feuilles : « À faire » (vue courte, à remplir par le labo), « Détail » (tout, pour vérifier), « Guide », « Lisez-moi ».

Toutes les colonnes sont exportables dans les deux versions (décision de l'auteur du 15/12/2026, pour tester le format
avant l'avocat ; numéro RPPS et opposition compris). Une colonne inconnue est refusée, jamais retirée en silence. La
version client retire toujours les lignes des personnes qui ont refusé d'être contactées.

**Profils d'export** (plans/plan-export-terrain.md, lot 1) : un ``Profil`` dit, pour « À faire » et « Détail », les
colonnes livrées, leur ordre et leur libellé affiché, et si le « Guide » est inclus (le « Lisez-moi » l'est toujours,
décision D4). Deux profils intégrés, en lecture seule : ``TERRAIN`` (défaut de la version client) et « Complet »
(``complet()`` : toutes les colonnes, ordre des tableaux, noms techniques ; défaut de la version interne ; une colonne
ajoutée plus tard à un tableau y entre d'elle-même, jamais dans un profil enregistré). Les profils enregistrés sont dans
la base (``profils.py``). Colonnes obligatoires dans tout profil : ``id_mouvement`` (masquée : retrouver ses lignes d'un
fichier à l'autre) et ``fiabilite`` (une incertitude est toujours signalée) ; dans « À faire », les trois colonnes de
suivi ; en version interne, ``opposition`` est ajoutée à « Détail ». Les textes qui renvoient à une colonne
(Lisez-moi, Guide) utilisent son libellé, ou se reformulent sans elle quand elle n'est pas livrée (``renvois.py``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import DATA_DIR, categories, historique, mouvements, renvois, vocabulaire


@dataclass(frozen=True)
class Colonne:
    code: str
    champ: str | None             # None : à remplir par le labo
    aide: str = ""                # « Lisez-moi » et fenêtre d'export
    titre: str = ""               # en-tête, si différent du code
    largeur: int = 14
    zone: bool = False            # seulement quand une zone est choisie
    obligatoire: bool = False     # dans tout profil
    masquee: bool = False
    aide_guide: str = ""          # ajouté à ``aide`` quand la feuille « Guide » est livrée

    @property
    def entete(self) -> str:
        return self.titre or self.code


_PRATICIEN = "Praticien concerné. Une ligne par praticien et par mouvement ; vide : le mouvement concerne tout le cabinet."
_FIABILITE = " ".join(f"{lib} : {texte}" for lib, texte in categories.FIABILITES.values())
_TELEPHONE = ("Numéro du cabinet : celui du registre, sinon un numéro complété (annuaire santé Ameli, vérification "
              "manuelle)[ ; <telephone_source> dit d'où il vient][ ; absent, <telephone_info> dit pourquoi].")
_TEL_SOURCE = ("D'où vient le numéro : le registre public des professionnels de santé (« RPPS »), sinon la source et sa "
               "date. À citer si la personne demande d'où vous tenez ses coordonnées.")
_ANCIEN_TEL = ("Numéro de l'ancien cabinet : le dernier inscrit au registre, sinon un numéro complété (annuaire santé "
               "Ameli, vérification manuelle)[ ; <telephone_ancien_cabinet_source> dit d'où il vient].")
_ANCIEN_SOURCE = "D'où vient le numéro de l'ancien cabinet : « RPPS », sinon la source et sa date."
# plan export terrain, lot 3 (controle_tel.py) : un signal, jamais une correction
_TEL_INFO = ("Pourquoi le numéro manque, ou ce qui le rend douteux : format invalide, indicatif d'une autre région, numéro "
             "partagé avec d'autres cabinets, portable, autre numéro dans l'annuaire santé Ameli. Un signal à vérifier, "
             "jamais une correction.")
_ANCIEN_INFO = "Ce qui rend douteux le numéro de l'ancien cabinet (mêmes contrôles que pour le numéro du cabinet)."
CONTROLE_NUMEROS = ("Les numéros sont contrôlés (format, indicatif comparé aux départements où il est utilisé par les "
                    "cabinets dentaires, numéro partagé avec d'autres cabinets, portable, désaccord avec l'annuaire santé "
                    "Ameli) : un numéro douteux est signalé, jamais retiré ni corrigé. Aucun contrôle automatique ne "
                    "garantit que le numéro répond ni que c'est le bon cabinet.")
_DISTANCE = ("À vol d'oiseau, entre centres de communes, jusqu'à l'adresse actuelle. Commune inconnue : jusqu'au centre du "
             "code postal, donc approximative.")
# dossier § 3.4, point 2 : 7 sociétés, de 2 semaines à 5 mois entre l'Insee et le registre (pas une mesure)
_VU_LE = ("Date à laquelle le changement est apparu dans le registre public des professionnels de santé. Le changement "
          "réel a eu lieu avant, souvent plusieurs semaines avant : le registre enregistre une société de 2 semaines à "
          "5 mois après sa création (7 cas observés, pas une mesure).")
# remplacé dans les aides de « commune » selon ``Profil.commune_repli``
_COMMUNE_VIDE = "{commune_vide}"
_VIDE = "Vide : plusieurs communes possibles pour ce code postal."
_REPLI = ("« code postal (plusieurs communes) » : ce code postal couvre plusieurs communes et l'adresse ne permet pas de "
          "choisir ; « (commune inconnue) » : code postal absent de la liste officielle des communes.")
_ID = "Colonne masquée. Identifiant stable d'un mouvement, le même d'un fichier à l'autre : pour retrouver vos notes."
RESULTATS = ("à rappeler", "rendez-vous", "pas intéressé", "ne plus contacter")

A_FAIRE = (
    Colonne("date", "jour", _VU_LE, largeur=12),
    Colonne("evenement", "phrase", "Ce qui s'est passé, en une phrase.", largeur=58),
    Colonne("evenement_court", "evenement_court", "Ce qui s'est passé, en une phrase courte, sans nom de praticien[ (voir "
            "<praticien>)][ ; tout le détail : <detail>].", largeur=50),
    Colonne("praticien", "qui", "Praticien concerné, sinon le cabinet.", largeur=28),
    Colonne("raison_sociale", "raison_sociale", "Nom du cabinet.", largeur=34),
    Colonne("adresse", "adresse", "Adresse actuelle.", largeur=34),
    Colonne("commune", "commune", _COMMUNE_VIDE, largeur=20),
    Colonne("distance_km", "distance_km", _DISTANCE, largeur=12, zone=True),
    Colonne("telephone", "telephone", _TELEPHONE, largeur=16),
    Colonne("telephone_source", "telephone_source", _TEL_SOURCE, largeur=24),
    Colonne("telephone_info", "telephone_info", _TEL_INFO, largeur=24),
    Colonne("telephone_ancien_cabinet", "telephone_ancien_cabinet", _ANCIEN_TEL, largeur=18),
    Colonne("telephone_ancien_cabinet_source", "telephone_ancien_cabinet_source", _ANCIEN_SOURCE, largeur=24),
    Colonne("telephone_ancien_cabinet_info", "telephone_ancien_cabinet_info", _ANCIEN_INFO, largeur=24),
    Colonne("action", "action", "Ce que vous pouvez faire pour cette ligne, selon que le cabinet est votre client ou non.",
            largeur=58),
    Colonne("votre_client", None, "À remplir par vous : le fichier ne sait pas qui sont vos clients.", "votre client ?", 14,
            obligatoire=True),
    Colonne("fiabilite", "fiabilite_libelle", _FIABILITE, largeur=12, obligatoire=True),
    Colonne("contacte_le", None, "À remplir par vous.", "contacté le", 14, obligatoire=True),
    Colonne("resultat", None, "À remplir par vous.", "résultat", 18, obligatoire=True),
    Colonne("id_mouvement", "id_mouvement", _ID, largeur=18, obligatoire=True, masquee=True),
)
DETAIL = (
    Colonne("evenement", "categorie_libelle", "Type d'événement.", largeur=22,
            aide_guide=" Ce que cela veut dire, ce que vous pouvez en faire et un exemple inventé : feuille « Guide »."),
    Colonne("sous_type", "sous_type_libelle", "Précision sur l'événement (nouvelle adresse, deuxième site, sans successeur…).",
            largeur=22),
    Colonne("priorite", "priorite", "1 : à appeler d'abord (avis de l'auteur du fichier, pas une mesure).", largeur=9),
    Colonne("action", "action", "Ce que vous pouvez faire pour cette ligne.", largeur=55),
    Colonne("entre_le", "jour_precedent", "Publication précédente du registre, où le changement n'était pas encore visible.",
            largeur=12),
    Colonne("et_le", "jour", _VU_LE, largeur=12),
    Colonne("praticien", "praticien", _PRATICIEN, largeur=28),
    Colonne("raison_sociale", "raison_sociale", "Nom du cabinet inscrit au registre.", largeur=36),
    Colonne("enseigne", "enseigne", "Enseigne du cabinet, quand le registre en donne une.", largeur=20),
    Colonne("type_structure", "type_structure", "Cabinet individuel, cabinet de groupe, société d'exercice ou centre de santé.",
            largeur=20),
    Colonne("adresse", "adresse", "Adresse actuelle du cabinet.", largeur=36),
    Colonne("complement_adresse", "complement_adresse", "Complément d'adresse (bâtiment, étage, résidence…).", largeur=22),
    Colonne("etablissement", "etablissement", historique.ETABLISSEMENT_TEXTE, largeur=20),
    Colonne("code_postal", "code_postal"),
    Colonne("commune", "commune", "Reconstituée quand le registre ne donne que le code postal[ ; <commune_source> dit "
                                  "comment]. " + _COMMUNE_VIDE, largeur=20),
    Colonne("departement", "departement"),
    Colonne("distance_km", "distance_km", _DISTANCE, zone=True),
    Colonne("dans_zone", "dans_zone", "Adresse actuelle du cabinet. Une ligne est gardée si l'ancienne ou la nouvelle "
                                      "adresse est dans la zone.", zone=True),
    Colonne("telephone", "telephone", _TELEPHONE, largeur=16),
    Colonne("telephone_source", "telephone_source", _TEL_SOURCE, largeur=30),
    Colonne("telephone_info", "telephone_info", _TEL_INFO, largeur=24),
    Colonne("ancien_cabinet", "ancien_cabinet", "Cabinet où le praticien exerçait avant ce changement, avec son adresse.",
            largeur=45),
    Colonne("telephone_ancien_cabinet", "telephone_ancien_cabinet", _ANCIEN_TEL, largeur=20),
    Colonne("telephone_ancien_cabinet_source", "telephone_ancien_cabinet_source", _ANCIEN_SOURCE, largeur=30),
    Colonne("telephone_ancien_cabinet_info", "telephone_ancien_cabinet_info", _ANCIEN_INFO, largeur=24),
    Colonne("fiabilite", "fiabilite_libelle", _FIABILITE, obligatoire=True),
    Colonne("detail", "detail", "Ce que montre le registre, en clair.", largeur=60),
    Colonne("nb_evenements_lieu", "nb_evenements_lieu", "Mouvements de la même commune (sinon du même code postal) dans ce "
                                                        "fichier."),
    Colonne("statut_structure", "statut_structure", "Dernière présence connue du cabinet (présente, absente, détachée, "
                                                    "disparue, remplacée)."),
    Colonne("opposition", "opposition", "« oui » : ne pas contacter, ne pas transmettre. Toujours « non » en version "
                                        "client : ces lignes en sont retirées."),
    Colonne("commune_source", "commune_source", largeur=26),
    Colonne("changement_rpps", "changement_rpps", "Ce que le registre montre, d'où l'événement est déduit ; à garder pour "
                                                  "vérifier.", largeur=22),
    Colonne("code_changement_rpps", "type"), Colonne("id_structure", "id_structure", largeur=18),
    Colonne("id_precedent", "id_precedent", largeur=18),
    Colonne("sirene", "sirene", "Répertoire Sirene de l'Insee, indépendant du registre : date de création de "
                                "l'établissement, fermeture, ou départ encore actif. Une création à la même adresse ou "
                                "une fermeture confirme le changement (fiabilité « sûr »).", largeur=34),
    Colonne("siret", "siret", "SIRET du cabinet (registre, sinon retrouvé dans Sirene).", largeur=16),
    Colonne("ameli", "ameli", "Annuaire santé Ameli : à la même adresse avant ou après le registre. Pas une source "
                              "indépendante du registre.", largeur=40),
    Colonne("regle_classement", "regle_classement", "Déménagement : comment les deux adresses ont été comparées (même rue "
                                                    "autre numéro, autre voie…). À garder pour vérifier.", largeur=24),
    Colonne("distance_adresses_m", "distance_adresses_m", "Déménagement : distance entre les deux adresses, en mètres, "
                                                          "quand la Base adresse nationale les trouve toutes deux. Une "
                                                          "information, pas une preuve de déménagement.", largeur=14),
    Colonne("id_mouvement", "id_mouvement", _ID, largeur=18, obligatoire=True, masquee=True),
    Colonne("rpps", "rpps", "Numéro RPPS du praticien concerné."),
)
FEUILLES = {"a_faire": A_FAIRE, "detail": DETAIL}
# catégories absentes de « À faire » : rien à y faire dans l'immédiat, elles restent dans « Détail »
HORS_A_FAIRE = ("contact", "administratif")


class FiltresMouvements(BaseModel):
    """Filtres de ``GET /v1/mouvements`` et de l'export. Sans commune : France entière."""
    model_config = ConfigDict(extra="forbid")

    type: list[str] | None = Field(None, description="changements RPPS (types techniques)")
    du: date | None = None
    au: date | None = None
    departement: list[str] | None = None
    categorie: list[Literal[categories.CODES_EVENEMENT]] | None = None
    sous_type: list[Literal[categories.CODES_SOUS_TYPE]] | None = None
    code_commune: str | None = Field(None, pattern=r"^[0-9][0-9AB][0-9]{3}$", description="commune du labo (code INSEE, "
                                     "GET /v1/zones/communes) : centre de la zone ; vide : France entière")
    rayon_km: float = Field(mouvements.RAYON_DEFAUT, gt=0, le=300, description="rayon à vol d'oiseau ; sans effet sans "
                                                                              "commune")
    administratif: bool = Field(False, description="garder les changements d'écriture du RPPS")
    tri: Literal[mouvements.TRIS] = Field("date", description="date : plus récents d'abord ; lieu : communes qui ont le plus "
                                          "de mouvements d'abord ; depart : départs d'abord")

    @field_validator("type")
    @classmethod
    def _types(cls, v):
        if inconnus := [t for t in v or [] if t not in historique.TYPES_EVENEMENT]:
            raise ValueError(f"Type d'événement inconnu : {', '.join(inconnus)}")
        return v

    @field_validator("code_commune")
    @classmethod
    def _commune(cls, v):
        if v and v not in mouvements.communes().ref:
            raise ValueError(f"Commune inconnue : {v}")
        return v

    @property
    def zone(self) -> mouvements.Zone | None:
        return mouvements.Zone(self.code_commune, self.rayon_km) if self.code_commune else None

    @property
    def par_defaut(self) -> bool:
        """Ni événement ni sous-type demandé : les événements affichés par défaut sur la page (arrivées à confirmer
        masquées, décision D4 ; administratif selon sa case)."""
        return not self.categorie and not self.sous_type

    def arguments(self) -> dict:
        """Arguments de ``mouvements.lister``."""
        return {"zone": self.zone, "du": self.du, "au": self.au, "types": self.type, "departements": self.departement,
                "categories_": list(categories.CODES_PAR_DEFAUT) if self.par_defaut else self.categorie,
                "sous_types": self.sous_type, "administratif": self.administratif, "tri": self.tri}


class ColonneProfil(BaseModel):
    """Une colonne d'un profil : son code (tableaux ``A_FAIRE`` / ``DETAIL``) et son libellé affiché (vide : l'en-tête
    technique)."""
    model_config = ConfigDict(extra="forbid")

    code: str
    libelle: str | None = Field(None, max_length=60)


class Profil(BaseModel):
    """Profil d'export : colonnes de « À faire » et « Détail », dans l'ordre, avec leur libellé ; feuille « Guide »."""
    model_config = ConfigDict(extra="forbid")

    nom: str = Field(min_length=1, max_length=60)
    a_faire: list[ColonneProfil]
    detail: list[ColonneProfil]
    guide: bool = True
    commune_repli: bool = Field(False, description="commune vide : « code postal (plusieurs communes) »")
    regrouper: bool = Field(False, description="« À faire » : une ligne par visite (même événement, même précision, même "
                            "adresse) ; « Détail » garde une ligne par mouvement")
    tri_priorite: bool = Field(False, description="« À faire » : priorité, puis distance, puis date la plus récente ; "
                               "sinon les départs d'abord")
    vocabulaire_simple: bool = Field(False, description="« À faire » et « Lisez-moi » sans sigle (registre public des "
                                     "professionnels de santé, répertoire officiel des entreprises…)")
    lecture_seule: bool = Field(False, description="profil intégré (Terrain, Complet) : à dupliquer pour le modifier")
    avertissements: list[str] = Field(default_factory=list, description="colonnes retirées de l'outil depuis "
                                      "l'enregistrement : elles ne sont plus livrées")

    @field_validator("nom")
    @classmethod
    def _nom(cls, v: str):
        if not (v := v.strip()):
            raise ValueError("nom vide")
        return v

    @model_validator(mode="after")
    def _coherence(self):
        for feuille, tableau in FEUILLES.items():
            choisies = getattr(self, feuille)
            connues = {c.code: c for c in tableau}
            codes = [c.code for c in choisies]
            if inconnues := [c for c in codes if c not in connues]:
                raise ValueError(f"Colonne inconnue dans « {_TITRES[feuille]} » : {', '.join(inconnues)}")
            if doubles := sorted({c for c in codes if codes.count(c) > 1}):
                raise ValueError(f"Colonne en double dans « {_TITRES[feuille]} » : {', '.join(doubles)}")
            if manquantes := [c.code for c in tableau if c.obligatoire and c.code not in codes]:
                raise ValueError(f"Colonne obligatoire absente de « {_TITRES[feuille]} » : {', '.join(manquantes)}")
            entetes = [c.libelle or connues[c.code].entete for c in choisies]
            if doubles := sorted({e for e in entetes if entetes.count(e) > 1}):
                raise ValueError(f"Libellé en double dans « {_TITRES[feuille]} » : {', '.join(doubles)}")
        return self

    def definition(self) -> dict:
        """Ce qui est enregistré dans la base."""
        return self.model_dump(exclude={"lecture_seule", "avertissements"})


_TITRES = {"a_faire": "À faire", "detail": "Détail"}


def _colonnes(*paires: tuple[str, str | None]) -> list[ColonneProfil]:
    return [ColonneProfil(code=code, libelle=libelle) for code, libelle in paires]


# Profil « Terrain » (proposition amelioration-v3, § 1) : une ligne se lit dans l'ordre des questions du prospecteur :
# est-ce chez moi ? que s'est-il passé ? qui ? mes notes, quel numéro ? que dire ?
TERRAIN = Profil(
    nom="Terrain", lecture_seule=True, commune_repli=True, regrouper=True, tri_priorite=True, vocabulaire_simple=True,
    a_faire=_colonnes(
        ("commune", "Commune"), ("distance_km", "Distance (km)"), ("evenement_court", "Événement"),
        ("praticien", "Praticien"),
        ("votre_client", "Votre client ?"), ("contacte_le", "Contacté le"), ("resultat", "Résultat"),
        ("telephone", "Téléphone"), ("telephone_info", "Info téléphone"), ("telephone_ancien_cabinet", "Tél. ancien cabinet"),
        ("action", "Que faire"), ("fiabilite", "Fiabilité"), ("date", "Vu le"), ("telephone_source", "Source du numéro"),
        ("id_mouvement", None)),
    detail=_colonnes(
        ("commune", "Commune"), ("distance_km", "Distance (km)"), ("evenement", "Événement"), ("sous_type", "Précision"),
        ("praticien", "Praticien"), ("raison_sociale", "Cabinet"), ("telephone", "Téléphone"),
        ("telephone_info", "Info téléphone"), ("telephone_ancien_cabinet", "Tél. ancien cabinet"), ("action", "Que faire"),
        ("ancien_cabinet", "Venait de"), ("type_structure", "Type de cabinet"), ("adresse", "Adresse"),
        ("complement_adresse", "Complément"), ("fiabilite", "Fiabilité"), ("et_le", "Vu le"),
        ("telephone_source", "Source du numéro"), ("detail", "Détail complet"), ("id_mouvement", None)))


def complet(version: str = "interne") -> Profil:
    """Profil « Complet » : toutes les colonnes des tableaux, dans leur ordre, sous leur nom technique (stable pour un
    import dans un CRM). Les deux versions ont les mêmes colonnes, numéro RPPS et ``opposition`` compris (décision D7 de
    l'auteur, 17/12/2026, pour tester le format avant l'avocat) ; la version client retire toujours les lignes opposées.
    ``version`` est gardé pour les appelants."""
    return Profil(nom="Complet", lecture_seule=True,
                  **{f: [ColonneProfil(code=c.code) for c in tableau] for f, tableau in FEUILLES.items()})


def interne() -> Profil:
    """Profil « Interne » (v5.3, R4.5) : toutes les colonnes, numéro RPPS compris ; auteur seulement. ``exporter`` le
    refuse dès qu'un client ou une commande est fourni, et en mode production."""
    return complet().model_copy(update={"nom": "Interne"})


def integres(version: str = "client") -> list[Profil]:
    return [TERRAIN, complet(version), *([interne()] if version == "interne" else [])]


def integre(nom: str, version: str = "client") -> Profil | None:
    return next((p for p in integres(version) if p.nom.casefold() == nom.strip().casefold()), None)


@dataclass(frozen=True)
class Livree:
    """Une colonne telle que livrée : sa définition et son en-tête."""
    col: Colonne
    entete: str

    @property
    def code(self) -> str:
        return self.col.code


class ConfigExport(FiltresMouvements):
    """Réglages de l'export. Par défaut : toute la période, toutes les feuilles, profil Terrain (version client) ou
    Complet (version interne)."""
    version: Literal[mouvements.VERSIONS] = Field("client", description="client : lignes opposées retirées ; interne : "
                                                  "toutes les lignes, signalées dans la colonne « opposition »")
    profil: str | None = Field(None, max_length=60, description="nom d'un profil (GET /v1/profils-export/mouvements) ; "
                               "vide : Terrain en version client, Complet en version interne")
    a_faire: bool = Field(True, description="feuille « À faire »")
    guide: bool = Field(True, description="feuille « Guide » (et inclus dans le profil)")
    colonnes_a_faire: list[str] | None = Field(None, description="colonnes de « À faire » à la place de celles du profil, "
                                               "sous leur nom technique, dans l'ordre du tableau (GET /v1/referentiels : "
                                               "export_mouvements)")
    colonnes_detail: list[str] | None = Field(None, description="idem pour « Détail »")
    apercu: bool = Field(False, description="v5.3 : version client en aperçu de vérification, marqué « NE PAS ENVOYER » "
                         "(la version client est suspendue jusqu'à R4)")

    @model_validator(mode="after")
    def _colonnes(self):
        for tableau, voulues in ((A_FAIRE, self.colonnes_a_faire), (DETAIL, self.colonnes_detail)):
            if voulues is None:
                continue
            connues = {c.code: c for c in tableau}
            if inconnues := [v for v in voulues if v not in connues]:
                raise ValueError(f"Colonne inconnue : {', '.join(inconnues)}")
        return self

    @property
    def nom_profil(self) -> str:
        return self.profil or ("Complet" if self.version == "interne" else TERRAIN.nom)

    def livrees(self, profil: Profil | None = None) -> dict[str, list[Livree]]:
        """Colonnes livrées par feuille. ``profil`` : celui de ``self.profil`` déjà lu (profil enregistré) ; absent :
        profil intégré. Une colonne de zone n'existe que si une zone est choisie."""
        profil = profil or self.profil_integre()
        avec_zone = self.zone is not None
        out = {}
        for feuille, tableau in FEUILLES.items():
            connues = {c.code: c for c in tableau}
            if (voulues := getattr(self, f"colonnes_{feuille}")) is not None:
                choix = [ColonneProfil(code=c.code) for c in tableau if c.obligatoire or c.code in voulues]
            else:
                choix = getattr(profil, feuille)
            cols = [Livree(connues[c.code], c.libelle or connues[c.code].entete) for c in choix
                    if avec_zone or not connues[c.code].zone]
            if feuille == "detail" and self.version == "interne" and "opposition" not in {x.code for x in cols}:
                cols.insert(next(i for i, x in enumerate(cols) if x.code == "id_mouvement"),
                            Livree(connues["opposition"], connues["opposition"].entete))
            out[feuille] = cols
        return out

    def profil_integre(self) -> Profil:
        if not (p := integre(self.nom_profil, self.version)):
            raise ValueError(f"Profil inconnu : {self.nom_profil} (profil enregistré : le lire avec profils.trouver)")
        return p


def referentiel() -> dict:
    """Colonnes proposées, pour l'éditeur de profils (les mêmes dans les deux versions)."""
    return {nom: [{"code": c.code, "libelle": c.entete, "aide": renvois.resoudre(c.aide.replace(_COMMUNE_VIDE, _VIDE)),
                   "obligatoire": c.obligatoire, "zone": c.zone, "masquee": c.masquee} for c in tableau]
            for nom, tableau in FEUILLES.items()}


def _valeur(c: Colonne, m: dict, repli: bool = False):
    v = m[c.champ] if c.champ else None
    if c.champ == "distance_km" and v is None:
        return "inconnue"
    if c.champ == "commune" and not v and repli and (cp := m.get("code_postal")):
        plusieurs = len(mouvements.communes().cp.get(cp, ())) > 1
        return f"{cp} ({'plusieurs communes' if plusieurs else 'commune inconnue'})"
    if isinstance(v, bool):
        return "oui" if v else "non"
    return v


def _phrase(m: dict) -> str:
    """« Départ, sans successeur. Dr X … » : l'événement et son détail en une cellule."""
    st = m["sous_type_libelle"]
    prefixe = {"depart": "Départ", "installation": "Installation"}.get(m["categorie"])
    return f"{f'{prefixe}, {st[0].lower()}{st[1:]}' if prefixe else st}. {m['detail']}".strip()


_FIABILITE_ORDRE = ("a_verifier", "probable", "sur")       # la moins sûre d'abord : c'est elle qui reste au regroupement
SEPARATEUR_IDS = " ; "


def _cle_visite(m: dict) -> tuple:
    """Même visite : même événement, même précision, même adresse, même action hors noms (plan export terrain, lot 2)."""
    a = m["_action"]
    adresse = re.sub(r"[^0-9A-Z]", "", (m["adresse"] or "").upper())
    return (m["categorie"], m["sous_type"], adresse, m["code_postal"], a["cas"], a["douteuse"], a["tel"],
            (a["ancien"] or {}).get("tel"), a["destination"], a["successeur"], a["hors_zone"])


def _regrouper(lignes: list[dict], simple: bool) -> list[dict]:
    """Une ligne par visite. Praticiens listés, action écrite une fois pour tous, identifiants gardés (colonne masquée),
    fiabilité la moins sûre, première date vue ; l'événement court garde ses compléments s'ils sont communs."""
    groupes: dict[tuple, list[dict]] = {}
    for m in lignes:
        groupes.setdefault(_cle_visite(m), []).append(m)
    out = []
    for ms in groupes.values():
        if len(ms) == 1:
            out.append(ms[0])
            continue
        noms = list(dict.fromkeys(n for m in ms for n in m["_action"]["noms"]))
        rs = {m["_action"]["rs"] for m in ms}
        parts = {**ms[0]["_action"], "rs": rs.pop() if len(rs) == 1 else ""}
        fiab = min((m["fiabilite"] for m in ms), key=_FIABILITE_ORDRE.index)
        courts = {m["evenement_court"] for m in ms}
        premier = min(ms, key=lambda m: m["jour"])
        out.append({**premier, "_action": parts,
                    "praticien": ", ".join(dict.fromkeys(m["praticien"] for m in ms if m["praticien"])) or None,
                    "qui": ", ".join(dict.fromkeys(m["qui"] for m in ms if m["qui"])) or None,
                    "action": mouvements.ecrire_action(parts, noms=noms, simple=simple),
                    "evenement_court": courts.pop() if len(courts) == 1 else ms[0]["evenement_base"],
                    "fiabilite": fiab, "fiabilite_libelle": categories.FIABILITES[fiab][0],
                    "priorite": min(m["priorite"] for m in ms if m["priorite"] is not None),
                    "id_mouvement": SEPARATEUR_IDS.join(m["id_mouvement"] for m in ms), "regroupees": len(ms)})
    return out


def _lignes_a_faire(lignes: list[dict], profil: Profil, cols: list[Livree]) -> list[dict]:
    """Lignes de « À faire » : sans contacts ni administratif ni opposition ; numéro de l'ancien cabinet seulement quand
    celui du cabinet manque et qu'il peut servir ; puis, selon le profil, vocabulaire simple, regroupement et tri."""
    codes = {x.code for x in cols}
    out = []
    for m in lignes:
        if m["categorie"] in HORS_A_FAIRE or m["opposition"]:
            continue
        x = {**m, "phrase": _phrase(m), "qui": m["praticien"] or m["raison_sociale"] or m["enseigne"]}
        if m["telephone"] or not m["telephone_ancien_utile"]:
            x["telephone_ancien_cabinet"] = x["telephone_ancien_cabinet_source"] = None
            x["telephone_ancien_cabinet_info"] = None
        elif m["telephone_ancien_cabinet"]:
            # la source et les alertes affichées sont celles du numéro montré : celui de l'ancien cabinet
            if "telephone_ancien_cabinet_source" not in codes:
                x["telephone_source"] = f"ancien cabinet : {m['telephone_ancien_cabinet_source']}"
            if "telephone_ancien_cabinet_info" not in codes and m["telephone_ancien_cabinet_info"]:
                x["telephone_info"] = " ; ".join(v for v in (m["telephone_info"],
                                                             f"ancien cabinet : {m['telephone_ancien_cabinet_info']}") if v)
        if profil.vocabulaire_simple:
            x["action"] = mouvements.ecrire_action(m["_action"], simple=True)
            x["telephone_source"] = vocabulaire.source(x["telephone_source"])
            x["telephone_ancien_cabinet_source"] = vocabulaire.source(x["telephone_ancien_cabinet_source"])
            x["telephone_info"] = vocabulaire.simple(x["telephone_info"])
            x["telephone_ancien_cabinet_info"] = vocabulaire.simple(x["telephone_ancien_cabinet_info"])
        out.append(x)
    if profil.regrouper:
        out = _regrouper(out, profil.vocabulaire_simple)
    if profil.tri_priorite:
        out.sort(key=lambda m: (m["priorite"] if m["priorite"] is not None else 9,
                                m["distance_km"] if m["distance_km"] is not None else float("inf"),
                                -(m["jour"].toordinal() if m["jour"] else 0)))
    else:
        out.sort(key=lambda m: mouvements.ORDRE_DEPART.index(m["categorie"]))   # tri stable : les plus récents d'abord
    return out


def _lignes_detail(lignes: list[dict]) -> list[dict]:
    """Lignes de « Détail » : le départ d'un cabinet de plusieurs praticiens donne une ligne par praticien (son nom, son
    devenir avec l'adresse), sous le même ``id_mouvement`` ; « À faire » garde une ligne pour le cabinet."""
    return [{**m, **p} for m in lignes for p in (m.get("_praticiens") or [{}])]


def _feuille(wb, titre: str, cols: list[Livree], lignes: list[dict], vide: str, repli: bool = False):
    from openpyxl.styles import Alignment

    from .export import add_table_sheet

    ws = add_table_sheet(wb, titre, [x.entete for x in cols], [[_valeur(x.col, m, repli) for x in cols] for m in lignes],
                         widths={x.entete: x.col.largeur for x in cols},
                         choices={x.entete: v for x in cols for code, v in (("votre_client", ("oui", "non")),
                                                                            ("resultat", RESULTATS))
                                  if x.code == code and lignes})
    for i, x in enumerate(cols, start=1):
        lettre = ws.cell(1, i).column_letter
        ws.column_dimensions[lettre].hidden = x.col.masquee
        for (cellule,) in ws.iter_rows(min_row=2, min_col=i, max_col=i):
            cellule.alignment = Alignment(wrap_text=x.col.largeur >= 45, vertical="top", horizontal="left")
            if isinstance(cellule.value, date) or x.code == "contacte_le":
                cellule.number_format = "DD/MM/YYYY"
    # hauteur calculée : les tableurs coupent souvent la dernière ligne d'un texte renvoyé à la ligne
    for n, m in enumerate(lignes, start=2):
        nb = max((-(-len(str(_valeur(x.col, m, repli) or "")) // int(x.col.largeur * 0.85)) for x in cols
                  if x.col.largeur >= 45), default=1)
        ws.row_dimensions[n].height = 15 * max(nb, 1)
    if not lignes:
        ws["A2"] = vide
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"
    return ws


def _aide(x: Livree, libelles: dict[str, str], profil: Profil, guide: bool) -> str:
    """Aide d'une colonne pour le « Lisez-moi », renvois rendus pour les colonnes livrées."""
    texte = x.col.aide.replace(_COMMUNE_VIDE, _REPLI if profil.commune_repli else _VIDE)
    texte = renvois.resoudre(texte + (x.col.aide_guide if guide else ""), libelles)
    return vocabulaire.simple(texte) if profil.vocabulaire_simple else texte


def exporter(config: ConfigExport | None = None, *, profil: Profil | None = None,
             oppositions: Iterable[Path | None] = (), path: Path | None = None, apercu: bool | None = None,
             client: str | None = None, commande: str | None = None) -> Path:
    """Classeur XLSX des mouvements filtrés, sans limite. ``profil`` : le profil enregistré nommé par ``config.profil``,
    déjà lu (``profils.trouver``) ; absent : un profil intégré. ``oppositions`` : listes en plus de la liste commune.

    v5.3 (R1.1) : la version client nomme encore les praticiens ; elle est suspendue jusqu'à R4. ``apercu`` : même
    contenu pour vérification (vide : ``config.apercu``), fichier préfixé ``APERCU-`` et mention « NE PAS ENVOYER ». La version interne reste
    (auteur seul)."""
    from openpyxl import Workbook

    from . import conformite
    from .export import add_cover_sheet, date_courte

    config = config or ConfigExport()
    # v5.3 (R4.5) : cet export nomme des praticiens ; il ne sort jamais vers un client (export_signaux le remplace)
    if client or commande:
        raise conformite.LivraisonRefusee("l'export de l'historique nomme des praticiens : jamais pour un client ni une "
                                          "commande ; utiliser l'export des signaux (export_signaux)")
    if conformite.production():
        raise conformite.LivraisonRefusee("l'export de l'historique est interdit en mode production")
    apercu = config.apercu if apercu is None else apercu
    if config.version == "client" and not apercu:
        conformite.suspendre("la version client de l'export des mouvements", conformite.SUSPENDU_R4)
    profil = profil or config.profil_integre()
    zone, interne = config.zone, config.version == "interne"
    r = mouvements.lister(**config.arguments(), version=config.version, oppositions=oppositions)
    lignes = r["mouvements"]
    admin = config.administratif or "administratif" in (config.categorie or [])
    guide = config.guide and profil.guide
    etat = historique.etat_courant() or {}
    aujourd_hui = date.today().isoformat()
    path = path or DATA_DIR / "out" / "historique" / (
        f"{'APERCU-' if apercu else ''}historique-{config.version}-{f'{zone.code_commune}-{zone.rayon_km:g}km-' if zone else ''}{aujourd_hui}.xlsx")
    path.parent.mkdir(parents=True, exist_ok=True)

    livrees = config.livrees(profil)
    cols_a_faire = livrees["a_faire"] if config.a_faire else []
    cols_detail = livrees["detail"]
    courtes = _lignes_a_faire(lignes, profil, livrees["a_faire"])
    regroupees = sum(m.get("regroupees", 0) for m in courtes)
    simple = profil.vocabulaire_simple

    def texte(t: str) -> str:
        return vocabulaire.simple(t) if simple else t
    # libellé de chaque colonne livrée, pour les renvois des textes (celui de « À faire » d'abord)
    libelles: dict[str, str] = {}
    for x in (*cols_a_faire, *cols_detail):
        libelles.setdefault(x.code, x.entete)

    wb = Workbook()
    wb.remove(wb.active)
    if config.a_faire:
        _feuille(wb, "À faire", cols_a_faire, courtes, "Rien à faire dans cette zone et cette période.", profil.commune_repli)
    detail = _lignes_detail(lignes)
    _feuille(wb, "Détail", cols_detail, detail, "Aucun mouvement dans cette zone et cette période.", profil.commune_repli)
    if guide:
        categories.ajouter_guide(wb, categories.guide_mouvements(administratif=admin, libelles=libelles),
                                 index=len(wb.sheetnames))

    filtres = " ; ".join(x for x in (
        "événements : " + ", ".join(categories.PAR_CODE[c].libelle for c in config.categorie) if config.categorie else "",
        "sous-types : " + ", ".join(categories.SOUS_TYPES[s][1].libelle for s in config.sous_type) if config.sous_type else "",
        "changements RPPS : " + ", ".join(historique.LIBELLES.get(t, t) for t in config.type) if config.type else "",
        "départements : " + ", ".join(config.departement) if config.departement else "",
    ) if x) or "aucun : événements affichés par défaut (arrivées dans une équipe à confirmer masquées)"
    p1, p2 = etat.get("premiere"), etat.get("derniere")
    debut = max(config.du.isoformat() if config.du else "", p1 or "")
    fin = min(config.au.isoformat() if config.au else "9999", p2 or "9999")
    if interne:
        opp = renvois.resoudre(f"{sum(m['opposition'] for m in lignes)} ligne(s) signalée(s) dans la colonne <opposition> "
                               "de « Détail », absente(s) de « À faire » : ne pas contacter, ne pas transmettre", libelles)
        if r["sirets_opposition_inconnus"]:
            opp += (f". {r['sirets_opposition_inconnus']} opposition(s) par SIRET sans correspondance dans le RPPS : à "
                    "vérifier à la main")
    else:
        opp = f"{r['retires_opposition']} ligne(s) retirée(s) : personnes qui ont refusé d'être contactées"
    completes = [s for m in lignes for s in (m["telephone_source"], m["telephone_ancien_cabinet_source"])
                 if s not in (None, "RPPS")]
    # « Colonnes » : seulement les colonnes livrées, sous leur libellé ; « Détail » ne répète pas « À faire »
    colonnes: list[tuple[str, str]] = []
    vues = set()
    for titre, cols in (("À faire", cols_a_faire), ("Détail", cols_detail)):
        aides = [(x.entete, _aide(x, libelles, profil, guide)) for x in cols if x.col.aide and x.entete not in vues]
        vues |= {x.entete for x in cols}
        if aides:
            colonnes += [(f"Colonnes de « {titre} »", "Déjà décrites plus haut : non répétées." if titre == "Détail"
                          and cols_a_faire else ""), *aides]
    wb.active = wb.index(wb.create_sheet())
    add_cover_sheet(wb, "Lisez-moi", [
        *([("ATTENTION", conformite.APERCU)] if apercu else []),
        ("Mouvements de cabinets dentaires", "Version interne : ne pas transmettre (lignes des personnes opposées comprises)."
         if interne else "Changements repérés en comparant les publications successives d'un registre public."),
        ("Zone", r["zone"] or "France entière"),
        ("Période", f"du {date_courte(debut)} au {date_courte(fin)}" if debut and fin != "9999" else "aucune extraction"),
        ("Filtres", filtres),
        ("Lignes « Administratif »", "affichées dans « Détail »" if admin
         else "masquées (changements d'écriture sans réalité sur le terrain)"),
        ("Opposition", opp),
        ("Lignes", str(len(lignes)) + (f" mouvements ; {len(detail)} lignes dans « Détail » (départ d'un cabinet de "
                                        "plusieurs praticiens : une ligne par praticien, même identifiant)"
                                        if len(detail) > len(lignes) else "")),
        *([("Lignes dans « À faire »", f"{len(courtes)} (sans les contacts mis à jour"
            + (f" ; {regroupees} mouvements à la même adresse regroupés : une ligne par visite, « Détail » garde une ligne "
               "par praticien" if regroupees else "")
            + (" ; par priorité, puis distance, puis date la plus récente)" if profil.tri_priorite
               else " ; les départs d'abord)"))]
          if config.a_faire else []),
        ("Export du", date_courte(aujourd_hui)),
        ("Présentation", f"profil « {profil.nom} »"),
        ("Source", (f"Registre public des professionnels de santé (RPPS), publié par l'Agence du numérique en santé"
                    + (f" ; dernière publication utilisée : {date_courte(p2)}." if p2 else ".")
                    if simple else "RPPS : registre public des professionnels de santé, publié par l'Agence du numérique "
                    "en santé" + (f" ; dernière extraction utilisée : {date_courte(p2)}." if p2 else "."))
                   + " Il ne donne jamais la raison d'un changement."),
        ("Justesse mesurée", texte(categories.justesse_mesuree(libelles))),
        ("Contrôle des numéros", texte(CONTROLE_NUMEROS)),
        *([("Téléphones complétés", f"{len(completes)} numéro(s) absent(s) du registre, repris de : "
                                    + ", ".join(sorted({texte(s.split(' – ')[0]) for s in completes})) + ".")]
          if completes else []),
        # à faire valider par un avocat avant tout envoi (dossier, section 3.14)
        ("Avant de contacter", texte(renvois.resoudre(
            "Ces lignes concernent des personnes. Dites d'où viennent leurs coordonnées ([colonne <telephone_source> : ]"
            "le registre public des professionnels de santé (RPPS) ou l'annuaire santé Ameli de l'Assurance maladie) ; si "
            "quelqu'un refuse d'être contacté, notez-le et ne le recontactez plus.", libelles))),
        *([("Vos notes", renvois.resoudre(
            "Chaque export est un nouveau fichier : les colonnes à remplir y sont vides. Gardez l'ancien ; la colonne "
            "masquée <id_mouvement> permet de retrouver une ligne d'un fichier à l'autre"
            + (f" (ligne regroupée : ses identifiants séparés par « {SEPARATEUR_IDS.strip()} »)" if regroupees else "")
            + ".", libelles))]
          if config.a_faire else []),
        *colonnes])
    wb.active = 0
    wb.save(path)
    return path
