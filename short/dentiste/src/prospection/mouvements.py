"""Vue lisible de l'historique pour un gérant de labo (plans/plan-export-historique-labo.md). Le
classeur XLSX est dans ``export_mouvements.py``.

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
la v4.13, en attente de l'avocat) ; ``interne`` garde tout et signale les oppositions.

**Mouvement** (lot 2, H3) : un praticien, un déplacement, une ligne. Les événements sont d'abord répartis par praticien
(chaque titulaire d'un cabinet qui déménage a sa ligne), puis réunis quand ils décrivent le même déplacement :

- deux événements du même praticien au même endroit, à ``FENETRE`` extractions près ;
- la disparition d'un cabinet et ce que ses praticiens font au même moment (déménagement, installation, arrivée). Une
  disparition n'est publiée qu'après ``historique.DELAI_DISPARU`` extractions : elle complète alors la ligne existante,
  dont ``id_mouvement`` ne change pas.

Un départ est classé d'après ce que devient chaque titulaire (``_devenirs``) : le critère est sa **destination**. Une
structure sans titulaire garde une seule ligne, sinon chaque salarié d'un centre de santé ferait la sienne.
"""

from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Literal

import duckdb

from . import adresses, ban, categories, controle_tel, geo, historique, opposition, pseudonyme, recoupement, sirene, telephones, vocabulaire
from .diff import NUMERO
from .enrich.phones import national
from .ingest import ameli

log = logging.getLogger(__name__)

SIRENE = True                  # confirmation par Sirene (``sirene.py``), cache seulement
TELEPHONES_COMPLETES = True    # C4 : numéros de la correction gratuite quand le RPPS n'en a pas (``telephones.py``)
CONTROLE_TELEPHONES = True     # plan export terrain, lot 3 : numéros douteux signalés (``controle_tel.py``)
VERSIONS = ("client", "interne")
TRIS = ("date", "lieu", "depart")
# « départs d'abord » (décision D3) : ne pas perdre un client sans le voir venir
ORDRE_DEPART = ("depart", "nouveau_lieu", "installation", "reprise", "equipe", "arrivee", "contact", "administratif")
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
    """Apostrophe mal encodée par l'ANS (« Route d¿Avignon » -> « Route d'Avignon ») et espaces en double."""
    return re.sub(r"\s+", " ", re.sub(r"(?<=[dlDL])[¿?](?=\w)", "'", x or "")).strip()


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
        self.noms: dict[tuple[str | None, str], set[str]] = {}
        for code, c in self.ref.items():
            self.noms.setdefault((geo.departement(code), self._nom(c["nom"])), set()).add(code)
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
        if nom and not code:          # lignes d'activité : le nom sans le code INSEE (codes postaux CEDEX compris)
            homonymes = self.noms.get((geo.departement(None, code_postal), self._nom(nom)), set())
            code = next(iter(homonymes)) if len(homonymes) == 1 else None
        if code or nom:
            return code, _propre(nom) or self.ref.get(code or "", {}).get("nom"), "RPPS"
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
# textes de l'historique écrits pour l'outil -> phrases pour un labo ; {ici} : le cabinet de la ligne
_PHRASES = tuple((re.compile(a), b) for a, b in (
    (r"^collaborateur ou salarié devenu décideur : (.*?) exerçait à ",
     r"\1, jusque-là collaborateur ou salarié, devient titulaire ; exerçait à "),
    (r"^première structure libérale : (.*?) n'était décideur ni collaborateur d'aucune structure du périmètre",
     r"\1 s'installe à son compte : aucun cabinet à son nom auparavant dans le registre"),
    (r"^arrivée (?:du|de) (.*? \((?:titulaire ou associé|collaborateur libéral|salarié)\)) ; ", r"\1 rejoint {ici} ; "),
    (r"absent du RPPS à l'extraction précédente", "n'était pas inscrit au registre auparavant"),
    (r"avait une autre activité RPPS hors périmètre \(salarié, hôpital…\)",
     "exerçait jusque-là dans un autre cadre (hôpital, salariat…)")))
_STRUCTURE = re.compile(r"\b(?:R\d{14}|F[0-9A-Z]{9})\b")
# départ d'un cabinet de plusieurs praticiens : leur devenir groupé, du plus utile au labo au moins utile (singulier,
# pluriel) ; le détail de chacun, adresse comprise, est une ligne de « Détail » (``_praticiens``)
GROUPES_DEPART = {
    "installe": ("S'installe ailleurs", "S'installent ailleurs"),
    "ailleurs": ("Exerce ailleurs", "Exercent ailleurs"),
    "salarie": ("Devient salarié", "Deviennent salariés"),
    "salarie_deja": ("Reste salarié", "Restent salariés"),
    "autre": ("Exerce autrement", "Exercent autrement"),
    "non_indique": ("Lieu d'exercice non indiqué", "Lieu d'exercice non indiqué"),
    "plus": ("N'exerce plus, raison non précisée", "N'exercent plus, raison non précisée"),
}


def groupe_depart(dv: Devenir) -> tuple[str, dict | None]:
    """(groupe de ``GROUPES_DEPART``, lieu cité) : même ordre de lecture que la phrase de ``lister.depart``."""
    if dv.decideur and dv.nouvelles:
        return "installe", dv.nouvelles[0]
    if dv.nouvelles or dv.connues:
        return "ailleurs", (dv.nouvelles or dv.connues)[0]
    for groupe, lieux in (("salarie", dv.salarie), ("salarie_deja", dv.salarie_deja), ("autre", dv.autre)):
        if lieux:
            return groupe, lieux[0]
    return ("non_indique" if dv.inscrit else "plus"), None
_FIN_ADRESSE = re.compile(r"([^,|;:]+), (\d{5})(?=\s*(?:$|[|;]))")
_CHAMPS = ("id_structure", "raison_sociale", "enseigne", "adresse", "code_postal", "code_commune", "commune",
           "telephone_rpps", "siret_rpps", "rpps_decideurs", "rpps_praticiens", "type_structure", "complement_adresse",
           "departement", "statut")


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
            lignes = con.execute("SELECT rpps_pseudo, id_structure, siret FROM opposition").fetchall()
        finally:
            con.close()
        # v5.3 (R1.8) : la liste garde des pseudonymes ; les numéros du périmètre sont pseudonymisés pour comparer
        self.pseudos = {r for r, _, _ in lignes if r}
        self.rpps: set[str] = set()
        if self.pseudos:
            numeros = {n for s in structures.values() for n in (*(s["rpps_praticiens"] or ()), *(s["rpps_decideurs"] or ()))}
            self.rpps = {n for n in numeros if pseudonyme.de(n) in self.pseudos}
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
        if self.pseudos and numeros - self.rpps and {pseudonyme.de(n) for n in numeros - self.rpps} & self.pseudos:
            return True                       # praticien absent du périmètre courant (départ, ancienne structure)
        return bool(self.rpps & numeros or self.ids & ids or any(l in (e["detail"] or "") for l in self.libelles))


