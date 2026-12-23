"""Fichier de cabinets dentaires configurable, version minimale (Phase A, §3.3–3.4).

Zone : un ou plusieurs départements, ou un rayon autour d'un code postal. Période optionnelle
(« apparu dans nos données entre deux dates »). Livraison du **périmètre complet** avec colonnes
indicatrices ; le client filtre lui-même. Les contacts sont fournis quand ils existent, avec leur
source ; une absence reste vide, jamais devinée. Aucune donnée BODACC (§3.12).

Les colonnes ``*_rpps`` gardent les valeurs d'origine du RPPS ; ``telephone`` et ``siret`` sont les valeurs livrées
après correction, avec ``source_*``. Depuis la v5.3 (R1.5), aucun e-mail : ni lu au RPPS, ni livré.

Ce module deviendra l'exécuteur de la spécification de segment versionnée en Phase B.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from . import DATA_DIR, categories, conformite, conservation, geo
from . import opposition as opp
from .correction import COMPLET, resolve, run
from .export import add_cover_sheet, add_table_sheet, date_courte, source_mention, write_csv
from .perimetre import Perimetre, prepare

log = logging.getLogger(__name__)

SPEC_VERSION = "fichier-v1 (Phase A)"

COLUMNS = [
    # pour le labo : pourquoi appeler maintenant (feuille « Guide ») ; détail de l'événement (v4.13, K4)
    "evenement", "priorite", "que_faire",
    "sous_type", "id_evenement", "praticien_concerne", "ancien_cabinet", "telephone_ancien_cabinet",
    "telephone_ancien_cabinet_info", "contexte_exercice", "fiabilite", "valide_jusqu_au",
    # identité et lieu
    "id_structure", "groupe_id", "type_structure", "raison_sociale", "enseigne", "adresse", "complement_adresse",
    "code_postal", "commune", "code_commune", "departement",
    "siret", "source_siret", "siret_rpps", "finess_site",
    # personnes
    "praticiens", "nb_praticiens", "nb_decideurs", "nb_salaries", "specialites",
    # contacts
    "telephone", "source_telephone", "telephone_info", "telephone_rpps", "date_verification_contact",
    "confiance_contact",
    "gestionnaire", "telephone_gestionnaire",
    # statut et dates
    "statut", "apparu_le", "derniere_presence_rpps", "derniere_verification", "source_et_date",
    # indicateurs
    "est_groupe", "est_centre", "a_decideur_liberal", "a_telephone", "nb_structures_site",
    "distance_km", "geocode_ok", "geocode_niveau",
]
# colonnes retirées depuis la v5.3 (R1.5 : aucun e-mail) : une spécification enregistrée qui les cite les perd en
# silence (une commande reste relisible) ; un profil enregistré les perd avec un avertissement (``profils.py``)
MOBILE_NON_TRANSMIS = "numéro mobile non transmis"
TELEPHONE_OPPOSE = "numéro retiré (opposition)"
RETIREES = ("email", "source_email", "email_rpps", "email_mx_ok", "a_email")
WIDTHS = {"evenement": 22, "sous_type": 22, "praticien_concerne": 24, "ancien_cabinet": 40, "contexte_exercice": 26,
          "que_faire": 50, "praticiens": 40, "raison_sociale": 32, "enseigne": 28, "adresse": 32, "source_telephone": 30,
          "source_siret": 30, "source_et_date": 34, "specialites": 30}
METHODES = {"origine": "RPPS (structure)", "propagation": "RPPS (même site)", "finess": "FINESS",
            "api_recherche_entreprises": "API Recherche d'entreprises", "ameli": "Annuaire santé Ameli",
            "manuel": "Vérification manuelle"}

# sans période demandée, un événement compte tant qu'il est dans sa durée de conservation (``conservation.toml``,
# v5.3 ; avant : ``categories.VALIDITE_JOURS``) ; avec une période, tous les événements de la période
RECENT_JOURS = conservation.DUREE_MAX
COLONNES_CHANGEMENTS = [
    "evenement", "sous_type", "priorite", "que_faire", "jour", "valide_jusqu_au", "fiabilite", "id_evenement",
    "praticien_concerne", "ancien_cabinet", "telephone_ancien_cabinet", "telephone_ancien_cabinet_info",
    "id_structure", "raison_sociale", "adresse", "code_postal", "commune", "praticiens", "nb_praticiens",
    "telephone", "source_telephone", "telephone_info",
]
# plan export terrain : contrôle des numéros (``controle_tel``, lot 3) aussi dans le fichier client ; colonnes de
# téléphone écrites « 03 80 12 34 56 » avec l'option ``telephone_lisible`` du profil
CONTROLE_TELEPHONES = True
TELEPHONES = ("telephone", "telephone_ancien_cabinet", "telephone_gestionnaire")

DEFINITIONS = [
    ("evenement, priorite, que_faire", "Pourquoi appeler ce cabinet maintenant, d'après les changements vus dans "
                                       "le RPPS : Installation, Reprise d'un cabinet, Nouveau lieu, Équipe qui "
                                       "s'agrandit, Contact mis à jour, sinon Établi. Définitions et exemples : "
                                       "feuille « Guide ». Priorité 1 = à appeler d'abord (hypothèse de jugement). "
                                       "Les changements d'écriture sans réalité sur le terrain (identifiant changé "
                                       "par l'ANS, société créée par le même dentiste) ne comptent pas."),
    ("sous_type", "Précision de l'événement (v4.13) : nouvelle adresse ou adresse déjà occupée, reprise ou passage "
                  "au statut de titulaire, deuxième site ou déménagement… Sa priorité est celle de la ligne. Feuille "
                  "« Guide »."),
    ("id_evenement", "Identifiant d'un même événement sur le terrain : une arrivée et un départ à la même adresse au "
                     "même moment (reprise) portent le même. Stable d'une livraison à l'autre."),
    ("praticien_concerne", "Nom du praticien concerné par l'événement (titulaire du nouveau cabinet, praticien "
                           "arrivé), tel qu'inscrit au RPPS. Son numéro RPPS n'est pas livré."),
    ("ancien_cabinet, telephone_ancien_cabinet", "Cabinet où le praticien exerçait avant (structure d'origine, cabinet "
                                                "repris) et son téléphone : celui livré pour ce cabinet s'il est encore "
                                                "inscrit, sinon celui du RPPS à sa dernière présence. Utile quand le "
                                                "nouveau cabinet n'a pas encore de numéro."),
    ("telephone_info, telephone_ancien_cabinet_info", "Numéro à vérifier, sans qu'il soit retiré ni corrigé : "
                                                      "indicatif d'une autre région, numéro partagé avec d'autres "
                                                      "cabinets, portable, autre numéro dans l'annuaire santé Ameli, "
                                                      "ou numéro du registre au format invalide (alors non livré)."),
    ("contexte_exercice", "Seul ou nombre de praticiens de la structure ; pour un nouveau cabinet, s'il s'installe à "
                          "une adresse où d'autres structures étaient déjà inscrites."),
    ("fiabilite", "sûr : lu tel quel dans le registre, pas vérifié sur place ; probable : déduit d'un rapprochement par "
                  "l'adresse ou par une fenêtre de temps ; à vérifier : indice faible, à vérifier avant d'en parler."),
    ("valide_jusqu_au", "Date jusqu'à laquelle l'événement justifie un appel (durée par sous-type : hypothèse). "
                        "Au-delà, la structure redevient « Établi »."),
    ("Changements", "Feuille « Changements » : une ligne par événement utile au labo dans la zone et la période "
                    "(une structure peut en avoir plusieurs), triée par priorité puis date, avec les contacts de "
                    "la structure. La feuille « Cabinets » reste le périmètre complet."),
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
                 "international (E.164), validés syntaxiquement (pas d'appel). Aucun e-mail. Téléphones de l'annuaire santé "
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


def evenements_fichier(pr: Perimetre, periode: tuple[date, date] | None = None) -> list[dict]:
    """Événements de l'historique publié utiles au fichier client (catégories ``dans_fichier``), plus récents
    d'abord, chacun avec ``valide_jusqu_au``. Sans ``periode`` : ceux encore valides à la date de l'extraction
    (durée de conservation par sous-type, ``conservation.toml``) ; avec : tous ceux de la période."""
    from . import historique

    jour_ref = date.fromisoformat(pr.snapshot)
    du, au = periode or (jour_ref - timedelta(days=RECENT_JOURS), None)
    garder = [c.code for c in categories.CATEGORIES if c.dans_fichier]
    out = []
    for e in historique.evenements(du=du, au=au, limite=None, categories_=garder):   # plus récents d'abord
        v = categories.SOUS_TYPES[e["sous_type"]][1].validite_jours
        jour = e["jour"] if isinstance(e["jour"], date) else date.fromisoformat(str(e["jour"]))
        fin = jour + timedelta(days=v) if v is not None else None
        if periode is None and (fin is None or fin < jour_ref):
            continue
        out.append({**e, "jour": jour, "valide_jusqu_au": fin})
    return out


def categories_structures(pr: Perimetre, periode: tuple[date, date] | None = None,
                          evenements: list[dict] | None = None) -> dict[str, dict]:
    """Événement retenu pour chaque structure (``evenements_fichier``) : le plus prioritaire (priorité du sous-type,
    v4.13), puis le plus récent. Les catégories absentes du fichier (administratif, départ, contact, arrivée à
    confirmer) ne comptent pas."""
    meilleur: dict[str, dict] = {}
    for e in evenements if evenements is not None else evenements_fichier(pr, periode):
        i = e["id_structure"]
        if i not in meilleur or e["priorite"] < meilleur[i]["priorite"]:
            meilleur[i] = e
    return meilleur


def _anciens_cabinets(pr: Perimetre, ids: set[str]) -> dict[str, tuple[str, str | None]]:
    """(libellé, téléphone, structure) de chaque ancien cabinet : téléphone livré s'il est encore au périmètre, sinon
    celui du RPPS à sa dernière présence (normalisé)."""
    from . import historique
    from .enrich.phones import normalise

    ids = {i for i in ids if i}
    if not ids:
        return {}
    livres = dict(pr.con.execute("SELECT id_structure, telephone FROM contacts WHERE list_contains(?, id_structure)",
                                 [list(ids)]).fetchall())
    out = {}
    for i, s in historique.structures(list(ids)).items():
        libelle = ", ".join(x for x in (s.get("raison_sociale"), s.get("adresse"), s.get("code_postal")) if x)
        tel = livres.get(i) or normalise(s.get("telephone_rpps"))[0]
        out[i] = (libelle, tel, s)
    return out


def _controle(pr: Perimetre):
    """(contrôle des numéros, structures du périmètre) : construit une fois par périmètre et par fichier Ameli (l'aperçu
    de l'API le relit à chaque changement)."""
    from . import controle_tel

    jour = controle_tel.dernier_ameli()
    if pr.controle_tel is None or pr.controle_tel[0] != jour:
        cur = pr.con.execute("SELECT id_structure, adresse, code_postal, code_commune, departement, telephone_rpps, "
                             "rpps_praticiens FROM structures")
        noms = [c[0] for c in cur.description]
        structures = {r[0]: dict(zip(noms, r)) for r in cur.fetchall()}
        pr.controle_tel = (jour, controle_tel.construire(structures), structures)
    return pr.controle_tel[1], pr.controle_tel[2]


def _alertes(ctl, structures: dict, r: list, idx: dict, praticiens: list | None, ancien) -> tuple[str | None, str | None]:
    """(telephone_info, telephone_ancien_cabinet_info) d'une ligne : signalés, jamais retirés (lot 3)."""
    from .enrich.phones import national

    tel, s = r[idx["telephone"]], structures.get(r[idx["id_structure"]])
    seul = praticiens[0] if praticiens and len(praticiens) == 1 else None
    info = ctl.alertes(national(tel), s, brut=None if tel else r[idx["telephone_rpps"]],
                       nom=_nom(seul) if seul else None,
                       du_registre=(r[idx["source_telephone"]] or "").startswith("RPPS"))
    return " ; ".join(info) or None, _info_ancien(ctl, ancien)


def _info_ancien(ctl, ancien) -> str | None:
    from .enrich.phones import national

    if not ctl or not ancien or not ancien[1]:
        return None
    return " ; ".join(ctl.alertes(national(ancien[1]), ancien[2])) or None


def _fiabilite(e: dict | None) -> str | None:
    return categories.FIABILITES[e["fiabilite"]][0] if e and e.get("fiabilite") else None


def _contexte(nb_praticiens, e: dict | None) -> str:
    n = nb_praticiens or 0
    txt = "seul" if n <= 1 else f"{n} praticiens"
    if e and (e.get("nb_structures_adresse_avant") or 0) > 0:
        k = e["nb_structures_adresse_avant"]
        txt += f" ; adresse déjà occupée ({k} autre{'s' if k > 1 else ''} structure{'s' if k > 1 else ''})"
    return txt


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
               NULL::VARCHAR AS sous_type, NULL::VARCHAR AS id_evenement, NULL::VARCHAR AS praticien_concerne,
               NULL::VARCHAR AS ancien_cabinet, NULL::VARCHAR AS telephone_ancien_cabinet,
               NULL::VARCHAR AS telephone_ancien_cabinet_info, NULL::VARCHAR AS contexte_exercice, NULL::VARCHAR AS fiabilite, NULL::VARCHAR AS valide_jusqu_au,
               s.id_structure, g.groupe_id, s.type_structure, s.raison_sociale, s.enseigne, s.adresse,
               s.complement_adresse, s.code_postal, s.commune, s.code_commune, s.departement,
               c.siret, c.source_siret, s.siret_rpps, s.finess_site,
               s.praticiens_liste AS praticiens, s.nb_praticiens, s.nb_decideurs, s.nb_salaries, s.specialites,
               c.telephone, c.source_telephone, NULL::VARCHAR AS telephone_info, s.telephone_rpps,
               c.date_verification_contact, c.confiance_contact,
               cg.gestionnaire, coalesce(tg.e164, cg.telephone_gestionnaire) AS telephone_gestionnaire,
               {statut} AS statut,
               CASE WHEN a.apparu_le > DATE '{pr.archive_start}' THEN strftime(a.apparu_le, '%Y-%m-%d')
                    ELSE 'stock' END AS apparu_le,
               s.derniere_presence_rpps, DATE '{pr.snapshot}' AS derniere_verification,
               CASE WHEN s.detachee THEN '{source_detachee}' ELSE '{source}' END AS source_et_date,
               (s.code_secteur = 'SA08' OR s.nb_praticiens >= 2 OR g.nb_structures_site >= 2) AS est_groupe,
               s.est_centre, s.a_decideur_liberal,
               c.telephone IS NOT NULL AS a_telephone,
               g.nb_structures_site, z.distance_km, s.geocode_niveau IS NOT NULL AS geocode_ok, s.geocode_niveau
        FROM zone z
        JOIN structures s USING (id_structure)
        JOIN groupes g USING (id_structure)
        JOIN contacts c USING (id_structure)
        LEFT JOIN apparitions a USING (id_structure)
        LEFT JOIN centre_gestionnaire cg USING (id_structure)
        LEFT JOIN tel_check tg ON tg.valeur = cg.telephone_gestionnaire AND tg.valide
        {diff_join}
        WHERE NOT {opp.excluded_sql()} AND NOT {_DIFFUSION_SQL} {where_periode}
        ORDER BY s.departement, s.code_postal, s.commune, g.groupe_id, s.id_structure
    """)
    assert rel.columns == COLUMNS, rel.columns
    tous = evenements_fichier(pr, periode)
    par_structure = categories_structures(pr, periode, evenements=tous)
    anciens = _anciens_cabinets(pr, {e.get("id_ancien_cabinet") for e in tous})
    idx = {c: i for i, c in enumerate(COLUMNS)}
    i_cat = idx["evenement"]
    ctl, structures = _controle(pr) if CONTROLE_TELEPHONES else (None, {})
    mobiles = {sid for (sid,) in con.execute("SELECT id_structure FROM contacts WHERE mobile_retire").fetchall()}
    tel_opposes = opp.telephones_opposes(con) if con.execute(
        "SELECT count(*) FROM duckdb_tables() WHERE table_name = 'opposition'").fetchall()[0][0] else set()
    rows = []
    for r in rel.fetchall():
        r = list(r)
        praticiens = r[idx["praticiens"]] or []
        r[idx["praticiens"]] = ", ".join(sorted(_nom(p) for p in praticiens))
        e = par_structure.get(r[idx["id_structure"]])
        s = e["sous_type"] if e else _SOUS_TYPE_STATUT.get(r[idx["statut"]])
        if s:
            c, st = categories.SOUS_TYPES[s]
            prio = st.priorite
        else:
            c, st = categories.ETABLI, None
            prio = c.priorite
        ancien = anciens.get(e.get("id_ancien_cabinet")) if e else None
        # v5.3 (R1.4) : mobile jamais livré, ni dans la valeur d'origine du RPPS, ni cité par le contrôle des numéros
        if conformite.est_mobile(r[idx["telephone_rpps"]]):
            r[idx["telephone_rpps"]] = None
        if conformite.est_mobile(r[idx["telephone_gestionnaire"]]):        # standard du gestionnaire (FINESS) aussi
            r[idx["telephone_gestionnaire"]] = None
        info, info_ancien = _alertes(ctl, structures, r, idx, praticiens, ancien) if ctl else (None, None)
        if r[idx["id_structure"]] in mobiles:
            info = MOBILE_NON_TRANSMIS
        if tel_opposes and opp.cle_telephone(r[idx["telephone"]]) in tel_opposes:     # D5 : numéro sous opposition
            r[idx["telephone"]], r[idx["a_telephone"]], info = None, False, TELEPHONE_OPPOSE
        if tel_opposes and opp.cle_telephone(r[idx["telephone_rpps"]]) in tel_opposes:
            r[idx["telephone_rpps"]] = None
        r[idx["telephone_info"]] = info
        r[i_cat:i_cat + 12] = [
            c.libelle, prio if prio is not None else "", c.que_faire,
            st.libelle if st else "", (e or {}).get("id_evenement"), (e or {}).get("praticien_concerne"),
            ancien[0] if ancien else None, ancien[1] if ancien else None, info_ancien,
            _contexte(r[idx["nb_praticiens"]], e), _fiabilite(e), (e or {}).get("valide_jusqu_au")]
        rows.append([_cell(v) for v in r])
    par_id = {r[idx["id_structure"]]: r for r in rows}
    changements = []
    for e in sorted(tous, key=lambda e: (e["priorite"], -e["jour"].toordinal())):
        r = par_id.get(e["id_structure"])
        if r is None:                                   # hors zone ou retirée (opposition)
            continue
        c, st = categories.SOUS_TYPES[e["sous_type"]]
        ancien = anciens.get(e.get("id_ancien_cabinet"))
        valeurs = {"evenement": c.libelle, "sous_type": st.libelle, "priorite": st.priorite, "que_faire": c.que_faire,
                   "jour": e["jour"], "valide_jusqu_au": e["valide_jusqu_au"], "fiabilite": _fiabilite(e),
                   "id_evenement": e.get("id_evenement"), "praticien_concerne": e.get("praticien_concerne"),
                   "ancien_cabinet": ancien[0] if ancien else None,
                   "telephone_ancien_cabinet": ancien[1] if ancien else None,
                   "telephone_ancien_cabinet_info": _info_ancien(ctl, ancien)}
        changements.append([_cell(valeurs[k]) if k in valeurs else r[idx[k]] for k in COLONNES_CHANGEMENTS])
    stats = {
        "changements": changements,
        "structures": len(rows),
        "sites": len({r[COLUMNS.index("groupe_id")] for r in rows}),
        "retirees_opposition": con.execute(
            f"SELECT count(*) FROM zone z JOIN structures s USING (id_structure) "
            f"JOIN contacts c USING (id_structure) WHERE {opp.excluded_sql()}").fetchall()[0][0],
        **_comptes_diffusion(con),
    }
    return rows, stats


def remplissage(rows: list[list]) -> list[list]:
    """Tableau de remplissage : par champ et par source, en structures et en sites distincts."""
    idx = {c: i for i, c in enumerate(COLUMNS)}
    n = len(rows) or 1
    sites_total = len({r[idx["groupe_id"]] for r in rows}) or 1
    out = []
    for champ, src in (("telephone", "source_telephone"), ("siret", "source_siret")):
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


# v5.3 (R1.3) : structure en diffusion partielle ou opposée à la diffusion commerciale (Sirene) : exclue de tout
_DIFFUSION_SQL = ("EXISTS (SELECT 1 FROM diffusion_exclue x WHERE x.siret IN (c.siret, s.siret_rpps) "
                  "AND x.motif IS NOT NULL)")


def exclure_diffusion(pr: Perimetre) -> None:
    """Table ``diffusion_exclue`` (siret, motif) des SIRET de la zone connus de Sirene (``diffusion.verifier``)."""
    from . import diffusion

    con = pr.con
    sirets = [r[0] for r in con.execute(
        "SELECT DISTINCT unnest([c.siret, s.siret_rpps]) FROM zone JOIN structures s USING (id_structure) "
        "JOIN contacts c USING (id_structure)").fetchall()]
    connus = diffusion.verifier(sirets)
    con.execute("CREATE OR REPLACE TABLE diffusion_exclue (siret VARCHAR, motif VARCHAR)")
    if connus:
        con.executemany("INSERT INTO diffusion_exclue VALUES (?, ?)", list(connus.items()))


def _comptes_diffusion(con) -> dict:
    """Structures de la zone retirées par la diffusion Sirene, et celles dont la diffusion n'est pas vérifiée."""
    if not con.execute("SELECT count(*) FROM duckdb_tables() WHERE table_name = 'diffusion_exclue'").fetchall()[0][0]:
        return {"retirees_diffusion": 0, "diffusion_non_verifiee": None}
    retirees, inconnues = con.execute(f"""
        SELECT count(*) FILTER (WHERE {_DIFFUSION_SQL}),
               count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM diffusion_exclue x
                                                  WHERE x.siret IN (c.siret, s.siret_rpps)))
        FROM zone z JOIN structures s USING (id_structure) JOIN contacts c USING (id_structure)""").fetchall()[0]
    return {"retirees_diffusion": retirees, "diffusion_non_verifiee": inconnues}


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
    exclure_diffusion(pr)
    rows, stats = build_rows(pr, periode=periode)
    stats.update(opposition_lignes=n_opp, departements=depts)
    return pr, rows, stats


# --- livraison client (v5.3, R4.6) ----------------------------------------------------------------------------------
# colonnes qu'un fichier client peut contenir : jamais une colonne interdite (``conformite.COLONNES_INTERDITES``), ni le
# numéro brut du registre (il peut être un mobile ; ``telephone`` est la valeur livrée)
RETIREES_CLIENT = ("telephone_rpps", "nb_decideurs", "nb_salaries")      # petits comptes de personnes
COLONNES_CLIENT = [c for c in COLUMNS if (c not in conformite.COLONNES_INTERDITES or c in conformite.AUTORISEES_D18)
                   and c not in RETIREES_CLIENT]        # « praticiens » : seulement avec D18 (``write`` la retire sinon)


def colonnes_client() -> list[str]:
    """``COLONNES_CLIENT`` du moment : « praticiens » seulement avec D18 (page d'information publiée)."""
    from . import obligations

    if obligations.individuels_livres():
        return list(COLONNES_CLIENT)
    return [c for c in COLONNES_CLIENT if c not in conformite.AUTORISEES_D18]


STATUT_CLIENT = {"déménagé": "nouvelle adresse de la structure"}
FIABILITE_CLIENT = {"sûr": "lu au registre", "probable": "à confirmer"}          # D2 ; « à vérifier » : jamais livré
_EVENEMENT = ("evenement", "priorite", "que_faire", "sous_type", "id_evenement", "fiabilite", "valide_jusqu_au")
# « Que faire » d'un événement sans signal, pour un labo (v5.3) : la structure seulement, jamais une colonne non livrée
# ni un praticien à suivre ; avec un signal, son texte (``signaux.QUE_FAIRE``) et sa fiabilité, comme dans l'export des
# signaux
QUE_FAIRE_CLIENT = {
    "installation": "Se présenter vite : une structure qui s'installe choisit ses fournisseurs maintenant.",
    "reprise": "Appeler le cabinet et demander le titulaire : un nouveau titulaire revoit souvent ses fournisseurs.",
    "nouveau_lieu": "Mettre l'adresse à jour ; si c'est un client, prévoir une visite à la nouvelle adresse.",
    "equipe": "Appeler le cabinet : une équipe qui s'agrandit augmente son volume de prothèses.",
    "depart": "Si c'est un client : appeler le cabinet pour savoir qui poursuit les soins prothétiques.",
    "contact": "Mettre à jour le numéro dans votre fichier.",
}
# feuille « Changements » du fichier client : les signaux de la zone (mêmes lignes que l'export des signaux)
CHANGEMENTS_CLIENT = [
    ("signal", "Signal"), ("que_faire", "Que faire"), ("jour", "Date du registre"),
    ("a_contacter_avant", "À contacter avant le"), ("valable_jusqu_au", "Valable jusqu'au"),
    ("fiabilite", "Fiabilité"), ("structure", "Structure"), ("adresse", "Adresse"), ("code_postal", "Code postal"),
    ("commune", "Commune"), ("nb_praticiens", "Nombre de praticiens"), ("telephone", "Téléphone du cabinet"),
    ("id_structure", "id_structure"), ("id_signal", "id_signal"),
]


def livrer(pr: Perimetre, rows: list[list], *, periode: tuple[date, date] | None = None,
           natures: dict[str, str] | None = None, le: date | None = None,
           avec_indices: bool = True) -> tuple[list[list], dict, dict, list[dict]]:
    """Lignes d'un fichier client (D14) : structures ``livrable`` seulement (cabinets individuels et cabinets de groupe
    sans société retrouvée : feuille « Indices par commune ») ; structure détachée retirée (D9) ; statut « déménagé »
    renommé ; événement « à vérifier » remplacé par « Établi », les autres fiabilités au vocabulaire D2 ; un événement
    qui a un signal prend son texte, sa fiabilité et sa date de validité (mêmes valeurs que l'export des signaux),
    sinon le texte de ``QUE_FAIRE_CLIENT``. Renvoie (lignes au format ``COLUMNS``, indices {mois : cases}, comptes des
    lignes écartées, signaux de la zone). Sans ``avec_indices`` (comptes de l'aperçu) : ni indices ni signaux."""
    from collections import Counter

    from . import signaux

    from . import obligations

    nommer = obligations.individuels_livres()
    natures = signaux.natures() if natures is None else natures
    res = signaux_zone(rows, periode=periode, natures=natures, le=le) if avec_indices else None
    par_structure = {s["id_structure"]: s for s in sorted(res.signaux if res else [], key=lambda s: s["jour"])}
    code_de = {c.libelle: c.code for c in categories.PAR_CODE.values()}
    i = {c: k for k, c in enumerate(COLUMNS)}
    out, ecartes = [], Counter()
    for r in rows:
        nat = signaux.nature_de(r[i["id_structure"]], r[i["type_structure"]], natures)
        if nat != signaux.LIVRABLE:
            ecartes["en indice par commune"] += 1
            continue
        if r[i["statut"]] == "détachée":
            ecartes["structure retirée du registre"] += 1        # « détachée » : mot banni des livrables
            continue
        r = list(r)
        if not nommer or signaux.secteur(r[i["type_structure"]]) not in signaux.SECTEURS_NOMMES:
            r[i["praticiens"]] = None                       # D18 : jamais sans page, jamais pour un centre de santé
        r[i["statut"]] = STATUT_CLIENT.get(r[i["statut"]], r[i["statut"]])
        r[i["nb_praticiens"]] = signaux.ordre_de_grandeur(r[i["nb_praticiens"]])       # 1, 2 à 3, 4 à 9, 10 et plus
        if r[i["fiabilite"]] == categories.FIABILITES["a_verifier"][0]:
            for c, v in zip(_EVENEMENT, (categories.ETABLI.libelle, None, categories.ETABLI.que_faire, None, None, None,
                                         None)):
                r[i[c]] = v
            ecartes["événement à vérifier remplacé par « Établi »"] += 1
        elif r[i["fiabilite"]]:
            r[i["fiabilite"]] = FIABILITE_CLIENT.get(r[i["fiabilite"]], r[i["fiabilite"]])
        code = code_de.get(r[i["evenement"]])
        s = par_structure.get(r[i["id_structure"]])
        if s and (not code or code == categories.ETABLI.code) and s.get("sous_type") in categories.SOUS_TYPES:
            # le registre brut laisse l'événement « à vérifier » mais les mouvements (Sirene, Ameli) le livrent en
            # signal : la ligne prend l'événement du signal, comme « Changements » et l'export des signaux
            cat, st = categories.SOUS_TYPES[s["sous_type"]]
            for c, v in zip(_EVENEMENT, (cat.libelle, st.priorite if st.priorite is not None else cat.priorite,
                                         s["que_faire"], st.libelle, s["id_signal"], s["fiabilite"],
                                         str(s["valable_jusqu_au"])[:10])):
                r[i[c]] = v
            ecartes["événement repris du signal"] += 1
        elif code and code != categories.ETABLI.code:
            if s:
                r[i["que_faire"]], r[i["fiabilite"]] = s["que_faire"], s["fiabilite"]
                r[i["valide_jusqu_au"]] = str(s["valable_jusqu_au"])[:10]
            else:
                r[i["que_faire"]] = QUE_FAIRE_CLIENT.get(code, categories.ETABLI.que_faire)
        out.append(r)
    return out, (res.indices if res else {}), dict(ecartes), (res.signaux if res else [])


def _date_xl(v):
    """Date ISO (ou date) en date Excel ; autre valeur inchangée."""
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v)[:10]) if v else None
    except ValueError:
        return v


