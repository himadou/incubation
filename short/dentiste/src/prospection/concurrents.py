"""Alertes concurrents (dossier v5.3, ``plans/plan-conformite-rgpd-v5.md``, R7.2).

Pour une zone (commune et rayon, ou départements) et une période, ce que deviennent les labos de prothèse dentaire
connus de la page Recrutement (table ``labo`` : labos certains ou probables) :

- **Labo fermé** : l'unité légale d'un labo en société a cessé (flux quotidien Sirene des labos, R7.1) ;
- **Établissement de labo fermé** : un établissement d'un labo en société ferme dans la zone, la société restant
  active ;
- **Annonce BODACC** (R6.4) : une annonce publiée au sujet d'un labo en société qui a un établissement dans la zone.
  Libellé strict (D7, décision de l'auteur du 22/12/2026) : « Annonce BODACC publiée le … » et le lien vers
  l'annonce, jamais la rubrique ni un qualificatif de notre part.

Les labos en nom propre (entrepreneurs individuels, catégorie juridique 1000) sont des personnes : leurs fermetures ne
sortent qu'en **indices par commune** (seuil 3, ``agregats.regrouper``). Écartés : diffusion Sirene partielle,
opposition à la diffusion commerciale, le labo du client lui-même (``exclure_siren``). Une alerte reste valable
``VALIDITE_JOURS`` jours (**hypothèse**). Comptes des écartés seulement.
"""

from __future__ import annotations

import hashlib
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable

from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import agregats, geo

LABO_FERME = "Labo fermé"
ETABLISSEMENT_FERME = "Établissement de labo fermé"
ANNONCE_BODACC = "Annonce BODACC"
TYPES = (LABO_FERME, ETABLISSEMENT_FERME, ANNONCE_BODACC)
SOURCE_SIRENE, SOURCE_BODACC = "Sirene (Insee)", "BODACC (DILA)"
VALIDITE_JOURS = 90          # hypothèse
QUE_FAIRE = {
    LABO_FERME: "Ses cabinets clients cherchent un autre labo : prospecter les cabinets de sa commune et alentour.",
    ETABLISSEMENT_FERME: "Le labo couvre peut-être moins ce secteur : prospecter les cabinets autour de cette adresse.",
    ANNONCE_BODACC: "Lire l'annonce avant d'en tirer une conclusion.",
}


@dataclass
class Resultat:
    alertes: list[dict] = field(default_factory=list)
    indices: dict[str, list[agregats.Case]] = field(default_factory=dict)     # mois AAAA-MM -> cases
    ecartes: Counter = field(default_factory=Counter)


def _date_fr(j: str) -> str:
    return date.fromisoformat(j[:10]).strftime("%d/%m/%Y")


def _periode(e: dict) -> dict:
    ps = e.get("periodesEtablissement") or [{}]
    return next((p for p in ps if not p.get("dateFin")), ps[0])


def _labos(con: sqlite3.Connection) -> tuple[dict[str, dict], dict[str, list[dict]]]:
    """Labos certains ou probables et leurs établissements connus (présents ou non)."""
    labos = {r["siren"]: dict(r) for r in con.execute(
        "SELECT siren, nom, nom_commercial, est_entrepreneur_individuel, opposition_diffusion_commerciale, "
        "statut_diffusion FROM labo WHERE est_labo_certain OR est_labo_probable")}
    etabs: dict[str, list[dict]] = defaultdict(list)
    for r in con.execute("SELECT siret, siren, adresse, code_postal, code_commune, commune, departement, latitude, "
                         "longitude, present FROM labo_etablissement"):
        if r["siren"] in labos:
            etabs[r["siren"]].append(dict(r))
    return labos, etabs


