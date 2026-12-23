"""Planificateur de tournées de visite d'une zone (D18.8, offre Pro, 22/12/2026).

Les cabinets du fichier de zone (``fichier.compute`` sans réseau puis ``fichier.livrer`` : mêmes règles que le fichier
livré ; avec D18, cabinets individuels nommés) sont regroupés par commune. Les communes sont ordonnées de proche en
proche (plus proche voisin depuis la commune de départ, centroïdes des communes) et la suite des visites est coupée en
tournées de ``visites_par_tournee`` visites, sans couper une commune quand c'est possible. ``cible`` :
``prioritaires`` (cabinets qui ont un événement encore valable : signal du fichier de zone) ou ``tous``.

Pas de géocodage des adresses : la distance d'une tournée est estimée entre centroïdes de communes (aller-retour
depuis la commune de départ), à vol d'oiseau : c'est une **hypothèse** d'ordre de grandeur, pas un itinéraire.

Classeur : Lisez-moi, Tournées (une ligne par tournée), Visites (une ligne par cabinet, colonnes de suivi à remplir).
Contrôlé par ``conformite.controler`` (sortie ``tournees``) ; avec un client, inscrit au journal des livraisons
(export ``tournees``). Mobiles jamais livrés (``fichier.livrer``)."""
from __future__ import annotations

import logging
from itertools import pairwise
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import DATA_DIR

log = logging.getLogger(__name__)

SORTIE_DIR = DATA_DIR / "out" / "tournees"
VISITES_PAR_TOURNEE = 8                 # hypothèse : une demi-journée à une journée de visites
CIBLES = ("prioritaires", "tous")
SUIVI = ("Date de visite", "Résultat", "Notes")
ENTETES_VISITES = ["Tournée", "Ordre", "Commune", "Code postal", "Structure", "Type", "Praticiens du cabinet",
                   "Adresse", "Téléphone du cabinet", "Événement", "Que faire", "Valable jusqu'au", *SUIVI]
ENTETES_TOURNEES = ["Tournée", "Communes", "Visites", "Avec un événement", "Distance estimée (km)"]


@dataclass
class ConfigTournees:
    commune: str
    rayon_km: float = 20
    visites_par_tournee: int = VISITES_PAR_TOURNEE
    cible: str = "prioritaires"
    client: str | None = None
    commande: str | None = None

    def __post_init__(self):
        if self.cible not in CIBLES:
            raise ValueError(f"cible inconnue : {self.cible} (attendu : {', '.join(CIBLES)})")
        if self.visites_par_tournee < 1:
            raise ValueError("au moins une visite par tournée")


@dataclass
class Plan:
    zone: str
    extraction: str
    nommes: bool
    tournees: list[dict] = field(default_factory=list)     # {numero, communes, visites: [dict], distance_km}
    hors_plan: int = 0                                      # cabinets de la zone non retenus (cible prioritaires)

    @property
    def visites(self) -> list[dict]:
        return [v for t in self.tournees for v in t["visites"]]


def _centre(code: str) -> tuple[float, float] | None:
    from . import geo

    c = geo.communes().get(code or "")
    return (c["lat"], c["lon"]) if c and c.get("lat") is not None else None


def ordonner_communes(depart: tuple[float, float], communes: dict[str, tuple[float, float] | None]) -> list[str]:
    """Plus proche voisin depuis ``depart`` ; les communes sans centroïde à la fin, par code."""
    from . import geo

    restantes = {k: v for k, v in communes.items() if v}
    ordre, pos = [], depart
    while restantes:
        k = min(restantes, key=lambda c: (geo.haversine_km(*pos, *restantes[c]), c))
        ordre.append(k)
        pos = restantes.pop(k)
    return ordre + sorted(k for k, v in communes.items() if not v)


def decouper(par_commune: list[tuple[str, list[dict]]], n: int) -> list[list[tuple[str, list[dict]]]]:
    """Coupe la suite des communes en tournées d'au plus ``n`` visites ; une commune plus grande que ``n`` est coupée
    en morceaux, les autres restent entières."""
    tournees, courante, taille = [], [], 0
    for commune, visites in par_commune:
        while len(visites) > n:                              # grande commune : tournées pleines sur place
            if courante:
                tournees.append(courante)
                courante, taille = [], 0
            tournees.append([(commune, visites[:n])])
            visites = visites[n:]
        if not visites:
            continue
        if taille + len(visites) > n and courante:
            tournees.append(courante)
            courante, taille = [], 0
        courante.append((commune, visites))
        taille += len(visites)
    if courante:
        tournees.append(courante)
    return tournees