# --- devenir des praticiens d'un cabinet disparu ------------------------------------------------------

@dataclass
class Devenir:
    """Ce que fait un praticien à l'extraction où la disparition de son cabinet est constatée, d'après toutes ses
    lignes de dentiste. ``nouvelles`` : cabinets libéraux où il n'était pas à la dernière présence ; ``connues`` : ceux
    où il exerçait déjà ; de même ``salarie`` (nouveau poste salarié) et ``salarie_deja`` (poste qu'il occupait déjà :
    il ferme son cabinet et le garde). Un lieu est un dictionnaire de ``_CHAMPS``."""
    rpps: str
    decideur: bool
    nouvelles: list[dict]
    connues: list[dict]
    salarie: list[dict]
    autre: list[dict]
    inscrit: bool             # a encore au moins une ligne au RPPS
    salarie_deja: list[dict] = field(default_factory=list)

    @property
    def salaries(self) -> list[dict]:
        return [*self.salarie, *self.salarie_deja]


def _lieu_activite(ligne: tuple) -> dict:
    return {**dict.fromkeys(_CHAMPS), **dict(zip(("id_structure", "raison_sociale", "adresse", "code_postal", "commune"), ligne))}


@lru_cache(maxsize=2)
def _devenirs(version: str, _modifie: int) -> dict[tuple[str, str], list[Devenir]]:
    """{(structure, jour de la disparition) : devenir de ses praticiens}, lu dans les extractions réduites
    (``activites.parquet``) : aucune table à ajouter à l'historique. Extraction absente : structure omise, la ligne
    garde alors le texte brut de l'événement."""
    con = duckdb.connect()
    out: dict[tuple[str, str], list[Devenir]] = {}
    try:
        jours: dict[tuple[str, str], list[str]] = {}
        for i, j, avant in con.execute(f"SELECT id_structure, jour::VARCHAR, jour_precedent::VARCHAR FROM read_parquet("
                                       f"'{version}/evenement.parquet') WHERE type = 'disparu'").fetchall():
            jours.setdefault((avant, j), []).append(i)
        snaps = historique.racine() / "snapshots"
        champs = "id_structure, raison_sociale, adresse, code_postal, commune"
        for (avant, j), ids in jours.items():
            fichiers = [snaps / avant / "structures.parquet", snaps / avant / historique.ACTIVITES, snaps / j / historique.ACTIVITES]
            if not all(f.exists() for f in fichiers):
                continue
            quittees = _structures(con, str(fichiers[0]), ids)
            qui = sorted({r for s in quittees.values() for r in (s["rpps_praticiens"] or [])})
            deja = set(con.execute(f"SELECT rpps, id_structure FROM read_parquet('{fichiers[1]}') WHERE list_contains(?, rpps)",
                                   [qui]).fetchall())
            lignes: dict[str, list[tuple]] = {}
            for l in con.execute(f"SELECT DISTINCT rpps, mode, {champs} FROM read_parquet('{fichiers[2]}') "
                                 f"WHERE list_contains(?, rpps) ORDER BY ALL", [qui]).fetchall():
                lignes.setdefault(l[0], []).append(l)
            for i, s in quittees.items():
                for r in sorted(s["rpps_praticiens"] or []):
                    ls = lignes.get(r, [])
                    def lieux(garder):
                        return [_lieu_activite(l[2:]) for l in ls if l[2] and garder(l)]
                    out.setdefault((i, j), []).append(Devenir(
                        r, r in (s["rpps_decideurs"] or []),
                        nouvelles=lieux(lambda l: l[1] == "L" and (r, l[2]) not in deja),
                        connues=lieux(lambda l: l[1] == "L" and (r, l[2]) in deja),
                        salarie=lieux(lambda l: l[1] == "S" and (r, l[2]) not in deja),
                        autre=lieux(lambda l: l[1] not in ("L", "S")), inscrit=bool(ls),
                        salarie_deja=lieux(lambda l: l[1] == "S" and (r, l[2]) in deja)))
    finally:
        con.close()
    return out


# --- fusion -----------------------------------------------------------------------------------------

FENETRE = 3                      # extractions, comme ``lien_evenement`` (hypothèse)
# événements répartis par praticien ; l'ordre dit lequel décrit le mieux un mouvement qui en réunit plusieurs
ORDRE_TYPES = ("demenage", "apparu", "praticien_nouveau", "arrivee")
# règles d'adresse « à vérifier » (``adresses.REGLES``) : ce que la ligne dit au labo
DOUTES = {
    "meme_voie_autre_numero": "même rue, autre numéro : peut-être une renumérotation ou une correction d'adresse",
    "type_de_voie_different": "même numéro, type de voie différent : peut-être une correction d'adresse",
    "type_et_numero_differents": "même nom de voie, type et numéro différents : peut-être une correction d'adresse",
    "code_postal_seul": "même adresse, autre code postal : peut-être une correction d'adresse",
}


@dataclass
class _Mouvement:
    rpps: str | None
    evs: list[dict]
    e: dict                      # événement principal
    categorie: str
    sous_type: str
    ici: dict                    # lieu affiché : la destination, ou le cabinet quitté quand il n'y en a pas
    avant: dict | None = None
    devenirs: tuple[Devenir, ...] = ()
    disparu: dict | None = None  # disparition du cabinet quitté
    regle: str | None = None     # règle d'adresse d'un déménagement (``adresses.comparer``)


def _avant(e: dict) -> str | None:
    """Structure d'où vient l'événement. Pour un départ, ``id_ancien_cabinet`` est le **successeur** : pas d'ancien
    cabinet, la ligne est elle-même celle du cabinet quitté."""
    return None if e["type"] == "disparu" else e.get("id_ancien_cabinet")


def _meme_adresse(a: dict, b: dict) -> bool:
    """Même règle que ``diff.meme_adresse_sql`` : même code postal et même numéro (avec son indice), ou même adresse
    quand l'une n'a pas de numéro."""
    def cle(x):
        m = re.match(NUMERO, unicodedata.normalize("NFKD", x["adresse"] or "").upper())
        return m[1].replace(" ", "") if m else ""
    if (a["code_postal"] or "") != (b["code_postal"] or ""):
        return False
    return cle(a) == cle(b) if cle(a) and cle(b) else _alnum(a["adresse"]) == _alnum(b["adresse"])


def _regle_adresse(a: dict | None, b: dict) -> tuple[str, str] | None:
    """(décision, règle) d'``adresses.comparer`` pour un déménagement de ``a`` vers ``b``, puis de la BAN en cache
    (``ban.comparer``) ; None sans ancienne adresse."""
    if not a:
        return None
    return ban.comparer(a["adresse"], a["code_postal"], b["adresse"], b["code_postal"])


