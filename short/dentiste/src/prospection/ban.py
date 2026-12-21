"""Base adresse nationale, réduite au nécessaire (``plans/plan-amelioration-classement-v2.md``, C5).

Trois usages seulement :

- déménagement dont seul le **code postal** change, ou le **type de voie** (avec ou sans le numéro) : si la BAN
  rattache les deux adresses au **même point adresse** (même identifiant, type « housenumber »), c'est la même
  adresse : correction (règle ``meme_adresse_ban``), pour tous les lecteurs (``historique._corrections`` et
  ``mouvements``). Une adresse qui n'existe pas est rattachée par la BAN à la plus proche qui existe, avec un score
  plus bas (essai du 15/12/2026 : « 20 rue » pour un « 20 avenue » : 0,65 ; « 20 boulevard » : 0,37) ; deux adresses
  qui existent toutes deux (un 14 rue et un 14 place du même nom) ont deux identifiants : rien ne change ;
- **commune inconnue** : la commune du point trouvé, si le score est suffisant et le code postal le même ;
- **distance en mètres** entre les deux adresses d'un déménagement géocodé : une information (colonne
  ``distance_adresses_m``), jamais un critère.

La BAN dit qu'une adresse existe, pas que le praticien y est : elle ne relève jamais une fiabilité.

**Lecture : cache seulement**, jamais de réseau en lisant les mouvements. ``completer`` (commande ``prospection ban``)
géocode les adresses utiles qui manquent au cache ``data/cache/ban/geocodage.json``. **Seules des adresses sont
envoyées** (adresse et code postal ; jamais un nom, un numéro RPPS ou un téléphone) au service de l'IGN
``data.geopf.fr/geocodage`` (50 requêtes par seconde et par adresse IP au plus ; on en fait 10).
"""

from __future__ import annotations

import json
import logging
import math
import re
import time
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Iterable

from . import DATA_DIR, adresses

log = logging.getLogger(__name__)

URL = "https://data.geopf.fr/geocodage/search"
USER_AGENT = "prospection-geocodage/0.1"
PAR_SECONDE = 10
REGLES = ("code_postal_seul", "type_de_voie_different", "type_et_numero_differents")   # tranchées par la BAN
REGLE = "meme_adresse_ban"
SCORE_EXACT = 0.8         # hypothèse : au-delà, l'adresse est trouvée telle quelle
SCORE_RATTACHE = 0.3      # hypothèse : l'autre, rattachée au même point, au moins à ce score
SCORE_COMMUNE = 0.6       # hypothèse : assez sûr pour en déduire la commune
SOURCE_COMMUNE = "adresse géocodée (BAN)"


@dataclass(frozen=True)
class Resultat:
    id: str
    type: str             # housenumber, street, locality, municipality
    score: float
    label: str
    code_postal: str
    code_commune: str
    commune: str
    lat: float
    lon: float


def fichier():
    return DATA_DIR / "cache" / "ban" / "geocodage.json"


def _propre(x: str | None) -> str:
    return re.sub(r"\s+", " ", re.sub(r"(?<=[dlDL])[¿?](?=\w)", "'", x or "")).strip()


def cle(adresse: str | None, code_postal: str | None) -> str | None:
    a = _propre(adresse)
    return f"{a.upper()}|{code_postal}" if a and code_postal else None


@lru_cache(maxsize=4)
def _lire(_mtime: float) -> dict[str, Resultat | None]:
    brut = json.loads(fichier().read_text(encoding="utf-8"))
    return {k: Resultat(**v) if v else None for k, v in brut.items()}


def cache() -> dict[str, Resultat | None]:
    """{clé : résultat, ou None si la BAN n'a rien trouvé} ; vide sans fichier."""
    f = fichier()
    return _lire(f.stat().st_mtime) if f.exists() else {}


def resultat(adresse: str | None, code_postal: str | None) -> Resultat | None:
    k = cle(adresse, code_postal)
    return cache().get(k) if k else None


def _telle_quelle(adresse: str | None, code_postal: str | None, r: Resultat) -> bool:
    """Adresse trouvée telle quelle : score élevé, ou même adresse que le point trouvé au sens d'``adresses.comparer``
    (orthographe près : « avenue de Villmemur » pour « Avenue de Villemur »)."""
    nom = r.label.removesuffix(f" {r.code_postal} {r.commune}")
    return r.score >= SCORE_EXACT or adresses.comparer(adresse, code_postal, nom, r.code_postal)[1] == "meme_adresse"


def meme_point(avant: str | None, cp_avant: str | None, apres: str | None, cp_apres: str | None) -> bool:
    """Les deux adresses rattachées au même point adresse de la BAN, l'une trouvée telle quelle."""
    a, b = resultat(avant, cp_avant), resultat(apres, cp_apres)
    return bool(a and b and a.type == b.type == "housenumber" and a.id == b.id
                and min(a.score, b.score) >= SCORE_RATTACHE
                and (_telle_quelle(avant, cp_avant, a) or _telle_quelle(apres, cp_apres, b)))


