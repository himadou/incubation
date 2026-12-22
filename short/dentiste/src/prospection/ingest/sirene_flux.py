"""Flux quotidien Sirene des établissements dentaires (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R6.1).

API Sirene 3.11 de l'Insee (portail-api.insee.fr, Licence Ouverte 2.0), clé gratuite de l'auteur lue dans
``~/.config/prospection/cle-api-sirene`` (ou le fichier nommé par ``PROSPECTION_CLE_API_SIRENE``) : jamais dans
``data/``, jamais écrite dans un journal ni une archive.

Chaque jour de traitement Insee ``J`` (``dateDernierTraitementEtablissement``) donne un dossier
``data/raw/sirene-flux/<J>/etablissements.jsonl.gz`` : les établissements d'activité 86.23Z (NAF rév. 2) ou 86.23Y
(NAF 2025) créés ou modifiés ce jour-là, une ligne JSON par établissement. Un jour n'est archivé qu'une fois terminé
(antérieur à la dernière mise à disposition annoncée par ``/informations``), puis jamais réécrit ; un jour sans
établissement est archivé vide, pour ne pas être redemandé.

**Minimisation** : l'API renvoie l'état civil des entrepreneurs individuels (nom, prénoms, sexe, pseudonyme) ; ces
champs ne sont jamais archivés (``CHAMPS_PERSONNE``). La diffusion partielle (``statutDiffusion… = 'P'``) est gardée
telle quelle : elle sert à exclure l'établissement à la lecture.

R7.1 : le même flux est archivé pour les labos de prothèse (activité 32.50A, NAF 2025 32.50Y) dans
``data/raw/sirene-flux-labos/`` (``FLUX``), pour les alertes concurrents (fermetures, créations).
"""

from __future__ import annotations

import gzip
import json
import logging
import os
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Iterator

import httpx

from .. import RAW_DIR
from ..archive import USER_AGENT, ArchivedFile, archive_stream, read_manifest

log = logging.getLogger(__name__)

API = "https://api.insee.fr/api-sirene/3.11"
CLE = Path.home() / ".config" / "prospection" / "cle-api-sirene"
NOM = "etablissements.jsonl"
ACTIVITE = "(periode(activitePrincipaleEtablissement:86.23Z) OR activitePrincipaleNAF25Etablissement:86.23Y)"
CHAMPS_PERSONNE = ("nomUniteLegale", "nomUsageUniteLegale", "prenom1UniteLegale", "prenom2UniteLegale",
                   "prenom3UniteLegale", "prenom4UniteLegale", "prenomUsuelUniteLegale", "pseudonymeUniteLegale",
                   "sexeUniteLegale")
PAGE = 1000
PAUSE_S = 2.1                  # 30 requêtes par minute au plus (limite de l'API)
RATTRAPAGE_JOURS = 31          # premier archivage : jours repris en arrière
SUBSET = "activité 86.23Z ou 86.23Y ; état civil des entrepreneurs individuels retiré"


class Flux:
    def __init__(self, dossier: str, activite: str, subset: str, libelle: str):
        self.dossier, self.activite, self.subset, self.libelle = dossier, activite, subset, libelle


FLUX = {
    "sirene-flux": Flux("sirene-flux", ACTIVITE, SUBSET, "établissement(s) dentaire(s)"),
    "sirene-flux-labos": Flux(
        "sirene-flux-labos",
        "(periode(activitePrincipaleEtablissement:32.50A) OR activitePrincipaleNAF25Etablissement:32.50Y)",
        "activité 32.50A ou 32.50Y ; état civil des entrepreneurs individuels retiré", "établissement(s) de labo"),
}


class CleAbsente(FileNotFoundError):
    """Pas de clé de l'API Sirene : le flux quotidien n'est pas archivé (rien d'autre n'en dépend)."""


def cle() -> str:
    p = Path(os.environ.get("PROSPECTION_CLE_API_SIRENE") or CLE)
    try:
        v = p.read_text(encoding="utf-8").strip()
    except OSError:
        v = ""
    if not v:
        raise CleAbsente(f"clé de l'API Sirene absente ({p}) : créer une clé sur portail-api.insee.fr")
    return v