def signaux_zone(rows: list[list], *, periode: tuple[date, date] | None = None, natures: dict[str, str] | None = None,
                 le: date | None = None):
    """Signaux et indices par commune des structures de la zone (``rows`` : toutes, avant ``livrer``), sur la période
    (sans période : tant que dure leur conservation) : ``signaux.Resultat``."""
    from . import signaux as signaux_
    from . import diffusion, mouvements, signaux

    i = {c: k for k, c in enumerate(COLUMNS)}
    ids = {r[i["id_structure"]] for r in rows}
    if not ids:
        return signaux_.Resultat()
    deps = sorted({r[i["departement"]] for r in rows if r[i["departement"]]})
    du, au = periode if periode else (None, None)
    mvts = [m for m in mouvements.lister(departements=deps, du=du, au=au, version="client")["mouvements"]
            if m["id_structure"] in ids]
    infos = signaux.infos_structures()
    sirets = [m.get("siret") or (infos.get(m["id_structure"]) or {}).get("siret") for m in mvts]
    le = le or date.today()
    res = signaux.construire(mvts, natures=signaux.natures() if natures is None else natures, structures=infos,
                             diffusion=diffusion.verifier(sirets), le=le, liens=signaux.liens_successeurs())
    # signaux Sirene (sociétés créées, nouveaux sites, centres ouverts) des communes de la zone, comme l'export des
    # signaux : départements de la zone, puis communes (ou codes postaux) où la zone a des structures
    communes = {r[i["code_commune"]] for r in rows if r[i["code_commune"]]}
    cps = {r[i["code_postal"]] for r in rows if r[i["code_postal"]]}
    extra, ec = signaux.signaux_sirene(rows=mvts, infos=infos, le=le, du=du, au=au, departements=deps,
                                       deja_signales=[x["siret"] for x in res.signaux])
    res.signaux.extend(x for x in extra if x.get("code_commune") in communes or x.get("code_postal") in cps)
    res.ecartes.update(ec)
    return res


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


