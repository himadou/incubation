"""Laboratoires de prothèse dentaire tirés de Sirene, pour la page « Recrutement » (brief
``plans/brief-recrutement-labos.md``, étape 2 : import local).

Source : API Recherche d'entreprises (Insee et RNE, Licence Ouverte 2.0), 7 requêtes/s par IP, 25
résultats par page, 10 000 résultats au plus par requête. Les données sont importées dans la base
locale (``store``, migration 2) ; la page ne fait aucun appel en direct.

Constats du 29/11/2026 (premiers appels réels) qui fixent l'algorithme :

- le filtre ``activite_principale=32.50Y`` (NAF 2025) est **refusé** (HTTP 400 : seule la NAF rév. 2 est
  acceptée). La recherche se fait en 32.50A ; ``activite_principale_naf25`` est seulement lu dans la réponse.
  Chaque import refait la vérification et la journalise ;
- ``matching_etablissements`` n'est rempli que si la requête porte un filtre d'établissement (département)
  ou un texte : une requête par SIREN ou sans filtre géographique le renvoie **vide**. Interrogé par
  département, il ne contient que les établissements **de ce département** ;
- le filtre ``departement`` retient aussi une entreprise dont l'établissement du département est **fermé**
  (11 des 66 réponses NAF de la Côte-d'Or) : seule une entreprise qui a un établissement **actif** dans la
  zone interrogée est gardée ;
- le siège (``siege``) est toujours dans la réponse : il est enregistré même hors de la zone demandée ;
- pour un import par départements, un labo dont des établissements ouverts manquent est complété par une
  requête sur son nom, sans filtre géographique, en gardant la réponse de même SIREN. Un import de toute la
  France (tous les départements) n'en a pas besoin.

Sélection : union par SIREN de la convention collective IDCC 0993 (prothésistes dentaires : labo
**certain**) et du code NAF 32.50A (matériel médico-chirurgical et dentaire, qui couvre aussi l'orthopédie
et la podologie : labo **probable** si le nom le dit, sinon **à revoir**). Les groupes industriels sont
marqués et écartés par défaut.

Conformité (brief §8) : aucun nom de dirigeant n'est stocké (la clé ``dirigeants`` est retirée du JSON
brut ; seuls ``a_holding`` et ``siren_holding`` en sont tirés, d'après les dirigeants personnes morales) ;
``opposition_diffusion_commerciale`` est gardé comme drapeau pour ne jamais réintroduire l'entreprise.
"""

from __future__ import annotations

import json
import logging
import math
import re
import sqlite3
import tomllib
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import DATA_DIR, categories, geo, store
from .enrich.siret import Client, _plain

log = logging.getLogger(__name__)

SOURCE = "sirene"
SOURCE_LIBELLE = "Sirene (Insee), API Recherche d'entreprises – Licence Ouverte 2.0"
IDCC_PROTHESISTES = "0993"
NAF = "32.50A"
NAF25 = "32.50Y"
PAR_PAGE = 25
LIMITE_ETABLISSEMENTS = 100
MAX_PAGES = 10_000 // PAR_PAGE
CACHE_DIR = DATA_DIR / "cache" / "recherche-entreprises-labos"
LABELS = Path(__file__).parent / "labels"

# hypothèse : au-delà, une entreprise non certaine (pas d'IDCC 0993) au nom non dentaire est un groupe
SEUIL_GROUPE = 5

# Requêtes par département : (motif « trouvé par », filtre)
FILTRES: list[tuple[str, dict[str, str]]] = [
    ("idcc", {"id_convention_collective": IDCC_PROTHESISTES}),
    ("naf", {"activite_principale": NAF}),
]

# Classement par le nom (``_plain`` : majuscules sans accents). Un nom dentaire suffit ; « prothèse » ou
# « labo » seul ne suffit que sans mot d'un autre métier du code 32.50A.
NOM_DENTAIRE = re.compile(r"DENTAIRE|DENTAL|DENTIS|ODONTO|\bDENT|SMILE|SOURIRE|CERAM|ZIRCON")
NOM_GENERIQUE = re.compile(r"PROTHES|\bLABO")
NOM_AUTRE_METIER = re.compile(r"ORTHOP|ORTHES|PODO|\bPIED|CHAUSS|SEMELLE|AUDIO|AUDITI|OPTIQ|OCULA|CAPILL|"
                              r"MAMMAIRE|VETERIN|ORTHOPROTH")


@lru_cache(maxsize=None)
def libelles(nom: str) -> dict[str, str]:
    """Nomenclatures de l'API (dépôt annuaire-entreprises-data-gouv-fr/search-api, licence MIT) :
    ``tranches-effectifs`` (codes Insee, vérifiés le 29/11/2026) et ``natures-juridiques``."""
    return json.loads((LABELS / f"{nom}.json").read_text(encoding="utf-8"))


def departements_france() -> list[str]:
    """Départements acceptés par l'API (métropole, Corse, DROM ; pas Saint-Pierre-et-Miquelon)."""
    return [d for d in geo.DEPARTEMENTS_LOCATIF if d != "975"]


# --- lecture d'une réponse ---------------------------------------------------------------------------------

def _bool(x: Any) -> int:
    return 1 if x is True or str(x).lower() in ("true", "1", "o", "oui") else 0


def _float(x: Any) -> float | None:
    try:
        return float(x) if x not in (None, "") else None
    except (TypeError, ValueError):
        return None


def nom_commercial(r: dict) -> str | None:
    siege = r.get("siege") or {}
    enseignes = siege.get("liste_enseignes") or []
    return siege.get("nom_commercial") or (enseignes[0] if enseignes else None)


def idcc_entreprise(r: dict, etabs: list[dict]) -> list[str]:
    out = set((r.get("complements") or {}).get("liste_idcc") or [])
    for e in [r.get("siege") or {}, *etabs]:
        out.update(e.get("liste_idcc") or [])
    return sorted(out)


def classer(r: dict, idcc: list[str]) -> tuple[bool, bool, bool]:
    """(certain, probable, groupe). Certain : IDCC 0993. Probable : NAF 32.50A et nom dentaire, ou
    « prothèse »/« labo » sans autre métier. Groupe : ni certain ni nom dentaire, et ETI/GE ou au moins
    ``SEUIL_GROUPE`` établissements ouverts."""
    siege = r.get("siege") or {}
    texte = _plain(" ".join(x for x in [r.get("nom_complet"), r.get("nom_raison_sociale"), r.get("sigle"),
                                        siege.get("nom_commercial"), *(siege.get("liste_enseignes") or [])] if x))
    certain = IDCC_PROTHESISTES in idcc
    dentaire = bool(NOM_DENTAIRE.search(texte))
    probable = (not certain and r.get("activite_principale") == NAF
                and (dentaire or (bool(NOM_GENERIQUE.search(texte)) and not NOM_AUTRE_METIER.search(texte))))
    grand = (r.get("categorie_entreprise") in ("ETI", "GE")
             or (r.get("nombre_etablissements_ouverts") or 0) >= SEUIL_GROUPE)
    return certain, probable, (not certain and not dentaire and grand)


def holding(r: dict) -> tuple[int, str | None]:
    """Un dirigeant personne morale autre qu'un commissaire aux comptes = une holding. Seul son SIREN est
    gardé ; les dirigeants personnes physiques ne sont jamais lus."""
    for d in r.get("dirigeants") or []:
        if d.get("type_dirigeant") != "personne morale":
            continue
        if "commissaire" in (d.get("qualite") or "").lower():
            continue
        return 1, d.get("siren") or None
    return 0, None


def finances(r: dict) -> tuple[float | None, str | None, float | None]:
    f = r.get("finances") or {}
    if not f:
        return None, None, None
    annee = max(f)
    return _float(f[annee].get("ca")), annee, _float(f[annee].get("resultat_net"))


def sans_dirigeants(r: dict) -> dict:
    """La réponse telle quelle, moins ``dirigeants`` et ``matching_etablissements`` (stockés à part)."""
    return {k: v for k, v in r.items() if k not in ("dirigeants", "matching_etablissements")}


def ligne_labo(r: dict, etabs: list[dict], trouve_par: set[str]) -> dict:
    c = r.get("complements") or {}
    idcc = idcc_entreprise(r, etabs)
    certain, probable, groupe = classer(r, idcc)
    a_holding, siren_holding = holding(r)
    ca, ca_annee, rn = finances(r)
    return {
        "siren": r["siren"], "nom": r.get("nom_complet") or r.get("nom_raison_sociale") or r["siren"],
        "nom_commercial": nom_commercial(r), "sigle": r.get("sigle"),
        "naf": r.get("activite_principale"), "naf25": r.get("activite_principale_naf25"),
        "nature_juridique": r.get("nature_juridique"), "categorie_entreprise": r.get("categorie_entreprise"),
        "annee_categorie_entreprise": r.get("annee_categorie_entreprise"),
        "tranche_effectif": r.get("tranche_effectif_salarie"),
        "annee_tranche_effectif": r.get("annee_tranche_effectif_salarie"),
        "date_creation": r.get("date_creation"), "etat_administratif": r.get("etat_administratif"),
        "date_fermeture": r.get("date_fermeture"),
        "nb_etablissements": r.get("nombre_etablissements"),
        "nb_etablissements_ouverts": r.get("nombre_etablissements_ouverts"),
        "idcc": json.dumps(idcc), "trouve_par": json.dumps(sorted(trouve_par)),
        "est_labo_certain": int(certain), "est_labo_probable": int(probable), "est_groupe": int(groupe),
        "est_ess": _bool(c.get("est_ess")), "est_entrepreneur_individuel": _bool(c.get("est_entrepreneur_individuel")),
        "est_organisme_formation": _bool(c.get("est_organisme_formation")), "est_qualiopi": _bool(c.get("est_qualiopi")),
        "ca_dernier": ca, "ca_annee": ca_annee, "resultat_net_dernier": rn,
        "a_holding": a_holding, "siren_holding": siren_holding,
        "opposition_diffusion_commerciale": _bool(r.get("opposition_diffusion_commerciale")),
        "statut_diffusion": r.get("statut_diffusion"), "date_mise_a_jour_insee": r.get("date_mise_a_jour_insee"),
        "raw_json": json.dumps(sans_dirigeants(r), ensure_ascii=False, sort_keys=True),
    }


class Placement:
    """Coordonnées d'un établissement : celles de Sirene, sinon le centroïde de la commune, sinon celui du
    code postal (aucun géocodage d'adresse : décision du 29/11/2026)."""

    def __init__(self, communes: dict[str, dict] | None = None):
        self._communes = communes
        self._cp: dict[str, tuple[float, float]] | None = None

    @property
    def communes(self) -> dict[str, dict]:
        if self._communes is None:
            try:
                self._communes = geo.communes()
            except Exception as exc:          # hors ligne et référentiel absent : coordonnées Sirene seules
                log.warning("Référentiel des communes indisponible (%s) : pas de centroïde de repli", exc)
                self._communes = {}
        return self._communes

    def code_postal(self, cp: str) -> tuple[float, float] | None:
        if self._cp is None:
            acc: dict[str, list[tuple[float, float]]] = {}
            for code, c in self.communes.items():
                if re.match(geo.ARRONDISSEMENTS, code):
                    continue
                for p in c.get("codes_postaux") or []:
                    acc.setdefault(p, []).append((c["lat"], c["lon"]))
            self._cp = {p: (sum(x for x, _ in v) / len(v), sum(y for _, y in v) / len(v)) for p, v in acc.items()}
        return self._cp.get(cp)

    def __call__(self, e: dict) -> tuple[float | None, float | None, str | None]:
        lat, lon = _float(e.get("latitude")), _float(e.get("longitude"))
        if lat is not None and lon is not None:
            return lat, lon, "sirene"
        c = self.communes.get(e.get("commune") or "")
        if c:
            return c["lat"], c["lon"], "commune"
        p = self.code_postal(e.get("code_postal") or "")
        if p:
            return p[0], p[1], "code postal"
        return None, None, None