def comparer(avant: str | None, cp_avant: str | None, apres: str | None, cp_apres: str | None) -> tuple[str, str]:
    """``adresses.comparer``, puis la BAN pour les règles qu'elle peut trancher (cache seulement)."""
    decision, regle = adresses.comparer(avant, cp_avant, apres, cp_apres)
    if regle in REGLES and meme_point(avant, cp_avant, apres, cp_apres):
        return adresses.CORRECTION, REGLE
    return decision, regle


def commune(adresse: str | None, code_postal: str | None) -> tuple[str, str] | None:
    """(code INSEE, nom) du point trouvé, si le score suffit et que le code postal est le même."""
    r = resultat(adresse, code_postal)
    if r and r.type in ("housenumber", "street", "locality") and r.score >= SCORE_COMMUNE \
            and r.code_postal == code_postal and r.code_commune:
        return r.code_commune, r.commune
    return None


def distance_m(avant: str | None, cp_avant: str | None, apres: str | None, cp_apres: str | None) -> int | None:
    """Distance entre deux adresses trouvées au numéro près, en mètres (information seulement)."""
    a, b = resultat(avant, cp_avant), resultat(apres, cp_apres)
    if not (a and b and a.type == b.type == "housenumber"):
        return None
    p1, p2 = math.radians(a.lat), math.radians(b.lat)
    h = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b.lon - a.lon) / 2) ** 2)
    return round(2 * 6_371_000 * math.asin(math.sqrt(h)))


def a_geocoder(lignes: Iterable[dict]) -> list[tuple[str | None, str | None]]:
    """Adresses utiles de lignes de ``mouvements.lister`` : les deux adresses d'un déménagement que la BAN peut
    trancher, l'adresse d'une ligne sans commune."""
    out = []
    for m in lignes:
        if m.get("regle_classement") in (*REGLES, REGLE):
            out += [(m["ancienne_adresse"], m["ancien_code_postal"]), (m["adresse"], m["code_postal"])]
        if not m.get("commune") or m.get("commune_source") == SOURCE_COMMUNE:
            out.append((m["adresse"], m["code_postal"]))
    return out


def _interroger(client, adresse: str, code_postal: str) -> Resultat | None:
    r = client.get(URL, params={"q": adresse, "postcode": code_postal, "limit": 1, "index": "address"})
    r.raise_for_status()
    features = r.json().get("features") or []
    if not features:
        return None
    p, (lon, lat) = features[0]["properties"], features[0]["geometry"]["coordinates"]
    return Resultat(p.get("id") or "", p.get("type") or "", float(p.get("score") or 0), p.get("label") or "",
                    p.get("postcode") or "", p.get("citycode") or "", p.get("city") or "", lat, lon)


def completer(paires: Iterable[tuple[str | None, str | None]]) -> dict[str, int]:
    """Géocode les (adresse, code postal) absents du cache ; renvoie {demandees, deja, trouvees, introuvables}."""
    import httpx

    connu = dict(cache())
    voulues, deja = {}, set()
    for adresse, cp in paires:
        if (k := cle(adresse, cp)) and k in connu:
            deja.add(k)
        elif k:
            voulues[k] = (_propre(adresse), cp)
    n = {"demandees": len(voulues), "deja": len(deja), "trouvees": 0, "introuvables": 0}
    if not voulues:
        return n
    try:
        with httpx.Client(timeout=20, headers={"User-Agent": USER_AGENT}) as client:
            for k, (adresse, cp) in voulues.items():
                debut = time.monotonic()
                connu[k] = _essayer(client, adresse, cp)
                n["trouvees" if connu[k] else "introuvables"] += 1
                time.sleep(max(0.0, 1 / PAR_SECONDE - (time.monotonic() - debut)))
    finally:                                       # une coupure ne perd pas les réponses déjà reçues
        _ecrire(connu)
    return n


def _essayer(client, adresse: str, cp: str, essais: int = 6) -> Resultat | None:
    """``_interroger`` avec nouvel essai sur erreur passagère (5xx, 429, réseau) ; 400 = adresse illisible."""
    import httpx

    for essai in range(essais):
        try:
            return _interroger(client, adresse, cp)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 400:
                return None
            if exc.response.status_code < 500 and exc.response.status_code != 429 or essai == essais - 1:
                raise
        except httpx.TransportError:
            if essai == essais - 1:
                raise
        time.sleep(min(60, 2 ** essai))
    return None


def _ecrire(connu: dict) -> None:
    f = fichier()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({k: asdict(v) if v else None for k, v in connu.items()}, ensure_ascii=False, indent=0),
                   encoding="utf-8")
    tmp.replace(f)