# fichier client (v5.3, R4.6) : définitions au vocabulaire livré (D2, D9)
DEFINITIONS_CLIENT = {
    "fiabilite": "lu au registre : lu tel quel dans le registre public, pas vérifié sur place ; à confirmer : déduit "
                 "d'un rapprochement par l'adresse ou par une fenêtre de temps. Les événements les plus incertains ne "
                 "sont pas livrés (la structure apparaît alors « Établi »).",
    "statut": "Par rapport à la publication précédente du registre dans notre archive : nouveau (structure inconnue "
              "auparavant), nouvelle adresse de la structure, existant. Quand le registre donne un nouvel identifiant "
              "à une structure (mêmes praticiens), elle n'est pas comptée comme nouvelle.",
    "Unité": "Une ligne = une structure du registre : société d'exercice, centre de santé ou cabinet de groupe rattaché "
             "à sa société. « groupe_id » regroupe les structures d'un même site physique (même SIRET, ou même adresse "
             "avec numéro de voie) ; le prix et les comptages portent sur les sites distincts.",
    "nb_praticiens": "Nombre de praticiens de la structure, en ordre de grandeur : 1, 2 à 3, 4 à 9, 10 et plus.",
}


def definitions(cols: list[str], libelles: dict[str, str] | None = None, *,
                client: bool = False) -> list[tuple[str, str]]:
    """Définitions utiles au fichier livré : celles qui ne nomment que des colonnes absentes sont omises. ``libelles`` :
    une colonne renommée par le profil est nommée par son libellé affiché ; ``client`` : textes de
    ``DEFINITIONS_CLIENT``."""
    libelles = libelles or {}
    garder = []
    for libelle, texte in DEFINITIONS:
        texte = DEFINITIONS_CLIENT.get(libelle, texte) if client else texte
        noms = [n.strip() for n in libelle.split(",")]
        if libelle == "Colonnes *_rpps":
            present = any(c.endswith("_rpps") for c in cols)
        elif all(n in COLUMNS for n in noms):
            present = any(n in cols for n in noms)
        else:                                       # notion générale (Unité, Décideur, Contacts…)
            present = True
        if present:
            noms_affiches = [f"« {libelles[n]} »" if n in libelles else n for n in noms]
            garder.append((", ".join(noms_affiches) if libelle != "Colonnes *_rpps" else libelle, texte))
    return garder


