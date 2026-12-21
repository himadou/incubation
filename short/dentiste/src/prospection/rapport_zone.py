"""Rapport de zone mensuel (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R5) : le cœur de l'abonnement.

Pour une zone (commune + rayon, ou départements, comme ``portrait.ZonePortrait``) et un mois, **en comptes
seulement** :

- le portrait chiffré de la zone (R2, ``portrait.calculer``) ;
- les signaux de structures du mois (R4) comptés par événement et par fiabilité, et les indices par commune du mois
  (déjà regroupés sous le seuil par ``agregats.regrouper``) ; la liste nominative des signaux n'est jamais dans le
  rapport : elle part à côté, par l'export des signaux, qui l'inscrit au journal des livraisons ;
- l'évolution sur 12 mois (signaux et indices par mois ; l'historique ne remonte qu'à sa première extraction) ;
- le contexte public : zonage des chirurgiens-dentistes des communes de la zone (ARS), effectifs, densité et
  honoraires moyens des libéraux par département (CNAM, seuil de 5 de la source), effectifs et part des 60 ans et
  plus (DREES) ; sources archivées par ``ingest/contexte.py`` ;
- pour une zone commune + rayon, le **volume attendu** (signaux par mois au rayon choisi, d'après l'historique) et le
  **rayon proposé** : le plus petit rayon de ``RAYONS`` qui donne au moins ``CIBLE_PAR_MOIS`` signaux par mois
  (document : « 2 à 3 signaux par mois » ; **hypothèse**, mesurée sur un historique encore court).

Un signal compte pour le mois où le registre l'a montré, avec la durée de conservation lue à la fin de ce mois
(``conservation``) : un signal sorti du flux depuis reste compté dans l'évolution, jamais livré.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from . import agregats, geo, historique, mouvements, portrait, signaux
from .ingest import contexte

CIBLE_PAR_MOIS = 2               # hypothèse (document : 2 à 3 signaux par mois)
RAYONS = (10, 15, 20, 25, 30, 40, 50, 60, 80, 100)
MOIS_EVOLUTION = 12
JOURS_PAR_MOIS = 30.4375
ANNEES_TENDANCE = 5
EVENEMENTS = {signaux.NOUVELLE_STRUCTURE: "Nouvelles structures", signaux.NOUVEAU_TITULAIRE: "Nouveaux titulaires",
              signaux.NOUVELLE_ADRESSE: "Nouvelles adresses", signaux.NOUVEAU_SITE: "Nouveaux sites",
              "agrandie": "Équipes agrandies", signaux.CENTRE_OUVERT: "Centres de santé ouverts"}
ORDRE_ZONAGE = tuple(contexte.NIVEAUX_ZONAGE.values())


# --- période ------------------------------------------------------------------------------------------------------

def _premier(d: date) -> date:
    return d.replace(day=1)


def _fin_mois(d: date) -> date:
    return (_premier(d) + timedelta(days=32)).replace(day=1) - timedelta(days=1)


def _mois_avant(d: date, n: int) -> date:
    a, m = divmod(d.year * 12 + d.month - 1 - n, 12)
    return date(a, m + 1, 1)


def mois_par_defaut(couvert: tuple[str, str]) -> str:
    """Le dernier mois terminé que l'historique couvre (même en partie), sinon le mois en cours."""
    fin = date.fromisoformat(couvert[1])
    precedent = _mois_avant(fin, 1)
    if fin == _fin_mois(fin):
        return fin.strftime("%Y-%m")
    return precedent.strftime("%Y-%m") if precedent.isoformat()[:7] >= couvert[0][:7] else fin.strftime("%Y-%m")


def bornes(mois: str, couvert: tuple[str, str]) -> tuple[date, date, bool]:
    """(du, au, complet) du mois ``AAAA-MM``, ramenés à la période couverte par l'historique."""
    d = date.fromisoformat(f"{mois}-01")
    du, au = max(d, date.fromisoformat(couvert[0])), min(_fin_mois(d), date.fromisoformat(couvert[1]))
    if du > au:
        raise ValueError(f"l'historique ne couvre pas {mois} (du {couvert[0]} au {couvert[1]})")
    return du, au, (du, au) == (d, _fin_mois(d))


# --- signaux ------------------------------------------------------------------------------------------------------

def _evenement(libelle: str) -> str:
    return libelle if libelle in EVENEMENTS else "agrandie"