def cle_visite(v: dict) -> tuple:
    """Dans une commune : cabinets avec un événement d'abord, puis par code postal et par rue (numéro croissant), pour
    que les cabinets d'une même rue se suivent."""
    import re

    m = re.match(r"\s*(\d+)\s*(?:B|BIS|T|TER|[A-D])?\b[\s,]*(.*)", (v.get("adresse") or "").upper())
    numero, rue = (int(m.group(1)), m.group(2)) if m else (0, (v.get("adresse") or "").upper())
    return (0 if v.get("evenement") else 1, v.get("code_postal") or "", rue.strip(), numero, v["id_structure"])


def _distance(depart, codes: list[str]) -> float | None:
    from . import geo

    points = [p for p in (_centre(c) for c in codes) if p]
    if not points or not depart:
        return None
    chemin = [depart, *points, depart]
    return round(sum(geo.haversine_km(*a, *b) for a, b in pairwise(chemin)), 1)


def calculer(cfg: ConfigTournees, *, pr=None, rows=None) -> Plan:
    """Plan de tournées ; ``pr`` / ``rows`` : périmètre et lignes déjà calculés (tests)."""
    from . import fichier, geo, obligations
    from .enrich import phones

    communes = geo.communes()
    info = communes.get(cfg.commune)
    if not info:
        raise ValueError(f"commune inconnue : {cfg.commune}")
    cp = (info.get("codes_postaux") or [None])[0]
    if rows is None:
        pr, rows, _ = fichier.compute(fichier.Zone(code_postal=cp, rayon_km=cfg.rayon_km), network=False)
    rows, _indices, _ecartes, _signaux = fichier.livrer(pr, rows)        # avec les signaux : mêmes événements
    i = {c: k for k, c in enumerate(fichier.COLUMNS)}
    etabli = "Établi"
    nommes = obligations.individuels_livres()
    visites = []
    for r in rows:
        evenement = r[i["evenement"]]
        a_evenement = bool(evenement) and evenement != etabli
        if cfg.cible == "prioritaires" and not a_evenement:
            continue
        visites.append({
            "id_structure": r[i["id_structure"]], "siret": r[i["siret"]], "code_commune": r[i["code_commune"]] or "",
            "commune": r[i["commune"]], "code_postal": r[i["code_postal"]],
            "structure": r[i["raison_sociale"]] or r[i["enseigne"]], "type": r[i["type_structure"]],
            "praticiens": r[i["praticiens"]] if nommes else None, "adresse": r[i["adresse"]],
            "telephone": r[i["telephone"]], "telephone_lisible": phones.national(r[i["telephone"]]) or r[i["telephone"]],
            "evenement": evenement if a_evenement else None,
            "que_faire": r[i["que_faire"]] if a_evenement else None,
            "valide_jusqu_au": r[i["valide_jusqu_au"]] if a_evenement else None,
            "priorite": r[i["priorite"]] if a_evenement and r[i["priorite"]] is not None else 99})
    hors_plan = len(rows) - len(visites)
    groupes: dict[str, list[dict]] = {}
    for v in visites:
        groupes.setdefault(v["code_commune"], []).append(v)
    for vs in groupes.values():
        vs.sort(key=cle_visite)
    depart = (info["lat"], info["lon"])
    ordre = ordonner_communes(depart, {c: _centre(c) for c in groupes})
    plan = Plan(zone=f"{cfg.rayon_km:g} km autour de {info['nom']}", extraction=getattr(pr, "snapshot", "") or "",
                nommes=nommes, hors_plan=hors_plan)
    for n, morceaux in enumerate(decouper([(c, groupes[c]) for c in ordre], cfg.visites_par_tournee), start=1):
        vs = [v for _, part in morceaux for v in part]
        for k, v in enumerate(vs, start=1):
            v["tournee"], v["ordre"] = n, k
        codes = [c for c, _ in morceaux]
        plan.tournees.append({"numero": n, "communes": [communes.get(c, {}).get("nom") or c for c in codes],
                              "visites": vs, "distance_km": _distance(depart, codes)})
    return plan


