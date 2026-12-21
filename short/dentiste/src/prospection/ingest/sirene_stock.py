"""Stock Sirene mensuel de l'Insee (data.gouv.fr, Licence Ouverte), archivé filtré au dentaire (v5.3, R1.2).

Deux fichiers Parquet amont (StockUniteLegale ≈ 0,7 Go, StockEtablissement ≈ 2,2 Go), téléchargés avec reprise
puis réduits avant archivage, dans le dossier de leur date amont ``data/raw/sirene-stock/<AAAA-MM-JJ>/`` :

- ``etablissements.parquet.gz`` : établissements (actifs ou fermés) d'activité 86.23Z / 86.23Y (NAF rév. 2 ou
  NAF 2025), plus tous ceux d'une SCM (catégorie juridique 6589), quelle que soit leur activité ;
- ``unites.parquet.gz`` : les unités légales de ces établissements ;
- ``liens.parquet.gz`` (R6.2) : les liens de succession (fichier ``StockEtablissementLiensSuccession``) dont le
  prédécesseur ou le successeur est un établissement archivé ci-dessus : transfert de siège, reprise d'un
  établissement par un autre (même SIREN ou non), avec la date du lien et la continuité économique.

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
LIENS = "Sirene : Fichier StockEtablissementLiensSuccession"
SUBSET_LIENS = "liens dont le prédécesseur ou le successeur est un établissement archivé (86.23Z / 86.23Y ou SCM)"


def _parquet(resources, prefix: str):
    """Version Parquet du fichier ``prefix`` exactement (« StockUniteLegale - … », pas « StockUniteLegaleHistorique »)."""
    return find_resource([r for r in resources if "parquet" in r.title.lower()
                          and r.title.lower().startswith(prefix.lower() + " - ")], prefix)


def _sql(p: Path) -> str:
    return "'" + str(p).replace("'", "''") + "'"


def archive(*, force: bool = False) -> list[ArchivedFile]:
    """Archive la dernière publication si elle ne l'est pas déjà (les deux fichiers ou aucun), puis ses liens de
    succession (R6.2)."""
    return _archive_stock(force=force) + archive_liens(force=force)


def _archive_stock(*, force: bool = False) -> list[ArchivedFile]:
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


def archive_liens(*, force: bool = False) -> list[ArchivedFile]:
    """Archive les liens de succession du mois (≈ 120 Mo à télécharger) filtrés aux établissements du stock archivé
    de la même date ; rien sans ce stock."""
    res = _parquet(list_resources(DATASET), LIENS)
    folder = RAW_DIR / "sirene-stock" / res.date
    if not (folder / "etablissements.parquet.gz").exists():
        log.warning("Sirene : pas de stock d'établissements du %s, liens de succession non archivés", res.date)
        return []
    if not force and already_archived(folder, "liens.parquet", res.id, res.last_modified):
        return []
    raw, lien = folder / "liens.parquet.download", folder / "liens.parquet.download.json"
    etat = _lire_lien(lien)
    source = {"url": res.url, "upstream_modified": res.last_modified}
    if etat.get("source") != source:
        raw.unlink(missing_ok=True)
        etat = {"source": source}
        _ecrire_lien(lien, etat)
    download_resumable(res.url, raw)
    controle, somme = _controler(raw, lien, etat, res.filesize, res.checksum)
    etabs = fichiers(folder)["etablissements"]
    tmp = folder / ".liens.filtre.parquet"
    con = duckdb.connect()
    con.execute(f"""COPY (SELECT l.* FROM read_parquet({_sql(raw)}) l
        WHERE l.siretEtablissementPredecesseur IN (SELECT siret FROM read_parquet({_sql(etabs)}))
           OR l.siretEtablissementSuccesseur IN (SELECT siret FROM read_parquet({_sql(etabs)})))
        TO {_sql(tmp)} (FORMAT parquet, COMPRESSION zstd)""")
    con.close()
    rec = archive_stream(folder, "liens.parquet", _file_chunks(tmp), source_url=res.url, upstream_id=res.id,
                         upstream_modified=res.last_modified, subset=SUBSET_LIENS, upstream_checksum=somme,
                         controle_amont=controle)
    for x in (tmp, raw, lien):
        x.unlink(missing_ok=True)
    return [rec]


def liens(sirets=None, snapshot: Path | None = None) -> list[dict]:
    """Liens de succession du dernier stock archivé qui en a (tous, ou ceux qui touchent ``sirets``) :
    {predecesseur, successeur, date, transfert_siege, continuite_economique}."""
    snaps = [p for p in snapshots() if (p / "liens.parquet.gz").exists()] if snapshot is None else [snapshot]
    if not snaps:
        return []
    snap = snaps[-1]
    dest = DATA_DIR / "cache" / "sirene-stock" / snap.name / "liens.parquet"
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(snap / "liens.parquet.gz", "rb") as src, open(dest.with_suffix(".tmp"), "wb") as dst:
            shutil.copyfileobj(src, dst)
        dest.with_suffix(".tmp").replace(dest)
    con = duckdb.connect()
    try:
        rows = con.execute(f"""SELECT siretEtablissementPredecesseur, siretEtablissementSuccesseur,
                                      dateLienSuccession, transfertSiege, continuiteEconomique
                               FROM read_parquet({_sql(dest)})""").fetchall()
    finally:
        con.close()
    voulus = set(sirets) if sirets is not None else None
    return [{"predecesseur": a, "successeur": b, "date": str(d) if d else None, "transfert_siege": bool(t),
             "continuite_economique": bool(c)} for a, b, d, t, c in rows
            if voulus is None or a in voulus or b in voulus]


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