class _Lieu:
    """Place un établissement (coordonnées Sirene, sinon centre de commune) et le compare à la zone."""

    def __init__(self, zone=None, departements: list[str] | None = None):
        from . import mouvements

        self.zone, self.deps = zone, set(departements or ())
        self.com = mouvements.communes()
        self.centre = zone.centre(self.com) if zone else None

    def placer(self, lat, lon, code_commune, code_postal, departement=None) -> tuple:
        """(dans la zone, distance au centre en km, département, latitude, longitude) ; coordonnées Sirene, sinon
        centre de la commune (ou du code postal), sinon None."""
        dep = departement or geo.departement(code_commune, code_postal)
        if lat is None or lon is None:
            pt = self.com.point(code_commune, code_postal)
            lat, lon = (pt[0], pt[1]) if pt else (None, None)
        if self.zone is None:
            return (not self.deps or dep in self.deps), None, dep, lat, lon
        if lat is None:
            return False, None, dep, None, None
        d = geo.haversine_km(self.centre["lat"], self.centre["lon"], lat, lon)
        return d <= self.zone.rayon_km, round(d, 1), dep, lat, lon


def calculer(con: sqlite3.Connection, *, zone=None, departements: list[str] | None = None, du: date | None = None,
             au: date | None = None, le: date | None = None, exclure_siren: Iterable[str] = (),
             flux: list[dict] | None = None, annonces: list[dict] | None = None) -> Resultat:
    """Alertes et indices de la zone pour la période (``du``..``au``, bornes incluses ; sans borne : les alertes
    encore valables au jour ``le``). ``flux`` et ``annonces`` : données déjà lues (tests)."""
    from .ingest import bodacc, sirene_flux

    le = le or date.today()
    au = min(au or le, le)
    du = du or (le - timedelta(days=VALIDITE_JOURS))
    exclus = {s for s in exclure_siren if s}
    labos, etabs = _labos(con)
    lieu = _Lieu(zone, departements)
    flux = sirene_flux.lire(flux="sirene-flux-labos") if flux is None else flux
    annonces = bodacc.annonces_labos() if annonces is None else annonces
    r = Resultat()
    en_nom_propre: dict[str, Counter] = defaultdict(Counter)
    par_siret = {e["siret"]: e for es in etabs.values() for e in es}

    def nom(lab: dict) -> str | None:
        return lab.get("nom") or lab.get("nom_commercial")

    def garder(lab: dict, siren: str, diffusion_ok: bool = True) -> bool:
        if siren in exclus:
            r.ecartes["votre labo"] += 1
            return False
        if lab["opposition_diffusion_commerciale"] or not diffusion_ok or lab.get("statut_diffusion") == "P":
            r.ecartes["diffusion Sirene partielle ou opposition commerciale"] += 1
            return False
        return True

    vus: set[tuple[str, str]] = set()
    for e in flux:
        siren, siret = e.get("siren") or "", e.get("siret") or ""
        lab = labos.get(siren)
        p = _periode(e)
        jour = (p.get("dateDebut") or "")[:10]
        if lab is None or p.get("etatAdministratifEtablissement") != "F" or not jour or not du.isoformat() <= jour <= au.isoformat():
            continue
        a = e.get("adresseEtablissement") or {}
        connu = par_siret.get(siret) or {}
        dans, dist, dep, lat, lon = lieu.placer(connu.get("latitude"), connu.get("longitude"),
                                      a.get("codeCommuneEtablissement") or connu.get("code_commune"),
                                      a.get("codePostalEtablissement") or connu.get("code_postal"))
        if not dans:
            continue
        ul = e.get("uniteLegale") or {}
        if str(ul.get("categorieJuridiqueUniteLegale")) == "1000" or lab["est_entrepreneur_individuel"]:
            code = a.get("codeCommuneEtablissement") or f"dep:{dep}"
            en_nom_propre[jour[:7]][code] += 1
            continue
        diffusion_ok = e.get("statutDiffusionEtablissement") == "O" and ul.get("statutDiffusionUniteLegale") in (None, "O")
        if not garder(lab, siren, diffusion_ok):
            continue
        type_ = LABO_FERME if ul.get("etatAdministratifUniteLegale") == "C" else ETABLISSEMENT_FERME
        cle = (siren, type_) if type_ == LABO_FERME else (siret, type_)
        if cle in vus:
            r.ecartes["même labo, autre établissement fermé"] += 1
            continue
        vus.add(cle)
        commune = a.get("libelleCommuneEtablissement") or connu.get("commune")
        r.alertes.append(_alerte(type_, jour, nom(lab), siren, commune, a.get("codePostalEtablissement")
                                 or connu.get("code_postal"), dep, dist, SOURCE_SIRENE, None,
                                 f"sirene:{siret}|{type_}|{jour}", f"{type_} (Sirene, le {_date_fr(jour)})",
                                 lat, lon))

    for an in annonces:
        jour = (an.get("dateparution") or "")[:10]
        if not jour or not du.isoformat() <= jour <= au.isoformat():
            continue
        for siren in an.get("sirens", ()):
            lab = labos.get(siren)
            if lab is None or lab["est_entrepreneur_individuel"]:
                continue
            places = [(lieu.placer(x["latitude"], x["longitude"], x["code_commune"], x["code_postal"],
                                   x["departement"]), x) for x in etabs.get(siren, ())]
            places = [(p, x) for p, x in places if p[0]]
            if not places:
                continue
            if not garder(lab, siren):
                continue
            (_, dist, dep, lat, lon), x = min(places, key=lambda t: t[0][1] if t[0][1] is not None else 0)
            r.alertes.append(_alerte(ANNONCE_BODACC, jour, nom(lab), siren, x["commune"], x["code_postal"], dep, dist,
                                     SOURCE_BODACC, an.get("url_complete"), f"bodacc:{an['id']}|{siren}",
                                     f"Annonce BODACC publiée le {_date_fr(jour)}", lat, lon))

    r.alertes = [x for x in r.alertes if x["valable_jusqu_au"] >= le.isoformat()]
    r.alertes.sort(key=lambda x: (x["jour"], x["id_alerte"]), reverse=True)
    for mois in sorted(en_nom_propre):
        r.indices[mois] = agregats.regrouper(en_nom_propre[mois])
    return r


