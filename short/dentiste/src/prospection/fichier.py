"""Fichier de cabinets dentaires configurable, version minimale (Phase A, §3.3–3.4).

Zone : un ou plusieurs départements, ou un rayon autour d'un code postal. Période optionnelle
(« apparu dans nos données entre deux dates »). Livraison du **périmètre complet** avec colonnes
indicatrices ; le client filtre lui-même. Les contacts sont fournis quand ils existent, avec leur
source ; une absence reste vide, jamais devinée. Aucune donnée BODACC (§3.12).

Les colonnes ``*_rpps`` gardent les valeurs d'origine du RPPS ; ``telephone``, ``email`` et
``siret`` sont les valeurs livrées après correction, avec ``source_*``.

Ce module deviendra l'exécuteur de la spécification de segment versionnée en Phase B.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

from . import DATA_DIR, categories, geo
from . import opposition as opp
from .correction import COMPLET, resolve, run
from .export import add_cover_sheet, add_table_sheet, date_courte, source_mention, write_csv
from .perimetre import Perimetre, prepare

log = logging.getLogger(__name__)

SPEC_VERSION = "fichier-v1 (Phase A)"

COLUMNS = [
    # pour le labo : pourquoi appeler maintenant (feuille « Guide »)
    "evenement", "priorite", "que_faire",
    # identité et lieu
    "id_structure", "groupe_id", "type_structure", "raison_sociale", "enseigne", "adresse", "complement_adresse",
    "code_postal", "commune", "code_commune", "departement",
    "siret", "source_siret", "siret_rpps", "finess_site",
    # personnes
    "praticiens", "nb_praticiens", "nb_decideurs", "nb_salaries", "specialites",
    # contacts
    "telephone", "source_telephone", "telephone_rpps", "email", "source_email", "email_rpps", "email_mx_ok",
    "date_verification_contact", "confiance_contact",
    "gestionnaire", "telephone_gestionnaire",
    # statut et dates
    "statut", "apparu_le", "derniere_presence_rpps", "derniere_verification", "source_et_date",
    # indicateurs
    "est_groupe", "est_centre", "a_decideur_liberal", "a_telephone", "a_email", "nb_structures_site",
    "distance_km", "geocode_ok", "geocode_niveau",
]
WIDTHS = {"evenement": 22, "que_faire": 50, "praticiens": 40, "raison_sociale": 32, "enseigne": 28, "adresse": 32, "source_telephone": 30,
          "source_email": 30, "source_siret": 30, "source_et_date": 34, "specialites": 30, "email": 30}
METHODES = {"origine": "RPPS (structure)", "propagation": "RPPS (même site)", "finess": "FINESS",
            "api_recherche_entreprises": "API Recherche d'entreprises", "ameli": "Annuaire santé Ameli",
            "manuel": "Vérification manuelle"}

# sans période demandée, la catégorie porte sur les événements des RECENT_JOURS derniers jours (hypothèse)
RECENT_JOURS = 90

DEFINITIONS = [
    ("evenement, priorite, que_faire", "Pourquoi appeler ce cabinet maintenant, d'après les changements vus dans "
                                       "le RPPS : Installation, Reprise d'un cabinet, Nouveau lieu, Équipe qui "
                                       "s'agrandit, Contact mis à jour, sinon Établi. Définitions et exemples : "
                                       "feuille « Guide ». Priorité 1 = à appeler d'abord (hypothèse de jugement). "
                                       "Les changements d'écriture sans réalité sur le terrain (identifiant changé "
                                       "par l'ANS, société créée par le même dentiste) ne comptent pas."),
    ("Unité", "Une ligne = une structure RPPS (cabinet individuel, cabinet de groupe, société d'exercice, "
              "centre de santé). « groupe_id » regroupe les structures d'un même site physique (même SIRET, "
              "ou même adresse avec numéro de voie) ; le prix et les comptages portent sur les sites distincts."),
    ("statut", "Par rapport à l'extraction RPPS précédente de notre archive : nouveau (structure inconnue ou "
               "décideur absent auparavant), déménagé (décideur venu d'un autre site), existant. Quand le RPPS "
               "donne un nouvel identifiant à un cabinet (mêmes praticiens), il n'est pas compté comme nouveau. "
               "Ne sont pas nouveaux non plus : un cabinet existant que le RPPS rattache à une structure (son "
               "praticien y était inscrit sans structure) et une société créée par le même praticien à la même "
               "adresse. "
               "détachée : la structure a été retirée du RPPS, mais un de ses décideurs y reste inscrit en "
               "libéral sans structure ; le cabinet exerce probablement toujours. Elle est livrée avec "
               "l'adresse et les valeurs RPPS de sa dernière présence (voir derniere_presence_rpps)."),
    ("derniere_presence_rpps", "Date de l'extraction RPPS d'où viennent l'identité, l'adresse et les colonnes "
                               "*_rpps : celle de la dernière extraction pour une structure présente, plus "
                               "ancienne pour une structure détachée."),
    ("apparu_le", "Date de la première extraction de notre archive qui contient la structure, ou la structure "
                  "qu'elle reprend à la même adresse quand le RPPS a changé son identifiant. « stock » : présente dès le début "
                  "de l'archive (le RPPS ne donne aucune date d'installation)."),
    ("Décideur", "Chirurgien-dentiste libéral, titulaire de cabinet ou associé, en activité de soin "
                 "(remplaçants exclus)."),
    ("est_groupe", "Cabinet de groupe, ou au moins 2 praticiens, ou plusieurs structures sur le même site."),
    ("Contacts", "Fournis quand ils existent, avec leur source. Une case vide signifie : aucune valeur "
                 "trouvée dans les sources officielles ; aucune valeur n'est devinée. Téléphones au format "
                 "international (E.164), validés syntaxiquement (pas d'appel). E-mails : syntaxe et domaine "
                 "(enregistrement MX) contrôlés ; adresses MSSanté exclues. Téléphones de l'annuaire santé "
                 "Ameli : praticien retrouvé par nom, prénom et code postal, adresse concordante avec le RPPS."),
    ("gestionnaire, telephone_gestionnaire", "Centres de santé seulement : organisme gestionnaire (entité "
                                             "juridique FINESS) et son standard. Ce n'est pas la ligne du centre ; "
                                             "il n'est pas compté dans « telephone » ni dans « a_telephone »."),
    ("confiance_contact", "A : source officielle (RPPS, FINESS, annuaire santé Ameli) ; B : vérification "
                          "manuelle sourcée (site de l'organisme gestionnaire, fichier transmis avec autorisation, "
                          "retour client) ; C : autre."),
    ("Colonnes *_rpps", "Valeurs d'origine du RPPS, non modifiées. Les colonnes sans suffixe sont les "
                        "valeurs livrées après correction."),
    ("distance_km", "À vol d'oiseau depuis le centre de la commune (ou du code postal si la commune est "
                    "inconnue) ; renseignée seulement pour une zone en rayon."),
]
CONFORMITE = [
    ("Finalité", "Prospection professionnelle de chirurgiens-dentistes pour une offre en rapport avec leur "
                 "profession (prothèse dentaire). Toute autre finalité est exclue."),
    ("Information et opposition", "Informer chaque cabinet au premier contact (art. 14 RGPD : source RPPS, "
                                  "finalité, droit d'opposition) et tenir une liste d'opposition ; nous "
                                  "signaler toute opposition reçue pour qu'elle soit retirée des fichiers."),
    ("Anti-cadeaux", "Aucun avantage, cadeau ou essai gratuit ne doit être proposé au praticien "
                     "(art. L1453-3 et suivants du code de la santé publique)."),
    ("Usage", "Fichier pour l'usage du client ; revente et diffusion interdites. Mention « Source : RPPS » "
              "et date obligatoires en cas de réutilisation (Licence Ouverte 2.0)."),
    ("Validation", "Conditions de vente et kit d'information : à faire valider par un avocat."),
]


@dataclass
class Zone:
    departements: list[str] = field(default_factory=list)
    code_postal: str | None = None
    rayon_km: float | None = None

    @property
    def est_rayon(self) -> bool:
        return self.code_postal is not None

    @property
    def slug(self) -> str:
        if self.est_rayon:
            return f"rayon-{self.code_postal}-{self.rayon_km:g}km"
        return "dept-" + "-".join(self.departements)

    @property
    def libelle(self) -> str:
        if self.est_rayon:
            return f"{self.rayon_km:g} km autour du code postal {self.code_postal}"
        noun = "département" if len(self.departements) == 1 else "départements"
        return f"{noun} {', '.join(self.departements)}"


def parse_zone(depts: str | None = None, rayon: str | None = None) -> Zone:
    if bool(depts) == bool(rayon):
        raise ValueError("Indiquer soit --depts (ex. 21,23), soit --rayon (ex. 21000:40)")
    if rayon:
        m = re.fullmatch(r"\s*(\d{5})\s*:\s*(\d+(?:[.,]\d+)?)\s*", rayon)
        if not m:
            raise ValueError(f"Rayon invalide : {rayon} (attendu CODE_POSTAL:KM, ex. 21000:40)")
        return Zone(code_postal=m.group(1), rayon_km=float(m.group(2).replace(",", ".")))
    codes = [d.strip().upper() for d in depts.split(",") if d.strip()]
    for d in codes:
        if not re.fullmatch(r"\d{2}|2A|2B|97\d", d):
            raise ValueError(f"Département invalide : {d}")
    return Zone(departements=codes)


def parse_periode(text: str | None) -> tuple[date, date] | None:
    if not text:
        return None
    m = re.fullmatch(r"\s*(\d{4}-\d{2}-\d{2})\s*:\s*(\d{4}-\d{2}-\d{2})\s*", text)
    if not m:
        raise ValueError(f"Période invalide : {text} (attendu AAAA-MM-JJ:AAAA-MM-JJ)")
    du, au = date.fromisoformat(m.group(1)), date.fromisoformat(m.group(2))
    if au < du:
        raise ValueError("Période : la date de fin précède la date de début")
    return du, au


def select_zone(pr: Perimetre, zone: Zone, table: str = "zone") -> str:
    """Table ``table`` (id_structure, distance_km) des structures de la zone."""
    con = pr.con
    if zone.est_rayon:
        lat0, lon0 = geo.centre_code_postal(con, zone.code_postal)
        dist = geo.distance_sql(str(lat0), str(lon0), "lat", "lon")
        con.execute(f"""
            CREATE OR REPLACE TABLE {table} AS
            SELECT id_structure, round({dist}, 1) AS distance_km FROM structures
            WHERE lat IS NOT NULL AND {dist} <= {zone.rayon_km}
        """)
    else:
        codes = ", ".join(f"'{d}'" for d in zone.departements)
        con.execute(f"""
            CREATE OR REPLACE TABLE {table} AS
            SELECT id_structure, NULL::DOUBLE AS distance_km FROM structures WHERE departement IN ({codes})
        """)
    return table


def _nom(p: dict) -> str:
    prenom = "-".join(w.capitalize() for w in (p.get("prenom") or "").lower().split("-"))
    prenom = " ".join(w[:1].upper() + w[1:] for w in prenom.split(" "))
    return f"{prenom} {(p.get('nom') or '').upper()}".strip()


def _cell(value):
    if value is True:
        return "oui"
    if value is False:
        return "non"
    if isinstance(value, date):
        return value.isoformat()
    return value


# sans événement dans l'historique publié (historique absent ou plus ancien) : d'après le statut
_SOUS_TYPE_STATUT = {"nouveau": "nouvelle_adresse", "déménagé": "demenage"}


def categories_structures(pr: Perimetre, periode: tuple[date, date] | None = None) -> dict[str, str]:
    """Sous-type (``categories.SOUS_TYPES``) de chaque structure qui a un événement utile dans l'historique publié,
    pendant ``periode`` (sinon les ``RECENT_JOURS`` jours avant l'extraction) : le plus prioritaire (priorité du
    sous-type, v4.13), puis le plus récent. Les catégories absentes du fichier (administratif, départ, contact)
    ne comptent pas."""
    from . import historique

    du, au = periode or (date.fromisoformat(pr.snapshot) - timedelta(days=RECENT_JOURS), None)
    garder = [c.code for c in categories.CATEGORIES if c.dans_fichier]
    meilleur: dict[str, str] = {}
    for e in historique.evenements(du=du, au=au, limite=None, categories_=garder):   # plus récents d'abord
        i, s = e["id_structure"], e["sous_type"]
        if i not in meilleur or e["priorite"] < categories.SOUS_TYPES[meilleur[i]][1].priorite:
            meilleur[i] = s
    return meilleur


def build_rows(pr: Perimetre, *, periode: tuple[date, date] | None = None) -> tuple[list[list], dict]:
    """Lignes du fichier (zone déjà choisie, contacts résolus, opposition chargée) et statistiques."""
    con = pr.con
    statut = "coalesce(d.statut, 'nouveau')" if pr.previous else "'non comparé'"
    statut = f"CASE WHEN s.detachee THEN 'détachée' ELSE {statut} END"
    diff_join = "LEFT JOIN diff d ON d.id_structure = s.id_structure" if pr.previous else ""
    where_periode = ""
    if periode:
        where_periode = (f"AND a.apparu_le > DATE '{pr.archive_start}' "
                         f"AND a.apparu_le BETWEEN DATE '{periode[0]}' AND DATE '{periode[1]}'")
    source = source_mention(pr.snapshot).removeprefix("Source : ").replace("'", "''")
    source_detachee = (source_mention("2000-01-01").removeprefix("Source : ").replace("'", "''")
                       .replace("01/01/2000", "' || strftime(s.derniere_presence_rpps, '%d/%m/%Y') || '"))
    source_detachee += " (structure retirée depuis, décideur toujours inscrit en libéral)"
    rel = con.sql(f"""
        SELECT NULL::VARCHAR AS evenement, NULL::VARCHAR AS priorite, NULL::VARCHAR AS que_faire,
               s.id_structure, g.groupe_id, s.type_structure, s.raison_sociale, s.enseigne, s.adresse,
               s.complement_adresse, s.code_postal, s.commune, s.code_commune, s.departement,
               c.siret, c.source_siret, s.siret_rpps, s.finess_site,
               s.praticiens_liste AS praticiens, s.nb_praticiens, s.nb_decideurs, s.nb_salaries, s.specialites,
               c.telephone, c.source_telephone, s.telephone_rpps, c.email, c.source_email, s.email_rpps,
               c.email_mx_ok, c.date_verification_contact, c.confiance_contact,
               cg.gestionnaire, coalesce(tg.e164, cg.telephone_gestionnaire) AS telephone_gestionnaire,
               {statut} AS statut,
               CASE WHEN a.apparu_le > DATE '{pr.archive_start}' THEN strftime(a.apparu_le, '%Y-%m-%d')
                    ELSE 'stock' END AS apparu_le,
               s.derniere_presence_rpps, DATE '{pr.snapshot}' AS derniere_verification,
               CASE WHEN s.detachee THEN '{source_detachee}' ELSE '{source}' END AS source_et_date,
               (s.code_secteur = 'SA08' OR s.nb_praticiens >= 2 OR g.nb_structures_site >= 2) AS est_groupe,
               s.est_centre, s.a_decideur_liberal,
               c.telephone IS NOT NULL AS a_telephone, c.email IS NOT NULL AS a_email,
               g.nb_structures_site, z.distance_km, s.geocode_niveau IS NOT NULL AS geocode_ok, s.geocode_niveau
        FROM zone z
        JOIN structures s USING (id_structure)
        JOIN groupes g USING (id_structure)
        JOIN contacts c USING (id_structure)
        LEFT JOIN apparitions a USING (id_structure)
        LEFT JOIN centre_gestionnaire cg USING (id_structure)
        LEFT JOIN tel_check tg ON tg.valeur = cg.telephone_gestionnaire AND tg.valide
        {diff_join}
        WHERE NOT {opp.excluded_sql()} {where_periode}
        ORDER BY s.departement, s.code_postal, s.commune, g.groupe_id, s.id_structure
    """)
    assert rel.columns == COLUMNS, rel.columns
    par_structure = categories_structures(pr, periode)
    i_cat, i_id, i_statut = COLUMNS.index("evenement"), COLUMNS.index("id_structure"), COLUMNS.index("statut")
    rows = []
    for r in rel.fetchall():
        r = list(r)
        r[COLUMNS.index("praticiens")] = ", ".join(sorted(_nom(p) for p in r[COLUMNS.index("praticiens")] or []))
        s = par_structure.get(r[i_id]) or _SOUS_TYPE_STATUT.get(r[i_statut])
        if s:
            c, st = categories.SOUS_TYPES[s]
            prio = st.priorite
        else:
            c = categories.ETABLI
            prio = c.priorite
        r[i_cat:i_cat + 3] = [c.libelle, prio if prio is not None else "", c.que_faire]
        rows.append([_cell(v) for v in r])
    stats = {
        "structures": len(rows),
        "sites": len({r[COLUMNS.index("groupe_id")] for r in rows}),
        "retirees_opposition": con.execute(
            f"SELECT count(*) FROM zone z JOIN structures s USING (id_structure) "
            f"JOIN contacts c USING (id_structure) WHERE {opp.excluded_sql()}").fetchall()[0][0],
    }
    return rows, stats


def remplissage(rows: list[list]) -> list[list]:
    """Tableau de remplissage : par champ et par source, en structures et en sites distincts."""
    idx = {c: i for i, c in enumerate(COLUMNS)}
    n = len(rows) or 1
    sites_total = len({r[idx["groupe_id"]] for r in rows}) or 1
    out = []
    for champ, src in (("telephone", "source_telephone"), ("email", "source_email"), ("siret", "source_siret")):
        avec = [r for r in rows if r[idx[champ]]]
        sites = {r[idx["groupe_id"]] for r in avec}
        out.append([champ, "toutes sources", len(avec), round(100 * len(avec) / n, 1),
                    len(sites), round(100 * len(sites) / sites_total, 1)])
        par_source: dict[str, list] = {}
        for r in avec:
            par_source.setdefault(_famille(r[idx[src]]), []).append(r)
        for fam, rs in sorted(par_source.items(), key=lambda kv: -len(kv[1])):
            s = {r[idx["groupe_id"]] for r in rs}
            out.append([champ, fam, len(rs), round(100 * len(rs) / n, 1), len(s), round(100 * len(s) / sites_total, 1)])
    gest = [r for r in rows if r[idx["telephone_gestionnaire"]]]
    if gest:
        s = {r[idx["groupe_id"]] for r in gest}
        out.append(["telephone_gestionnaire", "FINESS (entité juridique)", len(gest), round(100 * len(gest) / n, 1),
                    len(s), round(100 * len(s) / sites_total, 1)])
    return out


def _famille(source: str | None) -> str:
    if not source:
        return "?"
    if source.startswith("RPPS – même site"):
        return "RPPS (même site)"
    for prefix in ("RPPS", "FINESS", "API Recherche d'entreprises", "Annuaire santé Ameli", "Vérification manuelle"):
        if source.startswith(prefix):
            return prefix
    return source


REMPLISSAGE_COLUMNS = ["champ", "source", "structures", "% structures", "sites distincts", "% sites"]


def zone_departements(pr: Perimetre) -> list[str]:
    return [r[0] for r in pr.con.execute(
        "SELECT DISTINCT departement FROM zone JOIN structures USING (id_structure) "
        "WHERE departement IS NOT NULL ORDER BY 1"
    ).fetchall()]


def count_sites(zone: Zone, pr: Perimetre | None = None) -> tuple[int, int]:
    """(structures, sites distincts) de la zone, sans correction ni appel réseau (aperçu, devis)."""
    from .dedup import group_sites

    pr = pr or prepare()
    select_zone(pr, zone)
    group_sites(pr.con)
    return tuple(pr.con.execute(
        "SELECT count(*), count(DISTINCT groupe_id) FROM zone JOIN groupes USING (id_structure)"
    ).fetchall()[0])


def _empreinte_correction(siret: bool) -> tuple:
    """Ce dont dépend une correction sans réseau : sources archivées, contacts manuels, caches."""
    def dernier(source: str) -> str:
        d = DATA_DIR / "raw" / source
        return max((x.name for x in d.iterdir()), default="") if d.is_dir() else ""

    def mtime(p: Path) -> float:
        return p.stat().st_mtime if p.exists() else 0.0

    from .enrich import manuel
    return (siret, dernier("ameli"), dernier("finess"), dernier("finess-structures"), mtime(manuel.FICHIER),
            mtime(DATA_DIR / "cache" / "recherche-entreprises"), mtime(DATA_DIR / "cache" / "mx.json"))


def compute(zone: Zone, *, periode: tuple[date, date] | None = None, opposition: Path | None = None,
            network: bool = True, siret: bool = True, pr: Perimetre | None = None, memoriser: bool = False):
    """Zone, correction, contacts, opposition : renvoie (périmètre, lignes, statistiques).

    ``memoriser`` (aperçu de l'API, sans réseau) : la correction est faite une fois sur tout le périmètre et
    réutilisée tant que ses entrées ne changent pas (≈ 15 s sinon à chaque aperçu, à cause d'Ameli)."""
    pr = pr or prepare()
    select_zone(pr, zone)
    depts = zone_departements(pr)
    if memoriser and not network:
        if pr.correction != _empreinte_correction(siret):
            run(pr, departements=None, network=False, siret=siret)
            pr.correction = _empreinte_correction(siret)     # après : la correction écrit elle-même dans les caches
    else:
        run(pr, departements=depts, network=network, siret=siret)
        pr.correction = None
    resolve(pr, COMPLET)
    n_opp = opp.load(pr.con, [opposition])
    rows, stats = build_rows(pr, periode=periode)
    stats.update(opposition_lignes=n_opp, departements=depts)
    return pr, rows, stats


def sources_lines(pr: Perimetre, *, siret: bool) -> list[str]:
    sources = [source_mention(pr.snapshot)]
    if "FINESS" in pr.sources:
        libelle = pr.sources.get("FINESS_libelle") or f"FINESS – extraction du {date_courte(pr.sources['FINESS'])}"
        sources.append(f"{libelle} (centres de santé et leur organisme gestionnaire)")
    if siret:
        sources.append("API Recherche d'entreprises (Sirene) : SIRET manquants")
    if "Ameli" in pr.sources:
        sources.append(f"Annuaire santé Ameli (CNAM) – extraction du {date_courte(pr.sources['Ameli'])} "
                       "(téléphones manquants)")
    return sources


def definitions(cols: list[str]) -> list[tuple[str, str]]:
    """Définitions utiles au fichier livré : celles qui ne nomment que des colonnes absentes sont omises."""
    garder = []
    for libelle, texte in DEFINITIONS:
        noms = [n.strip() for n in libelle.split(",")]
        if libelle == "Colonnes *_rpps":
            present = any(c.endswith("_rpps") for c in cols)
        elif all(n in COLUMNS for n in noms):
            present = any(n in cols for n in noms)
        else:                                       # notion générale (Unité, Décideur, Contacts…)
            present = True
        if present:
            garder.append((libelle, texte))
    return garder


def write(out: Path, name: str, rows: list[list], *, pr: Perimetre, zone: Zone, stats: dict,
          periode: tuple[date, date] | None = None, commande: str | None = None, siret: bool = True,
          titre: str | None = None, colonnes: list[str] | None = None, spec_version: str | None = None,
          zone_libelle: str | None = None, filtres: str | None = None,
          remplissage_de: list[list] | None = None, note_remplissage: str | None = None,
          lisez_moi: list[tuple[str, str]] | None = None, avertissement: str | None = None) -> Path:
    """CSV + XLSX (Lisez-moi, Cabinets, Remplissage). ``rows`` suit ``COLUMNS`` ; ``colonnes`` choisit
    les colonnes livrées (le tableau de remplissage est toujours calculé sur les lignes complètes).
    ``remplissage_de`` : lignes sur lesquelles calculer le remplissage quand ``rows`` n'est qu'une
    sélection (extrait) ; ``note_remplissage`` le dit sur la page de garde. Les définitions de colonnes
    absentes du fichier livré sont omises ; ``lisez_moi`` ajoute des lignes à la page de garde ;
    ``avertissement`` est écrit en première ligne de la page de garde et du CSV."""
    sources = sources_lines(pr, siret=siret)
    spec_version = spec_version or SPEC_VERSION
    zone_txt = zone_libelle or zone.libelle
    cols = colonnes or COLUMNS
    pos = [COLUMNS.index(c) for c in cols]
    livrees = [[r[i] for i in pos] for r in rows]
    periode_txt = (f"structures apparues dans nos données entre le {date_courte(periode[0].isoformat())} et le "
                   f"{date_courte(periode[1].isoformat())}" if periode else "tout le périmètre (stock et nouveaux)")
    write_csv(out / f"{name}.csv", cols, livrees, preamble=[
        *([avertissement] if avertissement else []),
        *sources, f"Zone : {zone_txt} ; période : {periode_txt}",
        f"Commande : {commande or '—'} ; spécification : {spec_version}",
    ])
    wb = Workbook()
    add_cover_sheet(wb, "Lisez-moi", [
        *([("ATTENTION", avertissement)] if avertissement else []),
        ("Fichier", titre or f"Cabinets dentaires – {zone_txt}"),
        ("Commande", commande or "—"),
        ("Données", " ; ".join(sources)),
        ("Archive disponible depuis", date_courte(pr.archive_start)),
        ("Comparaison", f"statut calculé par rapport à l'extraction du {date_courte(pr.previous)}"
                        if pr.previous else "une seule extraction : statut « non comparé »"),
        ("Période", periode_txt),
        *([("Filtres", filtres)] if filtres else []),
        ("Structures", str(stats["structures"])),
        ("Sites distincts", str(stats["sites"])),
        ("Opposition", f"{stats['retirees_opposition']} structure(s) retirée(s) (liste d'opposition appliquée)"),
        ("Spécification", spec_version),
        ("Remplissage", note_remplissage or "voir l'onglet « Remplissage » (par champ et par source)"),
        *(lisez_moi or []),
        *definitions(cols),
        *CONFORMITE,
    ])
    add_table_sheet(wb, "Cabinets", cols, livrees, widths=WIDTHS)
    add_table_sheet(wb, "Remplissage", REMPLISSAGE_COLUMNS, remplissage(rows if remplissage_de is None else remplissage_de))
    if "evenement" in cols:
        categories.ajouter_guide(wb, fichier_client=True)
    out.mkdir(parents=True, exist_ok=True)
    wb.save(out / f"{name}.xlsx")
    return out / f"{name}.xlsx"


def build(zone: Zone, *, periode: tuple[date, date] | None = None, commande: str | None = None,
          opposition: Path | None = None, network: bool = True, siret: bool = True,
          pr: Perimetre | None = None, out_dir: Path | None = None) -> tuple[Path, dict]:
    pr, rows, stats = compute(zone, periode=periode, opposition=opposition, network=network, siret=siret, pr=pr)
    out = out_dir or DATA_DIR / "out" / "fichiers" / (commande or zone.slug) / pr.snapshot
    write(out, f"cabinets-dentaires-{zone.slug}", rows, pr=pr, zone=zone, stats=stats, periode=periode,
          commande=commande, siret=siret)
    log.info("Fichier : %d structures, %d sites distincts -> %s", stats["structures"], stats["sites"], out)
    return out, stats