def _par_mois(rows: list[dict], debut: date, fin: date) -> dict[str, signaux.Resultat]:
    """Signaux et indices de chaque mois de ``debut`` à ``fin``, conservation lue à la fin du mois."""
    from . import diffusion

    infos = signaux.infos_structures()
    natures = signaux.natures()
    sirets = [m.get("siret") or (infos.get(m["id_structure"]) or {}).get("siret") for m in rows]
    diff = diffusion.verifier(sirets)
    out = {}
    m = _premier(debut)
    while m <= fin:
        cle = m.strftime("%Y-%m")
        du_mois = [r for r in rows if str(r["jour"])[:7] == cle]
        out[cle] = signaux.construire(du_mois, natures=natures, structures=infos, diffusion=diff,
                                      le=min(_fin_mois(m), fin))
        m = _mois_avant(m, -1)
    return out


def _total_cases(cases: list[agregats.Case]) -> dict:
    if any(c.nombre is None for c in cases):
        return {"nombre": None, "libelle": agregats.NON_PUBLIE}
    n = sum(c.nombre for c in cases)
    return {"nombre": n, "libelle": str(n)}


def _resume_signaux(r: signaux.Resultat) -> dict:
    ev = Counter(_evenement(s["signal"]) for s in r.signaux)
    fi = Counter(s["fiabilite"] for s in r.signaux)
    return {"total": len(r.signaux), "avec_telephone": sum(1 for s in r.signaux if s["telephone"]),
            "evenements": [{"code": k, "nom": v, "nombre": ev.get(k, 0)} for k, v in EVENEMENTS.items()],
            "fiabilites": [{"nom": f, "nombre": fi.get(f, 0)} for f in signaux.FIABILITES]}


# --- contexte -----------------------------------------------------------------------------------------------------

def _dep(code: str, v: dict) -> str | None:
    return v.get("departement") or geo.departement(code)


def communes_zone(z: portrait.ZonePortrait) -> set[str]:
    """Codes INSEE des communes de la zone (centre de commune dans le rayon, ou commune des départements)."""
    ref = geo.communes()
    if z.departements:
        deps = set(z.departements)
        return {c for c, v in ref.items() if _dep(c, v) in deps}
    centre = mouvements.Zone(z.code_commune, z.rayon_km).centre(mouvements.communes())
    return {c for c, v in ref.items() if geo.haversine_km(centre["lat"], centre["lon"], v["lat"], v["lon"]) <= z.rayon_km}


def _zonage(codes: set[str]) -> dict:
    lignes = contexte.zonage_communes(codes)
    par = Counter(e["niveau"] for e in lignes)
    pop = Counter()
    for e in lignes:
        pop[e["niveau"]] += e["population"]
    return {"communes": len(lignes), "population": sum(pop.values()),
            "niveaux": [{"niveau": n, "communes": par[n], "population": pop[n]} for n in ORDRE_ZONAGE if par.get(n)],
            # dates JJ/MM/AAAA des arrêtés ARS en vigueur, de la plus ancienne à la plus récente
            "arretes": sorted({e["date_arrete"] for e in lignes if e["date_arrete"]},
                              key=lambda d: d[-4:] + d[3:5] + d[:2])}


def _cnam_case(n) -> dict | None:
    if n is None:
        return None
    return {"nombre": n if agregats.publiable(n, agregats.SEUIL_CNAM) else None,
            "libelle": f"{n:,}".replace(",", " ") if agregats.publiable(n, agregats.SEUIL_CNAM)
            else agregats.MOINS.format(seuil=agregats.SEUIL_CNAM)}


def _departement(code: str, nom: str, cn: dict, dr: dict) -> dict:
    c, d = cn.get(code) or {}, dr.get(code) or {}
    out: dict = {"code": code, "nom": nom}
    if c.get("effectifs"):
        a = max(c["effectifs"])
        avant = a - ANNEES_TENDANCE
        out["cnam"] = {"annee": a, "liberaux": _cnam_case(c["effectifs"][a]), "densite": c["densite"].get(a),
                       "annee_avant": avant if avant in c["effectifs"] else None,
                       "liberaux_avant": _cnam_case(c["effectifs"].get(avant)),
                       "odf": _cnam_case(c["odf"].get(a))}
    if c.get("honoraires_moyens"):
        a = max(c["honoraires_moyens"])
        out["honoraires"] = {"annee": a, "sans_depassement": c["honoraires_moyens"][a],
                             "depassements": c["depassements_moyens"].get(a)}
    if d.get("effectifs"):
        a = max(d["effectifs"])
        n, plus60 = d["effectifs"][a], d["60_et_plus"].get(a)
        avant = a - ANNEES_TENDANCE
        out["drees"] = {"annee": a, "effectifs": portrait.case(n), "liberaux": portrait.case(d["liberaux"].get(a, 0)),
                        "annee_avant": avant if avant in d["effectifs"] else None,
                        "effectifs_avant": portrait.case(d["effectifs"][avant]) if avant in d["effectifs"] else None,
                        "part_60_et_plus": round(100 * plus60 / n, 1) if n and plus60 is not None
                        and agregats.publiable(plus60) else None}
    return out


