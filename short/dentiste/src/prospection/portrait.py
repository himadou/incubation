"""Portrait chiffré d'une zone (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R2) : le premier contact des préventes.

Zone : une commune et un rayon (centres de communes, comme ``mouvements.Zone``) ou des départements. Contenu, en
comptes seulement :

- les structures du dernier jour de l'historique par nature (cabinets individuels, cabinets de groupe, sociétés
  d'exercice, centres de santé) et celles où exerce un orthodontiste (qualification ODF) ;
- les signaux positifs (installations, reprises, nouveaux lieux, équipes) des 12 derniers mois, par type et par mois
  (l'historique ne remonte qu'à sa première extraction) ;
- la couverture téléphonique en **sites distincts** après correction gratuite (numéro livré : jamais un mobile) ;
- la couverture du registre : une région dont le taux de signaux par structure est inférieur à ``SEUIL_DEGRADE`` fois
  le taux national est signalée « à couverture dégradée » (mesuré à chaque calcul, jamais une liste écrite en dur ;
  le seuil est une **hypothèse**).

Aucun compte de 1 ou 2 n'est publié (``agregats.SEUIL``) : la case dit « moins de 3 ». Un total n'est publié que si
toutes ses parties le sont (``agregats.total_sur``), sinon une petite case se retrouverait par soustraction : il dit
« non publié ». Aucun nom, aucune adresse.
Sorties : ``calculer`` (API, page Historique), ``ecrire_pdf`` (Jinja2 → WeasyPrint), CLI ``prospection portrait``.
"""

from __future__ import annotations

import logging
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import duckdb

from . import DATA_DIR, agregats, geo, historique, mouvements

log = logging.getLogger(__name__)

NATURES = {"SA07": "Cabinets individuels", "SA08": "Cabinets de groupe", "SA09": "Sociétés d'exercice",
           "SA05": "Centres de santé"}
ODF = "Orthopédie dento-faciale"
POSITIFS = ("installation", "reprise", "nouveau_lieu", "equipe")
LIBELLES = {"installation": "Installations", "reprise": "Reprises", "nouveau_lieu": "Nouveaux lieux",
            "equipe": "Équipes qui s'agrandissent"}
PERIODE_JOURS = 365
SEUIL_DEGRADE = 0.5            # hypothèse : moins de la moitié du taux national de signaux par structure
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


@dataclass(frozen=True)
class ZonePortrait:
    code_commune: str | None = None
    rayon_km: float = mouvements.RAYON_DEFAUT
    departements: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self):
        if bool(self.code_commune) == bool(self.departements):
            raise ValueError("indiquer soit une commune (avec un rayon), soit des départements")


def case(n: int) -> dict:
    """{nombre, libelle} : ``nombre`` vaut None sous le seuil (la case dit « moins de 3 »)."""
    ok = agregats.publiable(n)
    return {"nombre": n if ok else None, "libelle": f"{n:,}".replace(",", " ") if ok else
            agregats.MOINS.format(seuil=agregats.SEUIL)}


def _snapshot() -> tuple[str, Path]:
    jour = historique.couverture()[1]
    return jour, historique.racine() / "snapshots" / jour / "structures.parquet"


TYPES = {"cabinet individuel": "SA07", "cabinet de groupe": "SA08", "société d'exercice": "SA09",
         "centre de santé": "SA05"}


def _structures() -> tuple[str, list[dict]]:
    jour, p = _snapshot()
    src = f"read_parquet('{str(p).replace(chr(39), chr(39) * 2)}')"
    con = duckdb.connect()
    try:
        cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()}
        odf = f"coalesce(specialites, '') LIKE '%{ODF}%'" if "specialites" in cols else "false"
        dep = "departement" if "departement" in cols else "NULL::VARCHAR"
        types = ", ".join(f"'{t.replace(chr(39), chr(39) * 2)}'" for t in TYPES)
        c = con.execute(f"""SELECT id_structure, type_structure, {dep} AS departement, code_commune, code_postal,
                                   {odf} AS odf
                            FROM {src} WHERE type_structure IN ({types})""")
        noms = [d[0] for d in c.description]
        out = [dict(zip(noms, r)) for r in c.fetchall()]
    finally:
        con.close()
    for s in out:
        s["code_secteur"] = TYPES[s["type_structure"]]
        s["departement"] = s["departement"] or geo.departement(s["code_commune"], s["code_postal"])
    return jour, out


def _dans_zone(z: ZonePortrait, structures: list[dict]) -> tuple[list[dict], str]:
    if z.departements:
        deps = set(z.departements)
        return [s for s in structures if s["departement"] in deps], \
            ("département " if len(deps) == 1 else "départements ") + ", ".join(sorted(deps))
    com = mouvements.communes()
    mz = mouvements.Zone(z.code_commune, z.rayon_km)
    centre = mz.centre(com)
    out = []
    for s in structures:
        pt = com.point(s["code_commune"], s["code_postal"])
        if pt and geo.haversine_km(centre["lat"], centre["lon"], pt[0], pt[1]) <= z.rayon_km:
            out.append(s)
    return out, f"{z.rayon_km:g} km autour {geo.de_lieu(centre['nom'])}"


def _signaux(z: ZonePortrait, du: date) -> list[dict]:
    arg = ({"departements": list(z.departements)} if z.departements
           else {"zone": mouvements.Zone(z.code_commune, z.rayon_km)})
    return mouvements.lister(categories_=list(POSITIFS), du=du, **arg)["mouvements"]


def nom_mois(d: str) -> str:
    return f"{MOIS[int(d[5:7]) - 1]} {d[:4]}"