@lru_cache(maxsize=1)
def placement_defaut() -> Placement:
    """Placement partagé par les requêtes de l'API (référentiel des communes lu une fois)."""
    return Placement()


def ligne_etablissement(siren: str, e: dict, placer: Placement) -> dict:
    lat, lon, niveau = placer(e)
    return {
        "siret": e["siret"], "siren": siren, "est_siege": _bool(e.get("est_siege")),
        "adresse": e.get("adresse"), "code_postal": e.get("code_postal"), "code_commune": e.get("commune"),
        "commune": e.get("libelle_commune"),
        "departement": geo.departement(e.get("commune"), e.get("code_postal")),
        "latitude": lat, "longitude": lon, "geocode_niveau": niveau,
        "etat_administratif": e.get("etat_administratif"), "date_creation": e.get("date_creation"),
        "date_debut_activite": e.get("date_debut_activite"), "tranche_effectif": e.get("tranche_effectif_salarie"),
        "annee_tranche_effectif": e.get("annee_tranche_effectif_salarie"),
        "caractere_employeur": e.get("caractere_employeur"), "nom_commercial": e.get("nom_commercial"),
        "enseignes": json.dumps(e.get("liste_enseignes") or [], ensure_ascii=False),
        "idcc": json.dumps(e.get("liste_idcc") or []), "naf": e.get("activite_principale"),
        "statut_diffusion_etablissement": e.get("statut_diffusion_etablissement"),
    }


# --- collecte -----------------------------------------------------------------------------------------------

class Collecte:
    """Entreprises vues pendant un import, fusionnées par SIREN, avec leurs établissements actifs."""

    def __init__(self):
        self.entreprises: dict[str, dict] = {}
        self.etablissements: dict[str, dict[str, dict]] = {}
        self.trouve_par: dict[str, set[str]] = {}

    def ajouter(self, r: dict, motif: str, *, zone: str | None = None) -> None:
        """``zone`` : département interrogé ; l'entreprise n'est gardée que si un de ses établissements actifs
        y est (le filtre de l'API retient aussi les établissements fermés)."""
        siren = r["siren"]
        actifs = [e for e in r.get("matching_etablissements") or [] if e.get("etat_administratif") == "A"]
        if (zone is not None and siren not in self.entreprises
                and not any(geo.departement(e.get("commune"), e.get("code_postal")) == zone for e in actifs)):
            return
        self.entreprises[siren] = r
        self.trouve_par.setdefault(siren, set()).add(motif)
        etabs = self.etablissements.setdefault(siren, {})
        for e in [r.get("siege") or {}, *(r.get("matching_etablissements") or [])]:
            if e.get("siret") and e.get("etat_administratif") == "A":
                etabs[e["siret"]] = {**etabs.get(e["siret"], {}), **e}

    def manquants(self, siren: str) -> int:
        r = self.entreprises[siren]
        return max((r.get("nombre_etablissements_ouverts") or 0) - len(self.etablissements[siren]), 0)


def paginer(client: Client, params: dict, progres: Callable[[str], None] = lambda _: None) -> list[dict]:
    """Tous les résultats d'une requête (pages de 25, 10 000 au plus)."""
    out, page = [], 1
    while page <= MAX_PAGES:
        data = client.search({**params, "page": page, "per_page": PAR_PAGE})
        if data is None:
            raise RuntimeError(f"API Recherche d'entreprises : pas de réponse pour {params}")
        if data.get("erreur"):
            raise RuntimeError(f"API Recherche d'entreprises : requête refusée ({params}) : {data['erreur'][:200]}")
        out += data.get("results") or []
        total_pages = data.get("total_pages") or 1
        if page >= total_pages:
            break
        page += 1
    return out


def verifier_naf25(client: Client) -> str:
    """Le filtre NAF 2025 est-il accepté ? (refusé le 29/11/2026)"""
    data = client.search({"activite_principale": NAF25, "etat_administratif": "A", "per_page": 1})
    if data is None:
        return "non vérifié (pas de réponse)"
    if data.get("erreur"):
        return f"refusé par l'API : recherche en {NAF} (NAF rév. 2) seulement"
    return f"accepté : {data.get('total_results')} résultats en {NAF25} (à comparer avec {NAF})"


def completer(client: Client, collecte: Collecte, siren: str) -> bool:
    """Établissements hors de la zone interrogée : requête sur le nom, sans filtre géographique, réponse de même
    SIREN gardée. True si l'entreprise est complète après coup."""
    r = collecte.entreprises[siren]
    nom = r.get("nom_complet") or r.get("nom_raison_sociale")
    if not nom or len(_plain(nom)) < 3:
        return False
    for motif, filtre in FILTRES:
        if motif not in collecte.trouve_par[siren]:
            continue
        data = client.search({"q": nom, **filtre, "etat_administratif": "A", "per_page": PAR_PAGE,
                              "limite_matching_etablissements": LIMITE_ETABLISSEMENTS})
        for x in (data or {}).get("results") or []:
            if x.get("siren") == siren:
                collecte.ajouter({**x, "siege": x.get("siege") or r.get("siege")}, motif)
        if not collecte.manquants(siren):
            return True
    return not collecte.manquants(siren)


def collecter(client: Client, departements: list[str], *, completer_hors_zone: bool = True,
              progres: Callable[[str], None] = lambda _: None) -> tuple[Collecte, dict[str, bool]]:
    """Interroge chaque département avec chaque filtre. ``complets`` : SIREN -> tous ses établissements
    ouverts sont connus (False : il en manque, même après la requête sur le nom)."""
    collecte = Collecte()
    for i, d in enumerate(departements, 1):
        for motif, filtre in FILTRES:
            params = {**filtre, "departement": d, "etat_administratif": "A",
                      "limite_matching_etablissements": LIMITE_ETABLISSEMENTS}
            for r in paginer(client, params):
                collecte.ajouter(r, motif, zone=d)
        progres(f"département {d} ({i}/{len(departements)}) : {len(collecte.entreprises)} entreprises")
    complets = {}
    for siren in collecte.entreprises:
        if not collecte.manquants(siren):
            complets[siren] = True
        elif completer_hors_zone and not classer(collecte.entreprises[siren],
                                                 idcc_entreprise(collecte.entreprises[siren], []))[2]:
            complets[siren] = completer(client, collecte, siren)
        else:                                  # groupes : inutile de chercher leurs dizaines de sites
            complets[siren] = False
    return collecte, complets


# --- écriture --------------------------------------------------------------------------------------------

COLONNES_LABO = ["siren", "nom", "nom_commercial", "sigle", "naf", "naf25", "nature_juridique", "categorie_entreprise",
                 "annee_categorie_entreprise", "tranche_effectif", "annee_tranche_effectif", "date_creation",
                 "etat_administratif", "date_fermeture", "nb_etablissements", "nb_etablissements_ouverts", "idcc",
                 "trouve_par", "est_labo_certain", "est_labo_probable", "est_groupe", "est_ess",
                 "est_entrepreneur_individuel", "est_organisme_formation", "est_qualiopi", "ca_dernier", "ca_annee",
                 "resultat_net_dernier", "a_holding", "siren_holding", "opposition_diffusion_commerciale",
                 "statut_diffusion", "date_mise_a_jour_insee", "raw_json"]
SUIVIS = ["tranche_effectif", "annee_tranche_effectif", "etat_administratif", "nb_etablissements_ouverts",
          "nature_juridique", "categorie_entreprise"]
CHANGEMENTS = {"tranche": "tranche_effectif", "forme": "nature_juridique",
               "etablissements": "nb_etablissements_ouverts", "opposition": "opposition_diffusion_commerciale"}


def _upsert(con: sqlite3.Connection, table: str, cle: str, ligne: dict) -> None:
    cols = list(ligne)
    sets = ", ".join(f"{c} = excluded.{c}" for c in cols if c != cle and c != "premier_import")
    con.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) "
                f"ON CONFLICT ({cle}) DO UPDATE SET {sets}", list(ligne.values()))


def enregistrer(con: sqlite3.Connection, collecte: Collecte, complets: dict[str, bool], *, departements: list[str],
                france: bool, import_id: int, placer: Placement) -> dict[str, int]:
    """Écrit la collecte (idempotent) et journalise les changements. Renvoie les comptes de changements."""
    now = store.maintenant()
    comptes = {"nouveau": 0, "absent": 0, **{k: 0 for k in CHANGEMENTS}}
    changements: list[tuple] = []
    with store.transaction(con):
        avant = {r["siren"]: dict(r) for r in con.execute(
            f"SELECT siren, present, {', '.join(CHANGEMENTS.values())} FROM labo")}
        for siren, r in collecte.entreprises.items():
            etabs = list(collecte.etablissements[siren].values())
            ligne = ligne_labo(r, etabs, collecte.trouve_par[siren])
            ligne.update(etablissements_complets=int(complets.get(siren, True)), present=1, source=SOURCE,
                         premier_import=now, fetched_at=now)
            a = avant.get(siren)
            if a is None:
                changements.append((import_id, siren, "nouveau", None, ligne["nom"]))
            else:
                for type_, col in CHANGEMENTS.items():
                    if a[col] is not None and str(a[col]) != str(ligne[col]):
                        changements.append((import_id, siren, type_, str(a[col]), str(ligne[col])))
                if not a["present"]:
                    changements.append((import_id, siren, "nouveau", "absent", "de retour"))
            _upsert(con, "labo", "siren", ligne)
            vus = set()
            for e in etabs:
                _upsert(con, "labo_etablissement", "siret",
                        {**ligne_etablissement(siren, e, placer), "present": 1, "fetched_at": now})
                vus.add(e["siret"])
            # établissements de la zone interrogée qui n'ont plus été vus : fermés ou partis
            dans_zone = "" if france else f" AND departement IN ({', '.join('?' * len(departements))})"
            params = [siren, *([] if france else departements)]
            for (siret,) in con.execute(f"SELECT siret FROM labo_etablissement WHERE siren = ? AND present = 1"
                                        f"{dans_zone}", params).fetchall():
                if siret not in vus:
                    con.execute("UPDATE labo_etablissement SET present = 0 WHERE siret = ?", (siret,))
            con.execute(f"INSERT OR REPLACE INTO labo_historique (siren, import_id, fetched_at, {', '.join(SUIVIS)}) "
                        f"VALUES (?, ?, ?, {', '.join('?' * len(SUIVIS))})",
                        (siren, import_id, now, *[ligne[c] for c in SUIVIS]))
        # labos de la zone absents de cet import : cessés, plus diffusibles, ou sortis des critères
        if france:
            anciens = con.execute("SELECT siren FROM labo WHERE present = 1").fetchall()
        else:
            anciens = con.execute(
                f"SELECT DISTINCT l.siren FROM labo l JOIN labo_etablissement e USING (siren) WHERE l.present = 1 "
                f"AND e.departement IN ({', '.join('?' * len(departements))})", departements).fetchall()
        for (siren,) in anciens:
            if siren not in collecte.entreprises:
                con.execute("UPDATE labo SET present = 0 WHERE siren = ?", (siren,))
                changements.append((import_id, siren, "absent", None, None))
        con.executemany("INSERT INTO labo_changement (import_id, siren, type, avant, apres) VALUES (?, ?, ?, ?, ?)",
                        changements)
    for c in changements:
        comptes[c[2]] = comptes.get(c[2], 0) + 1
    return comptes


