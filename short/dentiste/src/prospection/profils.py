"""Profils d'export enregistrés (plans/plan-export-terrain.md, lots 1 et 1 bis), table ``profil_export`` de la base.

Deux types d'export : ``mouvements`` (export de l'historique, ``export_mouvements.Profil``) et ``fichier`` (fichier
client du Configurateur, ``profil_fichier.ProfilFichier``).

Les profils intégrés (Terrain, Complet) sont dans le code, en lecture seule : on les duplique pour les modifier. Un profil
enregistré liste ses colonnes : une colonne ajoutée plus tard à l'outil n'y entre pas d'elle-même ; une colonne retirée
de l'outil est ôtée à la lecture et signalée dans ``avertissements``, jamais ajoutée ni remplacée en silence.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Literal

from . import conformite, export_mouvements, profil_fichier, store
from .export_mouvements import Profil
from .profil_fichier import ProfilFichier

EXPORTS = ("mouvements", "fichier")
Export = Literal[EXPORTS]
UnProfil = Profil | ProfilFichier


def _modele(export: str):
    return ProfilFichier if export == "fichier" else Profil


def _feuilles(export: str) -> dict[str, set[str]]:
    if export == "fichier":
        return {"cabinets": set(profil_fichier.CONNUES)}
    return {f: {c.code for c in tableau} for f, tableau in export_mouvements.FEUILLES.items()}


def _integres(export: str, version: str = "client") -> list:
    return profil_fichier.integres() if export == "fichier" else export_mouvements.integres(version)


def _integre(export: str, nom: str | None, version: str = "client"):
    return profil_fichier.integre(nom) if export == "fichier" else export_mouvements.integre(nom, version)


class ProfilInconnu(LookupError):
    pass


class ProfilRefuse(ValueError):
    pass


def _lire(ligne: sqlite3.Row, export: str = "mouvements") -> UnProfil:
    d = json.loads(ligne["definition"])
    avertissements = []
    interdites = set(conformite.COLONNES_INTERDITES) if export == "fichier" else set()
    for feuille, connues in _feuilles(export).items():
        connues = connues - interdites           # v5.3 (R4.5) : une colonne interdite ne revient jamais par un profil
        if retirees := [c["code"] for c in d.get(feuille, []) if c["code"] not in connues]:
            avertissements.append(f"« {feuille} » : colonne(s) retirée(s) de l'outil : {', '.join(retirees)}")
            d[feuille] = [c for c in d[feuille] if c["code"] in connues]
    return _modele(export)(**{**d, "nom": ligne["nom"]}, avertissements=avertissements)


def lister(con: sqlite3.Connection, export: str = "mouvements", version: str = "client") -> list[UnProfil]:
    """Profils intégrés d'abord, puis les profils enregistrés par nom."""
    lignes = con.execute("SELECT nom, definition FROM profil_export WHERE export = ? ORDER BY lower(nom)", (export,))
    return [*_integres(export, version), *(_lire(x, export) for x in lignes.fetchall())]


def trouver(con: sqlite3.Connection, nom: str, export: str = "mouvements", version: str = "client") -> UnProfil:
    if p := _integre(export, nom, version):
        return p
    ligne = con.execute("SELECT nom, definition FROM profil_export WHERE export = ? AND lower(nom) = lower(?)",
                        (export, nom.strip())).fetchone()
    if not ligne:
        raise ProfilInconnu(f"Profil inconnu : {nom}")
    return _lire(ligne, export)


def enregistrer(con: sqlite3.Connection, profil: UnProfil, *, remplace: str | None = None,
                export: str = "mouvements") -> UnProfil:
    """Crée le profil, ou remplace le profil enregistré ``remplace`` (renommage compris). Refuse un nom de profil
    intégré ou déjà pris, et la modification d'un profil intégré."""
    if not isinstance(profil, _modele(export)):
        raise ProfilRefuse(f"Ce n'est pas un profil de l'export « {export} ».")
    if _integre(export, profil.nom) or (remplace and _integre(export, remplace)):
        raise ProfilRefuse("Les profils intégrés (Terrain, Complet) ne se modifient pas : dupliquez-les sous un autre nom.")
    profil = _modele(export)(**profil.definition())          # revalidé ; jamais en lecture seule
    maintenant = store.maintenant()
    with store.transaction(con):
        if remplace is not None:
            trouver(con, remplace, export)          # ProfilInconnu
        pris = con.execute("SELECT nom FROM profil_export WHERE export = ? AND lower(nom) = lower(?)",
                           (export, profil.nom)).fetchone()
        if pris and (remplace is None or pris["nom"].casefold() != remplace.strip().casefold()):
            raise ProfilRefuse(f"Un profil s'appelle déjà « {pris['nom']} ».")
        definition = json.dumps(profil.definition(), ensure_ascii=False)
        if remplace is None:
            con.execute("INSERT INTO profil_export (export, nom, definition, cree_le, maj_le) VALUES (?, ?, ?, ?, ?)",
                        (export, profil.nom, definition, maintenant, maintenant))
        else:
            con.execute("UPDATE profil_export SET nom = ?, definition = ?, maj_le = ? WHERE export = ? AND lower(nom) = "
                        "lower(?)", (profil.nom, definition, maintenant, export, remplace.strip()))
    return profil


def supprimer(con: sqlite3.Connection, nom: str, export: str = "mouvements") -> None:
    if _integre(export, nom):
        raise ProfilRefuse("Les profils intégrés (Terrain, Complet) ne se suppriment pas.")
    if not con.execute("DELETE FROM profil_export WHERE export = ? AND lower(nom) = lower(?)", (export, nom.strip())).rowcount:
        raise ProfilInconnu(f"Profil inconnu : {nom}")
