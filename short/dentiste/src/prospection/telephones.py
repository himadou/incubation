"""Téléphones de la correction gratuite pour les mouvements (``plans/plan-amelioration-classement-v2.md``, C4).

Le fichier client a déjà ses téléphones complétés (``correction.py`` : même site, FINESS, annuaire santé Ameli,
vérification manuelle). Ce module rend le même résultat aux mouvements : pour chaque structure de l'extraction courante
sans téléphone au RPPS, le numéro livré et sa source, que ``mouvements.lister`` met dans ``telephone`` et
``telephone_source``. Correction sans réseau (caches seulement) et sans l'étape SIRET, qui ne touche pas au téléphone.

Le calcul prend ≈ 15 s (Ameli) : il est gardé sur disque, dans ``data/cache/telephones-mouvements/``, tant que ses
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
VERSION = 2               # à augmenter quand le contenu calculé change : le cache est alors recalculé
SOURCE_RPPS = "RPPS"
# méthode de ``correction.PRIORITE`` -> libellé court, pour compter et filtrer
LIBELLES = {"origine": "RPPS", "propagation": "même site (RPPS)", "finess": "FINESS", "ameli": "annuaire santé Ameli",
            "manuel": "vérification manuelle"}

_MEMOIRE: dict[str, dict[str, tuple[str, str, str]]] = {}


def _cle() -> str | None:
    from . import fichier
    from .ingest import rpps

    snaps = rpps.snapshots()
    if not snaps:
        return None
    return hashlib.sha256(repr((VERSION, snaps[-1].name, fichier._empreinte_correction(False))).encode()).hexdigest()[:16]


def _calculer() -> dict[str, tuple[str, str, str]]:
    from .correction import COMPLET, resolve, run
    from .enrich.phones import national
    from .perimetre import prepare

    pr = prepare()
    try:
        run(pr, departements=None, network=False, siret=False)
        resolve(pr, COMPLET)
        lignes = pr.con.execute("""
            SELECT c.id_structure, c.telephone, c.source_telephone, c.methode_telephone
            FROM contacts c JOIN structures s USING (id_structure)
            WHERE s.telephone_rpps IS NULL AND c.telephone IS NOT NULL""").fetchall()
    finally:
        pr.con.close()
    # propagation : la source porte l'identifiant technique du cabinet d'origine, jamais livré
    return {sid: (national(tel) or tel, re.sub(r" – même site \([^)]*\)", " – autre cabinet à la même adresse", source),
                  methode) for sid, tel, source, methode in lignes}


def livres() -> dict[str, tuple[str, str, str]]:
    """{id_structure : (téléphone national, source, méthode)} des structures sans téléphone au RPPS."""
    cle = _cle()
    if cle is None:
        return {}
    if cle in _MEMOIRE:
        return _MEMOIRE[cle]
    dossier = DATA_DIR / "cache" / DOSSIER
    chemin = dossier / f"{cle}.json"
    if chemin.exists():
        valeurs = {k: tuple(v) for k, v in json.loads(chemin.read_text(encoding="utf-8")).items()}
    else:
        try:
            valeurs = _calculer()
        except FileNotFoundError as exc:          # périmètre ou fichier source absent : pas de numéro en plus
            log.warning("téléphones des mouvements : %s", exc)
            return {}
        dossier.mkdir(parents=True, exist_ok=True)
        for ancien in dossier.glob("*.json"):
            ancien.unlink()
        tmp = chemin.with_suffix(".tmp")
        tmp.write_text(json.dumps(valeurs, ensure_ascii=False), encoding="utf-8")
        tmp.replace(chemin)
    _MEMOIRE.clear()
    _MEMOIRE[cle] = valeurs
    return valeurs
