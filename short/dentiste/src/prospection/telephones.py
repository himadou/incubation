"""Téléphones de la correction gratuite pour les mouvements (``plans/plan-amelioration-classement-v2.md``, C4).

Le fichier client a déjà ses téléphones complétés (``correction.py`` : même site, FINESS, annuaire santé Ameli,
vérification manuelle). Ce module rend le même résultat aux mouvements : pour chaque structure de l'extraction courante
sans téléphone au RPPS, le numéro livré et sa source, que ``mouvements.lister`` met dans ``telephone`` et
``telephone_source`` ; et le SIRET retrouvé des structures qui n'en ont pas au RPPS, pour Sirene (``sirene.py``).
Correction sans réseau (caches seulement).

Le calcul prend ≈ 20 s (Ameli, SIRET en cache) : il est gardé sur disque, dans ``data/cache/telephones-mouvements/``, tant que ses
entrées ne changent pas (extraction RPPS, fichiers archivés, contacts manuels : ``fichier._empreinte_correction``).
Sans extraction archivée : aucun numéro, jamais d'erreur.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re

from . import DATA_DIR

log = logging.getLogger(__name__)

DOSSIER = "telephones-mouvements"
VERSION = 3               # à augmenter quand le contenu calculé change : le cache est alors recalculé
SOURCE_RPPS = "RPPS"
# méthode de ``correction.PRIORITE`` -> libellé court, pour compter et filtrer
LIBELLES = {"origine": "RPPS", "propagation": "même site (RPPS)", "finess": "FINESS", "ameli": "annuaire santé Ameli",
            "manuel": "vérification manuelle"}

_MEMOIRE: dict[str, dict] = {}


def _cle() -> str | None:
    from . import fichier
    from .ingest import rpps

    snaps = rpps.snapshots()
    if not snaps:
        return None
    return hashlib.sha256(repr((VERSION, snaps[-1].name, fichier._empreinte_correction(True))).encode()).hexdigest()[:16]


def _calculer() -> dict:
    from .correction import COMPLET, resolve, run
    from .enrich.phones import national
    from .perimetre import prepare

    pr = prepare()
    try:
        run(pr, departements=None, network=False, siret=True)
        resolve(pr, COMPLET)
        tels = pr.con.execute("""
            SELECT c.id_structure, c.telephone, c.source_telephone, c.methode_telephone
            FROM contacts c JOIN structures s USING (id_structure)
            WHERE s.telephone_rpps IS NULL AND c.telephone IS NOT NULL""").fetchall()
        sirets = pr.con.execute("""
            SELECT c.id_structure, c.siret FROM contacts c JOIN structures s USING (id_structure)
            WHERE s.siret_rpps IS NULL AND c.siret IS NOT NULL""").fetchall()
    finally:
        pr.con.close()
    # propagation : la source porte l'identifiant technique du cabinet d'origine, jamais livré
    return {"telephones": {sid: (national(tel) or tel, re.sub(r" – même site \([^)]*\)", " – autre cabinet à la même "
                                                              "adresse", source), methode)
                           for sid, tel, source, methode in tels},
            "sirets": dict(sirets)}


def _tout() -> dict:
    cle = _cle()
    if cle is None:
        return {"telephones": {}, "sirets": {}}
    if cle in _MEMOIRE:
        return _MEMOIRE[cle]
    dossier = DATA_DIR / "cache" / DOSSIER
    chemin = dossier / f"{cle}.json"
    if chemin.exists():
        brut = json.loads(chemin.read_text(encoding="utf-8"))
        valeurs = {"telephones": {k: tuple(v) for k, v in brut["telephones"].items()}, "sirets": brut["sirets"]}
    else:
        try:
            valeurs = _calculer()
        except FileNotFoundError as exc:          # périmètre ou fichier source absent : rien en plus
            log.warning("téléphones des mouvements : %s", exc)
            return {"telephones": {}, "sirets": {}}
        dossier.mkdir(parents=True, exist_ok=True)
        for ancien in dossier.glob("*.json"):
            ancien.unlink()
        tmp = chemin.with_suffix(".tmp")
        tmp.write_text(json.dumps(valeurs, ensure_ascii=False), encoding="utf-8")
        tmp.replace(chemin)
    _MEMOIRE.clear()
    _MEMOIRE[cle] = valeurs
    return valeurs


def livres() -> dict[str, tuple[str, str, str]]:
    """{id_structure : (téléphone national, source, méthode)} des structures sans téléphone au RPPS."""
    return _tout()["telephones"]


def sirets() -> dict[str, str]:
    """{id_structure : SIRET retrouvé par la correction (API Recherche d'entreprises, en cache)} des structures sans
    SIRET au RPPS."""
    return _tout()["sirets"]
