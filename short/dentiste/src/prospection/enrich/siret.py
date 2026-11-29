"""SIRET manquant : API Recherche d'entreprises (gratuite, 7 requêtes/s par IP), §3.4 priorité 1.

Pour chaque structure sans SIRET RPPS (hors centres de santé, traités par FINESS), on cherche
successivement : raison sociale, enseigne, puis le nom de chaque décideur, au code postal du RPPS
et avec le code NAF 86.23Z. Une valeur n'est acceptée que si :

- **un seul** établissement actif ressort à ce code postal, toutes réponses confondues ;
- son adresse concorde avec celle du RPPS (même numéro de voie, nom de voie proche :
  ``SEUIL_ADRESSE``, **hypothèse** à calibrer) ;
- l'unité légale ne s'oppose pas à la diffusion commerciale de ses données.

Sinon rien n'est ajouté (valeur douteuse = non livrée) et le motif est noté dans ``siret_essais``.
Réponses mises en cache dans ``data/cache/recherche-entreprises/`` : relancer ne refait pas les appels.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
import unicodedata
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

import duckdb
import httpx

from .. import DATA_DIR
from ..archive import USER_AGENT
from . import add_rows

log = logging.getLogger(__name__)

API = "https://recherche-entreprises.api.gouv.fr/search"
METHODE = "api_recherche_entreprises"
SOURCE = "API Recherche d'entreprises (Sirene)"
NAF_DENTISTE = "86.23Z"
MIN_INTERVAL = 1 / 7          # 7 requêtes/s par IP
SEUIL_ADRESSE = 0.6           # hypothèse : ratio de similarité du nom de voie
CACHE_DIR = DATA_DIR / "cache" / "recherche-entreprises"

ABREVIATIONS = {
    "AV": "AVENUE", "AVE": "AVENUE", "BD": "BOULEVARD", "BLD": "BOULEVARD", "R": "RUE", "PL": "PLACE",
    "CHE": "CHEMIN", "CH": "CHEMIN", "RTE": "ROUTE", "ALL": "ALLEE", "IMP": "IMPASSE", "QU": "QUAI",
    "QUA": "QUAI", "FG": "FAUBOURG", "FBG": "FAUBOURG", "CRS": "COURS", "SQ": "SQUARE", "PROM": "PROMENADE",
    "RES": "RESIDENCE", "LOT": "LOTISSEMENT", "ST": "SAINT", "STE": "SAINTE", "GAL": "GENERAL", "DR": "DOCTEUR",
}
INDICES = {"B", "BIS", "T", "TER", "Q", "QUATER"}


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", " ", text.upper()).strip()


def split_address(text: str | None, code_postal: str | None = None) -> tuple[str | None, str]:
    """(numéro de voie, nom de voie normalisé) ; coupe au code postal s'il est présent."""
    t = _plain(text or "")
    if code_postal and code_postal in t:
        t = t[: t.index(code_postal)].strip()
    tokens = t.split()
    num = None
    colle = re.fullmatch(r"(\d+)(B|BIS|T|TER|Q|QUATER)", tokens[0]) if tokens else None
    if colle:                                   # « 1T COURS ... » : indice colle au numéro
        tokens[0:1] = [colle.group(1), colle.group(2)]
    if tokens and tokens[0].isdigit():
        num = tokens.pop(0).lstrip("0") or "0"      # « 08 RUE » = « 8 RUE »
        if tokens and tokens[0] in INDICES:
            tokens.pop(0)
    return num, " ".join(ABREVIATIONS.get(tok, tok) for tok in tokens)


def address_match(rpps_adresse: str | None, api_adresse: str | None, code_postal: str | None) -> bool:
    n1, v1 = split_address(rpps_adresse)
    n2, v2 = split_address(api_adresse, code_postal)
    if not v1 or not v2:
        return False
    if n1 and n2 and n1 != n2:
        return False
    return SequenceMatcher(None, v1, v2).ratio() >= SEUIL_ADRESSE


def choose(response: dict, *, code_postal: str, adresse: str | None) -> tuple[str | None, str]:
    """(SIRET accepté ou None, motif)."""
    found = {}
    for r in response.get("results") or []:
        for e in r.get("matching_etablissements") or []:
            if e.get("code_postal") == code_postal and e.get("etat_administratif") == "A" and e.get("siret"):
                found[e["siret"]] = (r, e)
    if not found:
        return None, "aucun établissement actif au code postal"
    if len(found) > 1:
        return None, "plusieurs établissements"
    (siret, (r, e)), = found.items()
    if r.get("opposition_diffusion_commerciale"):
        return None, "opposition à la diffusion commerciale"
    if not address_match(adresse, e.get("adresse"), code_postal):
        return None, "adresse discordante"
    return siret, "accepté"