def _alerte(type_: str, jour: str, labo: str | None, siren: str, commune: str | None, code_postal: str | None,
            dep: str | None, dist: float | None, source: str, lien: str | None, cle: str, texte: str,
            lat: float | None = None, lon: float | None = None) -> dict:
    return {"id_alerte": hashlib.md5(cle.encode()).hexdigest()[:16], "jour": jour, "type": type_, "alerte": texte,
            "labo": labo, "siren": siren, "commune": commune, "code_postal": code_postal, "departement": dep,
            "distance_km": dist, "source": source, "lien": lien, "que_faire": QUE_FAIRE[type_],
            "valable_jusqu_au": (date.fromisoformat(jour) + timedelta(days=VALIDITE_JOURS)).isoformat(),
            "lat": lat, "lon": lon}     # carte de la page Recrutement (R7.3) ; jamais dans le classeur


def resume(r: Resultat) -> dict:
    """Comptes par type et indices (rapport de zone)."""
    return {"par_type": {t: sum(1 for a in r.alertes if a["type"] == t) for t in TYPES},
            "indices": sum(len(c) for c in r.indices.values()),
            "en_nom_propre": sum(c.nombre or 0 for cs in r.indices.values() for c in cs)}


# --- export et livraison ---------------------------------------------------------------------------------------------

COLONNES = (
    ("alerte", "Alerte", 44, "Ce qui s'est passé, avec sa date et sa source."),
    ("labo", "Labo", 34, "Dénomination publiée par Sirene (labos en société seulement)."),
    ("commune", "Commune", 22, "Commune de l'établissement dans votre zone (le plus proche du centre)."),
    ("code_postal", "Code postal", 10, "Code postal de cet établissement."),
    ("distance_km", "Distance (km)", 12, "Distance à vol d'oiseau entre le centre de votre zone et l'établissement."),
    ("que_faire", "Que faire", 60, "Une suggestion, à adapter à votre connaissance du secteur."),
    ("lien", "Lien vers l'annonce", 40, "Annonce BODACC (site officiel) : à lire avant d'en tirer une conclusion."),
    ("valable_jusqu_au", "Valable jusqu'au", 14, "Au-delà, l'alerte sort du flux."),
    ("siren", "SIREN", 12, "SIREN du labo (Annuaire des entreprises)."),
    ("source", "Source", 16, "Sirene (Insee) ou BODACC (DILA)."),
    ("id_alerte", "id_alerte", 18, "Colonne masquée : identifiant stable de l'alerte."),
)


