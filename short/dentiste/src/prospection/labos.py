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
import re
import sqlite3
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

from . import DATA_DIR, geo, store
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
