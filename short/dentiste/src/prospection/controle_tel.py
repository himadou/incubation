"""Contrôle des numéros de téléphone des mouvements (plans/plan-export-terrain.md, lot 3 ; proposition § 3).

**Signale** seulement : un numéro n'est jamais retiré ni corrigé, et la fiabilité du mouvement ne change pas (elle porte
sur le mouvement, pas sur le numéro). Contrôles, dans l'ordre des messages :

1. **format** : valeur du registre que ``phonenumbers`` refuse (le numéro n'est alors pas livré, le message dit pourquoi) ;
2. **indicatif** : les 4 premiers chiffres d'un numéro fixe (01 à 05) comparés aux départements où ce préfixe est
   **mesuré** dans nos propres données, numéros des cabinets dentaires du registre et de l'annuaire santé Ameli (aucune
   table inventée ; la table officielle de l'ARCEP n'a pas été vérifiée, décision D5). Alerte si le préfixe compte au
   moins ``SEUIL_NUMEROS`` numéros et que moins de ``SEUIL_PART`` d'entre eux sont dans le département du cabinet ou un
   département voisin (centres à moins de ``VOISINS_KM``) ; un préfixe dispersé (« 04 87 », VoIP) ne donne aucun avis.
   Seuils : **hypothèses**. La portabilité, la VoIP et les standards de réseaux de centres expliquent beaucoup de cas ;
3. **partagé** : le même numéro sur des cabinets d'autres adresses de la publication courante, sans praticien commun ;
4. **portable** : 06 ou 07 donné comme numéro de cabinet ;
5. **registre / Ameli** : pour un numéro du registre, l'annuaire santé Ameli donne au praticien, à la même adresse, un
   autre numéro et pas celui-là (homonymes exclus).
"""

from __future__ import annotations

import logging
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache

import duckdb

from . import adresses, geo, recoupement
from .enrich.phones import national, normalise
from .ingest import ameli as ameli_ingest

log = logging.getLogger(__name__)

SEUIL_NUMEROS = 30        # hypothèse (D5)
SEUIL_PART = 0.10         # hypothèse (D5) : moins de 10 % des numéros du préfixe près du cabinet
VOISINS_KM = 100          # hypothèse : départements dont les centres sont à moins de 100 km

INDICATIF = "indicatif d'une autre région : peut-être un standard de groupe, à vérifier"
PORTABLE = "numéro de portable : peut-être personnel"
# forme courte, dans l'action, à côté du numéro proposé
COURTS = {INDICATIF: "indicatif d'une autre région, à vérifier", PORTABLE: "portable, peut-être personnel"}


def _chiffres(tel: str | None) -> str:
    return re.sub(r"\D", "", tel or "")


def _cle_adresse(adresse: str | None, code_postal: str | None) -> str:
    return re.sub(r"[^0-9A-Z]", "", (adresse or "").upper()) + "|" + (code_postal or "")


@dataclass
class Controle:
    prefixes: dict[str, Counter]                  # "0442" -> {département : numéros}
    voisins: dict[str, set[str]]                  # département -> lui-même et ses voisins
    numeros: dict[str, list[tuple[str, frozenset]]]   # chiffres -> [(adresse, praticiens)] des cabinets présents
    ameli: dict[tuple[str, str], list[tuple[str, str]]]   # (clé du nom, code postal) -> [(voie, chiffres)]
    homonymes: frozenset = frozenset()

    def indicatif(self, chiffres: str, departement: str | None) -> bool:
        if not re.fullmatch(r"0[1-5]\d{8}", chiffres) or not departement:
            return False
        c = self.prefixes.get(chiffres[:4])
        if not c or sum(c.values()) < SEUIL_NUMEROS:
            return False
        pres = sum(n for d, n in c.items() if d in self.voisins.get(departement, {departement}))
        return pres / sum(c.values()) < SEUIL_PART

    def alertes(self, tel: str | None, s: dict | None, *, brut: str | None = None, nom: str | None = None,
                du_registre: bool = False) -> list[str]:
        """Messages pour le numéro ``tel`` (lisible) du cabinet ``s`` ; ``brut`` : valeur du registre, pour dire
        « format invalide » quand ``tel`` est vide ; ``nom`` et ``du_registre`` : comparaison avec Ameli (5)."""
        if not tel:
            return [f"format invalide ({brut.strip()})"] if brut and brut.strip() else []
        s = s or {}
        chiffres, out = _chiffres(tel), []
        departement = s.get("departement") or geo.departement(s.get("code_commune"), s.get("code_postal"))
        if self.indicatif(chiffres, departement):
            out.append(INDICATIF)
        ici = _cle_adresse(s.get("adresse"), s.get("code_postal"))
        miens = set(s.get("rpps_praticiens") or ())
        autres = {a for a, prat in self.numeros.get(chiffres, ()) if a != ici and not (prat & miens)}
        if autres:
            out.append(f"numéro partagé avec {len(autres)} autre{'s' if len(autres) > 1 else ''} cabinet"
                       f"{'s' if len(autres) > 1 else ''}")
        if chiffres[:2] in ("06", "07"):
            out.append(PORTABLE)
        if du_registre and nom and recoupement.cle_nom(nom) not in self.homonymes:
            ici_ameli = [t for v, t in self.ameli.get((recoupement.cle_nom(nom), s.get("code_postal") or ""), ())
                         if adresses.comparer(v, s.get("code_postal"), s.get("adresse"), s.get("code_postal"))[0]
                         == adresses.CORRECTION]
            if ici_ameli and chiffres not in ici_ameli:
                autre = national(ici_ameli[0]) or ici_ameli[0]
                out.append(f"l'annuaire santé Ameli donne le {autre} ; numéro utilisé : registre")
        return out

    @staticmethod
    def court(alertes: list[str]) -> str | None:
        """Mise en garde à écrire dans l'action à côté du numéro proposé (format invalide : le numéro n'est pas livré)."""
        for a in alertes:
            if a.startswith("numéro partagé"):
                return "numéro partagé avec d'autres cabinets, à vérifier"
            if a.startswith("l'annuaire santé Ameli"):
                return "autre numéro dans l'annuaire santé Ameli"
            if a in COURTS:
                return COURTS[a]
        return None