def importer(con: sqlite3.Connection, *, departements: list[str] | None = None, client: Client | None = None,
             placer: Placement | None = None, aujourd_hui: date | None = None,
             progres: Callable[[str], None] = lambda _: None) -> dict:
    """Importe les labos des ``departements`` (None : toute la France). Relancer le même jour réutilise les
    réponses en cache (``CACHE_DIR/<date>``) ; un autre jour interroge de nouveau l'API."""
    france = departements is None
    depts = departements_france() if france else [d.strip().upper() for d in departements]
    jour = (aujourd_hui or date.today()).isoformat()
    client = client or Client(cache_dir=CACHE_DIR / jour)
    placer = placer or Placement()
    cur = con.execute("INSERT INTO labo_import (debut, perimetre) VALUES (?, ?)",
                      (store.maintenant(), json.dumps("france" if france else depts)))
    import_id = cur.lastrowid
    appels_avant = client.calls
    verifications = {"naf25": verifier_naf25(client)}
    log.info("Filtre NAF 2025 (%s) : %s", NAF25, verifications["naf25"])
    collecte, complets = collecter(client, depts, completer_hors_zone=not france, progres=progres)
    comptes = enregistrer(con, collecte, complets, departements=depts, france=france, import_id=import_id,
                          placer=placer)
    incomplets = sorted(s for s, ok in complets.items() if not ok)
    verifications["etablissements_hors_zone"] = (
        "sans objet (toute la France)" if france else
        f"{len(incomplets)} entreprise(s) sur {len(collecte.entreprises)} dont des établissements ouverts restent "
        f"inconnus après la requête sur le nom (groupes compris, non complétés)")
    bilan = {"import_id": import_id, "entreprises": len(collecte.entreprises), "changements": comptes,
             "incompletes": len(incomplets), **stats(con, departements=None if france else depts)}
    con.execute("UPDATE labo_import SET fin = ?, requetes = ?, bilan = ?, verifications = ? WHERE id = ?",
                (store.maintenant(), client.calls - appels_avant, json.dumps(bilan, ensure_ascii=False),
                 json.dumps(verifications, ensure_ascii=False), import_id))
    bilan["verifications"] = verifications
    bilan["requetes"] = client.calls - appels_avant
    return bilan


# --- statistiques ----------------------------------------------------------------------------------------

def stats(con: sqlite3.Connection, *, departements: list[str] | None = None) -> dict:
    """Comptes des labos présents (zone : au moins un établissement présent dans ``departements``)."""
    where, params = "l.present = 1", []
    if departements:
        where += (f" AND EXISTS (SELECT 1 FROM labo_etablissement e WHERE e.siren = l.siren AND e.present = 1 "
                  f"AND e.departement IN ({', '.join('?' * len(departements))}))")
        params = list(departements)

    def un(sql: str) -> int:
        return con.execute(f"SELECT count(*) FROM labo l WHERE {where} AND ({sql})", params).fetchone()[0]

    tranches = dict(con.execute(f"SELECT coalesce(tranche_effectif, '?'), count(*) FROM labo l WHERE {where} "
                                f"AND est_labo_certain GROUP BY 1 ORDER BY 1", params).fetchall())
    etabs = con.execute(
        f"SELECT count(*), sum(geocode_niveau = 'sirene'), sum(geocode_niveau IS NULL) FROM labo_etablissement e "
        f"JOIN labo l USING (siren) WHERE e.present = 1 AND {where}", params).fetchone()
    return {
        "labos": un("1"), "certains": un("est_labo_certain"), "probables": un("est_labo_probable"),
        "a_revoir": un("NOT est_labo_certain AND NOT est_labo_probable AND NOT est_groupe"),
        "groupes": un("est_groupe"), "opposition": un("opposition_diffusion_commerciale"),
        "coeur_de_cible": un("est_labo_certain AND tranche_effectif IN ('02', '03') "
                             "AND NOT opposition_diffusion_commerciale"),
        "crees_depuis_2022": un("est_labo_certain AND date_creation >= '2022-01-01'"),
        "tranches_certains": tranches,
        "etablissements": etabs[0] or 0, "coordonnees_sirene": etabs[1] or 0, "sans_coordonnees": etabs[2] or 0,
    }