class ConfigConcurrents(BaseModel):
    """Réglages des alertes concurrents (requête de ``GET /v1/concurrents`` et de son export)."""
    model_config = ConfigDict(extra="forbid")

    commune: str | None = Field(None, pattern=r"^[0-9][0-9AB][0-9]{3}$", description="code INSEE du centre de la zone")
    rayon_km: float = Field(40, gt=0, le=300)
    departement: list[str] | None = Field(None, description="départements (sans commune)")
    du: date | None = Field(None, description="alertes à partir de cette date (défaut : celles encore valables)")
    au: date | None = None
    exclure_siren: str | None = Field(None, pattern=r"^[0-9]{9}$", description="SIREN du labo client, jamais listé")
    client: str | None = Field(None, max_length=80, description="client destinataire (filigrane, journal de livraison)")
    commande: str | None = Field(None, max_length=40, description="identifiant de la commande")

    @model_validator(mode="after")
    def _ordre(self):
        if self.du and self.au and self.du > self.au:
            raise ValueError("période : « du » après « au »")
        return self

    @property
    def zone(self):
        from . import mouvements

        return mouvements.Zone(code_commune=self.commune, rayon_km=self.rayon_km) if self.commune else None


def lister(config: ConfigConcurrents, con: sqlite3.Connection, *, le: date | None = None) -> Resultat:
    return calculer(con, zone=config.zone, departements=config.departement, du=config.du, au=config.au, le=le,
                    exclure_siren=[config.exclure_siren or ""])


def guide() -> list[tuple[str, str]]:
    return [
        (LABO_FERME, "La société qui exploitait le labo a cessé son activité d'après la base Sirene de l'Insee."),
        (ETABLISSEMENT_FERME, "Un établissement du labo, dans votre zone, est fermé d'après Sirene ; la société reste "
                              "active ailleurs."),
        (ANNONCE_BODACC, "Une annonce a été publiée au Bulletin officiel des annonces civiles et commerciales au sujet "
                         "de ce labo. Nous n'en donnons ni la nature ni le contenu : lisez-la sur le site officiel par "
                         "le lien fourni."),
        ("Indices par commune", "Les labos en nom propre sont des personnes : leurs fermetures sont comptées par "
                                "commune et par mois, jamais listées. Sous 3, la commune est regroupée avec les autres "
                                "de son intercommunalité, puis de son département ; « moins de 3 » sinon."),
        ("Labos suivis", "Les labos de prothèse dentaire en société de votre zone, repérés par leur convention "
                         "collective ou leur activité et leur dénomination. Un labo opposé à la diffusion commerciale "
                         "de ses données n'apparaît jamais."),
    ]


