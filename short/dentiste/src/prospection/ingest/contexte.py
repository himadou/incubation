"""Sources de contexte du rapport de zone (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R5) : archivage et lecture.

Trois sources publiques, agrégées (aucune personne n'y figure), archivées comme les autres par ``archive.py``
(dossier daté par la publication amont, ``manifest.json``) :

- **zonage des chirurgiens-dentistes** par commune, arrêtés des ARS (Atlasanté / DataSanté, jeu data.gouv.fr
  « Zonages des professionnels de santé libéraux », Licence Ouverte 2.0, mis à jour au fil des arrêtés) : fichier
  ``t-zonages-com.csv`` complet ;
- **CNAM, professionnels de santé libéraux** (data.ameli.fr, **licence ODbL** : attribution obligatoire, partage à
  l'identique d'une base dérivée ; attribution donnée dans le rapport, non validé juridiquement, D17) : effectifs et
  densités (lignes « tout sexe » des chirurgiens-dentistes) et honoraires (chirurgiens-dentistes), par département ;
- **DREES, démographie des professionnels de santé** (classeur « Chirurgiens-dentistes RPPS », Licence Ouverte 2.0,
  publication annuelle) : effectifs au 1er janvier par département, âge et mode d'exercice.

Lecture : seulement des comptes par département ou des niveaux de zonage par commune ; les comptes du rapport passent
ensuite par ``agregats`` (seuil de la CNAM, 5, pour ses propres chiffres).
"""

from __future__ import annotations

import csv
import gzip
import io
from functools import lru_cache
from pathlib import Path

import httpx

from .. import RAW_DIR
from ..archive import USER_AGENT, ArchivedFile, archive_url, open_archived
from ..datagouv import find_resource, lien_stable, list_resources

ZONAGE_DATASET = "69bd265e2545e17d2d65fd37"     # « Zonages des professionnels de santé libéraux » (Atlasanté)
ZONAGE = "zonages-communes.csv"
ZONAGE_RESSOURCE = "t-zonages-com"
DREES_DATASET = "6888814b4e3edfaa4b226531"      # « La démographie des professionnels de santé depuis 2012 »
DREES = "drees-chirurgiens-dentistes.xlsx"
DREES_RESSOURCE = "Chirurgiens-dentistes RPPS"
CNAM_API = "https://data.ameli.fr/api/explore/v2.1/catalog/datasets/{jeu}"
# nom d'archive -> (jeu data.ameli.fr, filtre de l'export, description du sous-ensemble pour le manifeste)
CNAM = {
    "cnam-effectifs.csv": ("demographie-effectifs-et-les-densites",
                           'search(profession_sante, "dentistes") AND libelle_sexe = "tout sexe"',
                           "chirurgiens-dentistes, tout sexe"),
    "cnam-honoraires.csv": ("honoraires", 'search(profession_sante, "dentistes")', "chirurgiens-dentistes"),
}
SOURCES = {
    "zonage": "Zonage des chirurgiens-dentistes, arrêtés des ARS (Atlasanté, Licence Ouverte 2.0)",
    "cnam": "Assurance Maladie, professionnels de santé libéraux (data.ameli.fr, licence ODbL)",
    "drees": "DREES, démographie des professionnels de santé, chirurgiens-dentistes (Licence Ouverte 2.0)",
}

NIVEAUX_ZONAGE = {
    "1_Tres_sous_dotee": "Très sous-dotée", "2_Sous_dotee": "Sous-dotée", "3_intermediaire": "Intermédiaire",
    "4_Tres_dotee": "Très dotée", "5b_Non_prioritaire": "Non prioritaire", "NC": "Non classée",
}
ENSEMBLE_CD = "Ensemble des chirurgiens-dentistes"
ODF_CD = "Chirurgiens-dentistes spécialistes d'orthopédie dento-faciale (ODF)"


# --- archivage ---------------------------------------------------------------------------------------------------

def _archive_datagouv(dataset: str, prefixe: str, dossier: str, nom: str, force: bool) -> ArchivedFile | None:
    res = find_resource(list_resources(dataset), prefixe)
    # l'URL publiée de certaines ressources mène à une page 404 : le lien stable de data.gouv.fr redirige toujours
    return archive_url(RAW_DIR / dossier / res.date, nom, lien_stable(res.id), upstream_id=res.id,
                       upstream_modified=res.last_modified, force=force, resumable=True,
                       expected_size=res.filesize, expected_checksum=res.checksum)