class _Client:
    def __init__(self, cle_: str, http: httpx.Client | None = None, pause: float = PAUSE_S):
        self.http = http or httpx.Client(timeout=60, headers={"User-Agent": USER_AGENT})
        self.entetes = {"X-INSEE-Api-Key-Integration": cle_, "Accept": "application/json"}
        self.pause = pause
        self._dernier = 0.0

    def get(self, chemin: str, params: dict | None = None) -> httpx.Response:
        for essai in range(6):
            attente = self._dernier + self.pause - time.monotonic()
            if attente > 0:
                time.sleep(attente)
            r = self.http.get(f"{API}{chemin}", params=params, headers=self.entetes)
            self._dernier = time.monotonic()
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(min(60, 5 * (essai + 1)))
                continue
            return r
        r.raise_for_status()
        return r


def mise_a_disposition(c: _Client) -> str:
    """Date et heure de la dernière mise à disposition des établissements (« 2026-12-21T07:49:09.000 »)."""
    r = c.get("/informations")
    r.raise_for_status()
    for x in r.json().get("datesDernieresMisesAJourDesDonnees", []):
        if x.get("collection") == "Établissements":
            return x["dateDerniereMiseADisposition"]
    raise LookupError("date de mise à disposition des établissements absente de /informations")


def minimiser(e: dict) -> dict:
    """L'établissement sans l'état civil de l'entrepreneur individuel."""
    e = dict(e)
    e["uniteLegale"] = {k: v for k, v in (e.get("uniteLegale") or {}).items() if k not in CHAMPS_PERSONNE}
    return e


def etablissements_du_jour(c: _Client, jour: date, activite: str = ACTIVITE) -> Iterator[dict]:
    """Établissements de l'activité ``activite`` traités par l'Insee le jour ``jour`` (toutes les pages, curseur)."""
    q = (f"{activite} AND dateDernierTraitementEtablissement:"
         f"[{jour.isoformat()}T00:00:00 TO {jour.isoformat()}T23:59:59.999]")
    curseur = "*"
    while True:
        r = c.get("/siret", {"q": q, "nombre": PAGE, "curseur": curseur})
        if r.status_code == 404:                       # « Aucun élément trouvé »
            return
        r.raise_for_status()
        d = r.json()
        for e in d.get("etablissements", []):
            yield minimiser(e)
        suivant = d["header"].get("curseurSuivant")
        if not suivant or suivant == curseur:
            return
        curseur = suivant


def jours_archives(root: Path | None = None, flux: str = "sirene-flux") -> list[str]:
    base = root or RAW_DIR / FLUX[flux].dossier
    return sorted(p.name for p in base.glob("????-??-??") if NOM in read_manifest(p))


def archive(*, force: bool = False, depuis: date | None = None, http: httpx.Client | None = None,
            pause: float = PAUSE_S, flux: str = "sirene-flux") -> list[ArchivedFile]:
    """Archive chaque jour terminé pas encore archivé, du lendemain du dernier jour archivé (sinon
    ``RATTRAPAGE_JOURS`` en arrière, ou ``depuis``) à la veille de la dernière mise à disposition."""
    c = _Client(cle(), http, pause)
    dispo = mise_a_disposition(c)
    dernier_complet = date.fromisoformat(dispo[:10]) - timedelta(days=1)
    f = FLUX[flux]
    faits = set(jours_archives(flux=flux))
    if depuis is None:
        depuis = (date.fromisoformat(max(faits)) + timedelta(days=1) if faits
                  else dernier_complet - timedelta(days=RATTRAPAGE_JOURS - 1))
    out = []
    j = depuis
    while j <= dernier_complet:
        if force or j.isoformat() not in faits:
            lignes = [json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n"
                      for e in etablissements_du_jour(c, j, f.activite)]
            out.append(archive_stream(
                RAW_DIR / f.dossier / j.isoformat(), NOM, iter([b"".join(x.encode() for x in lignes)]),
                source_url=f"{API}/siret", upstream_id=f"siret:{j.isoformat()}", upstream_modified=dispo,
                subset=f.subset))
            log.info("Sirene flux %s : %d %s", j, len(lignes), f.libelle)
        j += timedelta(days=1)
    return out


def lire(depuis: str | None = None, jusqu_a: str | None = None, root: Path | None = None,
         flux: str = "sirene-flux") -> list[dict]:
    """Établissements archivés des jours ``depuis``..``jusqu_a`` (inclus), la version la plus récente de chacun."""
    base = root or RAW_DIR / FLUX[flux].dossier
    par_siret: dict[str, dict] = {}
    for j in jours_archives(base, flux):
        if (depuis and j < depuis) or (jusqu_a and j > jusqu_a):
            continue
        with gzip.open(base / j / f"{NOM}.gz", "rt", encoding="utf-8") as f:
            for ligne in f:
                e = json.loads(ligne)
                par_siret[e["siret"]] = e
    return list(par_siret.values())
