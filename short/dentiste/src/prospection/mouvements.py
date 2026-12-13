"""Vue lisible de l'historique pour un gérant de labo (plans/plan-export-historique-labo.md, lot 1 : H1 et H2).

``historique.evenements()`` donne les événements RPPS bruts ; la page Recrutement, le fichier client et les
mesures K0 en dépendent, elle n'est donc pas modifiée. Ce module les reprend et y ajoute, **à la lecture** (rien à
reconstruire quand le labo change de commune) :

- la **commune** quand le RPPS la laisse vide (``Communes.resoudre``), et d'où elle vient ;
- le **nom** du praticien à la place de son numéro RPPS, et la raison sociale à la place de l'identifiant de
  structure, jusque dans ``detail`` ;
- des **téléphones** lisibles, la raison d'un numéro absent, l'ancien cabinet et son numéro ;
- la **zone** du labo : distance à vol d'oiseau entre centres de communes ; une ligne est gardée si l'ancienne **ou**
  la nouvelle adresse est dans la zone ;
- la **liste d'opposition**.

Deux versions : ``client`` (défaut) retire les lignes opposées et ne contient **aucun numéro RPPS** (décision D6 de
la v4.13, en attente de l'avocat) ; ``interne`` garde tout et signale les oppositions. La fusion « un praticien, une
ligne » est le lot 2.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Literal

import duckdb

from . import DATA_DIR, categories, geo, historique, opposition
from .enrich.phones import national
from .ingest import ameli

log = logging.getLogger(__name__)

VERSIONS = ("client", "interne")
RAYON_DEFAUT = 40
# Réutilisation de l'annuaire santé Ameli : question posée à l'avocat. À False, la commune ne vient que du RPPS et du
# référentiel des communes (les lignes restantes sont placées au centre de leur code postal).
COMMUNE_AMELI = True


# --- textes -----------------------------------------------------------------------------------------

def _alnum(x: str | None) -> str:
    x = unicodedata.normalize("NFKD", x or "").encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]", "", x)


def _rue(adresse: str | None) -> str:
    """Nom de la voie sans son numéro : « 23 bis rue de Champagne » -> « RUEDECHAMPAGNE »."""
    x = unicodedata.normalize("NFKD", adresse or "").encode("ascii", "ignore").decode().upper()
    return _alnum(re.sub(r"^\s*\d+\s*(?:(?:BIS|TER|QUATER|[A-Z])\b)?", "", x))


def _propre(x: str | None) -> str:
    """Apostrophe mal encodée par l'ANS : « Route d¿Avignon » -> « Route d'Avignon »."""
    return re.sub(r"(?<=[dlDL])[¿?](?=\w)", "'", x or "").strip()


def _adresse(adresse: str | None, code_postal: str | None, commune: str | None) -> str:
    return ", ".join(x for x in (_propre(adresse), " ".join(y for y in (code_postal, commune) if y)) if x)


# --- commune ----------------------------------------------------------------------------------------

class Communes:
    """Commune d'une adresse dont le RPPS ne donne que le code postal. Dans l'ordre : le code postal n'a qu'une
    commune (ou qu'un arrondissement de Paris, Lyon, Marseille) ; la même adresse, puis la même rue, ailleurs dans le
    RPPS ; la même adresse dans l'annuaire santé Ameli. Plusieurs communes possibles : aucune n'est choisie."""

    def __init__(self, rpps: Iterable[tuple[str, str, str]] = (), ameli_: Iterable[tuple[str, str, str]] = (),
                 ref: dict[str, dict] | None = None):
        """``rpps`` : (code postal, adresse, code commune) ; ``ameli_`` : (code postal, adresse, nom de ville)."""
        self.ref = geo.communes() if ref is None else ref
        self.cp: dict[str, set[str]] = {}
        arrondissements: dict[str, set[str]] = {}
        for code, c in self.ref.items():
            cible = arrondissements if re.match(geo.ARRONDISSEMENTS, code) else self.cp
            for p in c.get("codes_postaux") or []:
                cible.setdefault(p, set()).add(code)
        self.cp.update(arrondissements)
        self.adresse: dict[tuple[str, str], set[str]] = {}
        self.rue: dict[tuple[str, str], set[str]] = {}
        for p, a, code in rpps:
            if code not in self.ref:
                continue
            if v := _alnum(a):
                self.adresse.setdefault((p, v), set()).add(code)
            if len(v := _rue(a)) > 6:
                self.rue.setdefault((p, v), set()).add(code)
        self.ameli: dict[tuple[str, str], set[str]] = {}
        for p, a, ville in ameli_:
            codes = {c for c in self.cp.get(p, ()) if self._nom(self.ref[c]["nom"]) == self._nom(ville)}
            if (v := _alnum(a)) and codes:
                self.ameli.setdefault((p, v), set()).update(codes)

    @staticmethod
    def _nom(x: str) -> str:
        x = unicodedata.normalize("NFKD", x or "").encode("ascii", "ignore").decode().upper()
        return _alnum(re.sub(r"\bSTE\b", "SAINTE", re.sub(r"\bST\b", "SAINT", x)))

    def resoudre(self, code_postal: str | None, adresse: str | None, code: str | None = None,
                 nom: str | None = None) -> tuple[str | None, str | None, str | None]:
        """(code INSEE, nom, d'où vient la commune) ; (None, None, None) si elle reste inconnue."""
        # code postal et commune de départements différents, hors codes postaux à cheval : le RPPS se contredit (adresse
        # changée, commune gardée), le code postal est le plus sûr des deux
        if code and code_postal and code_postal not in self.ref.get(code, {}).get("codes_postaux", [code_postal]) \
                and geo.departement(code) != geo.departement(None, code_postal):
            code = nom = None
        if code or nom:
            return code, nom or self.ref.get(code or "", {}).get("nom"), "RPPS"
        p = code_postal or ""
        for source, codes in (("code postal d'une seule commune", self.cp.get(p)),
                              ("même adresse dans le RPPS", self.adresse.get((p, _alnum(_propre(adresse))))),
                              ("même rue dans le RPPS", self.rue.get((p, _rue(_propre(adresse))))),
                              ("même adresse dans l'annuaire santé Ameli", self.ameli.get((p, _alnum(_propre(adresse)))))):
            if codes and len(codes) == 1:
                c = next(iter(codes))
                return c, self.ref[c]["nom"], source
        return None, None, None

    def point(self, code: str | None, code_postal: str | None) -> tuple[float, float, str] | None:
        """(lat, lon, « commune » ou « code postal ») : centre de la commune, à défaut moyenne de celles du code
        postal ; None si les deux sont inconnus."""
        if c := self.ref.get(code or ""):
            return c["lat"], c["lon"], "commune"
        codes = self.cp.get(code_postal or "")
        if not codes:
            return None
        pts = [self.ref[c] for c in codes]
        return sum(p["lat"] for p in pts) / len(pts), sum(p["lon"] for p in pts) / len(pts), "code postal"


@lru_cache(maxsize=2)
def _communes_version(structures: str, _modifie: int, dossier_ameli: str | None) -> Communes:
    con = duckdb.connect()
    try:
        cols = {c[0] for c in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{structures}')").fetchall()}
        rpps = con.execute(f"SELECT code_postal, adresse, code_commune FROM read_parquet('{structures}') WHERE "
                           "code_commune IS NOT NULL AND code_postal IS NOT NULL").fetchall() if "code_commune" in cols else []
        villes: list[tuple] = []
        if dossier_ameli:
            t, _ = ameli.load_ps(con, Path(dossier_ameli))
            villes = con.execute(f"SELECT DISTINCT code_postal, voie, ville FROM {t} WHERE voie IS NOT NULL "
                                 "AND ville IS NOT NULL").fetchall()
        return Communes(rpps, villes)
    finally:
        con.close()


def communes() -> Communes:
    """Résolveur de la version courante de l'historique, gardé en mémoire."""
    d = historique.courant()
    if not d:
        return Communes()
    p = d / "structure.parquet"
    snaps = ameli.snapshots() if COMMUNE_AMELI else []
    return _communes_version(str(p), p.stat().st_mtime_ns, str(snaps[-1]) if snaps else None)


# --- zone du labo -----------------------------------------------------------------------------------

@dataclass(frozen=True)
class Zone:
    code_commune: str
    rayon_km: float = RAYON_DEFAUT

    def centre(self, c: Communes) -> dict:
        if self.code_commune not in c.ref:
            raise ValueError(f"commune inconnue : {self.code_commune} (code INSEE attendu)")
        return c.ref[self.code_commune]

    def libelle(self, c: Communes) -> str:
        return f"{self.rayon_km:g} km autour {geo.de_lieu(self.centre(c)['nom'])} (à vol d'oiseau, entre centres de communes)"


# --- lecture ----------------------------------------------------------------------------------------

_RPPS = re.compile(r"[^:;(|]*\(RPPS (\d{11})\)|\b(1\d{10})\b")
_REFORMULE = (("arrivée de Dr ", "arrivée du Dr "), ("collaborateur ou salarié, mode L)", "collaborateur libéral)"), ("collaborateur ou salarié, mode S)", "salarié)"),
              ("(décideur, mode L)", "(titulaire ou associé)"), ("(décideur)", "(titulaire ou associé)"),
              (", où il reste (second lieu)", ", toujours un de ses lieux d'exercice"))
_STRUCTURE = re.compile(r"\b(?:R\d{14}|F[0-9A-Z]{9})\b")
_FIN_ADRESSE = re.compile(r"([^,|;:]+), (\d{5})(?=\s*(?:$|[|;]))")
_CHAMPS = ("id_structure", "raison_sociale", "enseigne", "adresse", "code_postal", "code_commune", "commune",
           "telephone_rpps", "siret_rpps", "rpps_decideurs", "rpps_praticiens")


def _structures(con: duckdb.DuckDBPyConnection, source: str, ids: Iterable[str] | None = None) -> dict[str, dict]:
    """Structures d'un parquet, par identifiant ; une colonne absente (historiques fictifs) vaut None."""
    cols = {c[0] for c in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{source}')").fetchall()}
    sel = ", ".join(c if c in cols else f"NULL AS {c}" for c in _CHAMPS)
    sql, params = f"SELECT {sel} FROM read_parquet('{source}')", []
    if ids is not None:
        sql, params = sql + " WHERE list_contains(?, id_structure)", [list(ids)]
    return {r[0]: dict(zip(_CHAMPS, r)) for r in con.execute(sql, params).fetchall()}


def _noms(con: duckdb.DuckDBPyConnection, structures: str, numeros: set[str]) -> dict[str, str]:
    """« Dr Prénom NOM » de chaque numéro RPPS. Les activités archivées donnent « PRÉNOM NOM » d'un bloc ; la
    coupure entre les deux vient de ``praticiens_liste``. Coupure inconnue : le nom est gardé tel quel."""
    if not numeros:
        return {}
    bruts = dict(con.execute(f"SELECT rpps, nom FROM {historique._noms()} WHERE nom IS NOT NULL AND list_contains(?, rpps)",
                             [list(numeros)]).fetchall())
    cols = {c[0] for c in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{structures}')").fetchall()}
    coupures: dict[str, tuple[str, str]] = {}
    # la version courante ne garde que la dernière présence : les extractions sont lues pour les rares noms absents
    extraits = [str(p) for p in sorted((historique.racine() / "snapshots").glob("*/structures.parquet"))]
    for fichiers in ([structures], extraits):
        manquants = [n for n in bruts.values() if n not in coupures]
        if "praticiens_liste" in cols and manquants and fichiers:
            coupures.update({k: (p, n) for k, p, n in con.execute(
                "SELECT DISTINCT concat_ws(' ', p.prenom, p.nom) AS k, p.prenom, p.nom FROM (SELECT unnest(praticiens_liste) "
                f"AS p FROM read_parquet({fichiers}, union_by_name = true)) WHERE list_contains(?, k)",
                [manquants]).fetchall()})
    out = {}
    for numero, brut in bruts.items():
        prenom, nom = coupures.get(brut, (None, None))
        out[numero] = f"Dr {prenom.title()} {nom}" if prenom and nom else f"Dr {brut}"
    return out


class _Opposition:
    def __init__(self, structures: dict[str, dict], chemins: Iterable[Path | None]):
        con = duckdb.connect()
        try:
            opposition.load(con, chemins)
            lignes = con.execute("SELECT rpps, id_structure, siret FROM opposition").fetchall()
        finally:
            con.close()
        self.rpps = {r for r, _, _ in lignes if r}
        sirets = {s for _, _, s in lignes if s}
        self.ids = {i for _, i, _ in lignes if i} | {
            i for i, s in structures.items() if (s["siret_rpps"] and s["siret_rpps"] in sirets)
            or self.rpps & set(s["rpps_praticiens"] or ()) or self.rpps & set(s["rpps_decideurs"] or ())}
        # le RPPS ne donne pas toujours le SIRET : une telle opposition ne peut pas être reconnue ici
        self.sirets_inconnus = len(sirets - {s["siret_rpps"] for s in structures.values()})
        # structure opposée citée en toutes lettres dans le « détail » d'une autre (« … exerce désormais à … »)
        self.libelles = {f"{s['raison_sociale']}, {s['adresse']}" for i in self.ids
                         if (s := structures.get(i)) and s["raison_sociale"] and s["adresse"]}

    def vise(self, e: dict, numeros: set[str], ids: set[str]) -> bool:
        return bool(self.rpps & numeros or self.ids & ids or any(l in (e["detail"] or "") for l in self.libelles))


def _avant(e: dict) -> str | None:
    """Structure d'où vient l'événement. Pour un départ, ``id_ancien_cabinet`` est le **successeur** : pas d'ancien
    cabinet, la ligne est elle-même celle du cabinet quitté."""
    return None if e["type"] == "disparu" else e.get("id_ancien_cabinet")


def lister(*, zone: Zone | None = None, du: date | None = None, au: date | None = None,
           types: list[str] | None = None, departements: list[str] | None = None,
           categories_: list[str] | None = None, sous_types: list[str] | None = None, administratif: bool = False,
           version: Literal["client", "interne"] = "client", oppositions: Iterable[Path | None] = (),
           tri: str = "date", limite: int | None = None) -> dict:
    """Mouvements lisibles : {mouvements, total, retires_opposition, sirets_opposition_inconnus, zone}.

    ``administratif`` : garder les changements d'écriture (masqués sinon, sauf demande explicite dans
    ``categories_``). ``oppositions`` : listes en plus de la liste commune. ``total`` et ``nb_evenements_lieu`` sont
    comptés après tous les filtres, avant ``limite``."""
    if version not in VERSIONS:
        raise ValueError(f"version inconnue : {version}")
    if tri not in historique.TRIS_EVENEMENT:
        raise ValueError(f"tri inconnu : {tri}")
    c = communes()
    vide = {"mouvements": [], "total": 0, "retires_opposition": 0, "sirets_opposition_inconnus": 0,
            "zone": zone.libelle(c) if zone else None}
    d = historique.courant()
    if not d:
        return vide
    administratif = administratif or "administratif" in (categories_ or [])
    if administratif and categories_:           # la case « administratif » s'ajoute aux événements choisis
        categories_ = [*categories_, "administratif"]
    centre = zone.centre(c) if zone else None
    tous = historique.evenements(du=du, au=au, limite=None)
    # « en déménagement » : la structure a un déménagement dans la période, quel que soit l'événement de la ligne
    demenagent = {e["id_structure"] for e in tous if e["sous_type"] == "demenage"}
    lignes = [e for e in tous
              if (administratif or e["categorie"] != "administratif")
              and (not types or e["type"] in types) and (not departements or e["departement"] in departements)
              and (not categories_ or e["categorie"] in categories_) and (not sous_types or e["sous_type"] in sous_types)]

    source = str(d / "structure.parquet")
    con = duckdb.connect()
    try:
        structures = _structures(con, source)
        # déménagement sur place (même identifiant) : l'adresse d'avant est dans l'extraction précédente
        sur_place: dict[str, set[str]] = {}
        for e in lignes:
            if e["type"] == "demenage" and not _avant(e) and e["jour_precedent"]:
                sur_place.setdefault(str(e["jour_precedent"]), set()).add(e["id_structure"])
        veille = {}
        for jour, ids in sur_place.items():
            p = historique.racine() / "snapshots" / jour / "structures.parquet"
            if p.exists():
                veille.update({(jour, i): s for i, s in _structures(con, str(p), ids).items()})
        cites = {id(e): {x for m in _RPPS.finditer(e["detail"] or "") for x in m.groups() if x}
                 | {x for x in (e["rpps"], e["rpps_concerne"]) if x} for e in lignes}
        titulaires = {e["id_structure"]: list((structures.get(e["id_structure"]) or {}).get("rpps_decideurs") or [])
                      for e in lignes}
        noms = _noms(con, source, set().union(*cites.values(), *titulaires.values()))
    finally:
        con.close()
    opp = _Opposition(structures, oppositions)
    interne = version == "interne"

    def praticien(numero: str) -> str:
        nom = noms.get(numero)
        if interne:
            return f"{nom} (RPPS {numero})" if nom else f"{numero} (nom non trouvé)"
        return nom or "praticien (nom non trouvé)"

    def lieu(s: dict) -> dict:
        code, nom, src = c.resoudre(s["code_postal"], s["adresse"], s["code_commune"], s["commune"])
        return {"code_commune": code, "commune": nom, "commune_source": src,
                "adresse": _adresse(s["adresse"], s["code_postal"], nom)}

    def cabinet(s: dict) -> str:
        return ", ".join(x for x in (s["raison_sociale"] or s["enseigne"], lieu(s)["adresse"]) if x)

    def distance(code: str | None, cp: str | None) -> tuple[float, str] | None:
        p = c.point(code, cp)
        return (geo.haversine_km(centre["lat"], centre["lon"], p[0], p[1]), p[2]) if p else None

    def detail(e: dict, ici: dict, avant: dict | None) -> str:
        if e["type"] == "demenage" and avant:
            return f"Ancienne adresse : {lieu(avant)['adresse']} → nouvelle adresse : {ici['adresse']}"
        t = _propre(e["detail"])
        t = _FIN_ADRESSE.sub(lambda m: f"{m[1]}, {m[2]}{' ' + n if (n := c.resoudre(m[2], m[1])[1]) else ''}", t)
        t = _RPPS.sub(lambda m: (" " if m[0].startswith(" ") else "") + praticien(m[1] or m[2]), t)
        t = _STRUCTURE.sub(lambda m: cabinet(s) if (s := structures.get(m[0])) else "un cabinet non retrouvé", t)
        for a, b in _REFORMULE:
            t = t.replace(a, b)
        return t

    out, retires = [], 0
    for e in lignes:
        s = {k: e.get(k) for k in ("raison_sociale", "enseigne", "adresse", "code_postal", "code_commune", "commune")}
        ici = lieu(s)
        id_avant = _avant(e)
        avant = structures.get(id_avant) if id_avant else veille.get((str(e["jour_precedent"]), e["id_structure"]))
        m = {"distance_km": None, "dans_zone": None, "distance_source": None}
        if zone:
            dist = distance(ici["code_commune"], e["code_postal"])
            dedans = dist is not None and dist[0] <= zone.rayon_km
            d_avant = None
            if avant:
                d_avant = distance(lieu(avant)["code_commune"], avant["code_postal"])
            if not (dedans or dist is None or (d_avant and d_avant[0] <= zone.rayon_km)):
                continue
            m = {"distance_km": round(dist[0]) if dist else None, "dans_zone": dedans if dist else None,
                 "distance_source": dist[1] if dist else "inconnue"}
        ids = {x for x in (e["id_structure"], id_avant, e["id_precedent"], e.get("id_ancien_cabinet")) if x}
        oppose = opp.vise(e, cites[id(e)], ids | set(_STRUCTURE.findall(e["detail"] or "")))
        if oppose and not interne:
            retires += 1
            continue
        qui = [e["rpps_concerne"]] if e["rpps_concerne"] else titulaires[e["id_structure"]]
        tel = national(e["telephone_rpps"])
        info = None
        if not tel:
            info = ("en déménagement" if e["id_structure"] in demenagent else
                    "nouveau cabinet, numéro pas encore connu" if e["categorie"] == "installation"
                    or e["sous_type"] == "deuxieme_site" else "non renseigné")
        out.append({
            **{k: e.get(k) for k in ("jour", "jour_precedent", "type", "id_structure", "id_precedent", "departement",
                                     "code_postal", "type_structure", "categorie", "categorie_libelle", "sous_type",
                                     "sous_type_libelle", "priorite", "que_faire", "fiabilite", "etablissement",
                                     "statut_structure", "raison_sociale", "enseigne")},
            "changement_rpps": historique.LIBELLES.get(e["type"], e["type"]),
            "adresse": _propre(e["adresse"]) or None, "complement_adresse": _propre(e["complement_adresse"]) or None,
            "commune": ici["commune"], "code_commune": ici["code_commune"], "commune_source": ici["commune_source"],
            "lieu": ici["code_commune"] or e["code_postal"], **m,
            "praticien": " ; ".join(noms.get(r, "praticien (nom non trouvé)") for r in qui) or None,
            "telephone": tel, "telephone_info": info,
            "ancien_cabinet": cabinet(avant) if avant else None,
            "telephone_ancien_cabinet": national(avant["telephone_rpps"]) if avant else None,
            "detail": detail(e, ici, avant),
            "opposition": oppose,
            "rpps": (e["rpps"] or e["rpps_concerne"]) if interne else None,
        })
    nb = Counter(x["lieu"] for x in out)
    for x in out:
        x["nb_evenements_lieu"] = nb[x["lieu"]]
    if tri == "lieu":           # tri stable : les plus récents d'abord dans chaque lieu
        out.sort(key=lambda x: (-x["nb_evenements_lieu"], x["commune"] or "~", x["lieu"] or ""))
    return {"mouvements": out[:limite] if limite else out, "total": len(out), "retires_opposition": retires,
            "sirets_opposition_inconnus": opp.sirets_inconnus, "zone": vide["zone"]}


# --- export XLSX ------------------------------------------------------------------------------------

# (colonne, champ, version) : « interne » = jamais dans la version client
COLONNES = [
    ("evenement", "categorie_libelle", None), ("sous_type", "sous_type_libelle", None), ("priorite", "priorite", None),
    ("que_faire", "que_faire", None), ("entre_le", "jour_precedent", None), ("et_le", "jour", None),
    ("praticien", "praticien", None), ("raison_sociale", "raison_sociale", None), ("enseigne", "enseigne", None),
    ("type_structure", "type_structure", None), ("adresse", "adresse", None),
    ("complement_adresse", "complement_adresse", None), ("etablissement", "etablissement", None),
    ("code_postal", "code_postal", None), ("commune", "commune", None), ("departement", "departement", None),
    ("distance_km", "distance_km", None), ("dans_zone", "dans_zone", None),
    ("telephone", "telephone", None), ("telephone_info", "telephone_info", None),
    ("ancien_cabinet", "ancien_cabinet", None), ("telephone_ancien_cabinet", "telephone_ancien_cabinet", None),
    ("detail", "detail", None), ("nb_evenements_lieu", "nb_evenements_lieu", None),
    ("statut_structure", "statut_structure", None), ("opposition", "opposition", "interne"),
    ("commune_source", "commune_source", None), ("changement_rpps", "changement_rpps", None),
    ("code_changement_rpps", "type", None), ("id_structure", "id_structure", None),
    ("id_precedent", "id_precedent", None), ("rpps", "rpps", "interne"),
]
COLONNES_ZONE = ("distance_km", "dans_zone")
LARGEURS = {"raison_sociale": 36, "adresse": 36, "detail": 60, "evenement": 22, "changement_rpps": 18, "que_faire": 50,
            "praticien": 28, "ancien_cabinet": 45, "commune": 20, "telephone_info": 22, "telephone": 16,
            "commune_source": 26}


def colonnes(version: str, avec_zone: bool) -> list[tuple[str, str]]:
    return [(n, k) for n, k, v in COLONNES if (v is None or v == version) and (avec_zone or n not in COLONNES_ZONE)]


def _cellule(nom: str, m: dict, cle: str):
    v = m[cle]
    if isinstance(v, date):
        return v.isoformat()
    if nom == "distance_km" and v is None:
        return "inconnue"
    if isinstance(v, bool):
        return "oui" if v else "non"
    return v


def exporter(*, zone: Zone | None = None, du: date | None = None, au: date | None = None,
             types: list[str] | None = None, departements: list[str] | None = None,
             categories_: list[str] | None = None, sous_types: list[str] | None = None, administratif: bool = False,
             version: Literal["client", "interne"] = "client", oppositions: Iterable[Path | None] = (),
             tri: str = "date", path: Path | None = None) -> Path:
    """Classeur XLSX des mouvements filtrés, sans limite : « Guide », « Lisez-moi », « Événements », « Signification »
    (onglets réorganisés au lot 3)."""
    from openpyxl import Workbook

    from .export import add_cover_sheet, add_table_sheet, date_courte

    r = lister(zone=zone, du=du, au=au, types=types, departements=departements, categories_=categories_,
               sous_types=sous_types, administratif=administratif, version=version, oppositions=oppositions, tri=tri)
    lignes = r["mouvements"]
    interne = version == "interne"
    admin = administratif or "administratif" in (categories_ or [])
    etat = historique.etat_courant() or {}
    aujourd_hui = date.today().isoformat()
    path = path or DATA_DIR / "out" / "historique" / (
        f"historique-{version}-{f'{zone.code_commune}-{zone.rayon_km:g}km-' if zone else ''}{aujourd_hui}.xlsx")
    path.parent.mkdir(parents=True, exist_ok=True)
    filtres = " ; ".join(x for x in (
        "événements : " + ", ".join(categories.PAR_CODE[c].libelle for c in categories_) if categories_ else "",
        "sous-types : " + ", ".join(categories.SOUS_TYPES[s][1].libelle for s in sous_types) if sous_types else "",
        "changements RPPS : " + ", ".join(historique.LIBELLES.get(t, t) for t in types) if types else "",
        "départements : " + ", ".join(departements) if departements else "",
    ) if x) or "aucun (tous les événements)"
    p1, p2 = etat.get("premiere"), etat.get("derniere")
    debut = max(x for x in (du.isoformat() if du else "", p1 or "") ) or None
    fin = min(x for x in (au.isoformat() if au else "9999", p2 or "9999"))
    opp = (f"{r['retires_opposition']} ligne(s) retirée(s) (liste d'opposition appliquée)" if not interne else
           f"{sum(m['opposition'] for m in lignes)} ligne(s) signalée(s) dans la colonne « opposition » : ne pas contacter, "
           "ne pas transmettre")
    if interne and r["sirets_opposition_inconnus"]:
        opp += (f". {r['sirets_opposition_inconnus']} opposition(s) par SIRET sans correspondance dans le RPPS : à vérifier "
                "à la main")
    avec = dict(colonnes(version, zone is not None))
    guide = [
        ("evenement", "Feuille « Guide » : définition, ce que le labo peut en faire et un exemple inventé. Priorité 1 : à "
                      "appeler d'abord (hypothèse de jugement, pas une mesure)."),
        ("entre_le / et_le", "Les deux publications du registre qui encadrent l'événement (il n'est pas publié tous les "
                             "jours). Le registre ne donne pas la date réelle."),
        ("praticien", "Praticien concerné, sinon les titulaires du cabinet."),
        ("commune", "Reconstituée quand le registre ne donne que le code postal ; « commune_source » dit comment. Vide : "
                    "plusieurs communes possibles."),
        ("distance_km / dans_zone", "Adresse actuelle du cabinet. Une ligne est gardée si l'ancienne ou la nouvelle adresse "
                                    "est dans la zone. Commune inconnue : distance au centre du code postal, donc "
                                    "approximative."),
        ("telephone", "Numéro inscrit au registre. Absent, « telephone_info » dit pourquoi ; « telephone_ancien_cabinet » "
                      "est le dernier numéro connu de l'ancien cabinet."),
        ("nb_evenements_lieu", "Événements de la même commune (sinon du même code postal) dans ce fichier."),
        ("etablissement", historique.ETABLISSEMENT_TEXTE),
        ("statut_structure", "Dernière présence connue du cabinet (présente, absente, détachée, disparue, remplacée)."),
        ("changement_rpps", "Ce que le registre montre, d'où l'événement est déduit ; à garder pour vérifier."),
    ]
    wb = Workbook()
    add_cover_sheet(wb, "Lisez-moi", [
        ("Mouvements de cabinets dentaires", "Version interne complète : ne pas transmettre (numéros RPPS, lignes opposées)."
         if interne else "Changements repérés en comparant les publications successives d'un registre public."),
        ("Zone", r["zone"] or "France entière"),
        ("Période", f"du {date_courte(debut)} au {date_courte(fin)}" if debut and fin != "9999" else "aucune extraction"),
        ("Filtres", filtres),
        ("Lignes « Administratif »", "affichées" if admin else "masquées (changements d'écriture sans réalité sur le terrain)"),
        ("Opposition", opp),
        ("Lignes", str(len(lignes))),
        ("Export du", date_courte(aujourd_hui)),
        ("Tri", "par lieu : les communes qui ont le plus d'événements d'abord, puis les plus récents" if tri == "lieu"
                else "par date : les plus récents d'abord"),
        ("Source", "RPPS : registre public des professionnels de santé, publié par l'Agence du numérique en santé"
                   + (f" ; dernière extraction utilisée : {date_courte(p2)}." if p2 else ".")),
        *[(k, v) for k, v in guide if k.split(" / ")[0] in avec],
        ("Signification", "Feuille « Signification » : ce que le registre montre, les causes possibles, ce qu'il faut "
                          "vérifier. Il ne donne jamais la raison d'un changement."),
    ])
    cols = colonnes(version, zone is not None)
    add_table_sheet(wb, "Événements", [n for n, _ in cols], [[_cellule(n, m, k) for n, k in cols] for m in lignes],
                    widths=LARGEURS)
    categories.ajouter_signification(wb)
    categories.ajouter_guide(wb)
    wb.save(path)
    return path
