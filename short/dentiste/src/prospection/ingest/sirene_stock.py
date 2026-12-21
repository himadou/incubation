"""Stock Sirene mensuel de l'Insee (data.gouv.fr, Licence Ouverte), archivé filtré au dentaire (v5.3, R1.2).

Deux fichiers Parquet amont (StockUniteLegale ≈ 0,7 Go, StockEtablissement ≈ 2,2 Go), téléchargés avec reprise
puis réduits avant archivage, dans le dossier de leur date amont ``data/raw/sirene-stock/<AAAA-MM-JJ>/`` :

- ``etablissements.parquet.gz`` : établissements (actifs ou fermés) d'activité 86.23Z / 86.23Y (NAF rév. 2 ou
  NAF 2025), plus tous ceux d'une SCM (catégorie juridique 6589), quelle que soit leur activité ;
- ``unites.parquet.gz`` : les unités légales de ces établissements.

Toutes les colonnes sont gardées. Le stock ne porte pas l'opposition à la diffusion commerciale ; il porte la
**diffusion partielle** (``statutDiffusion… = 'P'``), utilisée par ``diffusion.py`` (R1.3) et ``rattachement.py``.
La lecture passe par une copie décompressée dans ``data/cache/sirene-stock/<date>/``.
"""

from __future__ import annotations

import gzip
import logging
import shutil
from functools import lru_cache
from pathlib import Path

import duckdb

from .. import DATA_DIR, RAW_DIR
from ..archive import (ArchivedFile, _controler, _ecrire_lien, _file_chunks, _lire_lien, already_archived,
                       archive_stream, download_resumable)
from ..datagouv import find_resource, list_resources

log = logging.getLogger(__name__)

DATASET = "5b7ffc618b4c4169d30727e0"
FICHIERS = {"unites": "Sirene : Fichier StockUniteLegale", "etablissements": "Sirene : Fichier StockEtablissement"}
NAF = ("86.23Z", "86.23Y")
SCM = "6589"
SUBSET = {"etablissements": "activité 86.23Z / 86.23Y (NAF ou NAF 2025), ou établissement d'une SCM (6589)",
          "unites": "unités légales des établissements archivés"}
MOTIF_PARTIELLE = "diffusion partielle (Sirene)"


def _parquet(resources, prefix: str):
    """Version Parquet du fichier ``prefix`` exactement (« StockUniteLegale - … », pas « StockUniteLegaleHistorique »)."""
    return find_resource([r for r in resources if "parquet" in r.title.lower()
                          and r.title.lower().startswith(prefix.lower() + " - ")], prefix)


def _sql(p: Path) -> str:
    return "'" + str(p).replace("'", "''") + "'"


