"""Comparer l'ancienne et la nouvelle adresse d'un déménagement (plan ``plan-amelioration-classement-v2.md``, C2).

Une seule décomposition (numéro, indice, type de voie, nom de voie), reprise de ``enrich.siret.split_address`` qui,
elle, jette l'indice. Les autres lectures d'adresse (``diff``, ``siret``) ne changent pas.

``comparer`` rend une **décision** et le **nom de la règle** qui l'a prise :

- ``correction`` : la même adresse écrite autrement ; le mouvement passe en administratif ;
- ``a_verifier`` : peut-être une correction, peut-être un vrai déménagement ; reste dans « À faire », fiabilité
  « à vérifier » ;
- ``demenagement`` : deux adresses distinctes.

Règles réglées sur le jeu de référence du 15/12/2026 (20 paires vérifiées à la main : **peu de cas**, à revoir à
chaque mesure) :

- même rue, autre numéro : « à vérifier » **quel que soit l'écart**. Des écarts de 2, 19 et 95 étaient des
  renumérotations ou un agrandissement, un écart de 30 un vrai déménagement : l'écart ne décide rien ;
- indice ajouté ou retiré (« 11 » → « 11 bis ») : correction (2 cas sur 2) ;
- type de voie différent : jamais une correction sans la BAN (dans une commune du jeu, un 14 rue et un 14 place du même nom
  existent tous deux) ;
- code postal différent, même rue et même numéro : « à vérifier » (une route peut traverser deux communes).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

from .enrich.siret import ABREVIATIONS

CORRECTION, A_VERIFIER, DEMENAGEMENT = "correction", "a_verifier", "demenagement"

# règle -> décision ; l'ordre est celui de ``comparer``
REGLES = {
    "ancienne_adresse_vide": CORRECTION,       # le RPPS remplit une adresse qu'il laissait vide
    "meme_adresse": CORRECTION,                # même numéro, même indice, même voie à l'orthographe ou au bâtiment près
    "voie_completee": CORRECTION,              # sans numéro des deux côtés, nom complété (lieu-dit)
    "numero_ajoute": CORRECTION,               # numéro ajouté (ou retiré) à la même voie
    "indice_ajoute": CORRECTION,               # « 11 » → « 11 bis »
    "meme_voie_autre_numero": A_VERIFIER,
    "type_de_voie_different": A_VERIFIER,      # même numéro, « route » → « avenue » : la BAN peut trancher (C5)
    "type_et_numero_differents": A_VERIFIER,
    "code_postal_seul": A_VERIFIER,            # même adresse, autre code postal
    "meme_adresse_ban": CORRECTION,            # une des trois règles ci-dessus, même point adresse de la BAN (``ban.py``)
    "autre_voie": DEMENAGEMENT,
    "autre_commune": DEMENAGEMENT,
}

TYPES_VOIE = {
    "RUE", "AVENUE", "BOULEVARD", "PLACE", "CHEMIN", "ROUTE", "ALLEE", "IMPASSE", "QUAI", "FAUBOURG", "COURS",
    "SQUARE", "PROMENADE", "RESIDENCE", "LOTISSEMENT", "DOMAINE", "HAMEAU", "LIEU", "LIEUDIT", "MONTEE", "PASSAGE",
    "SENTIER", "VOIE", "ESPLANADE", "PARVIS", "QUARTIER", "CITE", "TRAVERSE", "RUELLE", "CLOS", "VILLA", "ROND",
    "ROCADE", "CHAUSSEE", "VENELLE", "MAIL", "ZA", "ZI", "ZAC", "PARC", "CHE", "SENTE",
}
_TYPES_ABREGES = {"BD": "BOULEVARD", "BLD": "BOULEVARD", "BOUL": "BOULEVARD", "AV": "AVENUE", "AVE": "AVENUE",
                  "R": "RUE", "PL": "PLACE", "CH": "CHEMIN", "CHE": "CHEMIN", "RTE": "ROUTE", "ALL": "ALLEE",
                  "IMP": "IMPASSE", "QU": "QUAI", "QUA": "QUAI", "FG": "FAUBOURG", "FBG": "FAUBOURG", "CRS": "COURS",
                  "SQ": "SQUARE", "PROM": "PROMENADE", "RES": "RESIDENCE", "LOT": "LOTISSEMENT", "DOM": "DOMAINE",
                  "HAM": "HAMEAU", "LD": "LIEUDIT", "PAS": "PASSAGE", "PASS": "PASSAGE", "CHS": "CHAUSSEE",
                  "TRA": "TRAVERSE", "ESP": "ESPLANADE"}
_INDICES = {"B": "BIS", "BIS": "BIS", "T": "TER", "TER": "TER", "Q": "QUATER", "QUATER": "QUATER"}
_MOTS_VIDES = {"DE", "DU", "DES", "LA", "LE", "LES", "L", "D", "AU", "AUX", "ET"}
SEUIL_VOIE = 0.85             # hypothèse : « Villemur » / « Villmemur » passent, « Belfort » / « Brest » non


@dataclass(frozen=True)
class Adresse:
    numero: int | None
    indice: str | None        # BIS, TER, QUATER ou une lettre
    type_voie: str | None
    voie: str                 # nom de voie, mots vides retirés
    code_postal: str


def _plain(x: str | None) -> str:
    x = unicodedata.normalize("NFKD", x or "").encode("ascii", "ignore").decode().upper()
    x = re.sub(r"(?<=[DL])[¿?'’](?=\w)", " ", x)
    return re.sub(r"[^A-Z0-9]+", " ", x).strip()


def decomposer(adresse: str | None, code_postal: str | None = None) -> Adresse:
    mots = _plain(adresse).split()
    numero = indice = type_voie = None
    if (mots and (colle := re.fullmatch(r"(\d+)([A-Z]+)", mots[0]))
            and (colle[2] in _INDICES or len(colle[2]) == 1) and colle[2] not in _TYPES_ABREGES):
        mots[0:1] = [colle[1], colle[2]]                     # « 51C », « 2T », « 11B »
    if mots and mots[0].isdigit():
        numero = int(mots.pop(0))
        if mots and mots[0].isdigit():                       # « 12-14 rue » : la plage garde son premier numéro
            mots.pop(0)
        if mots and (mots[0] in _INDICES or (len(mots[0]) == 1 and mots[0] not in _TYPES_ABREGES and len(mots) > 1)):
            mot = mots.pop(0)
            indice = _INDICES.get(mot, mot)
    while mots and (t := _TYPES_ABREGES.get(mots[0], mots[0])) in TYPES_VOIE:
        if t == "LIEU" and len(mots) > 1 and mots[1] == "DIT":
            mots.pop(0)
            t = "LIEUDIT"
        type_voie = type_voie or t                           # « RUE RUE MICHEL CHASLES » : le type une fois
        mots.pop(0)
    voie = " ".join(ABREVIATIONS.get(m, m) for m in mots if m not in _MOTS_VIDES)
    return Adresse(numero, indice, type_voie, voie, (code_postal or "").strip())


def _meme_voie(a: str, b: str) -> bool:
    """À l'orthographe près, ou un bâtiment / un complément ajouté à la fin du nom."""
    if not a or not b:
        return False
    if a == b:
        return True
    court, long_ = sorted((a, b), key=len)
    if len(court) >= 4 and long_.startswith(court + " "):
        return True
    return SequenceMatcher(None, a, b).ratio() >= SEUIL_VOIE


