"""Signaux de structures et indices par commune (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R4.1 à R4.4).

Construits **à la lecture**, au-dessus de ``mouvements.lister`` (version client : lignes en opposition déjà retirées) ;
la détection et la classification ne changent pas.

- **Signal** : un événement positif (installation, reprise, nouveau lieu, équipe qui s'agrandit) d'une structure
  ``livrable`` (centre de santé, société d'exercice, cabinet de groupe rattaché à sa société selon la méthode stricte,
  ``rattachement.py``). Libellé neutre construit à partir de la structure seule (type, dénomination, adresse, date),
  jamais à partir de ``detail`` ni d'un nom de praticien (R4.2).
- **Indice par commune** : les installations, reprises et nouveaux lieux des structures ``indice`` (cabinets
  individuels, cabinets de groupe sans société retrouvée), comptés par commune et par mois, regroupés à l'EPCI puis au
  département sous le seuil (``agregats.regrouper``, R1.7).
- **Signal Sirene** (R6.3) : un établissement 86.23Z / 86.23Y du flux quotidien Sirene (``ingest/sirene_flux.py``),
  créé dans la période par une personne morale, actif, diffusible, hors opposition et inconnu du RPPS (aucun signal ni
  structure courante de même SIRET) : « Société d'exercice dentaire créée » (nouvelle unité légale), « Nouveau site de
  la structure » (nouvel établissement d'une société existante) ou « Centre de santé dentaire ouvert » (association,
  mutuelle, organisme public). Fiabilité « à confirmer » tant que le RPPS ne l'a pas montré (**hypothèse** prudente) ;
  téléphone seulement si l'annuaire Ameli donne un seul fixe à la même adresse (``telephone_adresse.py``). Un entrepreneur individuel ne donne rien de plus : le RPPS le compte déjà dans les indices.
- **Lien de succession** (R6.3) : un déménagement dont le SIRET succède à un lien Sirene daté de ``LIEN_AVANT_JOURS``
  avant à ``LIEN_APRES_JOURS`` après passe à « confirmé par Sirene » (jamais une ligne « à vérifier »).
- **Rien** pour les départs, les changements de coordonnées (veille clients seulement), l'administratif, les arrivées à
  confirmer (D9).
- **D18** (22/12/2026, dossier v5.6) : une fois la page d'information publiée (``obligations.individuels_livres``),
  toutes les structures sont livrables (``natures`` renvoie ``TOUT_LIVRABLE``) et ``praticiens`` donne le nom
  d'exercice des praticiens du cabinet (cabinets individuels, de groupe, sociétés d'exercice ; jamais pour un centre
  de santé) ; jamais de numéro RPPS, d'e-mail ni de mobile. Sans page : règles de la v5.3 ci-dessus.

Fiabilité livrée (D2) : « confirmé par Sirene », « lu au registre », « à confirmer » ; « à vérifier » n'est jamais
livré. Dates (D3) : « à contacter avant le » = jour + fenêtre d'opportunité, « valable jusqu'au » = jour + durée de
conservation ; un signal sort du flux à la fin de sa durée (``conservation.py``). Une structure en diffusion partielle
Sirene ou en opposition commerciale n'est jamais livrée (``diffusion.verifier``), ni un numéro mobile.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Iterable

from . import agregats, conformite, conservation, geo, telephone_adresse

LIVRABLE, INDICE = "livrable", "indice"
# secteur RPPS -> nature quand le rattachement du jour ne connaît pas la structure (apparue après son calcul)
NATURE_PAR_SECTEUR = {"SA05": LIVRABLE, "SA09": LIVRABLE, "SA08": INDICE, "SA07": INDICE}
SECTEUR_PAR_TYPE = {"centre de santé": "SA05", "société d'exercice": "SA09", "cabinet de groupe": "SA08",
                    "cabinet individuel": "SA07"}

NOUVELLE_STRUCTURE = "Nouvelle structure inscrite"
NOUVEAU_TITULAIRE = "Nouveau titulaire dans la structure"
NOUVELLE_ADRESSE = "Structure inscrite à une nouvelle adresse"
NOUVEAU_SITE = "Nouveau site de la structure"
AGRANDIE = "La structure compte désormais {n} praticiens"
CENTRE_OUVERT = "Centre de santé dentaire ouvert"
SOCIETE_CREEE = "Société d'exercice dentaire créée"           # R6.3 : flux Sirene seulement
SOURCE_RPPS, SOURCE_SIRENE = "registre RPPS", "Sirene (Insee)"
# R6.3 : un lien de succession Sirene confirme un déménagement s'il est daté de 365 jours avant à 31 jours après
LIEN_AVANT_JOURS, LIEN_APRES_JOURS = 365, 31

# sous-type -> libellé du signal ; tout autre sous-type ne donne aucun signal
LIBELLES = {"nouvelle_adresse": NOUVELLE_STRUCTURE, "adresse_occupee": NOUVELLE_STRUCTURE,
            "reprise": NOUVEAU_TITULAIRE, "passage_titulaire": NOUVEAU_TITULAIRE,
            "demenage": NOUVELLE_ADRESSE, "deuxieme_site": NOUVEAU_SITE, "nouveau_praticien": AGRANDIE}
# installations, reprises et nouveaux lieux : ce que comptent les indices par commune
SOUS_TYPES_INDICE = ("nouvelle_adresse", "adresse_occupee", "reprise", "passage_titulaire", "demenage", "deuxieme_site")
CATEGORIES_INDICE = {"nouvelle_adresse": "installation", "adresse_occupee": "installation", "reprise": "reprise",
                     "passage_titulaire": "reprise", "demenage": "nouveau_lieu", "deuxieme_site": "nouveau_lieu"}

CONFIRME_SIRENE, LU_AU_REGISTRE, A_CONFIRMER = "confirmé par Sirene", "lu au registre", "à confirmer"
FIABILITES = (CONFIRME_SIRENE, LU_AU_REGISTRE, A_CONFIRMER)
ORDRES = ((1, "1"), (3, "2 à 3"), (9, "4 à 9"), (None, "10 et plus"))


def ordre_de_grandeur(n: int | None) -> str | None:
    """Nombre de praticiens en ordre de grandeur : 1, 2 à 3, 4 à 9, 10 et plus."""
    if not n:
        return None
    return next(lib for plafond, lib in ORDRES if plafond is None or n <= plafond)


def fiabilite(f: str, sirene_avis: str | None) -> str | None:
    """Libellé livré (D2) ; None : « à vérifier », jamais livré."""
    if f == "a_verifier":
        return None
    if f == "sur":
        return CONFIRME_SIRENE if sirene_avis == "cree" else LU_AU_REGISTRE
    return A_CONFIRMER


def secteur(type_structure: str | None) -> str | None:
    return SECTEUR_PAR_TYPE.get(type_structure or "")


def nature_de(id_structure: str, type_structure: str | None, natures: dict[str, str]) -> str | None:
    return natures.get(id_structure) or NATURE_PAR_SECTEUR.get(secteur(type_structure) or "")


def _date_fr(jour) -> str:
    d = jour if isinstance(jour, date) else date.fromisoformat(str(jour)[:10])
    return d.strftime("%d/%m/%Y")


def libelle_neutre(libelle: str, m: dict) -> str:
    """« Nouveau titulaire dans la structure : SELARL X, 3 rue Y, 21000 Dijon (inscrit au registre le 02/12/2026) »."""
    nom = m.get("raison_sociale") or m.get("enseigne")
    lieu = ", ".join(x for x in (m.get("adresse"), " ".join(x for x in (m.get("code_postal"), m.get("commune")) if x))
                     if x)
    quoi = ", ".join(x for x in (nom, lieu) if x)
    return f"{libelle} : {quoi} (registre du {_date_fr(m['jour'])})" if quoi else \
        f"{libelle} (registre du {_date_fr(m['jour'])})"


@dataclass
class Resultat:
    signaux: list[dict] = field(default_factory=list)
    indices: dict[str, list[agregats.Case]] = field(default_factory=dict)       # mois AAAA-MM -> cases
    ecartes: Counter = field(default_factory=Counter)                           # motif -> nombre (comptes seulement)
    # comptes bruts des indices, avant le seuil : interne seulement (agrégats de la newsletter, R8), jamais livré
    comptes_indices: dict[str, Counter] = field(default_factory=dict)            # mois -> {commune : nombre}


def construire(mouvements: Iterable[dict], *, natures: dict[str, str], structures: dict[str, dict],
               diffusion: dict[str, str | None] | None = None, le: date | None = None,
               liens: dict[str, list[str]] | None = None) -> Resultat:
    """Signaux et indices à partir des lignes de ``mouvements.lister`` (version client).

    ``natures`` : {id_structure : livrable / indice} (``rattachement``) ; ``structures`` : {id_structure :
    {nb_praticiens, siret, finess, first_seen, code_secteur}} de l'historique courant ; ``diffusion`` : {siret : motif}
    (``diffusion.verifier``) ; ``le`` : jour de lecture (durée de conservation) ; ``liens`` : {siret successeur :
    dates des liens de succession Sirene} (``liens_successeurs``)."""
    from . import obligations

    le = le or date.today()
    liens = liens or {}
    diffusion = diffusion or {}
    nommer = obligations.individuels_livres()          # D18
    r = Resultat()
    comptes: dict[str, Counter] = defaultdict(Counter)
    vus: set[str] = set()
    for m in mouvements:
        st = m.get("sous_type")
        if st not in LIBELLES:
            r.ecartes["aucun signal pour ce type d'événement"] += 1
            continue
        if m.get("dans_zone") is False:          # un signal décrit la structure à sa (nouvelle) adresse : dans le rayon
            r.ecartes["structure hors de la zone (ancienne adresse seulement dans la zone)"] += 1
            continue
        fiab = fiabilite(m.get("fiabilite") or "", m.get("sirene_avis"))
        if fiab is None:
            r.ecartes["à vérifier (jamais livré)"] += 1
            continue
        if m.get("opposition"):
            r.ecartes["opposition"] += 1
            continue
        if not conservation.encore_valable(m["jour"], st, le):
            r.ecartes["durée de conservation dépassée"] += 1
            continue
        info = structures.get(m["id_structure"]) or {}
        nat = nature_de(m["id_structure"], m.get("type_structure"), natures)
        siret = (m.get("siret") or info.get("siret") or "").replace(" ", "") or None
        if siret and diffusion.get(siret):
            r.ecartes["diffusion Sirene partielle ou opposition commerciale"] += 1
            continue
        if nat == INDICE:
            if st in SOUS_TYPES_INDICE:
                code = m.get("code_commune") or f"dep:{m.get('departement') or geo.departement(None, m.get('code_postal')) or ''}"
                comptes[str(m["jour"])[:7]][code] += 1
            else:
                r.ecartes["équipe d'une structure en indice"] += 1
            continue
        if nat != LIVRABLE:
            r.ecartes["nature inconnue"] += 1
            continue
        nb = info.get("nb_praticiens")
        if st == "nouveau_praticien":
            if not nb or nb < 2:
                r.ecartes["équipe sans effectif connu"] += 1
                continue
            libelle = AGRANDIE.format(n=ordre_de_grandeur(nb))
        elif st in ("nouvelle_adresse", "adresse_occupee") and secteur(m.get("type_structure")) == "SA05":
            libelle = CENTRE_OUVERT
        else:
            libelle = LIBELLES[st]
        # un signal décrit la structure : plusieurs praticiens au même événement le même jour = un signal
        cle = f"{m['id_structure']}|{libelle}|{str(m['jour'])[:10]}"
        if cle in vus:
            r.ecartes["même signal pour un autre praticien de la structure"] += 1
            continue
        vus.add(cle)
        tel = m.get("telephone")
        if tel and conformite.est_mobile(tel):
            tel = None
        if st == "demenage" and siret and fiab != CONFIRME_SIRENE and lien_confirme(liens.get(siret, ()), m["jour"]):
            fiab = CONFIRME_SIRENE
            r.ecartes["déménagement confirmé par un lien de succession Sirene (information)"] += 1
        r.signaux.append({
            "id_signal": hashlib.md5(cle.encode()).hexdigest()[:16], "jour": str(m["jour"])[:10], "signal": libelle,
            "evenement": libelle_neutre(libelle, m), "type_structure": m.get("type_structure"),
            "structure": m.get("raison_sociale") or m.get("enseigne"), "enseigne": m.get("enseigne"),
            "adresse": m.get("adresse"), "complement_adresse": m.get("complement_adresse"),
            "code_postal": m.get("code_postal"), "commune": m.get("commune"), "code_commune": m.get("code_commune"),
            "departement": m.get("departement"), "distance_km": m.get("distance_km"),
            "telephone": tel, "telephone_source": m.get("telephone_source") if tel else None,
            "telephone_info": m.get("telephone_info") if tel else None,
            "nb_praticiens": ordre_de_grandeur(nb), "fiabilite": fiab,
            "a_contacter_avant": conservation.a_contacter_avant(m["jour"], st),
            "valable_jusqu_au": conservation.valable_jusqu_au(m["jour"], st),
            "que_faire": QUE_FAIRE[libelle if libelle in QUE_FAIRE else AGRANDIE],
            "siret": siret, "finess": info.get("finess"), "premiere_apparition": info.get("first_seen"),
            "sous_type": st, "id_structure": m["id_structure"], "source": SOURCE_RPPS,
        })
        if nommer:                                   # D18 : clé présente seulement quand les noms peuvent sortir
            r.signaux[-1]["praticiens"] = (info.get("praticiens") if secteur(m.get("type_structure")) in SECTEURS_NOMMES
                                           else None)
    for mois, c in sorted(comptes.items(), reverse=True):
        r.indices[mois] = agregats.regrouper(c)
        r.comptes_indices[mois] = Counter(c)
    return r


QUE_FAIRE = {
    NOUVELLE_STRUCTURE: "Appeler le cabinet et demander le titulaire : une nouvelle structure choisit ses fournisseurs.",
    NOUVEAU_TITULAIRE: "Appeler le cabinet et demander le titulaire : un nouveau titulaire revoit souvent ses fournisseurs.",
    NOUVELLE_ADRESSE: "Mettre l'adresse à jour ; si c'est un client, prévoir une visite à la nouvelle adresse.",
    NOUVEAU_SITE: "Appeler le cabinet : un nouveau site demande souvent un labo de proximité.",
    AGRANDIE: "Appeler le cabinet : une équipe qui s'agrandit augmente son volume de prothèses.",
    CENTRE_OUVERT: "Appeler le standard du centre et demander le responsable des achats prothèse.",
    SOCIETE_CREEE: "Passer à l'adresse ou chercher le numéro du cabinet : une société qui s'installe choisit ses "
                   "fournisseurs.",
}


# --- R6.3 : flux Sirene et liens de succession ------------------------------------------------------------------

def lien_confirme(dates: Iterable[str], jour) -> bool:
    """Un lien de succession daté de ``LIEN_AVANT_JOURS`` avant à ``LIEN_APRES_JOURS`` après ``jour`` ?"""
    j = jour if isinstance(jour, date) else date.fromisoformat(str(jour)[:10])
    return any(-LIEN_APRES_JOURS <= (j - date.fromisoformat(d[:10])).days <= LIEN_AVANT_JOURS for d in dates if d)


def liens_successeurs() -> dict[str, list[str]]:
    """{siret successeur : dates des liens} du dernier stock Sirene archivé qui en a (R6.2) ; {} sinon."""
    from .ingest import sirene_stock

    out: dict[str, list[str]] = defaultdict(list)
    for x in sirene_stock.liens():
        if x["successeur"] and x["date"]:
            out[x["successeur"]].append(x["date"])
    return dict(out)


def _periode_courante(e: dict) -> dict:
    ps = e.get("periodesEtablissement") or [{}]
    return next((p for p in ps if not p.get("dateFin")), ps[0])


def _adresse_sirene(a: dict) -> str | None:
    rue = " ".join(x for x in (a.get("numeroVoieEtablissement"), a.get("indiceRepetitionEtablissement"),
                               a.get("typeVoieEtablissement"), a.get("libelleVoieEtablissement")) if x)
    return rue or None


def depuis_sirene(etablissements: Iterable[dict], *, le: date, du: date | None = None, au: date | None = None,
                  deja: set[str] = frozenset(), opposes: set[str] = frozenset(),
                  diffusion: dict[str, str | None] | None = None) -> tuple[list[dict], Counter]:
    """Signaux des établissements du flux Sirene (voir le module). ``deja`` : SIRET déjà connus du RPPS (signaux ou
    structures courantes) ; ``opposes`` : SIRET et SIREN en opposition ; ``diffusion`` : {siret : motif}."""
    diffusion = diffusion or {}
    out, ecartes = [], Counter()
    for e in etablissements:
        siret, ul = e.get("siret") or "", e.get("uniteLegale") or {}
        cj = str(ul.get("categorieJuridiqueUniteLegale") or "")
        cree = (e.get("dateCreationEtablissement") or "")[:10]
        p = _periode_courante(e)
        if not cree or cree > le.isoformat() or (du and cree < du.isoformat()) or (au and cree > au.isoformat()):
            continue                                            # hors période (ou création annoncée à venir)
        if cj == "1000":
            ecartes["Sirene : entrepreneur individuel (compté par le RPPS)"] += 1
            continue
        if p.get("etatAdministratifEtablissement") != "A":
            ecartes["Sirene : établissement fermé"] += 1
            continue
        if (e.get("statutDiffusionEtablissement") != "O" or ul.get("statutDiffusionUniteLegale") not in (None, "O")
                or diffusion.get(siret)):
            ecartes["Sirene : diffusion partielle ou opposition commerciale"] += 1
            continue
        if siret in opposes or siret[:9] in opposes:
            ecartes["Sirene : opposition"] += 1
            continue
        if siret in deja:
            ecartes["Sirene : déjà connu du registre RPPS"] += 1
            continue
        ul_cree = (ul.get("dateCreationUniteLegale") or "")[:10]
        if cj[:1] in ("7", "8", "9"):
            libelle, st, type_ = CENTRE_OUVERT, "nouvelle_adresse", "centre de santé"
        elif e.get("etablissementSiege") and ul_cree and abs(
                (date.fromisoformat(cree) - date.fromisoformat(ul_cree)).days) <= 31:
            libelle, st, type_ = SOCIETE_CREEE, "nouvelle_adresse", "société d'exercice"
        else:
            libelle, st, type_ = NOUVEAU_SITE, "deuxieme_site", "société d'exercice"
        if not conservation.encore_valable(cree, st, le):
            ecartes["Sirene : durée de conservation dépassée"] += 1
            continue
        a = e.get("adresseEtablissement") or {}
        nom = ul.get("denominationUniteLegale") or ul.get("denominationUsuelle1UniteLegale")
        enseigne = p.get("enseigne1Etablissement") or p.get("denominationUsuelleEtablissement")
        cp, commune, code = a.get("codePostalEtablissement"), a.get("libelleCommuneEtablissement"), \
            a.get("codeCommuneEtablissement")
        adresse = _adresse_sirene(a)
        lieu = ", ".join(x for x in (adresse, " ".join(x for x in (cp, commune) if x)) if x)
        cle = f"sirene:{siret}|{libelle}|{cree}"
        out.append({
            "id_signal": hashlib.md5(cle.encode()).hexdigest()[:16], "jour": cree, "signal": libelle,
            "evenement": f"{libelle} : {', '.join(x for x in (nom or enseigne, lieu) if x)} (Sirene, établissement "
                         f"créé le {_date_fr(cree)})",
            "type_structure": type_, "structure": nom or enseigne, "enseigne": enseigne, "adresse": adresse,
            "complement_adresse": a.get("complementAdresseEtablissement"), "code_postal": cp, "commune": commune,
            "code_commune": code, "departement": geo.departement(code, cp), "distance_km": None,
            "telephone": None, "telephone_source": None, "telephone_info": None, "nb_praticiens": None,
            "fiabilite": A_CONFIRMER, "a_contacter_avant": conservation.a_contacter_avant(cree, st),
            "valable_jusqu_au": conservation.valable_jusqu_au(cree, st), "que_faire": QUE_FAIRE[libelle],
            "siret": siret, "finess": None, "premiere_apparition": None, "sous_type": st, "id_structure": "",
            "source": SOURCE_SIRENE,
        })
    return out, ecartes


def oppositions_sirene(oppositions=()) -> tuple[set[str], set[str]]:
    """(SIRET et SIREN, clés de téléphone) de la liste commune et des listes ``oppositions``."""
    import duckdb

    from . import opposition

    con = duckdb.connect()
    try:
        opposition.load(con, oppositions)
        sirets = {r[0] for r in con.execute("SELECT siret FROM opposition WHERE siret IS NOT NULL").fetchall()}
        return sirets, opposition.telephones_opposes(con)
    finally:
        con.close()


def sirets_opposes(oppositions=()) -> set[str]:
    """SIRET (et SIREN) de la liste commune et des listes ``oppositions``."""
    return oppositions_sirene(oppositions)[0]


def dans_zone(signaux_: list[dict], *, zone=None, departements: list[str] | None = None) -> list[dict]:
    """Signaux Sirene de la zone (centre de commune dans le rayon, avec la distance) ou des départements."""
    if departements:
        deps = set(departements)
        return [x for x in signaux_ if x["departement"] in deps]
    if zone is None:
        return list(signaux_)
    from . import mouvements

    com = mouvements.communes()
    centre = zone.centre(com)
    out = []
    for x in signaux_:
        pt = com.point(x["code_commune"], x["code_postal"])
        if pt:
            d = geo.haversine_km(centre["lat"], centre["lon"], pt[0], pt[1])
            if d <= zone.rayon_km:
                out.append({**x, "distance_km": round(d, 1)})
    return out


def signaux_sirene(*, rows: list[dict], infos: dict[str, dict], le: date, du: date | None = None,
                   au: date | None = None, zone=None, departements: list[str] | None = None, oppositions=(),
                   deja_signales: Iterable[str] = ()) -> tuple[list[dict], Counter]:
    """Signaux du flux Sirene archivé pour une zone et une période, hors SIRET déjà connus du RPPS."""
    from . import diffusion
    from .ingest import sirene_flux

    etabs = sirene_flux.lire()
    if not etabs:
        return [], Counter()
    deja = ({x for x in deja_signales if x} | {m.get("siret") for m in rows if m.get("siret")}
            | {i["siret"] for i in infos.values() if i.get("siret")})
    sirets, tels = oppositions_sirene(oppositions)
    out, ec = depuis_sirene(etabs, le=le, du=du, au=au, deja=deja, opposes=sirets,
                            diffusion=diffusion.verifier([e.get("siret") for e in etabs]))
    out = dans_zone(out, zone=zone, departements=departements)
    ec.update(telephone_adresse.completer(out, opposes=tels))    # option B : fixe Ameli à la même adresse
    return out, ec


def infos_structures() -> dict[str, dict]:
    """{id_structure : {nb_praticiens, siret, finess, first_seen, code_secteur, praticiens}} de l'historique courant
    (``praticiens`` : noms d'exercice « Prénom NOM » séparés par des virgules, lus seulement pour D18)."""
    import duckdb

    from . import historique

    d = historique.courant()
    if not d or not (d / "structure.parquet").exists():
        return {}
    con = duckdb.connect()
    try:
        cols = {c[0] for c in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{d / 'structure.parquet'}')").fetchall()}
        sel = ", ".join(c if c in cols else f"NULL AS {c}" for c in
                        ("id_structure", "nb_praticiens", "siret_rpps", "finess_site", "first_seen", "code_secteur",
                         "praticiens_liste"))
        rows = con.execute(f"SELECT {sel} FROM read_parquet('{d / 'structure.parquet'}')").fetchall()
    finally:
        con.close()
    return {r[0]: {"nb_praticiens": r[1], "siret": (r[2] or "").replace(" ", "") or None, "finess": r[3],
                   "first_seen": str(r[4]) if r[4] else None, "code_secteur": r[5],
                   "praticiens": noms_exercice(r[6])} for r in rows}


def noms_exercice(liste) -> str | None:
    """« Prénom NOM, Prénom NOM » à partir de ``praticiens_liste`` (liste de {nom, prenom}) ; None si vide."""
    from .fichier import _nom

    noms = sorted({_nom(p) for p in (liste or []) if isinstance(p, dict) and p.get("nom")})
    return ", ".join(noms) or None


class _ToutLivrable(dict):
    """D18 : toute structure est livrable."""

    def get(self, cle, defaut=None):
        return LIVRABLE


TOUT_LIVRABLE = _ToutLivrable()
SECTEURS_NOMMES = ("SA07", "SA08", "SA09")     # D18 : noms d'exercice livrés ; jamais pour un centre de santé (SA05)


def natures() -> dict[str, str]:
    """Nature de chaque structure d'après le dernier rattachement enregistré ({} s'il n'y en a pas : le secteur décide,
    et un cabinet de groupe reste alors en indice). D18 : ``TOUT_LIVRABLE`` une fois la page d'information publiée."""
    from . import obligations, rattachement

    if obligations.individuels_livres():
        return TOUT_LIVRABLE
    data = rattachement.charger()
    return data["nature"] if data else {}


def lister(*, zone=None, du: date | None = None, au: date | None = None, departements: list[str] | None = None,
           le: date | None = None, oppositions=()) -> Resultat:
    """Signaux et indices d'une zone et d'une période, depuis l'historique courant. ``oppositions`` : listes en plus de
    la liste commune (base de l'interface)."""
    from . import diffusion, mouvements

    rows = mouvements.lister(zone=zone, du=du, au=au, departements=departements, version="client",
                             oppositions=oppositions)["mouvements"]
    infos = infos_structures()
    sirets = [m.get("siret") or (infos.get(m["id_structure"]) or {}).get("siret") for m in rows]
    le = le or date.today()
    r = construire(rows, natures=natures(), structures=infos, diffusion=diffusion.verifier(sirets), le=le,
                   liens=liens_successeurs())
    extra, ec = signaux_sirene(rows=rows, infos=infos, le=le, du=du, au=au, zone=zone, departements=departements,
                               oppositions=oppositions, deja_signales=[x["siret"] for x in r.signaux])
    r.signaux.extend(extra)
    r.ecartes.update(ec)
    return r