def _repli_commune(code_postal: str | None) -> str | None:
    """« 06800 (plusieurs communes) » ou « (commune inconnue) » pour une commune vide (profil Terrain)."""
    if not code_postal:
        return None
    n = sum(code_postal in (c.get("codes_postaux") or ()) for c in geo.communes().values())
    return f"{code_postal} ({'plusieurs communes' if n > 1 else 'commune inconnue'})"


def _cle_priorite(r: list) -> tuple:
    prio, km = r[COLUMNS.index("priorite")], r[COLUMNS.index("distance_km")]
    try:
        recent = -date.fromisoformat(r[COLUMNS.index("apparu_le")]).toordinal()
    except (TypeError, ValueError):                 # « stock »
        recent = 0
    return (prio if isinstance(prio, int) else 99, km if isinstance(km, (int, float)) else float("inf"), recent)


def write(out: Path, name: str, rows: list[list], *, pr: Perimetre, zone: Zone, stats: dict,
          periode: tuple[date, date] | None = None, commande: str | None = None, siret: bool = True,
          titre: str | None = None, colonnes: list[str] | None = None, spec_version: str | None = None,
          zone_libelle: str | None = None, filtres: str | None = None,
          remplissage_de: list[list] | None = None, note_remplissage: str | None = None,
          lisez_moi: list[tuple[str, str]] | None = None, avertissement: str | None = None,
          libelles: dict[str, str] | None = None, commune_repli: bool = False, id_masque: bool = False,
          profil: str | None = None, telephone_lisible: bool = False, tri_priorite: bool = False,
          client: bool = False, indices: dict | None = None, ecartes: dict | None = None,
          destinataire: str | None = None, signaux: list[dict] | None = None) -> Path:
    """CSV + XLSX (Lisez-moi, Cabinets, Remplissage). ``rows`` suit ``COLUMNS`` ; ``colonnes`` choisit
    les colonnes livrées (le tableau de remplissage est toujours calculé sur les lignes complètes).
    ``remplissage_de`` : lignes sur lesquelles calculer le remplissage quand ``rows`` n'est qu'une
    sélection (extrait) ; ``note_remplissage`` le dit sur la page de garde. Les définitions de colonnes
    absentes du fichier livré sont omises ; ``lisez_moi`` ajoute des lignes à la page de garde ;
    ``avertissement`` est écrit en première ligne de la page de garde et du CSV. Profil du fichier client
    (``profil_fichier``, lot 1 bis) : ``colonnes`` dans l'ordre du profil, colonnes de suivi comprises (vides, listes
    déroulantes), ``libelles`` affichés dans les en-têtes, le Lisez-moi et le Guide, ``commune_repli``, ``id_masque``,
    ``telephone_lisible`` (« 03 80 12 34 56 » au lieu de « +33380123456 »), ``tri_priorite`` (priorité, puis distance,
    puis apparition la plus récente ; sinon par département, code postal et commune).

    ``client`` (v5.3, R4.6) : ``rows`` sort de ``livrer`` ; colonnes limitées à ``COLONNES_CLIENT``, feuille
    « Indices par commune » (``indices``), obligations du client au Lisez-moi, « Changements » sans colonne interdite
    ni événement à vérifier ; le classeur passe par ``conformite.controler`` (supprimé s'il est refusé)."""
    from . import obligations
    from .enrich.phones import national
    from .profil_fichier import CHOIX, SUIVI
    libelles = libelles or {}
    sources = sources_lines(pr, siret=siret)
    spec_version = spec_version or SPEC_VERSION
    zone_txt = zone_libelle or zone.libelle
    cols = colonnes or (COLONNES_CLIENT if client else COLUMNS)
    if client and not obligations.individuels_livres():         # D18 : noms d'exercice seulement avec la page publiée
        cols = [c for c in cols if c not in conformite.AUTORISEES_D18]
    if client and (interdites := [c for c in cols if c not in COLONNES_CLIENT and c not in SUIVI]):
        raise conformite.LivraisonRefusee(f"colonnes jamais livrées à un client : {', '.join(interdites)}")
    pos = [COLUMNS.index(c) if c in COLUMNS else None for c in cols]        # suivi : vide
    if tri_priorite:
        rows = sorted(rows, key=_cle_priorite)
    livrees = [[None if i is None else r[i] for i in pos] for r in rows]
    if telephone_lisible:
        for i in [cols.index(c) for c in TELEPHONES if c in cols]:
            for l in livrees:
                l[i] = national(l[i]) or l[i]
    if commune_repli and "commune" in cols:
        ic, icp = cols.index("commune"), COLUMNS.index("code_postal")
        for r, l in zip(rows, livrees):
            if not l[ic]:
                l[ic] = _repli_commune(r[icp])
    entetes = [libelles.get(c, c) for c in cols]
    periode_txt = (f"structures apparues dans nos données entre le {date_courte(periode[0].isoformat())} et le "
                   f"{date_courte(periode[1].isoformat())}" if periode else "tout le périmètre (stock et nouveaux)")
    write_csv(out / f"{name}.csv", entetes, livrees, preamble=[
        *([avertissement] if avertissement else []),
        *sources, f"Zone : {zone_txt} ; période : {periode_txt}",
        f"Commande : {commande or '—'} ; spécification : {spec_version}",
    ])
    wb = Workbook()
    add_cover_sheet(wb, "Lisez-moi", [
        *([("ATTENTION", avertissement)] if avertissement else []),
        ("Fichier", titre or f"Cabinets dentaires – {zone_txt}"),
        *([("Destinataire", f"{destinataire} : licence d'usage interne, fichier nominatif à ce client")]
          if destinataire else []),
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
        *([("Diffusion Sirene", f"{stats['retirees_diffusion']} structure(s) retirée(s) : diffusion partielle ou "
            "opposition à la diffusion commerciale au répertoire Sirene ; "
            f"{stats['diffusion_non_verifiee']} structure(s) dont la diffusion n'a pas pu être vérifiée (SIRET "
            "absent ou inconnu)")] if stats.get("diffusion_non_verifiee") is not None else []),
        ("Spécification", spec_version + (f", profil « {profil} »" if profil else "")),
        ("Remplissage", note_remplissage or "voir l'onglet « Remplissage » (par champ et par source)"),
        *(lisez_moi or []),
        *([("Ordre des lignes", "par priorité (1 = à appeler d'abord), puis distance, puis apparition la plus "
             "récente")] if tri_priorite else []),
        *([("Colonnes de suivi", "« " + " », « ".join(libelles.get(c, c) for c in cols if c in SUIVI) + " » : à "
             "remplir par vous ; elles sont vides à chaque livraison. Gardez vos notes et retrouvez une ligne d'une "
             "livraison à l'autre par la colonne id_structure" + (" (masquée : clic droit sur les en-têtes, « "
             "Afficher »)" if id_masque else "") + ".")] if any(c in SUIVI for c in cols) else []),
        *([("Structures livrées", ("toutes les structures de la zone : sociétés d'exercice, centres de santé, cabinets "
             "de groupe et cabinets individuels, avec le nom d'exercice des praticiens d'un cabinet (jamais pour un "
             "centre de santé)" if obligations.individuels_livres() else
             "sociétés d'exercice, centres de santé et cabinets de groupe rattachés à leur "
             "société ; les cabinets individuels et les cabinets de groupe sans société retrouvée sont comptés dans "
             "« Indices par commune »") + (" (" + " ; ".join(f"{k} : {v}" for k, v in ecartes.items()) + ")"
                                         if ecartes else ""))] if client else []),
        *[(k, v.replace("au format international (E.164)", "au format national (« 03 80 12 34 56 »)")
           if telephone_lisible else v) for k, v in definitions(cols, libelles, client=client)],
        *(_obligations() if client else CONFORMITE),
    ])
    ws = add_table_sheet(wb, "Cabinets", entetes, livrees,
                         widths={libelles.get(c, c): w for c, w in WIDTHS.items()},
                         choices={libelles.get(c, c): v for c, v in CHOIX.items() if c in cols})
    if id_masque and "id_structure" in cols:
        ws.column_dimensions[get_column_letter(cols.index("id_structure") + 1)].hidden = True
    if client and "evenement" in cols:              # v5.3 : les signaux de la zone, comme l'export des signaux
        garder = {r[COLUMNS.index("id_structure")] for r in rows}
        lignes_ch = []
        for s in sorted(signaux or [], key=lambda s: (s["jour"], s["structure"] or ""), reverse=True):
            if s["id_structure"] and s["id_structure"] not in garder:      # signal Sirene : sans structure RPPS
                continue
            v = dict(s, telephone=national(s["telephone"]) or s["telephone"] if telephone_lisible else s["telephone"])
            lignes_ch.append([_date_xl(v[c]) if c in ("jour", "a_contacter_avant", "valable_jusqu_au") else v[c]
                              for c, _ in CHANGEMENTS_CLIENT])
        entetes = [t for _, t in CHANGEMENTS_CLIENT]
        add_table_sheet(wb, "Changements", entetes,
                        lignes_ch or [["Aucun signal dans cette zone et cette période."] + [None] * (len(entetes) - 1)],
                        widths={"Signal": 34, "Que faire": 50, "Structure": 32, "Adresse": 32})
        wc = wb["Changements"]
        for k in (len(entetes) - 1, len(entetes)):                      # id_structure et id_signal masqués
            wc.column_dimensions[get_column_letter(k)].hidden = True
    elif "evenement" in cols and stats.get("changements") is not None:      # D1 (v4.13) : une ligne par événement
        garder = {r[COLUMNS.index("id_structure")] for r in rows}
        ch_cols = [c for c in COLONNES_CHANGEMENTS if not client or c not in conformite.COLONNES_INTERDITES]
        ch_pos = [COLONNES_CHANGEMENTS.index(c) for c in ch_cols]
        i_fiab = COLONNES_CHANGEMENTS.index("fiabilite")
        tels = [i for i, c in enumerate(COLONNES_CHANGEMENTS) if c in TELEPHONES] if telephone_lisible else []
        changements = []
        for c in stats["changements"]:
            if c[COLONNES_CHANGEMENTS.index("id_structure")] not in garder:
                continue
            if client and c[i_fiab] == categories.FIABILITES["a_verifier"][0]:
                continue
            v = [national(x) or x if i in tels else x for i, x in enumerate(c)]
            if client:
                from .signaux import ordre_de_grandeur

                v[i_fiab] = FIABILITE_CLIENT.get(v[i_fiab], v[i_fiab])
                i_nb = COLONNES_CHANGEMENTS.index("nb_praticiens")
                v[i_nb] = ordre_de_grandeur(v[i_nb]) if isinstance(v[i_nb], int) else v[i_nb]
            changements.append([v[k] for k in ch_pos])
        add_table_sheet(wb, "Changements", [libelles.get(c, c) for c in ch_cols], changements,
                        widths={libelles.get(c, c): w for c, w in WIDTHS.items()})
    if client:
        _feuille_indices(wb, indices or {})
    add_table_sheet(wb, "Remplissage", REMPLISSAGE_COLUMNS, remplissage(rows if remplissage_de is None else remplissage_de))
    if "evenement" in cols:
        # renvois du Guide : seulement aux colonnes livrées (Cabinets, Changements)
        livrees = [*cols, *(COLONNES_CHANGEMENTS if "Changements" in wb.sheetnames and not client else ())]
        entetes_g, lignes_g = categories.guide({c: libelles.get(c, c) for c in livrees},
                                               que_faire=QUE_FAIRE_CLIENT if client else None)
        if client:                                  # v5.3 : en-têtes lisibles par un labo
            entetes_g = [categories.ENTETES_GUIDE_CLIENT.get(e, e) for e in entetes_g]
        categories.ajouter_guide(wb, (entetes_g, lignes_g))
    from .tracabilite import filigraner

    filigraner(wb, destinataire, commande)
    out.mkdir(parents=True, exist_ok=True)
    wb.save(out / f"{name}.xlsx")
    if client:
        try:
            conformite.controler(conformite.textes_xlsx(out / f"{name}.xlsx"), colonnes=cols, quoi=name)
        except conformite.LivraisonRefusee:
            for ext in (".xlsx", ".csv"):
                (out / f"{name}{ext}").unlink(missing_ok=True)
            raise
    return out / f"{name}.xlsx"