def _arbitrer_sirene(ms: list[_Mouvement], sirets: dict[str, str]) -> None:
    """Déménagement douteux : établissement Sirene du nouveau cabinet à la nouvelle adresse depuis plus de 2 ans ->
    correction d'adresse (administratif) ; depuis moins de 18 mois -> déménagement, plus « à vérifier »."""
    for m in ms:
        if m.sous_type != "demenage" or m.regle not in DOUTES:
            continue
        siret = (m.ici["siret_rpps"] or "").replace(" ", "") or sirets.get(m.ici["id_structure"] or "")
        r = sirene.arbitrer(sirene.etablissement(siret), str(m.e["jour"]), m.ici["adresse"], m.ici["code_postal"]) \
            if siret else None
        if r:
            m.regle = r
            if r == sirene.REGLE_CORRECTION:
                m.categorie = m.sous_type = "administratif"


def _rassembler(evs: list[dict], structures: dict[str, dict], veille: dict[tuple[str, str], dict],
                devenirs: dict[tuple[str, str], list[Devenir]]) -> list[_Mouvement]:
    """Événements de tout l'historique -> mouvements, avant toute zone."""
    jours = sorted({str(j) for e in evs for j in (e["jour"], e["jour_precedent"]) if j}
                   | set((historique.etat_courant() or {}).get("extractions") or []))
    rang = {j: i for i, j in enumerate(jours)}

    def ici(e: dict) -> dict:
        return structures.get(e["id_structure"]) or {**dict.fromkeys(_CHAMPS), **{k: e[k] for k in _CHAMPS if k in e}}

    def complet(lieu: dict) -> dict:
        return structures.get(lieu["id_structure"]) or lieu

    out: list[_Mouvement] = []
    par_praticien: dict[str, list[_Mouvement]] = {}
    demenages = {(e["id_structure"], e["jour"]) for e in evs if e["type"] == "demenage" and e["categorie"] != "administratif"}
    for e in sorted(evs, key=lambda e: (e["jour"], e["type"], e["id_structure"])):
        if e["type"] == "disparu" or (e["type"] == "succession" and (e["id_structure"], e["jour"]) in demenages):
            continue             # une succession à une autre adresse est déjà dite par son déménagement
        s = ici(e)
        avant = structures.get(_avant(e) or "") or veille.get((str(e["jour_precedent"]), e["id_structure"]))
        if (e["type"] == "demenage" and e["categorie"] != "administratif"
                and ((r := _regle_adresse(avant, s)) or ("",))[0] == adresses.CORRECTION):
            out.append(_Mouvement(None, [e], e, "administratif", "administratif", s, avant, regle=r[1]))
            continue
        qui: list[str | None] = [None]
        if e["categorie"] != "administratif" and e["type"] in ORDRE_TYPES:
            if e["type"] == "apparu":
                qui = list(dict.fromkeys(m[1] for p in (e["detail"] or "").split(" ; ")
                                         if (m := re.match(r"[^:]*: (\S+)", p)))) or list(s["rpps_decideurs"] or []) or [None]
            elif e["type"] == "demenage":
                qui = sorted(s["rpps_decideurs"] or []) or [None]
            else:
                qui = [e["rpps"]]
        for r in qui:
            m = _Mouvement(r, [e], e, e["categorie"], e["sous_type"], s, avant)
            if r is None:
                out.append(m)
                continue
            # même praticien, même endroit, presque le même jour : un seul mouvement (l'ANS scinde parfois un
            # cabinet en plusieurs structures à la même adresse)
            pareil = next((x for x in par_praticien.get(r, []) if rang[str(e["jour"])] - rang[str(x.e["jour"])] <= FENETRE
                           and (x.e["id_structure"] == e["id_structure"] or _meme_adresse(x.ici, s))), None)
            if pareil is None:
                par_praticien.setdefault(r, []).append(m)
                out.append(m)
                continue
            pareil.evs.append(e)
            if ORDRE_TYPES.index(e["type"]) < ORDRE_TYPES.index(pareil.e["type"]):
                pareil.e, pareil.categorie, pareil.sous_type, pareil.ici = e, e["categorie"], e["sous_type"], s
                pareil.avant = avant or pareil.avant

    for e in evs:
        if e["type"] != "disparu":
            continue
        s = ici(e)
        devs = devenirs.get((e["id_structure"], str(e["jour"])))
        if devs is None:
            out.append(_Mouvement(None, [e], e, e["categorie"], e["sous_type"], s))
            continue
        fin, restent = rang[str(e["jour_precedent"])], []
        for dv in devs:
            candidats = [m for m in par_praticien.get(dv.rpps, []) if m.disparu is None and m.categorie != "administratif"
                         and m.ici["id_structure"] != e["id_structure"]
                         and fin - FENETRE <= rang[str(m.e["jour"])] <= fin + 1 + FENETRE]
            if not candidats:
                restent.append(dv)
                continue
            m = min(candidats, key=lambda m: (m.e["id_precedent"] != e["id_structure"], ORDRE_TYPES.index(m.e["type"]),
                                              abs(rang[str(m.e["jour"])] - fin), m.e["id_structure"]))
            m.evs.append(e)
            m.disparu, m.devenirs = e, (dv,)
            if m.sous_type == "arrivee" and _meme_adresse(m.ici, s):
                m.categorie = m.sous_type = "administratif"      # son cabinet continue sur place, sous un autre identifiant
            elif (m.sous_type == "arrivee" and dv.decideur and not dv.nouvelles
                  and m.ici["id_structure"] in {x["id_structure"] for x in dv.salaries}):
                # titulaire devenu salarié : son cabinet ferme, il ne s'installe pas ailleurs
                m.e, m.categorie, m.sous_type, m.ici, m.avant = e, "depart", e["sous_type"], s, None
                continue
            elif m.sous_type in ("arrivee", "deuxieme_site"):
                # il quitte un cabinet qui ferme pour un autre : un déménagement, pas un second lieu
                m.categorie, m.sous_type, m.avant = "nouveau_lieu", "demenage", s
            m.avant = m.avant or s
        titulaires = [dv for dv in restent if dv.decideur]
        if any(dv.decideur for dv in devs):
            groupes = [(dv.rpps, (dv,)) for dv in titulaires]
        else:
            groupes = [(None, tuple(restent))] if restent else []
        for r, dvs in groupes:
            m = _Mouvement(r, [e], e, "depart", e["sous_type"], s, devenirs=dvs, disparu=e)
            liberaux = [x for dv in dvs for x in (*dv.nouvelles, *dv.connues)]
            if any(_meme_adresse(complet(x), s) for x in liberaux):
                m.categorie = m.sous_type = "administratif"      # le cabinet continue sur place, sous un autre identifiant
            elif r and dvs[0].nouvelles:
                m.categorie, m.sous_type, m.avant, m.ici = "nouveau_lieu", "demenage", s, complet(dvs[0].nouvelles[0])
            elif r and dvs[0].connues and e["sous_type"] != "avec_successeur":
                m.sous_type = "autre_site"
            out.append(m)
    # tout déménagement, qu'il vienne d'un événement ou d'une disparition rapprochée, compare ses deux adresses
    for m in out:
        if m.regle is None and m.e["type"] == "demenage" and m.sous_type == "administratif":
            m.regle = (_regle_adresse(m.avant, m.ici) or (None, None))[1]      # déjà écarté par ``historique``
        elif m.sous_type == "demenage" and (r := _regle_adresse(m.avant, m.ici)):
            m.regle = r[1]
            if r[0] == adresses.CORRECTION:
                m.categorie = m.sous_type = "administratif"
    return out