def exporter(cfg: ConfigTournees, plan: Plan, path: Path) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    from . import conformite, obligations

    entetes = [e for e in ENTETES_VISITES if plan.nommes or e != "Praticiens du cabinet"]
    wb = Workbook()
    info = wb.active
    info.title = "Lisez-moi"
    lisez = [
        ("Tournées de visite", plan.zone),
        *([("Destinataire", cfg.client + (f", commande {cfg.commande}" if cfg.commande else ""))] if cfg.client else []),
        ("Source", f"RPPS – Annuaire Santé (ANS), extraction du {plan.extraction or '?'} ; téléphones fixes : RPPS, "
                   "FINESS, annuaire santé Ameli (CNAM)"),
        ("Cabinets retenus", f"{len(plan.visites)} en {len(plan.tournees)} tournée(s) de {cfg.visites_par_tournee} "
                             "visites au plus" + (" : cabinets qui ont un événement encore valable" if
                                                   cfg.cible == "prioritaires" else " : tous les cabinets de la zone")
                             + (f" ({plan.hors_plan} autres cabinets dans la zone)" if plan.hors_plan else "")),
        ("Ordre", "Les communes sont visitées de proche en proche depuis la commune de départ ; dans une commune, les "
                  "cabinets qui ont un événement passent d'abord."),
        ("Distance estimée", "Aller-retour entre les centres des communes, à vol d'oiseau : un ordre de grandeur, pas "
                             "un itinéraire."),
        ("Colonnes de suivi", "« " + " », « ".join(SUIVI) + " » : à remplir par vous."),
        ("Praticiens", "Noms d'exercice publiés au RPPS, jamais pour un centre de santé." if plan.nommes else
                       "Coordonnées de la structure seulement."),
        *obligations.lignes(),
    ]
    for ligne in lisez:
        info.append(list(ligne))
    info.column_dimensions["A"].width, info.column_dimensions["B"].width = 22, 110
    ws = wb.create_sheet("Tournées")
    ws.append(ENTETES_TOURNEES)
    for t in plan.tournees:
        ws.append([t["numero"], ", ".join(t["communes"]), len(t["visites"]),
                   sum(1 for v in t["visites"] if v["evenement"]), t["distance_km"]])
    for lettre, w in zip("ABCDE", (9, 60, 9, 18, 20)):
        ws.column_dimensions[lettre].width = w
    wv = wb.create_sheet("Visites")
    wv.append(entetes)
    cles = {"Tournée": "tournee", "Ordre": "ordre", "Commune": "commune", "Code postal": "code_postal",
            "Structure": "structure", "Type": "type", "Praticiens du cabinet": "praticiens", "Adresse": "adresse",
            "Téléphone du cabinet": "telephone_lisible", "Événement": "evenement", "Que faire": "que_faire",
            "Valable jusqu'au": "valide_jusqu_au"}
    jaune = PatternFill("solid", fgColor="FFF2CC")
    for v in plan.visites:
        wv.append([v.get(cles[e]) if e in cles else None for e in entetes])
        for k, e in enumerate(entetes, start=1):
            if e in SUIVI:
                wv.cell(wv.max_row, k).fill = jaune
    largeurs = {"Tournée": 8, "Ordre": 6, "Commune": 20, "Code postal": 9, "Structure": 34, "Type": 18,
                "Praticiens du cabinet": 30, "Adresse": 32, "Téléphone du cabinet": 15, "Événement": 26,
                "Que faire": 40, "Valable jusqu'au": 12, "Date de visite": 12, "Résultat": 18, "Notes": 30}
    for k, e in enumerate(entetes):
        wv.column_dimensions[chr(65 + k)].width = largeurs[e]
    wv.freeze_panes = "F2"
    for feuille in (ws, wv):
        for c in feuille[1]:
            c.font = Font(bold=True)
    if cfg.client:
        from .tracabilite import filigraner

        filigraner(wb, cfg.client, cfg.commande)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    conformite.controler(conformite.textes_xlsx(path), colonnes=[cles.get(e, e) for e in entetes],
                         quoi=f"tournées {plan.zone}")
    return path


def produire(cfg: ConfigTournees, *, con=None, path: Path | None = None, pr=None, rows=None) -> dict:
    """Écrit le classeur ; avec ``cfg.client`` et ``con``, inscrit la livraison au journal. Renvoie le résumé."""
    from . import obligations, tracabilite

    plan = calculer(cfg, pr=pr, rows=rows)
    nom = f"tournees-{cfg.commune}-{cfg.rayon_km:g}km-{cfg.cible}.xlsx"
    path = path or SORTIE_DIR / (cfg.client and _slug(cfg.client) or "apercu") / date.today().isoformat() / nom
    if cfg.client:
        obligations.exiger_page()
    exporter(cfg, plan, path)
    envoi = None
    if cfg.client and con is not None:
        envoi = tracabilite.enregistrer(
            con, "tournees", destinataire=cfg.client, commande=cfg.commande or "", extraction=plan.extraction,
            fichier=str(path.relative_to(DATA_DIR)) if path.is_relative_to(DATA_DIR) else str(path),
            lignes=[{"id_ligne": v["id_structure"], "id_structure": v["id_structure"], "siret": v["siret"],
                     "telephone": v["telephone"]} for v in plan.visites])
    return {"classeur": path, "tournees": len(plan.tournees), "visites": len(plan.visites),
            "hors_plan": plan.hors_plan, "envoi": envoi, "zone": plan.zone}


def _slug(texte: str) -> str:
    import re
    import unicodedata

    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "client"