def archive(*, force: bool = False) -> list[ArchivedFile]:
    """Archive la dernière publication si elle ne l'est pas déjà (les deux fichiers ou aucun)."""
    resources = list_resources(DATASET)
    res = {nom: _parquet(resources, prefix) for nom, prefix in FICHIERS.items()}
    folder = RAW_DIR / "sirene-stock" / res["etablissements"].date
    noms = {nom: f"{nom}.parquet" for nom in res}
    if not force and all(already_archived(folder, noms[n], r.id, r.last_modified) for n, r in res.items()):
        return []
    folder.mkdir(parents=True, exist_ok=True)
    bruts = {}
    for nom, r in res.items():
        raw, lien = folder / f"{noms[nom]}.download", folder / f"{noms[nom]}.download.json"
        source = {"url": r.url, "upstream_modified": r.last_modified}
        etat = _lire_lien(lien)
        if etat.get("source") != source:
            raw.unlink(missing_ok=True)
            etat = {"source": source}
            _ecrire_lien(lien, etat)
        if not etat.get("controle"):
            log.info("Sirene : téléchargement de %s (%.0f Mo)", r.title, (r.filesize or 0) / 1e6)
            download_resumable(r.url, raw)
            controle, somme = _controler(raw, lien, etat, r.filesize, r.checksum)
            etat = {**etat, "controle": controle, "somme": somme}
            _ecrire_lien(lien, etat)
        bruts[nom] = (raw, lien, etat)

    tmp = {nom: folder / f".{nom}.filtre.parquet" for nom in res}
    con = duckdb.connect()
    e, u = _sql(bruts["etablissements"][0]), _sql(bruts["unites"][0])
    naf = ", ".join(f"'{x}'" for x in NAF)
    con.execute(f"""CREATE TEMP TABLE garder AS
        SELECT DISTINCT siren FROM read_parquet({e})
        WHERE activitePrincipaleEtablissement IN ({naf}) OR activitePrincipaleNAF25Etablissement IN ({naf})
        UNION SELECT siren FROM read_parquet({u}) WHERE categorieJuridiqueUniteLegale::VARCHAR = '{SCM}'""")
    con.execute(f"""COPY (SELECT * FROM read_parquet({e}) e
        WHERE activitePrincipaleEtablissement IN ({naf}) OR activitePrincipaleNAF25Etablissement IN ({naf})
           OR siren IN (SELECT siren FROM read_parquet({u}) WHERE categorieJuridiqueUniteLegale::VARCHAR = '{SCM}'))
        TO {_sql(tmp['etablissements'])} (FORMAT parquet, COMPRESSION zstd)""")
    con.execute(f"""COPY (SELECT * FROM read_parquet({u}) WHERE siren IN (SELECT siren FROM garder))
        TO {_sql(tmp['unites'])} (FORMAT parquet, COMPRESSION zstd)""")
    con.close()

    done = []
    for nom, r in res.items():
        raw, lien, etat = bruts[nom]
        done.append(archive_stream(
            folder, noms[nom], _file_chunks(tmp[nom]), source_url=r.url, upstream_id=r.id,
            upstream_modified=r.last_modified, subset=SUBSET[nom], upstream_checksum=etat.get("somme"),
            controle_amont=etat.get("controle")))
    for nom in res:
        tmp[nom].unlink(missing_ok=True)
        bruts[nom][0].unlink(missing_ok=True)
        bruts[nom][1].unlink(missing_ok=True)
    return done


def snapshots(root: Path | None = None) -> list[Path]:
    base = root or RAW_DIR / "sirene-stock"
    return sorted(p for p in base.glob("????-??-??")
                  if (p / "etablissements.parquet.gz").exists() and (p / "unites.parquet.gz").exists())


def fichiers(snapshot: Path | None = None) -> dict[str, Path] | None:
    """{unites, etablissements} : chemins Parquet décompressés du dernier stock archivé (None s'il n'y en a pas)."""
    snap = snapshot or (snapshots() or [None])[-1]
    if snap is None:
        return None
    out = {}
    for nom in FICHIERS:
        dest = DATA_DIR / "cache" / "sirene-stock" / snap.name / f"{nom}.parquet"
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(snap / f"{nom}.parquet.gz", "rb") as src, open(dest.with_suffix(".tmp"), "wb") as dst:
                shutil.copyfileobj(src, dst)
            dest.with_suffix(".tmp").replace(dest)
        out[nom] = dest
    return out


def date_stock(snapshot: Path | None = None) -> str | None:
    snap = snapshot or (snapshots() or [None])[-1]
    return snap.name if snap else None


@lru_cache(maxsize=2)
def _diffusion(cle: str) -> tuple[dict[str, str | None], dict[str, str | None]]:
    f = fichiers()
    if not f:
        return {}, {}
    con = duckdb.connect()
    unites = {s: (MOTIF_PARTIELLE if p == "P" else None) for s, p in con.execute(
        f"SELECT siren, statutDiffusionUniteLegale FROM read_parquet({_sql(f['unites'])})").fetchall()}
    etabs = {s: (MOTIF_PARTIELLE if p == "P" else None) for s, p in con.execute(
        f"SELECT siret, statutDiffusionEtablissement FROM read_parquet({_sql(f['etablissements'])})").fetchall()}
    con.close()
    return unites, etabs


def diffusion() -> tuple[dict[str, str | None], dict[str, str | None]]:
    """({siren : motif ou None}, {siret : motif ou None}) du dernier stock archivé ; vides sans stock."""
    return _diffusion(f"{DATA_DIR}:{date_stock()}")