def dernier_import(con: sqlite3.Connection) -> dict | None:
    r = con.execute("SELECT * FROM labo_import WHERE fin IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    if not r:
        return None
    d = dict(r)
    for k in ("perimetre", "bilan", "verifications"):
        d[k] = json.loads(d[k]) if d[k] else None
    return d


# --- recherche : filtres, rayon, score, facettes (étape 3) ----------------------------------------------
#
# Tout se calcule en Python sur les labos présents (quelques milliers pour la France) : distances à vol
# d'oiseau (haversine, après une boîte englobante), facettes disjonctives (chaque compteur applique tous les
# filtres sauf celui de sa facette). Les entreprises opposées à la diffusion commerciale ne sortent jamais :
# seul leur nombre, sous les mêmes filtres, est rendu.

SCORE = Path(__file__).parent / "labos_score.toml"
RAYON_DEFAUT, RAYON_MIN, RAYON_MAX = 40, 1, 100

UNIVERS = {"certain": "Labo certain (IDCC 0993)", "probable": "Labo probable (NAF 32.50A et nom)",
           "a_revoir": "À revoir (NAF 32.50A seul)"}
RESEAU = {"independant": "Indépendant (1 établissement ouvert)", "multi_sites": "Plusieurs établissements ouverts"}
TYPES_SIGNAL = {"site_web": "Site web", "cfao_visible": "CFAO visible", "offre_essai": "Offre d'essai",
                "recrutement_commercial": "Recrutement commercial", "annonce_cession": "Annonce de cession",
                "presence_protesia": "Présent sur Protesia", "autre": "Autre"}
TAILLES = {"solo": ("Solo (0 à 2 salariés)", ["NN", "00", "01"]), "petit": ("Petit (3 à 9)", ["02", "03"]),
           "moyen": ("Moyen (10 à 49)", ["11", "12"]),
           "grand": ("Grand (50 et plus)", ["21", "22", "31", "32", "41", "42", "51", "52", "53"])}
PREREGLAGES = [
    {"id": "coeur_de_cible", "libelle": "Cœur de cible", "description": "3 à 9 salariés, société, indépendant",
     "filtres": {"tranche": ["02", "03"], "entrepreneur_individuel": False, "reseau": "independant"}},
    {"id": "recent", "libelle": "Labo récent", "description": "créé il y a moins de 5 ans",
     "filtres": {"cree_depuis_ans": 5}},
    {"id": "reseau", "libelle": "Réseau ou groupe", "description": "plusieurs établissements ouverts",
     "filtres": {"reseau": "multi_sites"}},
    {"id": "solo", "libelle": "Solo ou très petit", "description": "0 à 2 salariés ou non employeur",
     "filtres": {"tranche": ["NN", "00", "01"]}},
    {"id": "cooperative", "libelle": "Coopérative ou groupement", "description": "coopérative ou GIE",
     "filtres": {"cooperative_gie": True}},
]
TRIS = ("score", "distance", "zone_active", "nom", "effectif", "date_creation")
# Zone active (brief §5, mode inverse) : installations, reprises et nouveaux lieux autour du labo, d'après les
# catégories pour un labo (``categories.py`` ; 01/12/2026 : plus les types techniques, dont les successions,
# presque toutes administratives)
TYPES_ZONE_ACTIVE = {c: categories.PAR_CODE[c].libelle for c in ("installation", "reprise", "nouveau_lieu")}
PERIODE_DEFAUT, PERIODE_MIN, PERIODE_MAX = 365, 7, 3650
CELLULE_DEG = 0.5                  # grille des événements (pré-filtre avant haversine)
TENDANCES = {"hausse": "Effectif en hausse", "baisse": "Effectif en baisse", "stable": "Effectif stable",
             "inconnue": "Un seul import (pas de tendance)"}
STATUTS = {"nouveau": "Jamais contacté", "prospect": "Dans Prospects", "conversation": "Conversation commencée",
           "refus": "A refusé d'être recontacté"}


@lru_cache(maxsize=1)
def bareme() -> dict:
    return tomllib.loads(SCORE.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def natures_cooperative() -> frozenset[str]:
    """Formes juridiques coopératives et groupements (GIE, GEIE), d'après les libellés officiels."""
    return frozenset(c for c, lib in libelles("natures-juridiques").items()
                     if "coopérative" in lib.lower() or c in ("6210", "6220"))


# Libellés courts des formes juridiques les plus courantes (tableau) ; sinon le libellé officiel avant « ( » ou « , ».
NATURES_COURTES = {"1000": "Entrepreneur individuel", "5499": "SARL", "5498": "EURL", "5710": "SAS", "5720": "SASU",
                   "5453": "SARL coopérative artisanale", "5485": "SELARL", "5785": "SELAS", "5599": "SA",
                   "6220": "GIE", "6210": "GEIE", "5202": "SNC"}


def nature_courte(code: str | None) -> str | None:
    if not code:
        return None
    if code in NATURES_COURTES:
        return NATURES_COURTES[code]
    lib = libelles("natures-juridiques").get(code)
    return re.split(r"[(,]", lib)[0].strip() if lib else code


def rang_tranche(code: str | None) -> int:
    ordre = list(libelles("tranches-effectifs"))
    return ordre.index(code) if code in ordre else -1


class Recherche(BaseModel):
    """Filtres de la page « Recrutement » (brief §6), point de référence et rayon (§5), tri et pagination.
    Valeurs par défaut sûres : labos certains ou probables, groupes exclus ; les entreprises opposées à la
    diffusion commerciale sont toujours exclues."""
    model_config = ConfigDict(extra="forbid")

    univers: list[Literal["certain", "probable", "a_revoir"]] = Field(["certain", "probable"])
    inclure_groupes: bool = False
    tranche: list[str] = Field([], description="codes Insee de tranche d'effectif (02, 03…)")
    cree_depuis_ans: int | None = Field(None, ge=0, le=200, description="créé il y a moins de N ans")
    cree_avant: date | None = None
    debut_activite_depuis: date | None = Field(None, description="un établissement a débuté son activité depuis")
    reseau: Literal["independant", "multi_sites"] | None = None
    holding: bool | None = None
    nature_juridique: list[str] = []
    entrepreneur_individuel: bool | None = None
    cooperative_gie: bool | None = None
    ess: bool | None = None
    ca_min: float | None = None
    ca_max: float | None = None
    resultat_min: float | None = None
    resultat_max: float | None = None
    comptes_publies: bool | None = None
    organisme_formation: bool | None = None
    qualiopi: bool | None = None
    signal: list[str] = Field([], description="types de signaux saisis à la main (au moins un)")
    statut: list[Literal["nouveau", "prospect", "conversation", "refus"]] = Field(
        [], description="statut du recrutement : jamais contacté, dans Prospects, conversation, refus")
    departement: list[str] = []
    region: list[str] = Field([], description="codes INSEE de région")
    code_postal: list[str] = []
    commune: list[str] = Field([], description="codes INSEE de commune")
    ref_structure: str | None = Field(None, description="identifiant de structure RPPS (cabinet d'un événement)")
    ref_code_postal: str | None = Field(None, pattern=r"^\d{5}$")
    ref_commune: str | None = Field(None, description="code INSEE de commune")
    ref_lat: float | None = Field(None, ge=-90, le=90)
    ref_lon: float | None = Field(None, ge=-180, le=180)
    rayon_km: float = Field(RAYON_DEFAUT, ge=RAYON_MIN, le=RAYON_MAX,
                            description="rayon autour du point de référence, et autour de chaque labo (zone active)")
    periode_jours: int = Field(PERIODE_DEFAUT, ge=PERIODE_MIN, le=PERIODE_MAX,
                               description="zone active : événements des N derniers jours")
    zone_active_min: int | None = Field(None, ge=1, description="au moins N événements de cabinets dans le rayon")
    tendance: list[Literal["hausse", "baisse", "stable", "inconnue"]] = Field(
        [], description="tranche d'effectif entre les deux derniers imports")
    tri: Literal["score", "distance", "zone_active", "nom", "effectif", "date_creation"] = "score"
    page: int = Field(1, ge=1)
    taille: int = Field(50, ge=1, le=500)

    @model_validator(mode="after")
    def _coherence(self):
        refs = [self.ref_structure, self.ref_code_postal, self.ref_commune,
                (self.ref_lat, self.ref_lon) if self.ref_lat is not None or self.ref_lon is not None else None]
        if sum(x is not None for x in refs) > 1:
            raise ValueError("un seul point de référence : structure, code postal, commune ou coordonnées")
        if (self.ref_lat is None) != (self.ref_lon is None):
            raise ValueError("ref_lat et ref_lon vont ensemble")
        if self.tri == "distance" and all(x is None for x in refs):
            raise ValueError("le tri par distance demande un point de référence")
        inconnus = [t for t in self.signal if t not in TYPES_SIGNAL]
        if inconnus:
            raise ValueError(f"type de signal inconnu : {', '.join(inconnus)}")
        return self

    @property
    def a_reference(self) -> bool:
        return any(x is not None for x in (self.ref_structure, self.ref_code_postal, self.ref_commune, self.ref_lat))


class ReferenceIntrouvable(LookupError):
    pass


class LaboExclu(LookupError):
    """Entreprise opposée à la diffusion commerciale : jamais affichée."""


def point_reference(r: Recherche, placer: Placement) -> dict | None:
    """{type, libelle, lat, lon, niveau} du point choisi, ou None. Une structure RPPS est placée au centroïde de
    sa commune (à défaut de son code postal) : aucun géocodage d'adresse."""
    if r.ref_lat is not None:
        return {"type": "coordonnees", "libelle": f"{r.ref_lat:.4f}, {r.ref_lon:.4f}", "lat": r.ref_lat,
                "lon": r.ref_lon, "niveau": "coordonnées"}
    if r.ref_structure:
        from . import historique

        st = historique.structure(r.ref_structure)
        if not st:
            raise ReferenceIntrouvable(f"structure {r.ref_structure} absente de l'historique courant")
        lat, lon, niveau = placer({"commune": st["code_commune"], "code_postal": st["code_postal"]})
        if lat is None:
            raise ReferenceIntrouvable(f"structure {r.ref_structure} : commune et code postal inconnus")
        nom = st["raison_sociale"] or st["enseigne"] or r.ref_structure
        return {"type": "structure", "libelle": f"{nom}, {st['commune'] or st['code_postal']}", "lat": lat,
                "lon": lon, "niveau": niveau, "id_structure": r.ref_structure}
    if r.ref_code_postal:
        p = placer.code_postal(r.ref_code_postal)
        if not p:
            raise ReferenceIntrouvable(f"code postal inconnu : {r.ref_code_postal}")
        return {"type": "code_postal", "libelle": f"code postal {r.ref_code_postal}", "lat": p[0], "lon": p[1],
                "niveau": "code postal"}
    if r.ref_commune:
        c = placer.communes.get(r.ref_commune)
        if not c:
            raise ReferenceIntrouvable(f"commune inconnue : {r.ref_commune}")
        return {"type": "commune", "libelle": c["nom"], "lat": c["lat"], "lon": c["lon"], "niveau": "commune"}
    return None


COLONNES_LECTURE = [c for c in COLONNES_LABO if c != "raw_json"] + ["etablissements_complets", "present", "fetched_at"]


def _charger(con: sqlite3.Connection, sirens: list[str] | None = None) -> list[dict]:
    """Labos présents avec leurs établissements présents et les types de leurs signaux."""
    where, params = "present = 1", []
    if sirens is not None:
        where = f"siren IN ({', '.join('?' * len(sirens))})"
        params = sirens
    labos = {r["siren"]: {**dict(r), "etablissements": [], "signaux": set()} for r in con.execute(
        f"SELECT {', '.join(COLONNES_LECTURE)} FROM labo WHERE {where}", params)}
    if not labos:
        return []
    for e in con.execute("SELECT * FROM labo_etablissement WHERE present = 1 ORDER BY est_siege DESC, siret"):
        if e["siren"] in labos:
            labos[e["siren"]]["etablissements"].append(dict(e))
    for s in con.execute("SELECT siren, type FROM labo_signal"):
        if s["siren"] in labos:
            labos[s["siren"]]["signaux"].add(s["type"])
    return list(labos.values())


def univers(labo: dict) -> str:
    return "certain" if labo["est_labo_certain"] else "probable" if labo["est_labo_probable"] else "a_revoir"


def anciennete_ans(labo: dict, aujourd_hui: date) -> float | None:
    try:
        d = date.fromisoformat(labo["date_creation"])
    except (TypeError, ValueError):
        return None
    return round((aujourd_hui - d).days / 365.25, 1)


def score(labo: dict, aujourd_hui: date, *, evenements_proches: int | None = None,
          rayon_km: float | None = None) -> tuple[int, list[dict]]:
    """(total, détail) : chaque critère rempli avec ses points (barème ``labos_score.toml``). Le critère « zone
    active » ne compte que si le nombre d'événements de cabinets proches est connu (historique publié)."""
    b = bareme()
    p, prm = b["poids"], b["parametres"]
    detail = []

    def ajouter(cle: str, libelle: str, points: int) -> None:
        if points:
            detail.append({"critere": cle, "libelle": libelle, "points": points})

    if labo["est_labo_certain"]:
        ajouter("labo_certain", "Labo certain (convention collective des prothésistes, IDCC 0993)", p["labo_certain"])
    if labo["tranche_effectif"] in ("02", "03"):
        ajouter("tranche_3_9", f"3 à 9 salariés ({labo['annee_tranche_effectif'] or 'année inconnue'})",
                p["tranche_3_9"])
    if not labo["est_entrepreneur_individuel"]:
        ajouter("societe", "Société (pas un entrepreneur individuel)", p["societe"])
    if labo["nb_etablissements_ouverts"] == 1:
        ajouter("independant", "Indépendant (un seul établissement ouvert)", p["independant"])
    age = anciennete_ans(labo, aujourd_hui)
    if age is not None and age < prm["recent_ans"]:
        ajouter("recent", f"Créé il y a moins de {prm['recent_ans']} ans", p["recent"])
    if evenements_proches:      # proportionnel au nombre d'événements, plafonné
        pluriel = "s" if evenements_proches > 1 else ""
        ajouter("zone_active", f"Zone active : {evenements_proches} cabinet{pluriel} nouveau{'x' if pluriel else ''}, "
                               f"déménagé{pluriel} ou repris à moins de {rayon_km:g} km",
                min(p["zone_active"] * evenements_proches, p["zone_active_plafond"]))
    actifs = sorted(set(labo["signaux"]) & set(prm["signaux_actifs"]))
    if actifs:
        ajouter("signal_actif", "Prospection active (saisie à la main) : " + ", ".join(TYPES_SIGNAL[t] for t in actifs),
                min(p["signal_actif"] * len(actifs), p["signal_plafond"]))
    if labo["resultat_net_dernier"] is not None and labo["resultat_net_dernier"] > 0:
        ajouter("resultat_positif", f"Résultat net positif ({labo['ca_annee']})", p["resultat_positif"])
    return sum(d["points"] for d in detail), detail


def _plus_proche(labo: dict, ref: dict | None) -> tuple[dict | None, float | None]:
    """L'établissement le plus proche du point (boîte englobante puis haversine), ou à défaut le siège."""
    etabs = labo["etablissements"]
    if not etabs:
        return None, None
    if ref is None:
        return next((e for e in etabs if e["est_siege"]), etabs[0]), None
    meilleur, dmin = None, None
    for e in etabs:
        if e["latitude"] is None:
            continue
        d = geo.haversine_km(ref["lat"], ref["lon"], e["latitude"], e["longitude"])
        if dmin is None or d < dmin:
            meilleur, dmin = e, d
    if meilleur is None:
        return next((e for e in etabs if e["est_siege"]), etabs[0]), None
    return meilleur, round(dmin, 1)


def _dans_boite(labo: dict, ref: dict, rayon: float) -> bool:
    """Pré-filtre : au moins un établissement dans le carré qui contient le cercle."""
    dlat = rayon / 111.0
    dlon = rayon / (111.0 * max(math.cos(math.radians(ref["lat"])), 0.01))
    return any(e["latitude"] is not None and abs(e["latitude"] - ref["lat"]) <= dlat
               and abs(e["longitude"] - ref["lon"]) <= dlon for e in labo["etablissements"])


def charger_evenements(du: date, au: date) -> tuple[list[dict], tuple[str, str]] | None:
    """Événements de cabinets (catégories ``TYPES_ZONE_ACTIVE``) de l'historique courant entre deux dates, et la
    période que l'historique couvre vraiment ; None sans historique publié. Remplacé dans les tests."""
    from . import historique

    couvert = historique.couverture()
    if couvert is None:
        return None
    return uniques(historique.evenements(categories_=list(TYPES_ZONE_ACTIVE), du=du, au=au, limite=None)), couvert


def uniques(evenements: list[dict]) -> list[dict]:
    """Un même événement de terrain compté une fois (v4.13, K4) : lignes de même ``id_evenement`` réduites à la
    première ; une ligne sans identifiant reste."""
    vus, out = set(), []
    for e in evenements:
        i = e.get("id_evenement")
        if i and i in vus:
            continue
        vus.add(i)
        out.append(e)
    return out


class ZoneActive:
    """Événements placés au centroïde de leur commune (à défaut de leur code postal, aucun géocodage d'adresse),
    regroupés par point puis rangés dans une grille de ``CELLULE_DEG`` : chaque labo n'examine que les cellules
    de la boîte qui contient son cercle, puis la distance haversine (pas de produit cartésien)."""

    def __init__(self, evenements: list[dict], placer: Placement, *, rayon_km: float, du: date, au: date,
                 couvert: tuple[str, str]):
        self.rayon_km, self.du, self.au, self.couvert = rayon_km, du, au, couvert
        self.points: list[dict] = []
        index: dict[tuple[float, float], int] = {}
        self.non_places = 0
        for e in evenements:
            lat, lon, _ = placer({"commune": e.get("code_commune") or "", "code_postal": e.get("code_postal") or ""})
            if lat is None:
                self.non_places += 1
                continue
            i = index.get((lat, lon))
            if i is None:
                i = index[(lat, lon)] = len(self.points)
                self.points.append({"lat": lat, "lon": lon, "commune": e.get("commune") or e.get("code_postal") or "",
                                    "n": 0, "types": {}})
            pt = self.points[i]
            pt["n"] += 1
            pt["types"][e["categorie"]] = pt["types"].get(e["categorie"], 0) + 1
        self.cellules: dict[tuple[int, int], list[int]] = {}
        for i, pt in enumerate(self.points):
            self.cellules.setdefault(self._cellule(pt["lat"], pt["lon"]), []).append(i)

    @staticmethod
    def _cellule(lat: float, lon: float) -> tuple[int, int]:
        return math.floor(lat / CELLULE_DEG), math.floor(lon / CELLULE_DEG)

    def autour(self, lat: float, lon: float) -> set[int]:
        r = self.rayon_km
        dlat = r / 111.0
        dlon = r / (111.0 * max(math.cos(math.radians(lat)), 0.01))
        (i0, j0), (i1, j1) = self._cellule(lat - dlat, lon - dlon), self._cellule(lat + dlat, lon + dlon)
        out = set()
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                for k in self.cellules.get((i, j), ()):
                    pt = self.points[k]
                    if abs(pt["lat"] - lat) <= dlat and abs(pt["lon"] - lon) <= dlon \
                            and geo.haversine_km(lat, lon, pt["lat"], pt["lon"]) <= r:
                        out.add(k)
        return out

    def pour(self, etablissements: list[dict]) -> set[int]:
        """Points à moins du rayon d'au moins un établissement présent du labo."""
        out: set[int] = set()
        for e in etablissements:
            if e["latitude"] is not None:
                out |= self.autour(e["latitude"], e["longitude"])
        return out

    def detail(self, points: set[int]) -> dict:
        types: dict[str, int] = {}
        communes: dict[str, int] = {}
        for k in points:
            pt = self.points[k]
            communes[pt["commune"]] = communes.get(pt["commune"], 0) + pt["n"]
            for t, n in pt["types"].items():
                types[t] = types.get(t, 0) + n
        return {"par_type": [{"valeur": t, "libelle": lib, "nombre": types.get(t, 0)}
                             for t, lib in TYPES_ZONE_ACTIVE.items()],
                "communes": [{"commune": c, "nombre": n}
                             for c, n in sorted(communes.items(), key=lambda x: (-x[1], x[0]))]}

    def info(self) -> dict:
        return {"disponible": True, "rayon_km": self.rayon_km, "du": self.du.isoformat(), "au": self.au.isoformat(),
                "couvert_du": self.couvert[0], "couvert_au": self.couvert[1],
                "evenements": sum(pt["n"] for pt in self.points), "non_places": self.non_places,
                "types": [{"valeur": k, "libelle": v} for k, v in TYPES_ZONE_ACTIVE.items()]}


def zone_active(r: Recherche, placer: Placement, aujourd_hui: date) -> ZoneActive | None:
    du = aujourd_hui - timedelta(days=r.periode_jours)
    charge = charger_evenements(du, aujourd_hui)
    if charge is None:
        return None
    evenements, couvert = charge
    return ZoneActive(evenements, placer, rayon_km=r.rayon_km, du=du, au=aujourd_hui, couvert=couvert)


def _info_zone(zone: ZoneActive | None, r: Recherche) -> dict:
    return zone.info() if zone else {"disponible": False, "rayon_km": r.rayon_km, "types": [
        {"valeur": k, "libelle": v} for k, v in TYPES_ZONE_ACTIVE.items()]}


def _rang_effectif(code: str | None) -> int | None:
    """Rang de la tranche pour comparer deux imports ; NN (non employeur) vaut 00 (aucun salarié)."""
    if not code:
        return None
    r = rang_tranche("00" if code == "NN" else code)
    return r if r >= 0 else None


def tendances(con: sqlite3.Connection) -> dict[str, str]:
    """SIREN -> hausse / baisse / stable : tranche d'effectif entre ses deux derniers imports (absent : un seul
    import, tendance inconnue). L'API ne donne que l'état courant : la tendance vient des instantanés."""
    out: dict[str, str] = {}
    lignes = con.execute("""
        SELECT siren, tranche_effectif FROM (
            SELECT siren, tranche_effectif,
                   row_number() OVER (PARTITION BY siren ORDER BY import_id DESC) AS rang
            FROM labo_historique) WHERE rang <= 2 ORDER BY siren, rang""").fetchall()
    derniers: dict[str, list[str | None]] = {}
    for siren, tranche in lignes:
        derniers.setdefault(siren, []).append(tranche)
    for siren, tranches in derniers.items():
        if len(tranches) < 2:
            continue
        apres, avant = _rang_effectif(tranches[0]), _rang_effectif(tranches[1])
        if apres is None or avant is None:
            continue
        out[siren] = "hausse" if apres > avant else "baisse" if apres < avant else "stable"
    return out


def statuts_prospects(con: sqlite3.Connection) -> dict[str, tuple[str, int]]:
    """SIREN -> (statut du recrutement, id du prospect). Un prospect est relié à un labo par sa colonne siren, ou
    par les 9 premiers chiffres d'un SIRET saisi à la main. Plusieurs prospects : le statut le plus avancé
    l'emporte ; l'id est celui du prospect relié par sa colonne siren, sinon le premier."""
    rang = {"prospect": 1, "conversation": 2, "refus": 3}
    statut: dict[str, str] = {}
    ident: dict[str, tuple[bool, int]] = {}
    for r in con.execute("SELECT p.id, p.siren, p.siret, p.opposition, "
                         "EXISTS (SELECT 1 FROM conversation c WHERE c.prospect_id = p.id) AS conv "
                         "FROM prospect p ORDER BY p.id"):
        chiffres = re.sub(r"\D", "", r["siret"] or "")
        siren = r["siren"] or (chiffres[:9] if len(chiffres) >= 9 else None)
        if not siren:
            continue
        st = "refus" if r["opposition"] else "conversation" if r["conv"] else "prospect"
        if rang[st] > rang.get(statut.get(siren, ""), 0):
            statut[siren] = st
        if siren not in ident or (r["siren"] and not ident[siren][0]):
            ident[siren] = (bool(r["siren"]), r["id"])
    return {s: (statut[s], ident[s][1]) for s in statut}


def _preparer(labo: dict, ref: dict | None, rayon: float, aujourd_hui: date,
              statuts: dict[str, tuple[str, int]] | None = None, *, zone: ZoneActive | None = None,
              tendance: dict[str, str] | None = None) -> dict:
    labo["univers"] = univers(labo)
    labo["statut_recrutement"], labo["prospect_id"] = (statuts or {}).get(labo["siren"], ("nouveau", None))
    labo["tendance"] = (tendance or {}).get(labo["siren"], "inconnue")
    if zone is not None:
        labo["_zone"] = zone.pour(labo["etablissements"])
        labo["nb_evenements_proches"] = sum(zone.points[k]["n"] for k in labo["_zone"])
    else:
        labo["_zone"], labo["nb_evenements_proches"] = set(), None
    if ref is not None and not _dans_boite(labo, ref, rayon):
        labo["proche"], labo["distance_km"] = _plus_proche(labo, None)[0], None
        labo["hors_boite"] = True
    else:
        labo["proche"], labo["distance_km"] = _plus_proche(labo, ref)
        labo["hors_boite"] = False
    labo["anciennete_ans"] = anciennete_ans(labo, aujourd_hui)
    labo["score"], labo["score_detail"] = score(labo, aujourd_hui, evenements_proches=labo["nb_evenements_proches"],
                                                rayon_km=zone.rayon_km if zone else None)
    etabs = labo["etablissements"]
    labo["_deps"] = {e["departement"] for e in etabs if e["departement"]}
    labo["_cps"] = {e["code_postal"] for e in etabs if e["code_postal"]}
    labo["_communes"] = {e["code_commune"] for e in etabs if e["code_commune"]}
    labo["_debuts"] = [e["date_debut_activite"] for e in etabs if e["date_debut_activite"]]
    return labo


def _predicats(r: Recherche, ref: dict | None) -> list[tuple[str, Callable[[dict], bool]]]:
    """(facette, prédicat) ; les filtres non renseignés ne donnent aucun prédicat."""
    out: list[tuple[str, Callable[[dict], bool]]] = [("univers", lambda x: x["univers"] in r.univers)]
    if not r.inclure_groupes:
        out.append(("groupes", lambda x: not x["est_groupe"]))
    if r.tranche:
        out.append(("tranche", lambda x: x["tranche_effectif"] in r.tranche))
    if r.cree_depuis_ans is not None:
        out.append(("cree_depuis_ans", lambda x: x["anciennete_ans"] is not None
                    and x["anciennete_ans"] < r.cree_depuis_ans))
    if r.cree_avant:
        out.append(("cree_avant", lambda x: bool(x["date_creation"]) and x["date_creation"] < r.cree_avant.isoformat()))
    if r.debut_activite_depuis:
        d = r.debut_activite_depuis.isoformat()
        out.append(("debut_activite_depuis", lambda x: any(v >= d for v in x["_debuts"])))
    if r.reseau:
        out.append(("reseau", lambda x: _reseau(x) == r.reseau))
    if r.holding is not None:
        out.append(("holding", lambda x: bool(x["a_holding"]) == r.holding))
    if r.nature_juridique:
        out.append(("nature_juridique", lambda x: x["nature_juridique"] in r.nature_juridique))
    for champ, col in (("entrepreneur_individuel", "est_entrepreneur_individuel"), ("ess", "est_ess"),
                       ("organisme_formation", "est_organisme_formation"), ("qualiopi", "est_qualiopi")):
        v = getattr(r, champ)
        if v is not None:
            out.append((champ, lambda x, col=col, v=v: bool(x[col]) == v))
    if r.cooperative_gie is not None:
        out.append(("cooperative_gie", lambda x: (x["nature_juridique"] in natures_cooperative()) == r.cooperative_gie))
    for champ, col, sens in (("ca_min", "ca_dernier", 1), ("ca_max", "ca_dernier", -1),
                             ("resultat_min", "resultat_net_dernier", 1), ("resultat_max", "resultat_net_dernier", -1)):
        v = getattr(r, champ)
        if v is not None:
            out.append((champ, lambda x, col=col, v=v, sens=sens: x[col] is not None and (x[col] - v) * sens >= 0))
    if r.comptes_publies is not None:
        out.append(("comptes_publies", lambda x: (x["ca_annee"] is not None) == r.comptes_publies))
    if r.signal:
        out.append(("signal", lambda x: bool(x["signaux"] & set(r.signal))))
    if r.departement:
        deps = {d.upper() for d in r.departement}
        out.append(("departement", lambda x: bool(x["_deps"] & deps)))
    if r.region:
        deps_r = {d for code in r.region for d in geo.REGIONS.get(code, ("", []))[1]}
        out.append(("region", lambda x: bool(x["_deps"] & deps_r)))
    if r.code_postal:
        out.append(("code_postal", lambda x: bool(x["_cps"] & set(r.code_postal))))
    if r.commune:
        out.append(("commune", lambda x: bool(x["_communes"] & set(r.commune))))
    if r.statut:
        out.append(("statut", lambda x: x["statut_recrutement"] in r.statut))
    if r.tendance:
        out.append(("tendance", lambda x: x["tendance"] in r.tendance))
    if r.zone_active_min is not None:
        out.append(("zone_active_min", lambda x: (x["nb_evenements_proches"] or 0) >= r.zone_active_min))
    if ref is not None:
        out.append(("rayon", lambda x: x["distance_km"] is not None and x["distance_km"] <= r.rayon_km))
    return out


def _reseau(labo: dict) -> str:
    return "independant" if (labo["nb_etablissements_ouverts"] or 0) <= 1 else "multi_sites"


FACETTES: dict[str, tuple[Callable[[dict], list[str]], Callable[[str], str]]] = {
    "univers": (lambda x: [x["univers"]], lambda v: UNIVERS.get(v, v)),
    "tranche": (lambda x: [x["tranche_effectif"] or "?"],
                lambda v: libelles("tranches-effectifs").get(v, "Tranche inconnue")),
    "nature_juridique": (lambda x: [x["nature_juridique"] or "?"],
                         lambda v: libelles("natures-juridiques").get(v, "Forme inconnue").strip()),
    "reseau": (lambda x: [_reseau(x)], lambda v: RESEAU[v]),
    "departement": (lambda x: sorted(x["_deps"]), lambda v: f"{v} – {geo.nom_departement(v)}"),
    "signal": (lambda x: sorted(x["signaux"]), lambda v: TYPES_SIGNAL.get(v, v)),
    "statut": (lambda x: [x["statut_recrutement"]], lambda v: STATUTS[v]),
    "tendance": (lambda x: [x["tendance"]], lambda v: TENDANCES[v]),
}


def _facettes(labos: list[dict], predicats: list[tuple[str, Callable[[dict], bool]]]) -> dict[str, list[dict]]:
    out = {}
    for nom, (valeurs, libelle) in FACETTES.items():
        autres = [p for n, p in predicats if n != nom]
        comptes: dict[str, int] = {}
        for x in labos:
            if all(p(x) for p in autres):
                for v in valeurs(x):
                    comptes[v] = comptes.get(v, 0) + 1
        if nom == "tranche":
            ordre = sorted(comptes, key=rang_tranche)
        elif nom in ("univers", "reseau", "statut", "tendance"):   # toutes les valeurs, ordre fixe
            ordre = list({"univers": UNIVERS, "reseau": RESEAU, "statut": STATUTS, "tendance": TENDANCES}[nom])
        else:
            ordre = sorted(comptes, key=lambda v: (-comptes[v], v))
        out[nom] = [{"valeur": v, "libelle": libelle(v), "nombre": comptes.get(v, 0)} for v in ordre]
    return out


def _cle_tri(tri: str):
    inf = float("inf")
    return {
        "score": lambda x: (-x["score"], x["distance_km"] if x["distance_km"] is not None else inf, x["nom"]),
        "distance": lambda x: (x["distance_km"] if x["distance_km"] is not None else inf, -x["score"], x["nom"]),
        "zone_active": lambda x: (-(x["nb_evenements_proches"] or 0), -x["score"], x["nom"]),
        "nom": lambda x: (x["nom"],),
        "effectif": lambda x: (-rang_tranche(x["tranche_effectif"]), -x["score"], x["nom"]),
        "date_creation": lambda x: (-(date.fromisoformat(x["date_creation"]).toordinal() if x["date_creation"] else 0),
                                    x["nom"]),
    }[tri]


def resume(labo: dict) -> dict:
    """Une ligne du tableau des résultats."""
    e = labo["proche"] or {}
    return {
        "siren": labo["siren"], "nom": labo["nom"], "nom_commercial": labo["nom_commercial"],
        "univers": labo["univers"], "est_groupe": bool(labo["est_groupe"]),
        "siret_proche": e.get("siret"), "commune": e.get("commune"), "code_postal": e.get("code_postal"),
        "departement": e.get("departement"), "distance_km": labo["distance_km"],
        "tranche_effectif": labo["tranche_effectif"], "annee_tranche_effectif": labo["annee_tranche_effectif"],
        "tranche_libelle": libelles("tranches-effectifs").get(labo["tranche_effectif"] or "", None),
        "nature_juridique": labo["nature_juridique"],
        "nature_libelle": (libelles("natures-juridiques").get(labo["nature_juridique"] or "") or "").strip() or None,
        "nature_courte": nature_courte(labo["nature_juridique"]),
        "est_entrepreneur_individuel": bool(labo["est_entrepreneur_individuel"]),
        "date_creation": labo["date_creation"], "anciennete_ans": labo["anciennete_ans"],
        "nb_etablissements_ouverts": labo["nb_etablissements_ouverts"],
        "score": labo["score"], "score_detail": labo["score_detail"],
        "nb_evenements_proches": labo["nb_evenements_proches"], "tendance": labo["tendance"],
        "signaux": sorted(labo["signaux"]),
        "statut_recrutement": labo["statut_recrutement"], "prospect_id": labo["prospect_id"],
    }


def source_donnees(con: sqlite3.Connection) -> dict:
    d = dernier_import(con)
    return {"libelle": SOURCE_LIBELLE, "date": d["fin"][:10] if d else None}


def rechercher(con: sqlite3.Connection, r: Recherche, *, placer: Placement | None = None,
               aujourd_hui: date | None = None) -> dict:
    """Liste paginée, total, facettes, nombre d'entreprises exclues pour opposition (sous les mêmes filtres),
    point de référence et source."""
    sel = _selection(con, r, placer=placer, aujourd_hui=aujourd_hui)
    retenus, ref = sel["retenus"], sel["ref"]
    debut = (r.page - 1) * r.taille
    return {
        "total": len(retenus), "page": r.page, "taille": r.taille,
        "labos": [resume(x) for x in retenus[debut:debut + r.taille]],
        "facettes": _facettes(sel["labos"], sel["predicats"]),
        "exclus_opposition": sel["exclus_opposition"],
        "reference": {**ref, "rayon_km": r.rayon_km} if ref else None,
        "zone_active": _info_zone(sel["zone"], r),
        "source": source_donnees(con),
    }


def _selection(con: sqlite3.Connection, r: Recherche, *, placer: Placement | None = None,
               aujourd_hui: date | None = None) -> dict:
    """Labos non opposés retenus par les filtres, triés (toutes pages), et ce qu'il faut pour les décrire."""
    aujourd_hui = aujourd_hui or date.today()
    placer = placer or placement_defaut()
    ref = point_reference(r, placer)
    statuts, tend, zone = statuts_prospects(con), tendances(con), zone_active(r, placer, aujourd_hui)
    tous = [_preparer(x, ref, r.rayon_km, aujourd_hui, statuts, zone=zone, tendance=tend) for x in _charger(con)]
    opposes = [x for x in tous if x["opposition_diffusion_commerciale"]]
    labos = [x for x in tous if not x["opposition_diffusion_commerciale"]]
    predicats = _predicats(r, ref)
    retenus = [x for x in labos if all(p(x) for _, p in predicats)]
    retenus.sort(key=_cle_tri(r.tri))
    return {"retenus": retenus, "labos": labos, "predicats": predicats, "ref": ref, "zone": zone,
            "exclus_opposition": sum(all(p(x) for _, p in predicats) for x in opposes)}


# --- carte de la concurrence (R7.3) -------------------------------------------------------------------------------

CARTE_MAX = 3000          # au-delà, la carte montre les plus pertinents selon le tri


def carte(con: sqlite3.Connection, r: Recherche, *, placer: Placement | None = None,
          aujourd_hui: date | None = None, alertes: list[dict] | None = None) -> dict:
    """Points de la carte : chaque labo retenu par les filtres (toutes pages, établissement le plus proche du point de
    référence), avec ses alertes concurrents encore valables (R7.2) ; plus les labos fermés ou absents de l'import
    qui ont une alerte dans le rayon du point de référence (ou dans les départements filtrés). Usage interne."""
    from . import concurrents

    aujourd_hui = aujourd_hui or date.today()
    sel = _selection(con, r, placer=placer, aujourd_hui=aujourd_hui)
    ref = sel["ref"]
    if alertes is None:
        alertes = concurrents.calculer(con, le=aujourd_hui).alertes
    par_siren: dict[str, list[dict]] = {}
    for a in alertes:
        par_siren.setdefault(a["siren"], []).append(
            {"type": a["type"], "alerte": a["alerte"], "jour": a["jour"], "lien": a["lien"], "lat": a["lat"],
             "lon": a["lon"]})
    points, sans = [], 0
    for x in sel["retenus"][:CARTE_MAX]:
        e = x["proche"] or {}
        if e.get("latitude") is None:
            sans += 1
            continue
        points.append({"siren": x["siren"], "nom": x["nom_commercial"] or x["nom"], "lat": e["latitude"],
                       "lon": e["longitude"], "commune": e.get("commune"), "distance_km": x["distance_km"],
                       "score": x["score"], "univers": x["univers"], "statut_recrutement": x["statut_recrutement"],
                       "ferme": False, "alertes": [_sans_coord(a) for a in par_siren.get(x["siren"], [])]})
    vus = {p["siren"] for p in points} | {x["siren"] for x in sel["retenus"]}
    deps = set(r.departement)
    for siren, als in par_siren.items():
        if siren in vus:
            continue
        a = next((a for a in als if a["lat"] is not None), None)
        if a is None:
            continue
        if ref and geo.haversine_km(ref["lat"], ref["lon"], a["lat"], a["lon"]) > r.rayon_km:
            continue
        lab = next(iter(_labo_brut(con, siren)), None)
        if lab is None or (deps and not deps & {e["departement"] for e in _etabs(con, siren)}):
            continue
        points.append({"siren": siren, "nom": lab["nom_commercial"] or lab["nom"], "lat": a["lat"], "lon": a["lon"],
                       "commune": None, "distance_km": round(geo.haversine_km(ref["lat"], ref["lon"], a["lat"],
                                                                               a["lon"]), 1) if ref else None,
                       "score": None, "univers": None, "statut_recrutement": None, "ferme": True,
                       "alertes": [_sans_coord(a) for a in als]})
    return {"points": points, "sans_coordonnees": sans, "tronque": max(len(sel["retenus"]) - CARTE_MAX, 0),
            "reference": {**ref, "rayon_km": r.rayon_km} if ref else None,
            "alertes": sum(len(p["alertes"]) for p in points)}


def _sans_coord(a: dict) -> dict:
    return {k: a[k] for k in ("type", "alerte", "jour", "lien")}


def _labo_brut(con: sqlite3.Connection, siren: str) -> list[dict]:
    return [dict(x) for x in con.execute("SELECT siren, nom, nom_commercial FROM labo WHERE siren = ? AND NOT "
                                         "opposition_diffusion_commerciale", (siren,))]


def _etabs(con: sqlite3.Connection, siren: str) -> list[dict]:
    return [dict(x) for x in con.execute("SELECT departement FROM labo_etablissement WHERE siren = ?", (siren,))]


# --- export XLSX des résultats (tous les labos filtrés, toutes pages) ------------------------------------------

LIEN_ANNUAIRE = "https://annuaire-entreprises.data.gouv.fr/entreprise/{}"
LIBELLES_TRI = {"score": "score (plus haut d'abord)", "distance": "distance (plus proche d'abord)",
                "zone_active": "zone active (plus d'événements d'abord)", "nom": "nom",
                "effectif": "effectif (plus grand d'abord)", "date_creation": "date de création (plus récent d'abord)"}


def _filtres_lisibles(r: Recherche) -> str:
    """Les filtres qui diffèrent des valeurs par défaut, hors point de référence, rayon, tri et pagination."""
    hors = {"page", "taille", "tri", "rayon_km", "ref_structure", "ref_code_postal", "ref_commune", "ref_lat", "ref_lon"}
    champs = {k: v for k, v in r.model_dump(exclude_defaults=True).items() if k not in hors}
    if not champs:
        return "par défaut (labos certains ou probables, groupes exclus)"

    def valeur(v: Any) -> str:
        if isinstance(v, list):
            return ", ".join(map(str, v))
        if isinstance(v, bool):
            return "oui" if v else "non"
        return v.isoformat() if isinstance(v, date) else str(v)
    return "; ".join(f"{k} : {valeur(v)}" for k, v in champs.items())


def exporter(con: sqlite3.Connection, r: Recherche, *, path: Path | None = None, placer: Placement | None = None,
             aujourd_hui: date | None = None) -> Path:
    """Classeur XLSX de tous les labos retenus par les filtres (toutes pages, dans l'ordre du tri ; ``page`` et
    ``taille`` sont ignorés), avec une feuille « Lisez-moi ». Les entreprises opposées à la diffusion
    commerciale n'y sont jamais (seul leur nombre est donné) ; aucun nom de dirigeant n'est stocké."""
    from openpyxl import Workbook

    from .export import add_cover_sheet, add_table_sheet, date_courte

    aujourd_hui = aujourd_hui or date.today()
    sel = _selection(con, r, placer=placer, aujourd_hui=aujourd_hui)
    ref, zone = sel["ref"], sel["zone"]
    lignes = [resume(x) for x in sel["retenus"]]
    src = source_donnees(con)
    info_zone = _info_zone(zone, r)
    path = path or DATA_DIR / "out" / "labos" / f"labos-recrutement-{aujourd_hui.isoformat()}.xlsx"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    add_cover_sheet(wb, "Lisez-moi", [
        ("Recrutement des labos", "Laboratoires de prothèse dentaire retenus par les filtres de la page Recrutement, "
                                  "toutes pages ; usage interne, rien n'est envoyé."),
        ("Source", f"{src['libelle']}" + (f", données du {date_courte(src['date'])}" if src["date"] else "")),
        ("Point de référence", f"{ref['libelle']}, rayon de {r.rayon_km:g} km" if ref else "aucun (pas de rayon)"),
        ("Filtres", _filtres_lisibles(r)),
        ("Tri", LIBELLES_TRI[r.tri]),
        ("Lignes", str(len(lignes))),
        ("Exclus", f"{sel['exclus_opposition']} entreprise(s) opposée(s) à la diffusion commerciale sous ces filtres, "
                   "jamais listée(s)."),
        ("Zone active", f"événements de cabinets (nouveaux, déménagés, repris) des {r.periode_jours} derniers jours à "
                        f"moins de {r.rayon_km:g} km d'un établissement" if info_zone["disponible"]
                        else "non calculée : aucun historique RPPS publié"),
        ("Contact", "Aucun nom de dirigeant : la personne à contacter se trouve à la main."),
    ])
    colonnes = ["siren", "siret_proche", "nom", "nom_commercial", "univers", "groupe", "commune", "code_postal",
                "departement", *(["distance_km"] if ref else []), "effectif", "annee_effectif", "tendance", "forme",
                "nature_juridique", "date_creation", "anciennete_ans", "etablissements_ouverts", "score",
                "score_detail", *(["evenements_proches"] if info_zone["disponible"] else []), "signaux",
                "statut_recrutement", "annuaire_entreprises"]
    rows = []
    for x in lignes:
        v = {
            "siren": x["siren"], "siret_proche": x["siret_proche"], "nom": x["nom"], "nom_commercial": x["nom_commercial"],
            "univers": UNIVERS.get(x["univers"], x["univers"]), "groupe": "oui" if x["est_groupe"] else "",
            "commune": x["commune"], "code_postal": x["code_postal"], "departement": x["departement"],
            "distance_km": x["distance_km"], "effectif": x["tranche_libelle"], "annee_effectif": x["annee_tranche_effectif"],
            "tendance": TENDANCES.get(x["tendance"], x["tendance"]), "forme": x["nature_courte"],
            "nature_juridique": x["nature_libelle"], "date_creation": x["date_creation"],
            "anciennete_ans": round(x["anciennete_ans"], 1) if x["anciennete_ans"] is not None else None,
            "etablissements_ouverts": x["nb_etablissements_ouverts"], "score": x["score"],
            "score_detail": " · ".join(f"+{c['points']} {c['libelle']}" for c in x["score_detail"]),
            "evenements_proches": x["nb_evenements_proches"],
            "signaux": ", ".join(TYPES_SIGNAL.get(t, t) for t in x["signaux"]),
            "statut_recrutement": STATUTS.get(x["statut_recrutement"], x["statut_recrutement"]),
            "annuaire_entreprises": LIEN_ANNUAIRE.format(x["siren"]),
        }
        rows.append([v[c] for c in colonnes])
    add_table_sheet(wb, "Labos", colonnes, rows,
                    widths={"nom": 36, "nom_commercial": 24, "nature_juridique": 30, "score_detail": 60,
                            "annuaire_entreprises": 30, "effectif": 22})
    wb.save(path)
    return path


def fiche(con: sqlite3.Connection, siren: str, *, r: Recherche | None = None, placer: Placement | None = None,
          aujourd_hui: date | None = None) -> dict:
    """Fiche détaillée : données Sirene (sans dirigeants), établissements (distance au point si donné),
    signaux saisis à la main, historique des imports, changements, détail du score."""
    aujourd_hui = aujourd_hui or date.today()
    r = r or Recherche()
    placer = placer or placement_defaut()
    trouves = _charger(con, [siren])
    if not trouves:
        raise KeyError(f"labo {siren} introuvable")
    labo = trouves[0]
    if labo["opposition_diffusion_commerciale"]:
        raise LaboExclu(f"labo {siren} exclu : opposition à la diffusion commerciale de ses données Sirene")
    ref = point_reference(r, placer)
    zone = zone_active(r, placer, aujourd_hui)
    labo = _preparer(labo, ref, 20_000, aujourd_hui, statuts_prospects(con), zone=zone,   # plus proche, tout rayon
                     tendance=tendances(con))
    etabs = []
    for e in labo["etablissements"]:
        d = (round(geo.haversine_km(ref["lat"], ref["lon"], e["latitude"], e["longitude"]), 1)
             if ref and e["latitude"] is not None else None)
        etabs.append({**{k: e[k] for k in ("siret", "est_siege", "adresse", "code_postal", "code_commune", "commune",
                                            "departement", "latitude", "longitude", "geocode_niveau",
                                            "date_creation", "date_debut_activite", "tranche_effectif",
                                            "annee_tranche_effectif", "caractere_employeur", "nom_commercial")},
                      "est_siege": bool(e["est_siege"]), "enseignes": json.loads(e["enseignes"]),
                      "distance_km": d})
    signaux = store.rows(con.execute("SELECT id, type, valeur, url_source, date, note, cree_le FROM labo_signal "
                                     "WHERE siren = ? ORDER BY date DESC, id DESC", (siren,)))
    historique = store.rows(con.execute(
        f"SELECT import_id, fetched_at, {', '.join(SUIVIS)} FROM labo_historique WHERE siren = ? ORDER BY import_id",
        (siren,)))
    changements = store.rows(con.execute(
        "SELECT c.import_id, i.debut AS date, c.type, c.avant, c.apres FROM labo_changement c "
        "JOIN labo_import i ON i.id = c.import_id WHERE c.siren = ? ORDER BY c.import_id", (siren,)))
    return {
        **resume(labo),
        "sigle": labo["sigle"], "naf": labo["naf"], "naf25": labo["naf25"],
        "categorie_entreprise": labo["categorie_entreprise"],
        "annee_categorie_entreprise": labo["annee_categorie_entreprise"],
        "etat_administratif": labo["etat_administratif"], "nb_etablissements": labo["nb_etablissements"],
        "idcc": json.loads(labo["idcc"]), "trouve_par": json.loads(labo["trouve_par"]),
        "est_ess": bool(labo["est_ess"]), "est_organisme_formation": bool(labo["est_organisme_formation"]),
        "est_qualiopi": bool(labo["est_qualiopi"]),
        "ca_dernier": labo["ca_dernier"], "ca_annee": labo["ca_annee"],
        "resultat_net_dernier": labo["resultat_net_dernier"],
        "a_holding": bool(labo["a_holding"]), "siren_holding": labo["siren_holding"],
        "etablissements_complets": bool(labo["etablissements_complets"]),
        "fetched_at": labo["fetched_at"],
        "etablissements": etabs, "signaux_saisis": signaux, "historique": historique, "changements": changements,
        "annonces_bodacc": annonces_bodacc(siren),
        "reference": {**ref, "rayon_km": r.rayon_km} if ref else None,
        "zone_active": {**_info_zone(zone, r), **(zone.detail(labo["_zone"]) if zone else {"par_type": [], "communes": []})},
        "source": {"libelle": SOURCE_LIBELLE, "date": labo["fetched_at"][:10]},
    }


def etat_import(con: sqlite3.Connection) -> dict:
    """Dernier import (date, zone, vérifications), import planifié ou en cours, comptes des labos présents."""
    d = dernier_import(con)
    prochain = prochain_import(con)
    echec = _dernier_echec_import(con)
    return {"dernier_import": d and {"id": d["id"], "debut": d["debut"], "fin": d["fin"], "perimetre": d["perimetre"],
                                     "requetes": d["requetes"], "verifications": d["verifications"] or {}},
            "tache_en_cours": tache_import_en_cours(con),
            "prochain_import": prochain.isoformat(timespec="seconds"),
            "dernier_echec": echec and {"fin": echec["fin"],
                                        "erreur": ((echec["erreur"] or "").splitlines() or ["cause inconnue"])[-1]},
            "intervalle_jours": INTERVALLE_IMPORT_JOURS,
            "stats": stats(con), "source": source_donnees(con)}


# --- import hebdomadaire (worker) et à la demande (bouton « Mettre à jour ») ----------------------------------

INTERVALLE_IMPORT_JOURS = 7      # hypothèse : Sirene change tous les jours, un labo nouveau attend au plus une semaine
REESSAI_IMPORT_H = 6             # après un import en échec (réseau, API indisponible)


def tache_import_en_cours(con: sqlite3.Connection) -> int | None:
    """Identifiant de la tâche ``labos_import`` en attente ou en cours, s'il y en a une."""
    r = con.execute("SELECT id FROM tache WHERE type = 'labos_import' AND statut IN ('en_attente', 'en_cours') "
                    "ORDER BY id LIMIT 1").fetchone()
    return r[0] if r else None


def _dernier_import_france(con: sqlite3.Connection) -> datetime | None:
    r = con.execute("SELECT fin FROM labo_import WHERE fin IS NOT NULL AND perimetre = '\"france\"' "
                    "ORDER BY id DESC LIMIT 1").fetchone()
    return datetime.fromisoformat(r[0]) if r else None


def _dernier_echec_import(con: sqlite3.Connection) -> dict | None:
    """Dernière tâche d'import en échec, si aucun import n'a réussi depuis."""
    t = con.execute("SELECT statut, fin, erreur FROM tache WHERE type = 'labos_import' AND statut IN ('termine', 'echec') "
                    "ORDER BY id DESC LIMIT 1").fetchone()
    return dict(t) if t and t["statut"] == "echec" and t["fin"] else None


def prochain_import(con: sqlite3.Connection, maintenant: datetime | None = None) -> datetime:
    """Date du prochain import France : une semaine après le dernier import France réussi (tout de suite s'il
    n'y en a jamais eu), au plus tôt ``REESSAI_IMPORT_H`` heures après un échec."""
    maintenant = maintenant or datetime.now(timezone.utc)
    dernier = _dernier_import_france(con)
    du = dernier + timedelta(days=INTERVALLE_IMPORT_JOURS) if dernier else maintenant
    if (echec := _dernier_echec_import(con)):
        du = max(du, datetime.fromisoformat(echec["fin"]) + timedelta(hours=REESSAI_IMPORT_H))
    return du


def import_du(con: sqlite3.Connection, maintenant: datetime | None = None) -> bool:
    """Le worker dépose un import France quand il est dû ; jamais deux en file."""
    maintenant = maintenant or datetime.now(timezone.utc)
    return tache_import_en_cours(con) is None and maintenant >= prochain_import(con, maintenant)


def lancer_import(con: sqlite3.Connection) -> tuple[int, bool]:
    """Met en file un import France (bouton « Mettre à jour ») : (identifiant de tâche, créée). Une tâche déjà
    en attente ou en cours est rendue telle quelle."""
    if (t := tache_import_en_cours(con)) is not None:
        return t, False
    return store.ajouter_tache(con, "labos_import", {}), True


def referentiels() -> dict:
    """Listes de la page (les règles restent dans le backend)."""
    return {
        "univers": [{"valeur": k, "libelle": v} for k, v in UNIVERS.items()],
        "tranches": [{"valeur": k, "libelle": v} for k, v in libelles("tranches-effectifs").items()],
        "tailles": [{"id": k, "libelle": lib, "tranches": codes} for k, (lib, codes) in TAILLES.items()],
        "reseau": [{"valeur": k, "libelle": v} for k, v in RESEAU.items()],
        "types_signal": [{"valeur": k, "libelle": v} for k, v in TYPES_SIGNAL.items()],
        "prereglages": PREREGLAGES,
        "rayon": {"defaut": RAYON_DEFAUT, "min": RAYON_MIN, "max": RAYON_MAX},
        "tris": list(TRIS),
        "statuts": [{"valeur": k, "libelle": v} for k, v in STATUTS.items()],
        "tendances": [{"valeur": k, "libelle": v} for k, v in TENDANCES.items()],
        "periode": {"defaut": PERIODE_DEFAUT, "min": PERIODE_MIN, "max": PERIODE_MAX},
        "bareme": bareme(),
    }


# --- recrutement vers les prospects, signaux saisis à la main (étape 5) -------------------------------------

class SignalInvalide(ValueError):
    pass


def _labo_recrutable(con: sqlite3.Connection, siren: str) -> dict:
    trouves = _charger(con, [siren])
    if not trouves:
        raise KeyError(f"labo {siren} introuvable")
    if trouves[0]["opposition_diffusion_commerciale"]:
        raise LaboExclu(f"labo {siren} exclu : opposition à la diffusion commerciale de ses données Sirene")
    return trouves[0]


def prospect_du_labo(con: sqlite3.Connection, siren: str) -> dict | None:
    """Le prospect déjà relié à ce SIREN (colonne siren, sinon SIRET saisi à la main qui commence par lui)."""
    r = con.execute("SELECT * FROM prospect WHERE siren = ?", (siren,)).fetchone()
    if r:
        return dict(r)
    r = con.execute("SELECT * FROM prospect WHERE siren IS NULL AND substr(replace(siret, ' ', ''), 1, 9) = ? "
                    "ORDER BY id LIMIT 1", (siren,)).fetchone()
    return dict(r) if r else None


def recruter(con: sqlite3.Connection, siren: str, *, motif: str = "", siret: str | None = None,
             distance_km: float | None = None, ref_structure: str | None = None) -> tuple[dict, bool]:
    """Ajoute le labo aux prospects (segment labo, sans nom de contact : il se trouve à la main). Idempotent : un
    prospect déjà relié est renvoyé tel quel (seul son SIREN est rempli s'il manquait), jamais écrasé.
    ``siret`` : établissement retenu (le plus proche du point), à défaut le siège. Renvoie (prospect, créé)."""
    labo = _labo_recrutable(con, siren)
    with store.transaction(con):
        existant = prospect_du_labo(con, siren)
        if existant:
            if not existant["siren"]:
                con.execute("UPDATE prospect SET siren = ?, maj_le = ? WHERE id = ?",
                            (siren, store.maintenant(), existant["id"]))
            return dict(con.execute("SELECT * FROM prospect WHERE id = ?", (existant["id"],)).fetchone()), False
        etabs = labo["etablissements"]
        e = next((x for x in etabs if x["siret"] == siret), None) or next((x for x in etabs if x["est_siege"]), None) \
            or (etabs[0] if etabs else {})
        now = store.maintenant()
        cur = con.execute(
            "INSERT INTO prospect (cle, segment, entreprise, code_postal, commune, siret, source, notes, siren, "
            "motif_recrutement, distance_km, ref_structure, recrute_le, cree_le, maj_le) "
            "VALUES (?, 'labo', ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?, ?)",
            (f"sirene|{siren}", labo["nom_commercial"] or labo["nom"], e.get("code_postal") or "",
             e.get("commune") or "", e.get("siret") or "",
             f"Sirene (API Recherche d'entreprises), données du {labo['fetched_at'][:10]}", siren, motif.strip(),
             distance_km, ref_structure, now, now, now))
        return dict(con.execute("SELECT * FROM prospect WHERE id = ?", (cur.lastrowid,)).fetchone()), True


def recruter_lot(con: sqlite3.Connection, labos_: list[dict], *, motif: str = "",
                 ref_structure: str | None = None) -> list[dict]:
    """``labos_`` : [{siren, siret?, distance_km?}]. Un résultat par labo (créé, déjà présent ou refusé)."""
    out = []
    for x in labos_:
        try:
            p, cree = recruter(con, x["siren"], motif=motif, siret=x.get("siret"), distance_km=x.get("distance_km"),
                               ref_structure=ref_structure)
            out.append({"siren": x["siren"], "prospect_id": p["id"], "cree": cree, "erreur": None})
        except (KeyError, LaboExclu) as exc:
            out.append({"siren": x["siren"], "prospect_id": None, "cree": False, "erreur": str(exc.args[0])})
    return out


def signaux(con: sqlite3.Connection, siren: str) -> list[dict]:
    _labo_recrutable(con, siren)
    return store.rows(con.execute("SELECT id, type, valeur, url_source, date, note, cree_le FROM labo_signal "
                                  "WHERE siren = ? ORDER BY date DESC, id DESC", (siren,)))


BODACC_LIBELLE = "BODACC (DILA), annonces commerciales"


def annonces_bodacc(siren: str, annonces: list[dict] | None = None) -> list[dict]:
    """Annonces BODACC archivées d'un labo (R6.4), plus récentes d'abord : jour, famille telle que le BODACC la nomme
    et lien vers l'annonce, jamais le texte (D7 : aucun qualificatif de notre part)."""
    from .ingest import bodacc

    liste = bodacc.annonces_labos() if annonces is None else annonces
    out = [{"id": a["id"], "date": a["dateparution"], "famille": a.get("familleavis_lib") or a.get("familleavis"),
            "type": a.get("typeavis_lib"), "lien": a.get("url_complete")}
           for a in liste if siren in a.get("sirens", ())]
    return sorted(out, key=lambda a: (a["date"] or "", a["id"]), reverse=True)


def sirens_societes(con: sqlite3.Connection) -> list[str]:
    """SIREN des labos présents en société (ni entrepreneur individuel, ni opposition commerciale) : ceux dont les
    annonces BODACC sont archivées (R6.4)."""
    return [r[0] for r in con.execute(
        "SELECT siren FROM labo WHERE present = 1 AND NOT est_entrepreneur_individuel "
        "AND NOT opposition_diffusion_commerciale ORDER BY siren")]


def ajouter_signal(con: sqlite3.Connection, siren: str, *, type: str, source: str, date_: date | None = None,
                   valeur: str = "", note: str = "") -> dict:
    """Signal de prospection active vu à la main (offre d'essai, recrutement commercial…), avec sa source (URL ou
    description) et sa date : donnée saisie, jamais tirée de Sirene ni moissonnée."""
    if type not in TYPES_SIGNAL:
        raise SignalInvalide(f"type de signal inconnu : {type} ({', '.join(TYPES_SIGNAL)})")
    if not source.strip():
        raise SignalInvalide("la source du signal est obligatoire (URL ou description)")
    _labo_recrutable(con, siren)
    cur = con.execute("INSERT INTO labo_signal (siren, type, valeur, url_source, date, note, cree_le) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?)", (siren, type, valeur.strip(), source.strip(),
                                                       (date_ or date.today()).isoformat(), note.strip(),
                                                       store.maintenant()))
    return dict(con.execute("SELECT id, type, valeur, url_source, date, note, cree_le FROM labo_signal WHERE id = ?",
                            (cur.lastrowid,)).fetchone())


def supprimer_signal(con: sqlite3.Connection, id_: int) -> None:
    if not con.execute("DELETE FROM labo_signal WHERE id = ?", (id_,)).rowcount:
        raise KeyError(f"signal {id_} introuvable")
