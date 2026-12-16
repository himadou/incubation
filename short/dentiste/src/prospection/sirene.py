"""Répertoire Sirene (Insee) comme confirmation des mouvements (plan d'amélioration v2, suite de C6).

Sirene est tenu par l'Insee à partir des formalités des entreprises : il ne copie pas le RPPS. C'est donc une
**seconde source indépendante**, au contraire d'Ameli. Décision de l'auteur du 15/12/2026 (option A) : un mouvement
« probable » confirmé par Sirene passe en « sûr » (« sûr » = lu tel quel dans le registre, ou confirmé par Sirene).

Pour chaque ligne dont le cabinet a un SIRET (celui du RPPS, sinon celui retrouvé par la correction gratuite,
``telephones.sirets``), l'établissement Sirene donne une date de création, un état (actif, fermé) et une adresse :

- ``cree`` : établissement créé dans l'année qui précède la publication du registre (ou au plus ``APRES_JOURS``
  après) ; pour une installation, une reprise, un passage au statut de titulaire, un deuxième site ou un
  déménagement, **à la même adresse** que le cabinet (``adresses.comparer``) : confirmation ;
- ``ferme`` : établissement fermé ; pour un départ : confirmation ;
- ``actif`` : départ dont l'établissement est encore actif : « à vérifier » (départ douteux, ou Sirene en retard) ;
- ``ancien`` : établissement plus ancien ; information seulement (déménagement : SIRET pas mis à jour, correction
  d'adresse ou déménagement ancien, on ne sait pas).

Jamais de confirmation à partir de « à vérifier » : une adresse douteuse ou une commune inconnue le restent.

**Lecture : cache seulement** (``data/cache/sirene-mouvements/<siret>.json``). ``completer`` (commande
``prospection sirene``, tâche ``sirene`` du worker après chaque reconstruction de l'historique) interroge l'API
Recherche d'entreprises avec le **SIRET seul**, 7 requêtes par seconde au plus.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from datetime import date
from typing import Iterable

from . import DATA_DIR, adresses
from .export import date_courte

log = logging.getLogger(__name__)

API = "https://recherche-entreprises.api.gouv.fr/search"
USER_AGENT = "prospection-archiver/0.1"
PAR_SECONDE = 7
AVANT_JOURS = 365         # hypothèse : création au plus un an avant la publication du registre
APRES_JOURS = 31          # hypothèse : Sirene peut enregistrer la création un peu après le RPPS
CONFIRMABLES = ("nouvelle_adresse", "adresse_occupee", "reprise", "passage_titulaire", "deuxieme_site", "demenage")
DEPARTS = ("avec_successeur", "sans_successeur", "autre_site")


@dataclass(frozen=True)
class Etablissement:
    siret: str
    date_creation: str | None
    etat: str                 # A actif, F fermé
    date_fermeture: str | None
    adresse: str              # voie seule, sans code postal ni commune
    code_postal: str


@dataclass(frozen=True)
class Avis:
    code: str                 # cree, ferme, actif, ancien
    texte: str
    confirme: bool = False    # « probable » -> « sûr »
    doute: bool = False       # -> « à vérifier »


def dossier():
    return DATA_DIR / "cache" / "sirene-mouvements"


def _lire(siret: str) -> dict | None:
    f = dossier() / f"{siret}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def _extraire(reponse: dict, siret: str) -> Etablissement | None:
    for res in reponse.get("results") or []:
        for e in res.get("matching_etablissements") or []:
            if e.get("siret") == siret:
                cp = e.get("code_postal") or ""
                voie = (e.get("adresse") or "").split(f" {cp} ")[0] if cp else e.get("adresse") or ""
                return Etablissement(siret, e.get("date_creation"), e.get("etat_administratif") or "",
                                     e.get("date_fermeture"), voie.strip(), cp)
    return None


def etablissement(siret: str) -> Etablissement | None:
    """L'établissement en cache ; None s'il n'a pas été cherché ou n'a pas été trouvé."""
    r = _lire(siret)
    return _extraire(r, siret) if r else None


def avis(e: Etablissement | None, sous_type: str, jour: str, adresse: str | None, code_postal: str | None) -> Avis | None:
    if e is None:
        return None
    if e.etat == "F":
        quand = f" le {date_courte(e.date_fermeture)}" if e.date_fermeture else ""
        return Avis("ferme", f"établissement fermé{quand}", confirme=sous_type in DEPARTS)
    if sous_type in DEPARTS:
        return Avis("actif", "établissement encore actif", doute=True)
    if not e.date_creation:
        return None
    ecart = (date.fromisoformat(jour) - date.fromisoformat(e.date_creation)).days
    texte = f"établissement créé le {date_courte(e.date_creation)}"
    if -APRES_JOURS <= ecart <= AVANT_JOURS:
        meme = adresses.comparer(e.adresse, e.code_postal, adresse, code_postal)[0] == adresses.CORRECTION
        return Avis("cree", texte + ("" if meme else ", à une autre adresse"),
                    confirme=sous_type in CONFIRMABLES and meme)
    return Avis("ancien", texte)


# Déménagement douteux (même rue, autre numéro ; autre type de voie) : l'établissement Sirene du nouveau cabinet,
# actif, à la nouvelle adresse, tranche (décision de l'auteur, 16/12/2026, sur 4 groupes vérifiés : **hypothèses**).
CORRECTION_AU_MOINS_JOURS = 730          # créé plus de 2 ans avant le registre : l'adresse était déjà celle-là
DEMENAGEMENT_AU_PLUS_JOURS = 548         # créé moins de 18 mois avant : vrai déménagement
REGLE_CORRECTION = "sirene_adresse_ancienne"
REGLE_DEMENAGEMENT = "sirene_adresse_recente"


def arbitrer(e: Etablissement | None, jour: str, adresse: str | None, code_postal: str | None) -> str | None:
    """``REGLE_CORRECTION``, ``REGLE_DEMENAGEMENT`` ou None (rien à dire, la règle d'adresse reste)."""
    if e is None or e.etat != "A" or not e.date_creation:
        return None
    if adresses.comparer(e.adresse, e.code_postal, adresse, code_postal)[0] != adresses.CORRECTION:
        return None
    ecart = (date.fromisoformat(jour) - date.fromisoformat(e.date_creation)).days
    if ecart > CORRECTION_AU_MOINS_JOURS:
        return REGLE_CORRECTION
    if -APRES_JOURS <= ecart <= DEMENAGEMENT_AU_PLUS_JOURS:
        return REGLE_DEMENAGEMENT
    return None


def effet(av: Avis | None, fiabilite: str) -> str:
    """Fiabilité après l'avis : « probable » confirmé -> « sûr » ; départ encore actif -> « à vérifier »."""
    if av is None:
        return fiabilite
    if av.doute:
        return "a_verifier"
    if av.confirme and fiabilite == "probable":
        return "sur"
    return fiabilite


def completer(sirets: Iterable[str]) -> dict[str, int]:
    """Cherche les SIRET absents du cache ; renvoie {demandes, deja, trouves, introuvables}."""
    import httpx

    voulus, deja = [], 0
    for s in dict.fromkeys(x for x in sirets if x and len(x) == 14 and x.isdigit()):
        if (dossier() / f"{s}.json").exists():
            deja += 1
        else:
            voulus.append(s)
    n = {"demandes": len(voulus), "deja": deja, "trouves": 0, "introuvables": 0}
    if not voulus:
        return n
    dossier().mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=20, headers={"User-Agent": USER_AGENT}) as client:
        for s in voulus:
            debut = time.monotonic()
            r = client.get(API, params={"q": s})
            r.raise_for_status()
            tmp = dossier() / f"{s}.tmp"
            tmp.write_text(r.text, encoding="utf-8")
            tmp.replace(dossier() / f"{s}.json")
            n["trouves" if _extraire(r.json(), s) else "introuvables"] += 1
            time.sleep(max(0.0, 1 / PAR_SECONDE - (time.monotonic() - debut)))
    return n
