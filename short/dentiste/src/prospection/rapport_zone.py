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
              "agrandie": "Équipes agrandies", signaux.CENTRE_OUVERT: "Centres de santé ouverts",
              signaux.SOCIETE_CREEE: "Sociétés d'exercice créées (Sirene)"}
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


def _par_mois(rows: list[dict], debut: date, fin: date, z: portrait.ZonePortrait | None = None,
              oppositions=()) -> dict[str, signaux.Resultat]:
    """Signaux (RPPS et flux Sirene, R6.3) et indices de chaque mois de ``debut`` à ``fin``, conservation lue à la
    fin du mois."""
    from . import diffusion

    infos = signaux.infos_structures()
    natures = signaux.natures()
    liens = signaux.liens_successeurs()
    sirets = [m.get("siret") or (infos.get(m["id_structure"]) or {}).get("siret") for m in rows]
    diff = diffusion.verifier(sirets)
    arg = {} if z is None else ({"departements": list(z.departements)} if z.departements
                                else {"zone": mouvements.Zone(z.code_commune, z.rayon_km)})
    out = {}
    m = _premier(debut)
    while m <= fin:
        cle = m.strftime("%Y-%m")
        le = min(_fin_mois(m), fin)
        du_mois = [r for r in rows if str(r["jour"])[:7] == cle]
        r = signaux.construire(du_mois, natures=natures, structures=infos, diffusion=diff, le=le, liens=liens)
        extra, ec = signaux.signaux_sirene(rows=rows, infos=infos, le=le, du=m, au=le, oppositions=oppositions,
                                           deja_signales=[x["siret"] for x in r.signaux], **arg)
        r.signaux.extend(extra)
        r.ecartes.update(ec)
        out[cle] = r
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
    out: dict = {"code": code, "nom": nom, "cnam": None, "honoraires": None, "drees": None}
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
             calibrage: bool = True, labos=None, exclure_siren: str | None = None) -> dict:
    """Le rapport de la zone pour le mois ``AAAA-MM`` (défaut : ``mois_par_defaut``), en comptes seulement.
    ``labos`` : connexion à la base (table ``labo``) pour les comptes des alertes concurrents du mois (R7.2) ; sans
    elle, la section n'est pas calculée."""
    couvert = historique.couverture()
    if not couvert:
        raise ValueError("aucun historique publié")
    mois = mois or mois_par_defaut(couvert)
    du, au, complet = bornes(mois, couvert)
    debut = max(_mois_avant(du, MOIS_EVOLUTION - 1), date.fromisoformat(couvert[0]))
    par_mois = _par_mois(_lignes(z, debut, au, oppositions), debut, au, z, oppositions)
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
        "concurrents": None,
    }
    if labos is not None:
        from . import concurrents

        cz = concurrents.calculer(labos, zone=mouvements.Zone(z.code_commune, z.rayon_km) if z.code_commune else None,
                                  departements=list(z.departements) if z.departements else None, du=du, au=au, le=au,
                                  exclure_siren=[exclure_siren or ""])
        out["concurrents"] = concurrents.resume(cz)
    if calibrage and z.code_commune:
        # tout l'historique, pas seulement le mois du rapport : le volume attendu est une moyenne
        debut, fin = date.fromisoformat(couvert[0]), date.fromisoformat(couvert[1])
        france = _par_mois(_lignes(None, debut, fin, oppositions), debut, fin, None, oppositions)
        out["rayon"] = calibrer(z.code_commune, z.rayon_km, france, (fin - debut).days + 1)
    return out


# --- sorties (R5.3) -----------------------------------------------------------------------------------------------

NIVEAUX = {"commune": "commune", "epci": "intercommunalité", "departement": "département"}
LICENCE_CNAM = ("Contient des données de l'Assurance Maladie (data.ameli.fr) sous licence Open Database License "
                "(ODbL)")


def _milliers(n) -> str:
    return f"{int(n):,}".replace(",", " ") if n is not None else ""


def _euros(n) -> str:
    return f"{_milliers(round(n))} €" if n is not None else ""


