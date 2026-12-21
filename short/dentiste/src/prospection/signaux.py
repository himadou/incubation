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
- **Rien** pour les départs, les changements de coordonnées (veille clients seulement), l'administratif, les arrivées à
  confirmer (D9).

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

from . import agregats, conformite, conservation, geo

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


def construire(mouvements: Iterable[dict], *, natures: dict[str, str], structures: dict[str, dict],
               diffusion: dict[str, str | None] | None = None, le: date | None = None) -> Resultat:
    """Signaux et indices à partir des lignes de ``mouvements.lister`` (version client).

    ``natures`` : {id_structure : livrable / indice} (``rattachement``) ; ``structures`` : {id_structure :
    {nb_praticiens, siret, finess, first_seen, code_secteur}} de l'historique courant ; ``diffusion`` : {siret : motif}
    (``diffusion.verifier``) ; ``le`` : jour de lecture (durée de conservation)."""
    le = le or date.today()
    diffusion = diffusion or {}
    r = Resultat()
    comptes: dict[str, Counter] = defaultdict(Counter)
    vus: set[str] = set()
    for m in mouvements:
        st = m.get("sous_type")
        if st not in LIBELLES:
            r.ecartes["aucun signal pour ce type d'événement"] += 1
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
            "sous_type": st, "id_structure": m["id_structure"],
        })
    for mois, c in sorted(comptes.items(), reverse=True):
        r.indices[mois] = agregats.regrouper(c)
    return r


QUE_FAIRE = {
    NOUVELLE_STRUCTURE: "Appeler le cabinet et demander le titulaire : une nouvelle structure choisit ses fournisseurs.",
    NOUVEAU_TITULAIRE: "Appeler le cabinet et demander le titulaire : un nouveau titulaire revoit souvent ses fournisseurs.",
    NOUVELLE_ADRESSE: "Mettre l'adresse à jour ; si c'est un client, prévoir une visite à la nouvelle adresse.",
    NOUVEAU_SITE: "Appeler le cabinet : un nouveau site demande souvent un labo de proximité.",
    AGRANDIE: "Appeler le cabinet : une équipe qui s'agrandit augmente son volume de prothèses.",
    CENTRE_OUVERT: "Appeler le standard du centre et demander le responsable des achats prothèse.",
}


def infos_structures() -> dict[str, dict]:
    """{id_structure : {nb_praticiens, siret, finess, first_seen, code_secteur}} de l'historique courant."""
    import duckdb

    from . import historique

    d = historique.courant()
    if not d or not (d / "structure.parquet").exists():
        return {}
    con = duckdb.connect()
    try:
        cols = {c[0] for c in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{d / 'structure.parquet'}')").fetchall()}
        sel = ", ".join(c if c in cols else f"NULL AS {c}" for c in
                        ("id_structure", "nb_praticiens", "siret_rpps", "finess_site", "first_seen", "code_secteur"))
        rows = con.execute(f"SELECT {sel} FROM read_parquet('{d / 'structure.parquet'}')").fetchall()
    finally:
        con.close()
    return {r[0]: {"nb_praticiens": r[1], "siret": (r[2] or "").replace(" ", "") or None, "finess": r[3],
                   "first_seen": str(r[4]) if r[4] else None, "code_secteur": r[5]} for r in rows}


def natures() -> dict[str, str]:
    """Nature de chaque structure d'après le dernier rattachement enregistré ({} s'il n'y en a pas : le secteur décide,
    et un cabinet de groupe reste alors en indice)."""
    from . import rattachement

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
    return construire(rows, natures=natures(), structures=infos, diffusion=diffusion.verifier(sirets), le=le)