def exporter(config: ConfigConcurrents, con: sqlite3.Connection, *, path: Path | None = None,
             le: date | None = None, resultat: Resultat | None = None) -> Path:
    """Classeur « Lisez-moi », « Alertes », « Indices par commune », « Guide », contrôlé avant d'être rendu
    (``conformite.LivraisonRefusee``)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    from . import DATA_DIR, conformite, obligations
    from .export import add_cover_sheet, date_courte
    from .export_signaux import NIVEAUX, _zone
    from .tracabilite import filigraner

    le = le or date.today()
    r = resultat or lister(config, con, le=le)
    zone = config.zone
    nom_zone = f"{zone.code_commune}-{zone.rayon_km:g}km" if zone else (
        "-".join(config.departement) if config.departement else "france")
    path = path or DATA_DIR / "out" / "concurrents" / f"concurrents-{nom_zone}-{le.isoformat()}.xlsx"
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = [c for c in COLONNES if zone or c[0] != "distance_km"]

    wb = Workbook()
    ws = wb.active
    ws.title = "Alertes"
    ws.append([c[1] for c in cols])
    for a in r.alertes:
        ligne = []
        for code, *_ in cols:
            v = a.get(code)
            if code in ("valable_jusqu_au",) and v:
                v = date.fromisoformat(v)
            ligne.append(v)
        ws.append(ligne)
    for k, (code, _, largeur, _) in enumerate(cols, start=1):
        lettre = get_column_letter(k)
        ws.cell(1, k).font = Font(bold=True)
        ws.column_dimensions[lettre].width = largeur
        if code == "id_alerte":
            ws.column_dimensions[lettre].hidden = True
        if code == "valable_jusqu_au":
            for i in range(2, len(r.alertes) + 2):
                ws.cell(i, k).number_format = "DD/MM/YYYY"
        if code == "lien":
            for i in range(2, len(r.alertes) + 2):
                if ws.cell(i, k).value:
                    ws.cell(i, k).hyperlink = ws.cell(i, k).value
    ws.freeze_panes = "B2"
    if not r.alertes:
        ws.append(["Aucune alerte dans cette zone et cette période."])

    wi = wb.create_sheet("Indices par commune")
    wi.append(["Mois", "Niveau", "Territoire", "Labos en nom propre fermés"])
    for mois, cases in r.indices.items():
        for c in cases:
            wi.append([mois, NIVEAUX[c.niveau], c.nom, c.nombre if c.nombre is not None else c.libelle])
    if not r.indices:
        wi.append(["Aucun indice dans cette zone et cette période."])
    for k, w in enumerate((10, 18, 40, 26), start=1):
        wi.column_dimensions[get_column_letter(k)].width = w
        wi.cell(1, k).font = Font(bold=True)

    wg = wb.create_sheet("Guide")
    for titre, texte in guide():
        wg.append([titre, texte])
        wg.cell(wg.max_row, 1).font = Font(bold=True)
    wg.column_dimensions["A"].width, wg.column_dimensions["B"].width = 32, 100

    sources = "Source : Sirene – Insee ; BODACC – DILA ; Licence Ouverte 2.0"
    wb.active = wb.index(wb.create_sheet())
    add_cover_sheet(wb, "Lisez-moi", [
        ("Alertes concurrents", "Ce que deviennent les labos de prothèse dentaire de votre zone : fermetures et "
                                "annonces publiées au BODACC."),
        *([("Destinataire", config.client + (f", commande {config.commande}" if config.commande else ""))]
          if config.client else []),
        ("Zone", _zone(zone, config.departement)),
        ("Période", " ".join(x for x in (f"du {date_courte(config.du.isoformat())}" if config.du else "",
                                         f"au {date_courte(config.au.isoformat())}" if config.au else "") if x)
         or f"alertes encore valables ({VALIDITE_JOURS} jours)"),
        ("Alertes", str(len(r.alertes))),
        ("Export du", date_courte(le.isoformat())),
        ("Sources", sources),
        *obligations.lignes(),
        *((libelle, aide) for code, libelle, _, aide in cols if code != "id_alerte"),
    ])
    wb.properties.title = "Alertes concurrents"
    wb.properties.subject = sources
    filigraner(wb, config.client, config.commande)
    wb.move_sheet("Lisez-moi", offset=-(len(wb.sheetnames) - 1))
    wb.active = 1
    wb.save(path)
    try:
        conformite.controler(conformite.textes_xlsx(path), colonnes=[c[0] for c in cols], quoi=path.name)
    except conformite.LivraisonRefusee:
        path.unlink()
        raise
    return path


def livrer(config: ConfigConcurrents, con: sqlite3.Connection, *, le: date | None = None,
           client_id: int | None = None, commande_id: int | None = None, path: Path | None = None) -> tuple[Path, int]:
    """Export pour un client (``config.client`` obligatoire), inscrit au journal des livraisons, une ligne par
    alerte. Renvoie (classeur, id de la livraison)."""
    from . import DATA_DIR, obligations, tracabilite

    if not (config.client or "").strip():
        raise ValueError("une livraison a un destinataire : indiquer le client")
    obligations.exiger_page()
    le = le or date.today()
    r = lister(config, con, le=le)
    path = exporter(config, con, le=le, resultat=r, path=path)
    eid = tracabilite.enregistrer(
        con, "concurrents", destinataire=config.client, client_id=client_id, commande_id=commande_id,
        commande=config.commande or "",
        fichier=str(path.relative_to(DATA_DIR)) if path.is_relative_to(DATA_DIR) else str(path),
        lignes=[{"id_ligne": a["id_alerte"], "id_structure": f"labo:{a['siren']}", "siret": None, "telephone": None}
                for a in r.alertes])
    return path, eid