def _fiabilite(m: _Mouvement, commune_connue: bool, douteuse: bool) -> str:
    if m.sous_type != "administratif" and (douteuse or not commune_connue):
        return "a_verifier"
    if m.sous_type == "sans_successeur" and m.devenirs:
        if any(not (d.nouvelles or d.connues or d.salaries) and (d.inscrit or d.autre) for d in m.devenirs):
            return "a_verifier"                   # lieu d'exercice inconnu
        return "sur" if all(d.inscrit for d in m.devenirs) else "probable"      # cessation : une seule source
    return categories.fiabilite(m.sous_type, "" if m.sous_type != "arrivee" else "arrivee", m.e["detail"])


# --- action et événement court (plans/plan-export-terrain.md, lot 2) ---------------------------------------------
# L'action est écrite à partir de ses éléments (``_action`` de chaque ligne), pour qu'une ligne regroupée de « À faire »
# ou un profil en vocabulaire simple la réécrive sans retoucher une phrase déjà faite.

COURT_MAX = 150           # caractères de l'événement court (proposition amelioration-v3, § 6)


def _ou(x: list[str]) -> str:
    return x[0] if len(x) == 1 else f"{', '.join(x[:-1])} ou {x[-1]}"


def ecrire_action(p: dict, *, noms: list[str] | None = None, simple: bool = False) -> str:
    """Phrase de ``categories.ACTIONS`` remplie avec les éléments ``p`` d'une ligne ; ``noms`` : praticiens d'une ligne
    regroupée (à la place de ceux de ``p``) ; ``simple`` : modèles en vocabulaire simple (``vocabulaire.py``). Jamais de
    numéro RPPS."""
    if p["oppose"]:
        return categories.ACTION_OPPOSITION
    noms = [n for n in (p["noms"] if noms is None else noms) if n]
    les = [f"le {n}" for n in noms]
    adresse, rs = p["adresse"], p["rs"]
    au = f"au {adresse}" if adresse[:1].isdigit() else f"à l'adresse {adresse}"
    passer = f"passer {au}" + (f", demander {_ou(les)}" if les else f" ({rs})" if rs else "")
    son, ses = ("leur", "leurs") if len(noms) > 1 else ("son", "ses")
    def numero(tel: str, alerte: str | None) -> str:
        return f"{tel} ({alerte})" if alerte else tel
    if p["tel"]:
        tel = numero(p["tel"], p.get("tel_alerte"))
        joindre = (f"appeler {les[0]} au {tel}" if len(les) == 1 else
                   f"appeler {rs or 'le cabinet'} au {tel}" + (f", demander {_ou(les)}" if les else ""))
    elif a := p["ancien"]:
        tel = numero(a["tel"], a.get("alerte"))
        joindre = {
            "demenage": f"essayer l'ancien numéro ({tel}) ou {passer}",
            "principal": f"appeler {son} cabinet principal ({a['cabinet']}) au {tel}, ou {passer}",
        }.get(a["role"], f"appeler {son} ancien cabinet ({a['cabinet']}) au {tel} pour avoir {ses} nouvelles "
                         f"coordonnées (pas encore de numéro pour le nouveau cabinet), ou {passer}")
    else:
        joindre = passer
    modele, avant = categories.ACTIONS[p["cas"]], categories.ACTION_VOISINE if p["douteuse"] else ""
    if simple:
        modele, avant = vocabulaire.simple(modele), vocabulaire.simple(avant)
    return avant + modele.format(joindre=joindre, adresse=adresse, au_adresse=au, destination=p["destination"],
                                 successeur=p["successeur"], hors_zone=p["hors_zone"])


def _raccourcir(base: str, complements: list[str]) -> str:
    """Base et compléments séparés par « ; », compléments retirés depuis la fin au-delà de ``COURT_MAX``."""
    while complements and len(" ; ".join([base, *complements])) > COURT_MAX:
        complements = complements[:-1]
    t = " ; ".join([base, *complements])
    return t if len(t) <= COURT_MAX else t[:COURT_MAX - 1].rstrip() + "…"


# --- lecture ----------------------------------------------------------------------------------------