def _modifie_cnam(jeu: str) -> str:
    r = httpx.get(CNAM_API.format(jeu=jeu), timeout=30, follow_redirects=True, headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    m = r.json()["metas"]["default"]
    return m.get("data_processed") or m["modified"]


def archive(*, force: bool = False) -> list[ArchivedFile]:
    """Archive la dernière publication de chaque source (déjà archivée : rien n'est téléchargé)."""
    done = [
        _archive_datagouv(ZONAGE_DATASET, ZONAGE_RESSOURCE, "zonage", ZONAGE, force),
        _archive_datagouv(DREES_DATASET, DREES_RESSOURCE, "drees", DREES, force),
    ]
    for nom, (jeu, filtre, sous_ensemble) in CNAM.items():
        modifie = _modifie_cnam(jeu)
        done.append(archive_url(RAW_DIR / "cnam" / modifie[:10], nom, CNAM_API.format(jeu=jeu) + "/exports/csv",
                                params={"where": filtre, "delimiter": ";"}, upstream_id=jeu,
                                upstream_modified=modifie, force=force, subset=sous_ensemble))
    return [r for r in done if r]


# --- lecture -----------------------------------------------------------------------------------------------------

def dernier(source: str, nom: str, root: Path | None = None) -> Path | None:
    """Fichier archivé le plus récent de ``source`` (``data/raw/<source>/<date>/<nom>.gz``), ou None."""
    base = root or RAW_DIR / source
    dossiers = sorted(p for p in base.glob("????-??-??") if (p / f"{nom}.gz").exists())
    return dossiers[-1] / f"{nom}.gz" if dossiers else None


def publication(path: Path | None) -> str | None:
    return path.parent.name if path else None


def _nombre(v) -> float | None:
    if v is None:
        return None
    s = str(v).strip().replace("\u202f", "").replace("\xa0", "").replace(" ", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None                                  # « NS », « NC », vide


@lru_cache(maxsize=2)
def _zonage(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with open_archived(Path(path)) as f:
        for r in csv.DictReader(f):
            out[r["com_code"]] = {"code": r["com_code"], "nom": r["com_lib"], "niveau_type": r["niveau"],
                                  "niveau": NIVEAUX_ZONAGE.get(r["zdent_niveau"], r["zdent_niveau"] or "Non classée"),
                                  "date_arrete": r["zdent_date_arrete"] or None,
                                  "population": int(_nombre(r["pop"]) or 0)}
    return out


def zonage(path: Path | None = None) -> dict[str, dict]:
    """Code commune (ou arrondissement) -> {nom, niveau, date_arrete, population} ; vide sans archive."""
    p = path or dernier("zonage", ZONAGE)
    return _zonage(str(p)) if p else {}


def zonage_communes(codes: set[str], path: Path | None = None) -> list[dict]:
    """Niveau de zonage de chaque commune ; Paris, Lyon et Marseille (non classées) par arrondissement."""
    z = zonage(path)
    out = []
    for c in sorted(codes):
        e = z.get(c)
        if e is None:
            continue
        arrondissements = [v for k, v in z.items() if v["niveau_type"] == "ARM" and _arrondissement_de(k) == c]
        out.extend(arrondissements if e["niveau"] == "Non classée" and arrondissements else [e])
    return out


PLM = {"75056": ("751", 1, 20), "69123": ("6938", 1, 9), "13055": ("132", 1, 16)}


def _arrondissement_de(code: str) -> str | None:
    for commune, (prefixe, _, _) in PLM.items():
        if code.startswith(prefixe) and code != commune:
            return commune
    return None


def _code_departement(v: str) -> str:
    """« 021 -Côte-d Or » -> « 21 », « 02A -Corse-du-Sud » -> « 2A », « 971 -Guadeloupe » -> « 971 »."""
    code = str(v).split("-", 1)[0].strip()
    return code[1:] if len(code) == 3 and code.startswith("0") else code


@lru_cache(maxsize=2)
def _drees(path: str) -> dict:
    import openpyxl

    with gzip.open(path, "rb") as f:
        wb = openpyxl.load_workbook(io.BytesIO(f.read()), read_only=True)
    out: dict[str, dict] = {}
    try:
        it = wb["Effectifs"].iter_rows(values_only=True)
        entete = list(next(it))
        annees = [(k, int(h.rsplit("_", 1)[1])) for k, h in enumerate(entete) if str(h).startswith("effectif_")]
        i = {h: k for k, h in enumerate(entete)}
        for r in it:
            if r[i["secteur_activite"]] != "00-Ensemble" or r[i["sexe"]] != "0-Ensemble":
                continue
            if str(r[i["departement"]]).startswith("000"):       # total de la France ou d'un territoire
                if r[i["territoire"]] != "0-France entière" or r[i["region"]] != "00-Ensemble":
                    continue
                dep = "France"
            else:
                dep = _code_departement(r[i["departement"]])
            exercice, age = r[i["exercice"]], r[i["tranche_age"]]
            d = out.setdefault(dep, {"effectifs": {}, "liberaux": {}, "60_et_plus": {}})
            for k, a in annees:
                n = int(r[k] or 0)
                if exercice == "0-Ensemble" and age == "00-Ensemble":
                    d["effectifs"][a] = n
                elif exercice == "1-Libéral" and age == "00-Ensemble":
                    d["liberaux"][a] = n
                elif exercice == "0-Ensemble" and age[:2] in ("09", "10"):
                    d["60_et_plus"][a] = d["60_et_plus"].get(a, 0) + n
    finally:
        wb.close()
    return out


def drees(path: Path | None = None) -> dict[str, dict]:
    """Département (« 21 », « 2A », « 971 », et « France ») -> {effectifs, liberaux, 60_et_plus} par année."""
    p = path or dernier("drees", DREES)
    return _drees(str(p)) if p else {}


@lru_cache(maxsize=2)
def _cnam(effectifs: str | None, honoraires: str | None) -> dict:
    out: dict[str, dict] = {}

    def lignes(path: str | None):
        if not path:
            return
        with open_archived(Path(path)) as f:
            yield from csv.DictReader((ligne.lstrip("\ufeff") for ligne in f), delimiter=";")

    def dep_de(r: dict) -> str | None:
        if r["departement"] != "999":
            return r["departement"]
        return "France" if r["region"] == "99" else None       # 999 d'une région : total régional, non lu

    def entree(dep: str) -> dict:
        return out.setdefault(dep, {"effectifs": {}, "densite": {}, "odf": {}, "honoraires_moyens": {},
                                    "depassements_moyens": {}})

    for r in lignes(effectifs):
        if (r["classe_age"] != "tout_age" or r["libelle_sexe"] != "tout sexe"
                or r["profession_sante"] not in (ENSEMBLE_CD, ODF_CD) or not (dep := dep_de(r))):
            continue
        cle, a = ("effectifs" if r["profession_sante"] == ENSEMBLE_CD else "odf"), int(r["annee"])
        entree(dep)[cle][a] = int(_nombre(r["effectif"]) or 0)
        if cle == "effectifs":
            entree(dep)["densite"][a] = _nombre(r["densite"])
    for r in lignes(honoraires):
        if r["profession_sante"] != ENSEMBLE_CD or not (dep := dep_de(r)):
            continue
        a = int(r["annee"])
        entree(dep)["honoraires_moyens"][a] = _nombre(r["hono_sans_depassement_moyens"])
        entree(dep)["depassements_moyens"][a] = _nombre(r["depassements_moyens"])
    return out


def cnam(effectifs: Path | None = None, honoraires: Path | None = None) -> dict[str, dict]:
    """Département (et « France ») -> par année : effectifs et densité (pour 100 000 habitants) des
    chirurgiens-dentistes libéraux, effectifs ODF, honoraires moyens sans dépassement et dépassements moyens
    (€ par praticien ; les dépassements portent surtout sur la prothèse)."""
    e = effectifs or dernier("cnam", "cnam-effectifs.csv")
    h = honoraires or dernier("cnam", "cnam-honoraires.csv")
    return _cnam(str(e) if e else None, str(h) if h else None)


def publications() -> dict[str, str | None]:
    """Date de publication amont de chaque source archivée (None : pas encore archivée)."""
    return {"zonage": publication(dernier("zonage", ZONAGE)), "drees": publication(dernier("drees", DREES)),
            "cnam": publication(dernier("cnam", "cnam-effectifs.csv"))}