def comparer(avant: str | None, cp_avant: str | None, apres: str | None, cp_apres: str | None) -> tuple[str, str]:
    """(décision, règle) pour un déménagement de ``avant`` vers ``apres``. Rien sur la distance : elle n'est jamais
    le seul critère."""
    a, b = decomposer(avant, cp_avant), decomposer(apres, cp_apres)
    if not a.voie and a.numero is None:
        regle = "ancienne_adresse_vide"
    elif not _meme_voie(a.voie, b.voie):
        regle = "autre_voie" if a.code_postal == b.code_postal else "autre_commune"
    elif a.code_postal != b.code_postal:
        regle = ("code_postal_seul" if (a.numero, a.indice) == (b.numero, b.indice) and a.type_voie == b.type_voie
                 else "autre_commune")
    elif a.type_voie and b.type_voie and a.type_voie != b.type_voie:
        regle = "type_de_voie_different" if (a.numero, a.indice) == (b.numero, b.indice) else "type_et_numero_differents"
    elif a.numero is None and b.numero is None:
        regle = "meme_adresse" if a.voie == b.voie else "voie_completee"
    elif a.numero is None or b.numero is None:
        regle = "numero_ajoute"
    elif a.numero != b.numero:
        regle = "meme_voie_autre_numero"
    elif a.indice != b.indice:
        regle = "indice_ajoute"
    else:
        regle = "meme_adresse"
    return REGLES[regle], regle

