"""Profils du fichier client (plans/plan-export-terrain.md, lot 1 bis ; décisions D1 et D8 de l'auteur, 17/12/2026).

Même mécanisme que les profils de l'export des mouvements (``export_mouvements.Profil``), pour la feuille « Cabinets »
du fichier livré par le Configurateur : colonnes, ordre, libellés affichés. Deux profils intégrés en lecture seule :

- **Terrain** (défaut du Configurateur) : une ligne se lit dans l'ordre des questions d'un prospecteur, avec les trois
  colonnes de suivi à remplir (D8 : « Votre client ? », « Contacté le », « Résultat », listes déroulantes) ;
  l'identifiant de la structure est masqué ;
- **Complet** : les colonnes de ``fichier.COLUMNS``, dans leur ordre, sous leur nom technique : le fichier
  « standard » d'avant, inchangé (import dans un CRM).

La spécification de segment garde la liste **résolue** (colonnes, libellés, options), pas seulement le nom du profil :
une commande livrée reste reproductible si le profil change ensuite (``segment.SpecV4``).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import fichier
from .export_mouvements import ColonneProfil
from .export_signaux import RESULTATS

# colonnes de suivi : vides à la livraison, remplies par le client (D8) ; listes fermées (v5.3, R4.5)
SUIVI = ("votre_client", "contacte_le", "resultat")
CHOIX = {"votre_client": ("oui", "non"), "resultat": RESULTATS}
# v5.3 (R4.6) : seulement les colonnes qu'un fichier client peut contenir
CONNUES = (*fichier.COLONNES_CLIENT, *SUIVI)
OBLIGATOIRES = ("id_structure",)          # retrouver une ligne d'une livraison à l'autre
ZONE = ("distance_km",)                   # renseignée seulement pour une zone en rayon
AIDES = {
    "votre_client": "À remplir : « oui » si ce cabinet travaille déjà avec vous, « non » sinon.",
    "contacte_le": "À remplir : date de votre dernier contact.",
    "resultat": "À remplir : " + ", ".join(f"« {r} »" for r in RESULTATS) + ".",
    "id_structure": "Identifiant de la structure : il retrouve un cabinet d'une livraison à l'autre (masqué dans « "
                    "Terrain »).",
}


class ProfilFichier(BaseModel):
    """Profil du fichier client : colonnes de « Cabinets », dans l'ordre, avec leur libellé."""
    model_config = ConfigDict(extra="forbid")

    nom: str = Field(min_length=1, max_length=60)
    cabinets: list[ColonneProfil]
    commune_repli: bool = Field(False, description="commune vide : « code postal (plusieurs communes) »")
    id_masque: bool = Field(False, description="colonne id_structure masquée dans le classeur")
    telephone_lisible: bool = Field(False, description="téléphones écrits « 03 80 12 34 56 » (sinon « +33380123456 »)")
    tri_priorite: bool = Field(False, description="lignes par priorité, puis distance, puis apparition la plus récente ; "
                               "sinon par département, code postal et commune")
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
        codes = [c.code for c in self.cabinets]
        if inconnues := [c for c in codes if c not in CONNUES]:
            raise ValueError(f"Colonne inconnue dans « Cabinets » : {', '.join(inconnues)}")
        if doubles := sorted({c for c in codes if codes.count(c) > 1}):
            raise ValueError(f"Colonne en double dans « Cabinets » : {', '.join(doubles)}")
        if manquantes := [c for c in OBLIGATOIRES if c not in codes]:
            raise ValueError(f"Colonne obligatoire absente de « Cabinets » : {', '.join(manquantes)}")
        entetes = [c.libelle or c.code for c in self.cabinets]
        if doubles := sorted({e for e in entetes if entetes.count(e) > 1}):
            raise ValueError(f"Libellé en double dans « Cabinets » : {', '.join(doubles)}")
        return self

    def definition(self) -> dict:
        """Ce qui est enregistré dans la base."""
        return self.model_dump(exclude={"lecture_seule", "avertissements"})

    def spec(self) -> dict:
        """Champs de la spécification de segment (``segment.SpecV4``) : la liste résolue."""
        return {"profil": self.nom, "colonnes": [c.code for c in self.cabinets],
                "libelles": {c.code: c.libelle for c in self.cabinets if c.libelle},
                "commune_repli": self.commune_repli, "id_masque": self.id_masque,
                "telephone_lisible": self.telephone_lisible, "tri_priorite": self.tri_priorite}


def _colonnes(*paires: tuple[str, str | None]) -> list[ColonneProfil]:
    return [ColonneProfil(code=code, libelle=libelle) for code, libelle in paires]


# v5.3 (R4.5, tableau « Exports et colonnes » du document de l'auteur) : aucune donnée nominative de praticien
TERRAIN = ProfilFichier(
    nom="Terrain", lecture_seule=True, commune_repli=True, id_masque=True, telephone_lisible=True, tri_priorite=True,
    cabinets=_colonnes(
        ("raison_sociale", "Structure"), ("type_structure", "Type"), ("adresse", "Adresse"), ("commune", "Commune"),
        ("distance_km", "Distance (km)"), ("telephone", "Téléphone du cabinet"), ("source_telephone", "Source du numéro"),
        ("nb_praticiens", "Nombre de praticiens"), ("evenement", "Événement"), ("que_faire", "Que faire"),
        ("fiabilite", "Fiabilité"), ("valide_jusqu_au", "Valable jusqu'au"),
        ("votre_client", "Votre client ?"), ("contacte_le", "Contacté le"), ("resultat", "Résultat"),
        ("id_structure", None)))
COMPLET = ProfilFichier(nom="Complet", lecture_seule=True,
                        cabinets=_colonnes(*((c, None) for c in fichier.COLONNES_CLIENT)))


def integres() -> list[ProfilFichier]:
    return [TERRAIN, COMPLET]


def integre(nom: str | None) -> ProfilFichier | None:
    return next((p for p in integres() if nom and p.nom.casefold() == nom.strip().casefold()), None)


def _aide(code: str) -> str:
    if code in AIDES:
        return AIDES[code]
    for libelle, texte in fichier.DEFINITIONS:
        if code in [n.strip() for n in libelle.split(",")]:
            return texte
    return ""


def referentiel() -> dict:
    """Colonnes proposées à l'éditeur de profils, même forme que ``export_mouvements.referentiel``."""
    return {"cabinets": [{"code": c, "libelle": c, "aide": _aide(c), "obligatoire": c in OBLIGATOIRES,
                          "zone": c in ZONE, "masquee": False} for c in CONNUES]}