def calculer_contexte(z: portrait.ZonePortrait, codes: set[str] | None = None) -> dict:
    codes = communes_zone(z) if codes is None else codes
    ref = geo.communes()
    deps = sorted(set(z.departements) if z.departements else {_dep(c, ref[c]) for c in codes if c in ref} - {None})
    cn, dr = contexte.cnam(), contexte.drees()
    return {"zonage": _zonage(codes),
            "departements": [_departement(d, geo.nom_departement(d), cn, dr) for d in deps],
            "france": _departement("France", "France", cn, dr),
            "publications": contexte.publications(), "sources": dict(contexte.SOURCES)}


# --- rayon --------------------------------------------------------------------------------------------------------

def calibrer(code_commune: str, rayon_km: float, par_mois: dict[str, signaux.Resultat], jours: int) -> dict:
    """Signaux par mois selon le rayon autour de ``code_commune``, d'après tous les signaux de France de l'historique
    (``par_mois`` : résultats de ``_par_mois`` sans zone ; ``jours`` : durée couverte)."""
    com = mouvements.communes()
    centre = mouvements.Zone(code_commune, rayon_km).centre(com)
    distances = []
    for r in par_mois.values():
        for s in r.signaux:
            pt = com.point(s.get("code_commune"), s.get("code_postal"))
            if pt:
                distances.append(geo.haversine_km(centre["lat"], centre["lon"], pt[0], pt[1]))
    mois = max(jours / JOURS_PAR_MOIS, 1.0)

    def volume(km: float) -> float:
        return round(sum(1 for d in distances if d <= km) / mois, 1)

    table = [{"rayon_km": km, "par_mois": volume(km)} for km in RAYONS]
    propose = next((t["rayon_km"] for t in table if t["par_mois"] >= CIBLE_PAR_MOIS), None)
    return {"rayon_km": rayon_km, "par_mois": volume(rayon_km), "cible": CIBLE_PAR_MOIS, "propose": propose,
            "jours_mesures": jours, "table": table}


# --- rapport ------------------------------------------------------------------------------------------------------

def _lignes(z: portrait.ZonePortrait | None, du: date, au: date, oppositions=()) -> list[dict]:
    arg = {} if z is None else ({"departements": list(z.departements)} if z.departements
                                else {"zone": mouvements.Zone(z.code_commune, z.rayon_km)})
    return mouvements.lister(du=du, au=au, version="client", oppositions=oppositions, **arg)["mouvements"]


def calculer(z: portrait.ZonePortrait, mois: str | None = None, *, telephone: bool = True, oppositions=(),
             calibrage: bool = True) -> dict:
    """Le rapport de la zone pour le mois ``AAAA-MM`` (défaut : ``mois_par_defaut``), en comptes seulement."""
    couvert = historique.couverture()
    if not couvert:
        raise ValueError("aucun historique publié")
    mois = mois or mois_par_defaut(couvert)
    du, au, complet = bornes(mois, couvert)
    debut = max(_mois_avant(du, MOIS_EVOLUTION - 1), date.fromisoformat(couvert[0]))
    par_mois = _par_mois(_lignes(z, debut, au, oppositions), debut, au)
    r = par_mois[mois]
    indices = r.indices.get(mois, [])
    p = portrait.calculer(z, telephone=telephone)
    out = {
        "zone": p["zone"], "mois": mois, "nom_mois": portrait.nom_mois(mois), "du": du.isoformat(), "au": au.isoformat(),
        "mois_complet": complet, "extraction": couvert[1], "historique_depuis": couvert[0], "seuil": agregats.SEUIL,
        "portrait": p,
        "signaux": _resume_signaux(r),
        "indices": {"cases": [c.dict() for c in indices], "total": _total_cases(indices)},
        "evolution": [{"mois": k, "nom": portrait.nom_mois(k), "signaux": len(v.signaux),
                       "indices": _total_cases(v.indices.get(k, []))} for k, v in par_mois.items()],
        "contexte": calculer_contexte(z),
        "rayon": None,
    }
    if calibrage and z.code_commune:
        # tout l'historique, pas seulement le mois du rapport : le volume attendu est une moyenne
        debut, fin = date.fromisoformat(couvert[0]), date.fromisoformat(couvert[1])
        france = _par_mois(_lignes(None, debut, fin, oppositions), debut, fin)
        out["rayon"] = calibrer(z.code_commune, z.rayon_km, france, (fin - debut).days + 1)
    return out