def lister(*, zone: Zone | None = None, du: date | None = None, au: date | None = None,
           types: list[str] | None = None, departements: list[str] | None = None,
           categories_: list[str] | None = None, sous_types: list[str] | None = None, administratif: bool = False,
           version: Literal["client", "interne"] = "client", oppositions: Iterable[Path | None] = (),
           tri: str = "date", limite: int | None = None) -> dict:
    """Mouvements lisibles : {mouvements, total, retires_opposition, sirets_opposition_inconnus, zone}.

    ``du`` / ``au`` : mouvements dont au moins un événement est dans la période (un départ confirmé plus tard fait
    revenir son mouvement, complété). ``types`` : idem. ``administratif`` : garder les changements d'écriture (masqués
    sinon, sauf demande explicite dans ``categories_``). ``oppositions`` : listes en plus de la liste commune. ``total``
    et ``nb_evenements_lieu`` sont comptés après tous les filtres, avant ``limite``."""
    if version not in VERSIONS:
        raise ValueError(f"version inconnue : {version}")
    if tri not in TRIS:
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
    evs = historique.evenements(limite=None)    # tout l'historique : un mouvement peut être à cheval sur la période
    dans_periode = {id(e) for e in evs if (not du or e["jour"] >= du) and (not au or e["jour"] <= au)}

    source = str(d / "structure.parquet")
    con = duckdb.connect()
    try:
        structures = _structures(con, source)
        # déménagement sur place (même identifiant) : l'adresse d'avant est dans l'extraction précédente
        sur_place: dict[str, set[str]] = {}
        for e in evs:
            if e["type"] == "demenage" and not _avant(e) and e["jour_precedent"]:
                sur_place.setdefault(str(e["jour_precedent"]), set()).add(e["id_structure"])
        veille = {}
        for jour, ids in sur_place.items():
            p = historique.racine() / "snapshots" / jour / "structures.parquet"
            if p.exists():
                veille.update({(jour, i): s for i, s in _structures(con, str(p), ids).items()})
        mouvements = _rassembler(evs, structures, veille, _devenirs(str(d), (d / "evenement.parquet").stat().st_mtime_ns))
        if SIRENE:
            _arbitrer_sirene(mouvements, telephones.sirets())
        # « en déménagement » : la structure a un déménagement dans la période, quel que soit l'événement de la ligne
        demenagent = {m.ici["id_structure"] for m in mouvements
                      if m.sous_type == "demenage" and any(id(e) in dans_periode for e in m.evs)}
        mouvements = [m for m in mouvements if any(id(e) in dans_periode for e in m.evs)
                      and (administratif or m.categorie != "administratif")
                      and (not types or any(e["type"] in types for e in m.evs))]

        def numeros(m: _Mouvement) -> set[str]:
            return ({x for e in m.evs for g in _RPPS.finditer(e["detail"] or "") for x in g.groups() if x}
                    | {x for e in m.evs for x in (e["rpps"], e["rpps_concerne"]) if x}
                    | {dv.rpps for dv in m.devenirs} | ({m.rpps} if m.rpps else set())
                    | (set((structures.get(m.disparu["id_ancien_cabinet"] or "") or {}).get("rpps_decideurs") or ())
                       if m.disparu else set()))
        cites = {id(m): numeros(m) for m in mouvements}
        titulaires = {id(m): list(m.ici["rpps_decideurs"] or []) if not m.rpps else [] for m in mouvements}
        noms = _noms(con, source, set().union(*cites.values(), *titulaires.values()))
    finally:
        con.close()
    opp = _Opposition(structures, oppositions)
    interne = version == "interne"
    # second avis d'Ameli (plan amélioration v2, C3) : les deux versions, pour tester le format (D1 levé le 15/12/2026)
    am = recoupement.charger() if recoupement.SECOND_AVIS else None
    homonymes = recoupement.homonymes() if am else frozenset()
    # téléphones de la correction gratuite (C4) : Ameli, même site, vérification manuelle ; les deux versions
    completes = telephones.livres() if TELEPHONES_COMPLETES else {}
    ctl = controle_tel.construire(structures) if CONTROLE_TELEPHONES else None
    sirets_retrouves = telephones.sirets() if SIRENE else {}

    def ancien_tel(m: _Mouvement) -> tuple[str | None, str | None]:
        """(numéro, source) de l'ancien cabinet : celui du registre à sa dernière présence, sinon le numéro complété
        s'il est encore au périmètre (C4). Même identifiant que le cabinet actuel (déménagement sur place) : le numéro
        complété est celui de la nouvelle adresse, jamais repris ici."""
        if not m.avant:
            return None, None
        if tel := national(m.avant["telephone_rpps"]):
            return tel, telephones.SOURCE_RPPS
        if m.avant["id_structure"] != m.ici["id_structure"] and (x := completes.get(m.avant["id_structure"] or "")):
            return x[0], x[1]
        return None, None

    def praticien(numero: str) -> str:
        nom = noms.get(numero)
        if interne:
            return f"{nom} (RPPS {numero})" if nom else f"{numero} (nom non trouvé)"
        return nom or "praticien (nom non trouvé)"

    def lieu(s: dict) -> dict:
        code, nom, src = c.resoudre(s["code_postal"], s["adresse"], s["code_commune"], s["commune"])
        if code is None and (trouvee := ban.commune(s["adresse"], s["code_postal"])):     # C5 : cache seulement
            (code, nom), src = trouvee, ban.SOURCE_COMMUNE
        return {"code_commune": code, "commune": nom, "commune_source": src,
                "adresse": _adresse(s["adresse"], s["code_postal"], nom)}

    def cabinet(s: dict) -> str:
        return ", ".join(x for x in (_propre(s["raison_sociale"] or s["enseigne"]), lieu(s)["adresse"]) if x)

    def distance(s: dict) -> tuple[float, str] | None:
        p = c.point(lieu(s)["code_commune"], s["code_postal"])
        return (geo.haversine_km(centre["lat"], centre["lon"], p[0], p[1]), p[2]) if p else None

    def km(s: dict) -> str:
        if not zone or not (x := distance(s)):
            return ""
        return f" ({'≈ ' if x[1] == 'code postal' else ''}{round(x[0])} km)"

    def texte_brut(texte: str) -> str:
        t = _propre(texte)
        t = _FIN_ADRESSE.sub(lambda m: f"{m[1]}, {m[2]}{' ' + n if (n := c.resoudre(m[2], m[1])[1]) else ''}", t)
        t = _RPPS.sub(lambda m: (" " if m[0].startswith(" ") else "") + praticien(m[1] or m[2]), t)
        t = _STRUCTURE.sub(lambda m: cabinet(s) if (s := structures.get(m[0])) else "un cabinet non retrouvé", t)
        for a, b in _REFORMULE:
            t = t.replace(a, b)
        return t

    def depart(dv: Devenir) -> str:
        """Ce que devient un praticien dont le cabinet a disparu."""
        nom = praticien(dv.rpps)
        if not dv.decideur and (ls := dv.nouvelles or dv.connues):      # salarié ou collaborateur : il ne ferme rien
            return f"{nom} {'exerce désormais' if dv.nouvelles else 'continue'} à {cabinet(ls[0])}{km(ls[0])}"
        if dv.nouvelles:
            return f"{nom} part s'installer à {cabinet(dv.nouvelles[0])}{km(dv.nouvelles[0])}"
        if dv.connues:
            return f"{nom} ferme ce cabinet et continue à " + " ; ".join(f"{cabinet(x)}{km(x)}" for x in dv.connues)
        if dv.salarie:
            return f"{nom} devient salarié ({cabinet(dv.salarie[0])}{km(dv.salarie[0])})"
        if dv.salarie_deja:      # salarié là avant la fermeture : rien de nouveau de ce côté
            return f"{nom} ferme son cabinet ; reste salarié à {cabinet(dv.salarie_deja[0])}{km(dv.salarie_deja[0])}"
        if dv.autre:
            return f"{nom} exerce autrement ({cabinet(dv.autre[0])}{km(dv.autre[0])})"
        return f"{nom} : lieu d'exercice non indiqué" if dv.inscrit else f"{nom} n'exerce plus (raison non précisée)"

    def ordre_depart(dv: Devenir) -> tuple[int, float]:
        """Rang d'un praticien d'un cabinet de groupe qui part : son groupe, puis la distance de son lieu."""
        g, l = groupe_depart(dv)
        d = distance(l) if l and zone else None
        return list(GROUPES_DEPART).index(g), d[0] if d else float("inf")

    def depart_groupe(devenirs: list[Devenir]) -> str:
        """« Le cabinet a quitté le RPPS (13 praticiens). Exercent ailleurs (4) : Dr A à Nice (9 km), … » : un groupe
        par devenir, les plus proches d'abord dans chaque groupe ; la ville seulement (l'adresse est dans « Détail »)."""
        groupes: dict[str, list[str]] = defaultdict(list)
        for dv in sorted(devenirs, key=ordre_depart):
            g, l = groupe_depart(dv)
            groupes[g].append(praticien(dv.rpps) + (f" à {ville(l)}{km(l)}" if l else ""))
        parts = []
        for g, (un, plusieurs) in GROUPES_DEPART.items():
            if qui := groupes.get(g):
                parts.append(f"{un if len(qui) == 1 else plusieurs} ({len(qui)}) : {', '.join(qui)}")
        return f"Le cabinet a quitté le RPPS ({len(devenirs)} praticiens). " + ". ".join(parts) + ". D'après le RPPS"

    def detail(m: _Mouvement, ici: dict, entrant: bool, douteuse: bool) -> str:
        nom = praticien(m.rpps) if m.rpps else "Le cabinet"
        ajouts = []
        if m.sous_type == "hors_zone":
            t = (f"{nom} part s'installer à {ici['adresse']}{km(m.ici)}, d'après le RPPS"
                 + (f" ; ancienne adresse : {lieu(m.avant)['adresse']}" if m.avant else ""))
        elif m.sous_type == "demenage" and m.avant:
            t = f"{nom}{' arrive dans la zone' if entrant else ''} : {lieu(m.avant)['adresse']} → {ici['adresse']}"
        elif m.categorie == "depart" and m.devenirs and not m.rpps and len(m.devenirs) > 1:
            t = depart_groupe(m.devenirs)
        elif m.categorie == "depart" and m.devenirs:
            t = (("" if m.rpps else "Le cabinet a quitté le RPPS. ")
                 + " ; ".join(depart(dv) for dv in m.devenirs) + ". D'après le RPPS")
        elif m.sous_type == "deuxieme_site" and m.avant and m.rpps:
            t = f"{nom} ouvre un autre lieu d'exercice à {ici['adresse']} ; toujours à {cabinet(m.avant)}"
        elif m.e["type"] == "apparu" and m.rpps:
            t = texte_brut(next((p for p in m.e["detail"].split(" ; ") if m.rpps in p), m.e["detail"]))
        elif m.sous_type == "nouveau_praticien" and m.rpps and not m.e["detail"]:
            t = f"{nom}, qui n'était pas inscrit au registre, exerce à {cabinet(m.ici)}"
        else:
            t = texte_brut(m.e["detail"] or "")
        for motif, phrase in _PHRASES:
            t = motif.sub(lambda x: x.expand(phrase).replace("{ici}", cabinet(m.ici)), t)
        if m.categorie != "depart" and m.devenirs and (autres := [x for x in m.devenirs[0].connues
                                                                  if x["id_structure"] != m.ici["id_structure"]]):
            ajouts.append("exerce aussi à " + " ; ".join(cabinet(x) for x in autres))
        if (m.disparu and m.disparu["sous_type"] == "avec_successeur" and m.sous_type != "administratif"
                and (s := structures.get(m.disparu["id_ancien_cabinet"] or "")) and s["id_structure"] != m.ici["id_structure"]
                and (repreneurs := [x for x in s["rpps_decideurs"] or [] if x != m.rpps])):
            ajouts.append("à la même adresse, au même moment : " + ", ".join(noms.get(x, "un confrère") for x in repreneurs)
                          + " (reprise probable)")
        if douteuse:
            ajouts.append(DOUTES[m.regle])
        return " ; ".join([t, *ajouts])

    def ancien_utile(m: _Mouvement) -> bool:
        """Le numéro de l'ancien cabinet peut-il servir ? Pas celui d'un cabinet qui a lui-même quitté le registre."""
        if not m.avant:
            return False
        if m.avant["id_structure"] == m.ici["id_structure"]:
            return True
        return (structures.get(m.avant["id_structure"] or "") or {}).get("statut") in ("présente", None)

    def ville(s: dict) -> str:
        return lieu(s)["commune"] or s["code_postal"] or "commune inconnue"

    def destination_de(m: _Mouvement) -> dict | None:
        if m.categorie == "depart" and m.rpps and m.devenirs:
            dv = m.devenirs[0]
            return next(iter((*dv.connues, *dv.salaries)), None)
        return None

    def elements(m: _Mouvement, adresse: str, tel: str | None, entrant: bool, douteuse: bool, oppose: bool,
                 alerte: str | None = None, alerte_ancien: str | None = None) -> dict:
        """Ce qu'il faut pour écrire l'action d'une ligne (``ecrire_action``) ; ``alerte`` : mise en garde sur le numéro
        (``controle_tel``), écrite à côté de lui."""
        nom = noms.get(m.rpps or "")
        rs = _propre(m.ici["raison_sociale"] or m.ici["enseigne"])
        ancien = None
        tel_ancien = ancien_tel(m)[0]
        if not tel and tel_ancien and ancien_utile(m) and m.categorie != "depart":
            role = ("demenage" if m.sous_type == "demenage" else "principal" if m.sous_type == "deuxieme_site"
                    else "ancien")
            ancien = {"tel": tel_ancien, "role": role, "alerte": alerte_ancien,
                      "cabinet": _propre(m.avant["raison_sociale"] or m.avant["enseigne"]) or ville(m.avant)}
        destination = successeur = hors = ""
        dest = destination_de(m)
        if dest:
            destination = cabinet(dest)
        if m.sous_type == "avec_successeur":
            s = structures.get((m.disparu or m.e)["id_ancien_cabinet"] or "")
            successeur = " et le ".join(noms[x] for x in (s or {}).get("rpps_decideurs") or [] if x in noms and x != m.rpps)
            successeur = f"son successeur, le {successeur}" if successeur else "son successeur"
        cas = ("entrant" if entrant else "suivi" if destination and m.sous_type in ("autre_site", "sans_successeur")
               else "sans_successeur" if m.sous_type == "autre_site" else m.sous_type)
        if cas == "suivi" and zone and dest and (d := distance(dest)) and d[0] > zone.rayon_km:
            cas, hors = "suivi_hors_zone", f"{ville(dest)}, {round(d[0])} km"
        return {"oppose": oppose, "cas": cas, "douteuse": douteuse, "adresse": adresse, "noms": [nom] if nom else [],
                "rs": rs, "tel": tel, "tel_alerte": alerte, "ancien": ancien, "destination": destination, "successeur": successeur,
                "hors_zone": hors}

    def court(m: _Mouvement, entrant: bool, douteuse: bool, sv) -> tuple[str, str]:
        """(événement court, sa base) : une phrase sans nom de praticien, ≤ ``COURT_MAX`` caractères ; la liste complète
        reste dans ``detail``. La base seule sert quand des lignes regroupées n'ont pas les mêmes compléments."""
        st, av, ici_ = m.sous_type, m.avant, m.ici

        def cab(s: dict) -> str:
            return f"{_propre(s['raison_sociale'] or s['enseigne']) or 'un cabinet'} ({ville(s)})"
        comp = []
        if entrant and av:
            base = f"Arrive dans votre zone, venant de {ville(av)}"
        elif st == "nouvelle_adresse":
            base = "S'installe à son compte à une nouvelle adresse"
        elif st == "adresse_occupee":
            base = "S'installe à son compte là où d'autres dentistes exercent déjà"
        elif st == "reprise":
            base = "Reprend le cabinet comme titulaire"
        elif st == "passage_titulaire":
            base = "Devient titulaire du cabinet où il exerçait ; le titulaire précédent reste"
        elif st == "deuxieme_site":
            base = "Ouvre un deuxième cabinet"
            if av:
                comp.append(f"garde {cab(av)}")
        elif st == "demenage":
            base = (f"Déménage : {_propre(av['adresse']) or '?'} → {_propre(ici_['adresse']) or '?'} ("
                    + (ville(ici_) if ville(av) == ville(ici_) else f"{ville(av)} → {ville(ici_)}") + ")") if av \
                else "Déménage"
        elif st == "nouveau_praticien":
            base = "Nouveau praticien dans le cabinet, jamais inscrit au registre auparavant"
        elif st in ("arrivee", "arrivee_ameli"):
            base = "Rejoint le cabinet (à confirmer)"
        elif st == "avec_successeur":
            base = "Le cabinet a quitté le registre ; un successeur s'est installé à la même adresse"
        elif st == "hors_zone":
            base = f"Quitte votre zone pour {ville(ici_)}{km(ici_)}"
        elif m.categorie == "depart" and not m.rpps:
            centre = (ici_["type_structure"] or "").startswith("centre")
            base = f"{'Le centre de santé' if centre else 'Le cabinet'} a quitté le registre"
            if n := len(m.devenirs):
                ailleurs = sum(bool(dv.nouvelles or dv.connues or dv.salaries or dv.autre) for dv in m.devenirs)
                comp.append(f"{n} praticien{'s' if n > 1 else ''} concerné{'s' if n > 1 else ''}, "
                            + ("la plupart exercent ailleurs" if n > 1 and ailleurs > n / 2 else
                               f"{ailleurs} exerce{'nt' if ailleurs > 1 else ''} ailleurs") + " (voir Détail)")
        elif m.categorie == "depart":
            base = "Ferme ce cabinet" if st == "autre_site" else "Le cabinet a quitté le registre"
            if m.devenirs:
                dv = m.devenirs[0]
                comp.append(f"part s'installer à {ville(dv.nouvelles[0])}{km(dv.nouvelles[0])}" if dv.nouvelles else
                            f"continue à {ville(dv.connues[0])}{km(dv.connues[0])}" if dv.connues else
                            f"devient salarié à {ville(dv.salarie[0])}{km(dv.salarie[0])}" if dv.salarie else
                            f"reste salarié à {ville(dv.salarie_deja[0])}{km(dv.salarie_deja[0])}" if dv.salarie_deja
                            else "exerce autrement" if dv.autre else "lieu d'exercice non indiqué" if dv.inscrit
                            else "n'exerce plus (raison non précisée)")
        else:
            base = categories.SOUS_TYPES[st][1].libelle
        if av and st not in ("demenage", "deuxieme_site", "hors_zone", "reprise", "passage_titulaire") and not entrant and m.categorie != "depart" \
                and av["id_structure"] != ici_["id_structure"]:
            comp.append(f"venait de {cab(av)}")
        if sv and sv.code == "cree" and "autre adresse" not in sv.texte and (d := re.search(r"\d\d/\d\d/\d{4}", sv.texte)):
            comp.insert(0, f"société créée le {d[0]}")
        if douteuse:
            comp.insert(0, "peut-être une simple correction d'adresse")
        return _raccourcir(base, comp), _raccourcir(base, [])

    out, retires = [], 0
    for m in mouvements:
        ici, e, entrant = lieu(m.ici), m.e, False
        situe = {"distance_km": None, "dans_zone": None, "distance_source": None, "_distance_km": None}
        if zone:
            dist, d_avant = distance(m.ici), distance(m.avant) if m.avant else None
            dedans = dist is not None and dist[0] <= zone.rayon_km
            avant_dedans = d_avant is not None and d_avant[0] <= zone.rayon_km
            # lieu introuvable : gardé, sauf si l'ancienne adresse est connue et hors zone
            if not (dedans or avant_dedans or (dist is None and d_avant is None)):
                continue
            if m.sous_type == "demenage" and dist is not None and d_avant is not None:
                if avant_dedans and not dedans:
                    m.categorie, m.sous_type = "depart", "hors_zone"
                entrant = dedans and not avant_dedans
            situe = {"distance_km": round(dist[0]) if dist else None, "dans_zone": dedans if dist else None,
                     "distance_source": dist[1] if dist else "inconnue",
                     "_distance_km": dist[0] if dist else None}      # non arrondie : « à moins de 5 km » (presentation)
        av = None
        if am and m.rpps and (nom := noms.get(m.rpps)) and recoupement.cle_nom(nom) not in homonymes:
            av = recoupement.avis(am, nom, m.sous_type, str(e["jour"]), m.ici, m.avant)
        if m.sous_type == "arrivee" and av and av.code in recoupement.ARRIVEE_VUE:
            m.categorie, m.sous_type = "equipe", "arrivee_ameli"     # sort du masquage, reste « à vérifier » (D4)
        departement = m.ici["departement"] or geo.departement(ici["code_commune"], m.ici["code_postal"])
        if ((categories_ and m.categorie not in categories_) or (sous_types and m.sous_type not in sous_types)
                or (departements and departement not in departements)):
            continue
        ids = {x for ev in m.evs for x in (ev["id_structure"], ev["id_precedent"], ev.get("id_ancien_cabinet"),
                                           *_STRUCTURE.findall(ev["detail"] or "")) if x}
        ids |= {s["id_structure"] for s in (m.ici, m.avant, *(x for dv in m.devenirs for x in (
            *dv.nouvelles, *dv.connues, *dv.salarie, *dv.autre))) if s and s["id_structure"]}
        oppose = any(opp.vise(ev, cites[id(m)], ids) for ev in m.evs)
        if oppose and not interne:
            retires += 1
            continue
        cat, st = categories.SOUS_TYPES[m.sous_type]
        douteuse = m.sous_type in ("demenage", "hors_zone") and m.regle in DOUTES
        fiabilite = _fiabilite(m, ici["commune"] is not None, douteuse)
        if cat.code == "depart" and fiabilite == "sur":
            fiabilite = "probable"      # le RPPS seul peut perdre un cabinet ouvert (auteur, 16/12/2026) : « sûr » si Sirene le dit fermé
        # Sirene (Insee, indépendant du RPPS) : confirme -> « sûr », départ encore actif -> « à vérifier »
        siret = (m.ici["siret_rpps"] or "").replace(" ", "") or sirets_retrouves.get(m.ici["id_structure"] or "")
        sv = sirene.avis(sirene.etablissement(siret), m.sous_type, str(e["jour"]), m.ici["adresse"],
                         m.ici["code_postal"]) if SIRENE and siret else None
        fiabilite = sirene.effet(sv, fiabilite)
        fiabilite, priorite = recoupement.effet(av, fiabilite, st.priorite)
        tel = national(m.ici["telephone_rpps"])
        tel_source = telephones.SOURCE_RPPS if tel else None
        tel_ancien, tel_ancien_source = ancien_tel(m)
        if not tel and (x := completes.get(m.ici["id_structure"])):
            tel, tel_source = x[0], x[1]
        info = None
        if not tel:
            info = ("en déménagement" if m.sous_type in ("demenage", "hors_zone") or m.ici["id_structure"] in demenagent else
                    "nouveau cabinet, numéro pas encore connu" if m.categorie == "installation"
                    or m.sous_type == "deuxieme_site" else "non renseigné")
        # lot 3 : numéros douteux signalés, jamais retirés ; la fiabilité du mouvement ne change pas
        alertes = ctl.alertes(tel, m.ici, brut=None if tel else m.ici["telephone_rpps"], nom=noms.get(m.rpps or ""),
                              du_registre=tel_source == telephones.SOURCE_RPPS) if ctl else []
        alertes_ancien = ctl.alertes(tel_ancien, m.avant) if ctl and tel_ancien else []
        info = " ; ".join(x for x in (info, *alertes) if x) or None
        # stable : le premier événement publié du mouvement ; ce qui le complète ensuite ne le change pas
        premier = min(m.evs, key=lambda x: (x["jour"], x["id_structure"]))
        cle = "|".join((m.rpps or premier["type"], premier["id_structure"], str(premier["jour"])))
        dernier = max(x["jour"] for x in m.evs)
        # un événement de cabinet (contact, administratif) garde les noms de ses titulaires
        qui = [m.rpps] if m.rpps else ([] if m.categorie == "depart" else titulaires[id(m)])
        out.append({
            "jour": e["jour"], "jour_precedent": e["jour_precedent"], "complete_le": dernier if dernier > e["jour"] else None,
            "type": e["type"], "changement_rpps": " + ".join(dict.fromkeys(historique.LIBELLES.get(x["type"], x["type"])
                                                                          for x in (e, *m.evs))),
            "id_mouvement": hashlib.md5(cle.encode()).hexdigest()[:16],
            "id_structure": m.ici["id_structure"], "id_precedent": (m.avant or {}).get("id_structure") or e["id_precedent"],
            "categorie": cat.code, "categorie_libelle": cat.libelle, "sous_type": st.code, "sous_type_libelle": st.libelle,
            "priorite": priorite, "que_faire": cat.que_faire, "fiabilite": fiabilite,
            "fiabilite_libelle": categories.FIABILITES[fiabilite][0], "entrant": entrant,
            "etablissement": e.get("etablissement") if m.ici["id_structure"] == e["id_structure"] else None,
            "statut_structure": m.ici["statut"], "raison_sociale": m.ici["raison_sociale"], "enseigne": m.ici["enseigne"],
            "type_structure": m.ici["type_structure"], "departement": departement, "code_postal": m.ici["code_postal"],
            "adresse": _propre(m.ici["adresse"]) or None, "complement_adresse": _propre(m.ici["complement_adresse"]) or None,
            "commune": ici["commune"], "code_commune": ici["code_commune"], "commune_source": ici["commune_source"],
            "lieu": ici["code_commune"] or m.ici["code_postal"], **situe,
            "praticien": " ; ".join(noms.get(r, "praticien (nom non trouvé)") for r in qui) or None,
            "telephone": tel, "telephone_source": tel_source, "telephone_info": info,
            "ancien_cabinet": cabinet(m.avant) if m.avant else None,
            "ancienne_adresse": _propre(m.avant["adresse"]) or None if m.avant else None,
            "ancien_code_postal": m.avant["code_postal"] if m.avant else None,
            "telephone_ancien_cabinet": tel_ancien, "telephone_ancien_cabinet_source": tel_ancien_source,
            "detail": detail(m, ici, entrant, douteuse) + (suffixe := (f" ; Sirene : {sv.texte}" if sv else "")
                                                           + (f" ; Ameli : {av.texte}" if av else "")),
            # départ d'un cabinet de plusieurs praticiens : une ligne de « Détail » par praticien, même id_mouvement
            "_praticiens": [{"praticien": praticien(dv.rpps), "rpps": dv.rpps,
                             "detail": f"Le cabinet a quitté le RPPS ({len(m.devenirs)} praticiens) ; {depart(dv)}. "
                                       f"D'après le RPPS{suffixe}"} for dv in sorted(m.devenirs, key=ordre_depart)]
            if m.categorie == "depart" and not m.rpps and len(m.devenirs) > 1 else [],
            "action": ecrire_action(parts := elements(m, ici["adresse"], tel, entrant, douteuse, oppose,
                                                      controle_tel.Controle.court(alertes),
                                                      controle_tel.Controle.court(alertes_ancien))),
            "telephone_ancien_cabinet_info": " ; ".join(alertes_ancien) or None,
            "_action": parts, "telephone_ancien_utile": ancien_utile(m),
            **dict(zip(("evenement_court", "evenement_base"), court(m, entrant, douteuse, sv))),
            "opposition": oppose, "rpps": m.rpps, "regle_classement": m.regle,
            "distance_adresses_m": ban.distance_m(m.avant["adresse"], m.avant["code_postal"], m.ici["adresse"],
                                                  m.ici["code_postal"]) if m.avant else None,
            "ameli": av.texte if av else None, "ameli_avis": av.code if av else None,
            "siret": siret or None, "sirene": sv.texte if sv else None, "sirene_avis": sv.code if sv else None,
        })
    nb = Counter(x["lieu"] for x in out)
    for x in out:
        x["nb_evenements_lieu"] = nb[x["lieu"]]
    # les plus récents d'abord ; les praticiens d'un même cabinet restent côte à côte
    out.sort(key=lambda x: (x["type"], x["id_structure"] or "", x["praticien"] or ""))
    out.sort(key=lambda x: x["complete_le"] or x["jour"], reverse=True)
    if tri == "depart":
        out.sort(key=lambda x: ORDRE_DEPART.index(x["categorie"]))
    if tri == "lieu":           # tri stable : les plus récents d'abord dans chaque lieu
        out.sort(key=lambda x: (-x["nb_evenements_lieu"], x["commune"] or "~", x["lieu"] or ""))
    return {"mouvements": out[:limite] if limite else out, "total": len(out), "retires_opposition": retires,
            "sirets_opposition_inconnus": opp.sirets_inconnus, "zone": vide["zone"]}
