"""Profils d'export enregistrés (plans/plan-export-terrain.md, lot 1), table ``profil_export`` de la base.

Les profils intégrés (Terrain, Complet) sont dans le code, en lecture seule : on les duplique pour les modifier. Un profil
enregistré liste ses colonnes : une colonne ajoutée plus tard à l'outil n'y entre pas d'elle-même ; une colonne retirée
de l'outil est ôtée à la lecture et signalée dans ``avertissements``, jamais ajoutée ni remplacée en silence.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Literal

from . import export_mouvements, store
from .export_mouvements import Profil

EXPORTS = ("mouvements",)
Export = Literal[EXPORTS]


class ProfilInconnu(LookupError):
    pass


class ProfilRefuse(ValueError):
    pass


def _lire(ligne: sqlite3.Row) -> Profil:
    d = json.loads(ligne["definition"])
    avertissements = []
    for feuille, tableau in export_mouvements.FEUILLES.items():
        connues = {c.code for c in tableau}
        if retirees := [c["code"] for c in d.get(feuille, []) if c["code"] not in connues]:
            avertissements.append(f"« {feuille} » : colonne(s) retirée(s) de l'outil : {', '.join(retirees)}")
            d[feuille] = [c for c in d[feuille] if c["code"] in connues]
    return Profil(**{**d, "nom": ligne["nom"]}, avertissements=avertissements)


def lister(con: sqlite3.Connection, export: str = "mouvements", version: str = "client") -> list[Profil]:
    """Profils intégrés d'abord, puis les profils enregistrés par nom."""
    lignes = con.execute("SELECT nom, definition FROM profil_export WHERE export = ? ORDER BY lower(nom)", (export,))
    return [*export_mouvements.integres(version), *(_lire(x) for x in lignes.fetchall())]


def trouver(con: sqlite3.Connection, nom: str, export: str = "mouvements", version: str = "client") -> Profil:
    if p := export_mouvements.integre(nom, version):
        return p
    ligne = con.execute("SELECT nom, definition FROM profil_export WHERE export = ? AND lower(nom) = lower(?)",
                        (export, nom.strip())).fetchone()
    if not ligne:
        raise ProfilInconnu(f"Profil inconnu : {nom}")
    return _lire(ligne)


def enregistrer(con: sqlite3.Connection, profil: Profil, *, remplace: str | None = None,
                export: str = "mouvements") -> Profil:
    """Crée le profil, ou remplace le profil enregistré ``remplace`` (renommage compris). Refuse un nom de profil
    intégré ou déjà pris, et la modification d'un profil intégré."""
    if export_mouvements.integre(profil.nom) or (remplace and export_mouvements.integre(remplace)):
        raise ProfilRefuse("Les profils intégrés (Terrain, Complet) ne se modifient pas : dupliquez-les sous un autre nom.")
    profil = Profil(**profil.definition())          # revalidé ; jamais en lecture seule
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
    if export_mouvements.integre(nom):
        raise ProfilRefuse("Les profils intégrés (Terrain, Complet) ne se suppriment pas.")
    if not con.execute("DELETE FROM profil_export WHERE export = ? AND lower(nom) = lower(?)", (export, nom.strip())).rowcount:
        raise ProfilInconnu(f"Profil inconnu : {nom}")