def _voisins() -> dict[str, set[str]]:
    points: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for code, c in geo.communes().items():
        if (d := geo.departement(code)) and c.get("lat") is not None:
            points[d].append((c["lat"], c["lon"]))
    centres = {d: (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps)) for d, ps in points.items()}
    return {d: {e for e, (la, lo) in centres.items() if geo.haversine_km(c[0], c[1], la, lo) <= VOISINS_KM}
            for d, c in centres.items()}


@lru_cache(maxsize=2)
def _ameli(jour: str | None, _modifie: int) -> tuple[list[tuple[str, str]], dict]:
    """(numéros et codes postaux, numéros par praticien et code postal) du dernier fichier Ameli."""
    if not jour:
        return [], {}
    con = duckdb.connect()
    try:
        t, _ = ameli_ingest.load_ps(con, ameli_ingest.RAW_DIR / "ameli" / jour, table="ps")
        lignes = con.execute(f"SELECT nom, prenom, voie, code_postal, telephone FROM {t} "
                             "WHERE coalesce(telephone, '') <> ''").fetchall()
    finally:
        con.close()
    par_nom: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    numeros = []
    for nom, prenom, voie, cp, tel in lignes:
        e164, valide, _ = normalise(tel)
        if not valide:
            continue
        chiffres = _chiffres(national(tel))
        numeros.append((chiffres, cp or ""))
        par_nom[(recoupement.cle_nom(prenom) + recoupement.cle_nom(nom), cp or "")].append((" ".join((voie or "").split()), chiffres))
    return numeros, dict(par_nom)


def dernier_ameli() -> str | None:
    """Jour du dernier fichier Ameli archivé (remplacé dans les tests : jamais l'archive réelle)."""
    jours = [p.name for p in ameli_ingest.snapshots()]
    return jours[-1] if jours else None


def construire(structures: dict[str, dict]) -> Controle:
    """Contrôle pour les cabinets ``structures`` de la publication courante (``mouvements._structures``) et le dernier
    fichier Ameli archivé."""
    jour = dernier_ameli()
    modifie = (ameli_ingest.RAW_DIR / "ameli" / jour / f"{ameli_ingest.PS}.gz").stat().st_mtime_ns if jour else 0
    try:
        numeros_ameli, par_nom = _ameli(jour, modifie)
    except (FileNotFoundError, KeyError) as exc:          # fichier illisible : pas de contrôle Ameli, jamais d'erreur
        log.warning("Contrôle des numéros sans Ameli : %s", exc)
        numeros_ameli, par_nom = [], {}
    vus: set[tuple[str, str]] = set()
    numeros: dict[str, list[tuple[str, frozenset]]] = defaultdict(list)
    for s in structures.values():
        if not (tel := national(s.get("telephone_rpps"))):
            continue
        chiffres = _chiffres(tel)
        dep = s.get("departement") or geo.departement(s.get("code_commune"), s.get("code_postal"))
        if dep:
            vus.add((chiffres, dep))
        if s.get("statut") in (None, "présente"):
            numeros[chiffres].append((_cle_adresse(s.get("adresse"), s.get("code_postal")),
                                      frozenset(s.get("rpps_praticiens") or ())))
    vus |= {(c, d) for c, cp in numeros_ameli if (d := geo.departement(None, cp))}
    prefixes: dict[str, Counter] = defaultdict(Counter)
    for chiffres, dep in vus:
        prefixes[chiffres[:4]][dep] += 1
    return Controle(dict(prefixes), _voisins(), dict(numeros), par_nom,
                    recoupement.homonymes() if par_nom and recoupement.SECOND_AVIS else frozenset())