def _obligations() -> list[tuple[str, str]]:
    from . import obligations

    return [("Finalité", "Prospection professionnelle des structures dentaires pour une offre en rapport avec leur "
                         "activité (prothèse dentaire). Toute autre finalité est exclue."), *obligations.lignes(),
            ("Anti-cadeaux", "Aucun avantage ni cadeau ne doit être proposé au praticien (art. L1453-3 et suivants du "
                             "code de la santé publique).")]


def _feuille_indices(wb, indices: dict) -> None:
    from .export_signaux import NIVEAUX

    lignes = [[mois, NIVEAUX[c.niveau], c.nom, c.nombre if c.nombre is not None else c.libelle]
              for mois, cases in indices.items() for c in cases]
    add_table_sheet(wb, "Indices par commune", ["Mois", "Niveau", "Territoire",
                                                "Installations, reprises et nouveaux lieux"],
                    lignes or [["Aucun indice dans cette zone et cette période.", None, None, None]],
                    widths={"Territoire": 40, "Installations, reprises et nouveaux lieux": 22})


def build(zone: Zone, *, periode: tuple[date, date] | None = None, commande: str | None = None,
          opposition: Path | None = None, network: bool = True, siret: bool = True,
          pr: Perimetre | None = None, out_dir: Path | None = None, apercu: bool = False) -> tuple[Path, dict]:
    """Fichier d'une zone, au contenu client de la v5.3 (``livrer``, R4.6). La livraison reste suspendue jusqu'au
    journal de livraison ligne par ligne (R4.7) ; ``apercu`` écrit la version de vérification
    (``data/out/apercu-fichier/``, préfixe ``APERCU-``, « NE PAS ENVOYER »)."""
    if not apercu:              # R4.7 : une livraison passe par une commande, inscrite au journal (taches.fichier)
        conformite.suspendre("le fichier client hors commande", conformite.PAR_COMMANDE)
    pr, rows, stats = compute(zone, periode=periode, opposition=opposition, network=network, siret=siret, pr=pr)
    rows, indices, ecartes, signaux_ = livrer(pr, rows, periode=periode)
    stats = {**stats, "structures": len(rows), "sites": len({r[COLUMNS.index("groupe_id")] for r in rows})}
    out = out_dir or DATA_DIR / "out" / "apercu-fichier" / (commande or zone.slug) / pr.snapshot
    write(out, f"APERCU-cabinets-dentaires-{zone.slug}", rows, pr=pr, zone=zone, stats=stats, periode=periode,
          commande=commande, siret=siret, avertissement=conformite.APERCU, client=True, indices=indices,
          ecartes=ecartes, signaux=signaux_)
    log.info("Fichier : %d structures, %d sites distincts -> %s", stats["structures"], stats["sites"], out)
    return out, stats