def _attente(resp: httpx.Response, *, defaut: float, maximum: float = 120) -> float:
    """Secondes à attendre avant de réessayer : l'en-tête ``Retry-After`` (en secondes) s'il est présent
    (règle de l'API sur le 429), sinon ``defaut``."""
    try:
        return min(max(float(resp.headers.get("Retry-After", "")), 0), maximum)
    except ValueError:
        return defaut


class Client:
    """Appels limités en débit, avec cache disque (une réponse par jeu de paramètres)."""

    def __init__(self, *, network: bool = True, cache_dir: Path | None = None, http: httpx.Client | None = None,
                 min_interval: float = MIN_INTERVAL):
        self.network = network
        self.cache_dir = cache_dir or CACHE_DIR
        self.http = http
        self.min_interval = min_interval
        self._last = 0.0
        self.calls = 0

    def _path(self, params: dict) -> Path:
        key = json.dumps(params, sort_keys=True, ensure_ascii=False)
        return self.cache_dir / f"{hashlib.sha1(key.encode()).hexdigest()}.json"

    def search(self, params: dict) -> dict | None:
        path = self._path(params)
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        if not self.network:
            return None
        http = self.http or httpx
        for attempt in range(6):
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                resp = http.get(API, params=params, timeout=20, headers={"User-Agent": USER_AGENT})
            except httpx.TransportError as exc:
                log.warning("API Recherche d'entreprises : %s (essai %d)", exc.__class__.__name__, attempt + 1)
                time.sleep(2 * (attempt + 1))
                continue
            self.calls += 1
            if resp.status_code == 429 or resp.status_code >= 500:
                time.sleep(_attente(resp, defaut=2 * (attempt + 1)))
                continue
            if resp.status_code == 400:  # requête refusée (ex. texte trop court) : réponse vide mise en cache
                data = {"results": [], "erreur": resp.text[:200]}
            else:
                resp.raise_for_status()
                data = resp.json()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return data
        log.warning("API Recherche d'entreprises : abandon pour %s", params.get("q"))
        return None


def queries(row: dict) -> list[str]:
    out = []
    for q in (row.get("raison_sociale"), row.get("enseigne")):
        if q and len(_plain(q)) >= 3:
            out.append(q)
    for p in row.get("decideurs") or []:
        name = " ".join(x for x in (p.get("prenom"), p.get("nom")) if x)
        if len(_plain(name)) >= 3:
            out.append(name)
    seen, uniq = set(), []
    for q in out:
        k = _plain(q)
        if k not in seen:
            seen.add(k)
            uniq.append(q)
    return uniq


def enrich(con: duckdb.DuckDBPyConnection, *, departements: list[str] | None = None, network: bool = True,
           client: Client | None = None, table: str = "structures", today: date | None = None) -> dict[str, int]:
    """Cherche le SIRET des structures sans SIRET RPPS. Renvoie les comptes par motif."""
    client = client or Client(network=network)
    today = today or date.today()
    where = "siret_rpps IS NULL AND NOT est_centre AND code_postal IS NOT NULL"
    if departements:
        where += " AND departement IN (" + ", ".join(f"'{d}'" for d in departements) + ")"
    rel = con.sql(f"""
        SELECT s.id_structure, s.raison_sociale, s.enseigne, s.adresse, s.code_postal,
               s.decideurs_liste AS decideurs
        FROM {table} s WHERE {where} ORDER BY s.id_structure
    """)
    cols = rel.columns
    rows = [dict(zip(cols, r)) for r in rel.fetchall()]
    con.execute("CREATE OR REPLACE TABLE siret_essais (id_structure VARCHAR, motif VARCHAR, siret VARCHAR, requetes INTEGER)")
    added, essais, counts = [], [], {}
    for i, row in enumerate(rows, 1):
        motif, siret, n = "aucune requête possible", None, 0
        for q in queries(row):
            params = {"q": q, "code_postal": row["code_postal"], "activite_principale": NAF_DENTISTE,
                      "per_page": 10}
            data = client.search(params)
            n += 1
            if data is None:
                motif = "non interrogé (hors ligne)"
                continue
            siret, motif = choose(data, code_postal=row["code_postal"], adresse=row["adresse"])
            if siret:
                break
        counts[motif] = counts.get(motif, 0) + 1
        essais.append((row["id_structure"], motif, siret, n))
        if siret:
            added.append((row["id_structure"], "siret", siret, SOURCE, METHODE, today, "A"))
        if i % 200 == 0:
            log.info("SIRET : %d/%d structures, %d trouvés, %d appels", i, len(rows), len(added), client.calls)
    if essais:
        con.executemany("INSERT INTO siret_essais VALUES (?, ?, ?, ?)", essais)
    add_rows(con, added)
    return counts