def sources(r: dict) -> str:
    from .export import date_courte

    pub = r["contexte"]["publications"]
    parts = [f"RPPS – Annuaire Santé (ANS), extraction du {date_courte(r['extraction'])}",
             "base Sirene (Insee)", "annuaire santé Ameli (CNAM)"]
    if pub.get("zonage"):
        parts.append(f"zonage des chirurgiens-dentistes, arrêtés des ARS (Atlasanté, {date_courte(pub['zonage'])})")
    if pub.get("cnam"):
        parts.append(f"{LICENCE_CNAM}, {date_courte(pub['cnam'])}")
    if pub.get("drees"):
        parts.append(f"DREES, démographie des professionnels de santé ({date_courte(pub['drees'])})")
    return " ; ".join(parts) + " ; Licence Ouverte 2.0 pour les autres sources"


def _annee(r: dict, source: str) -> int | None:
    return next((d[source]["annee"] for d in [*r["contexte"]["departements"], r["contexte"]["france"]]
                 if d[source]), None)


def partiel(r: dict) -> str | None:
    """Pourquoi le mois n'est couvert qu'en partie (None s'il l'est en entier)."""
    from .export import date_courte

    if r["mois_complet"]:
        return None
    raisons = []
    if r["du"] > f"{r['mois']}-01":
        raisons.append(f"notre suivi du registre commence le {date_courte(r['historique_depuis'])}")
    if r["au"] < _fin_mois(date.fromisoformat(r["du"])).isoformat():
        raisons.append(f"dernière extraction le {date_courte(r['au'])}")
    return "mois couvert en partie : " + " ; ".join(raisons)


def html(r: dict, *, destinataire: str | None = None, signaux_joints: bool = False) -> str:
    from . import documents

    return documents.render_html(
        "rapport-zone.html.j2", r=r, date_fr=documents.date_fr, du=date.fromisoformat(r["du"]),
        au=date.fromisoformat(r["au"]), depuis=date.fromisoformat(r["historique_depuis"]), niveaux=NIVEAUX,
        departements=[*r["contexte"]["departements"], r["contexte"]["france"]], milliers=_milliers, euros=_euros,
        annee_cnam=_annee(r, "cnam"), annee_drees=_annee(r, "drees"), rayon_max=RAYONS[-1], sources=sources(r),
        destinataire=destinataire, signaux_joints=signaux_joints, partiel=partiel(r))


def ecrire_pdf(r: dict, dest, **k):
    from . import documents

    return documents.write_pdf(html(r, **k), dest)