@lru_cache(maxsize=2)
def _couverture_regions(_version: str, jour: str) -> dict:
    """Taux de signaux positifs par structure, par région et en France, sur toute la période suivie."""
    _, structures = _structures()
    reg = {d: n for n, ds in geo.REGIONS.values() for d in ds}
    par_region = Counter(reg.get(s["departement"]) for s in structures)
    sig = Counter(reg.get(m["departement"]) for m in mouvements.lister(categories_=list(POSITIFS))["mouvements"])
    total_s, total_m = sum(par_region.values()), sum(sig.values())
    france = total_m / total_s if total_s else 0.0
    regions = {}
    for r, n in par_region.items():
        if not r or not n:
            continue
        taux = sig.get(r, 0) / n
        regions[r] = {"nom": r, "taux_pour_mille": round(1000 * taux, 1),
                      "degradee": bool(france) and taux < SEUIL_DEGRADE * france}
    return {"france_pour_mille": round(1000 * france, 1), "regions": regions}


def couverture_regions() -> dict:
    v = historique.courant()
    return _couverture_regions(str(v), historique.couverture()[1])


def _telephone(z: ZonePortrait, ids: set[str], departements: list[str], *, pr=None, memoriser: bool = False) -> dict:
    """Sites distincts de la zone (``groupe_id``) et ceux qui ont un téléphone livré, après correction sans réseau."""
    from . import fichier

    if not departements:
        return {"sites": case(0), "avec_telephone": case(0), "pct": None}
    pr, rows, _ = fichier.compute(fichier.Zone(departements=departements), network=False, pr=pr, memoriser=memoriser)
    i = {c: k for k, c in enumerate(fichier.COLUMNS)}
    sites: dict[str, bool] = defaultdict(bool)
    for r in rows:
        if r[i["id_structure"]] in ids:
            sites[r[i["groupe_id"]]] |= r[i["telephone"]] is not None
    n, avec = len(sites), sum(sites.values())
    return {"sites": case(n), "avec_telephone": case(avec),
            "pct": round(100 * avec / n, 1) if n and agregats.publiable(n) else None}


def calculer(z: ZonePortrait, *, pr=None, memoriser: bool = False, telephone: bool = True) -> dict:
    """Le portrait de la zone (voir le module) ; toutes les cases passent par ``case``."""
    jour, tout = _structures()
    zs, libelle = _dans_zone(z, tout)
    natures = Counter(s["code_secteur"] for s in zs)
    couvert = historique.couverture()
    au = date.fromisoformat(couvert[1])
    du = max(date.fromisoformat(couvert[0]), au - timedelta(days=PERIODE_JOURS))
    sig = _signaux(z, du)
    mois = sorted({str(m["jour"])[:7] for m in sig})
    par_mois = Counter((str(m["jour"])[:7], m["categorie"]) for m in sig)
    par_cat = Counter(m["categorie"] for m in sig)
    reg = {d: n for n, ds in geo.REGIONS.values() for d in ds}
    deps = sorted({s["departement"] for s in zs if s["departement"]})
    cr = couverture_regions()
    regions = sorted({reg[d] for d in deps if d in reg})
    # pas de total par ligne : chaque colonne (un type de signal) est une partition indépendante des autres
    colonnes = {c: [par_mois.get((m, c), 0) for m in mois] for c in POSITIFS}
    totaux = {c: agregats.total_sur(colonnes[c], par_cat.get(c, 0)) for c in POSITIFS}
    return {
        "zone": libelle, "extraction": jour, "du": du.isoformat(), "au": au.isoformat(), "seuil": agregats.SEUIL,
        "structures": [{"code": c, "nom": NATURES[c], **case(natures.get(c, 0))} for c in NATURES],
        "total_structures": agregats.total_sur([natures.get(c, 0) for c in NATURES]),
        "odf": case(sum(bool(s["odf"]) for s in zs)),
        "signaux": {
            "categories": [{"code": c, "nom": LIBELLES[c], **totaux[c]} for c in POSITIFS],
            "total": agregats.total_sur([t["nombre"] if t["nombre"] is not None else 1 for t in totaux.values()],
                                        len(sig)),
            "mois": [{"mois": m, "nom": nom_mois(m),
                      "cases": [case(par_mois.get((m, c), 0)) for c in POSITIFS]} for m in mois]},
        "telephone": (_telephone(z, {s["id_structure"] for s in zs}, deps, pr=pr, memoriser=memoriser)
                      if telephone else None),
        "couverture": {"seuil_degrade": SEUIL_DEGRADE, "france_pour_mille": cr["france_pour_mille"],
                       "regions_zone": [cr["regions"][r] for r in regions if r in cr["regions"]],
                       "regions_degradees": sorted(r for r, v in cr["regions"].items() if v["degradee"])},
    }


def html(p: dict) -> str:
    from . import documents

    return documents.render_html("portrait.html.j2", p=p, date_fr=documents.date_fr,
                                 du=date.fromisoformat(p["du"]), au=date.fromisoformat(p["au"]))


def ecrire_pdf(p: dict, dest: Path | None = None) -> Path:
    from . import documents

    import unicodedata

    plat = unicodedata.normalize("NFKD", p["zone"].lower()).encode("ascii", "ignore").decode()
    nom = re.sub(r"-+", "-", "".join(ch if ch.isalnum() else "-" for ch in plat)).strip("-")
    dest = dest or DATA_DIR / "out" / "portrait" / f"{date.today().isoformat()}-{nom}.pdf"
    return documents.write_pdf(html(p), dest)