def ecrire_xlsx(r: dict, path, *, destinataire: str | None = None, commande: str | None = None):
    """Classeur du rapport (comptes seulement) ; refusé si ``conformite.controler`` trouve un problème."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    from . import conformite
    from .export import add_cover_sheet, date_courte
    from .tracabilite import filigraner

    def feuille(titre: str, entete: list[str], lignes: list[list], largeurs: tuple[int, ...]):
        ws = wb.create_sheet(titre)
        ws.append(entete)
        for ligne in lignes:
            ws.append(ligne)
        for k, w in enumerate(largeurs, start=1):
            ws.cell(1, k).font = Font(bold=True)
            ws.column_dimensions[ws.cell(1, k).column_letter].width = w
        if not lignes:
            ws.append(["Rien sur la période."])
        return ws

    def n(case: dict):
        return case["nombre"] if case["nombre"] is not None else case["libelle"]

    wb = Workbook()
    s = r["signaux"]
    feuille("Ce mois-ci", ["Quoi", "Nombre"],
            [["Signaux de structures", s["total"]], ["dont avec un numéro de cabinet", s["avec_telephone"]],
             *[[e["nom"], e["nombre"]] for e in s["evenements"]],
             *[[f"Fiabilité : {f['nom']}", f["nombre"]] for f in s["fiabilites"]],
             ["Indices par commune (cabinets individuels)", n(r["indices"]["total"])]], (48, 12))
    feuille("Indices du mois", ["Territoire", "Niveau", "Installations, reprises et nouveaux lieux"],
            [[c["nom"], NIVEAUX[c["niveau"]], n(c)] for c in r["indices"]["cases"]], (40, 18, 22))
    if r.get("concurrents"):
        c = r["concurrents"]
        feuille("Concurrents", ["Quoi", "Nombre"],
                [*[[t, nb] for t, nb in c["par_type"].items()],
                 ["Labos en nom propre fermés (indices par commune)", c["en_nom_propre"]]], (48, 12))
    feuille("Sur 12 mois", ["Mois", "Signaux de structures", "Indices par commune"],
            [[m["mois"], m["signaux"], n(m["indices"])] for m in r["evolution"]], (12, 22, 22))
    p = r["portrait"]
    feuille("Votre zone", ["Quoi", "Nombre"],
            [*[[x["nom"], n(x)] for x in p["structures"]], ["Total", n(p["total_structures"])],
             ["Dont structures où exerce un orthodontiste (ODF)", n(p["odf"])],
             *([["Lieux d'exercice", n(p["telephone"]["sites"])],
                ["Lieux d'exercice avec un numéro fixe publié", n(p["telephone"]["avec_telephone"])]]
               if p.get("telephone") else [])], (48, 12))
    if r["rayon"]:
        feuille("Volume attendu", ["Rayon (km)", "Signaux par mois (moyenne)"],
                [[t["rayon_km"], t["par_mois"]] for t in r["rayon"]["table"]], (14, 26))
    z = r["contexte"]["zonage"]
    feuille("Zonage ARS", ["Niveau", "Communes", "Habitants"],
            [[x["niveau"], x["communes"], x["population"]] for x in z["niveaux"]], (24, 12, 14))
    deps = []
    for d in [*r["contexte"]["departements"], r["contexte"]["france"]]:
        c, h, dr = d.get("cnam") or {}, d.get("honoraires") or {}, d.get("drees") or {}
        deps.append([d["nom"], n(c["liberaux"]) if c else None, c.get("densite"),
                     n(c["liberaux_avant"]) if c.get("liberaux_avant") else None, c.get("annee_avant"),
                     h.get("sans_depassement"), h.get("depassements"),
                     n(dr["effectifs"]) if dr else None, dr.get("part_60_et_plus")])
    feuille("Départements", ["Département", f"Dentistes libéraux {_annee(r, 'cnam') or ''}".strip(),
                             "Pour 100 000 habitants", "Dentistes libéraux 5 ans avant", "Année",
                             "Honoraires moyens sans dépassement (€)", "Dépassements moyens (€)",
                             f"Dentistes inscrits {_annee(r, 'drees') or ''}".strip(), "Part des 60 ans et plus (%)"],
            deps, (26, 16, 14, 16, 8, 18, 16, 16, 14))

    src = sources(r)
    wb.active = 0
    add_cover_sheet(wb, "Lisez-moi", [
        ("Rapport de zone", f"{r['nom_mois']} : ce qui a bougé dans les cabinets dentaires de votre zone, en comptes "
                            "seulement. Aucun praticien n'est nommé."),
        *([("Destinataire", destinataire + (f", commande {commande}" if commande else ""))] if destinataire else []),
        ("Zone", r["zone"]),
        ("Période", f"du {date_courte(r['du'])} au {date_courte(r['au'])}"
                    + ("" if r["mois_complet"] else f" ({partiel(r)})")),
        ("Historique", f"notre suivi du registre commence le {date_courte(r['historique_depuis'])}"),
        ("Signaux", "La liste des signaux (structure, adresse, numéro du cabinet, que faire) est dans le classeur des "
                    "signaux joint au rapport."),
        ("Petits nombres", f"Une case de 1 ou 2 s'écrit « moins de {r['seuil']} » (« moins de 5 » pour les chiffres de "
                           "l'Assurance Maladie) ; un total qui permettrait de la retrouver n'est pas publié."),
        ("Volume attendu", "Moyenne mesurée sur notre historique, à vol d'oiseau entre centres de communes : une "
                           "estimation, pas un engagement."),
        ("Sources", src),
    ])
    wb.properties.title = f"Rapport de zone, {r['nom_mois']}"
    wb.properties.subject = src
    filigraner(wb, destinataire, commande)
    wb.move_sheet("Lisez-moi", offset=-(len(wb.sheetnames) - 1))
    wb.active = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    try:
        conformite.controler(conformite.textes_xlsx(path), quoi=path.name)
    except conformite.LivraisonRefusee:
        path.unlink()
        raise
    return path


def _nom(texte: str) -> str:
    import re
    import unicodedata

    plat = unicodedata.normalize("NFKD", texte.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"-+", "-", "".join(ch if ch.isalnum() else "-" for ch in plat)).strip("-")


def produire(z: portrait.ZonePortrait, mois: str | None = None, *, client: str | None = None,
             commande: str | None = None, con=None, client_id: int | None = None, commande_id: int | None = None,
             oppositions=(), le: date | None = None, telephone: bool = True, labos=None) -> dict:
    """PDF et classeur du rapport. Sans client : aperçu en comptes seulement (``data/out/rapports/apercu/``), qu'on
    peut montrer pendant une conversation. Avec un client (sans page de bon usage, le courriel du vendeur sert de contact : D17), le dossier
    porte le nom du client, et les signaux du mois partent dans le classeur des signaux, inscrit au journal des
    livraisons (``export_signaux.livrer``, R4.7). Renvoie {pdf, xlsx, signaux, envoi_id, rapport}."""
    from . import DATA_DIR, conformite, export_signaux, obligations

    if client is not None and not client.strip():
        raise ValueError("une livraison a un destinataire : indiquer le client")
    if client:
        obligations.exiger_page()
        if con is None:
            raise ValueError("une livraison s'inscrit au journal : connexion à la base requise")
    r = calculer(z, mois, telephone=telephone, oppositions=oppositions, labos=labos if labos is not None else con)
    base = DATA_DIR / "out" / "rapports" / (_nom(client) if client else "apercu") / r["mois"]
    nom = f"rapport-zone-{_nom(r['zone'])}-{r['mois']}"
    out = {"rapport": r, "signaux": None, "envoi_id": None}
    # le rapport d'abord : s'il est refusé, aucune livraison n'est inscrite au journal
    out["xlsx"] = ecrire_xlsx(r, base / f"{nom}.xlsx", destinataire=client, commande=commande)
    page = html(r, destinataire=client, signaux_joints=bool(client))
    conformite.controler([page], quoi=f"{nom}.pdf")
    out["pdf"] = ecrire_pdf(r, base / f"{nom}.pdf", destinataire=client, signaux_joints=bool(client))
    if client:
        config = export_signaux.ConfigSignaux(
            commune=z.code_commune, rayon_km=z.rayon_km if z.code_commune else 40,
            departement=list(z.departements) or None, du=date.fromisoformat(f"{r['mois']}-01"),
            au=date.fromisoformat(r["au"]), client=client, commande=commande)
        out["signaux"], out["envoi_id"] = export_signaux.livrer(
            config, con, oppositions=oppositions, le=le, client_id=client_id, commande_id=commande_id,
            path=base / f"signaux-{_nom(r['zone'])}-{r['mois']}.xlsx")
    return out


# --- zones des tâches et des abonnements (R5.4) -------------------------------------------------------------------

def zone_de(*, commune: str | None = None, code_postal: str | None = None, rayon_km: float | None = None,
            departements=None) -> portrait.ZonePortrait:
    """Zone d'une tâche, de la CLI ou de l'API : départements, ou commune (sinon le code postal d'une seule commune)
    et rayon."""
    if departements:
        deps = [departements] if isinstance(departements, str) else list(departements)
        return portrait.ZonePortrait(departements=tuple(d.strip().upper() for d in deps if d.strip()))
    if not commune and code_postal:
        from .presentation import commune_du_code_postal

        commune = commune_du_code_postal(code_postal)
    if commune and commune not in geo.communes():
        raise ValueError(f"commune inconnue : {commune} (code INSEE attendu)")
    return portrait.ZonePortrait(commune, rayon_km or mouvements.RAYON_DEFAUT)


def zone_de_spec(spec: dict) -> portrait.ZonePortrait:
    """Zone d'un abonnement à partir de sa spécification de segment (départements, région, rayon autour d'un code
    postal) ; une zone nationale n'a pas de rapport de zone."""
    from . import segment

    z = segment.charger(spec).zone
    if z.type == "departements":
        return portrait.ZonePortrait(departements=tuple(z.codes))
    if z.type == "region":
        return portrait.ZonePortrait(departements=tuple(geo.REGIONS[z.code][1]))
    if z.type == "rayon":
        return zone_de(code_postal=z.code_postal, rayon_km=z.km)
    raise ValueError("zone nationale : pas de rapport de zone")


def abonnements_actifs(con, le: date) -> list[dict]:
    """Abonnements en cours le jour ``le`` (actifs, commencés, pas finis), avec leur client et leur commande."""
    rows = con.execute(
        "SELECT a.id, a.spec, a.client_id, a.commande_id, cl.nom AS client, c.numero AS commande FROM abonnement a "
        "JOIN client cl ON cl.id = a.client_id LEFT JOIN commande c ON c.id = a.commande_id "
        "WHERE a.actif = 1 AND a.debut <= ? AND (a.fin IS NULL OR a.fin = '' OR a.fin >= ?) ORDER BY a.id",
        (le.isoformat(), le.isoformat())).fetchall()
    return [dict(r) for r in rows]
