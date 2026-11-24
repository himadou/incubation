"""Annuaire santé Ameli (CNAM) : archivage et lecture des fichiers ouverts (téléphones).

Jeu de données data.gouv.fr « Annuaire santé Ameli » (Licence Ouverte 2.0, publication
hebdomadaire, art. L1461-2 du code de la santé publique). Deux fichiers CSV (« ; », champs
entre guillemets, en-tête) :

- professionnels de santé (PS, ≈ 150 Mo) : seules les lignes ``type_ps_code = 5`` (dentistes)
  sont archivées, comme le sous-ensemble ``dentistes`` du RPPS ; le manifeste indique le filtre ;
- centres de santé (CDS, ≈ 3 Mo) : archivé complet (jointure sur le numéro FINESS).

Aucun numéro RPPS dans le fichier PS : la jointure avec le RPPS se fait par nom, code postal
et adresse (``enrich/ameli.py``). Chaque fichier est daté par sa propre publication amont.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Iterator

from .. import RAW_DIR
from ..archive import ArchivedFile, archive_url, open_archived
from ..datagouv import find_resource, list_resources

DATASET = "68e51e04c4258097a201a3cc"       # « Annuaire santé Ameli » (CNAM)
PS = "liste-ps.csv"
CDS = "liste-cds.csv"
# Nom d'archive -> préfixe du titre de la ressource data.gouv.fr
FILES = {
    PS: "Liste des professionnels de santé (PS)",
    CDS: "Liste des centres de santé (CDS)",
}
TYPE_PS_DENTISTE = "5"
SUBSET_PS = ("type_ps_code", TYPE_PS_DENTISTE)

# Colonnes utiles (noms exacts de l'en-tête CNAM) -> nom interne
PS_COLUMNS = {
    "ps_activite_nom": "nom",
    "ps_activite_prenom": "prenom",
    "ps_activite_raison_sociale": "raison_sociale",
    "type_ps_code": "type_ps_code",
    "specialite_libelle": "specialite",
    "coordonnees_num_tel": "telephone",
    "coordonnees_voie": "voie",
    "coordonnees_complement": "complement",
    "coordonnees_code_postal": "code_postal",
    "coordonnees_ville": "ville",
}
CDS_COLUMNS = {
    "etab_finess": "finess",
    "etab_raison_sociale": "raison_sociale",
    "specialite_libelle": "specialite",
    "coordonnees_num_tel": "telephone",
    "coordonnees_voie": "voie",
    "coordonnees_code_postal": "code_postal",
}


def _split(line: bytes) -> list[str]:
    return next(csv.reader(io.StringIO(line.decode("utf-8-sig")), delimiter=";"))


def filtered_lines(path: Path, column: str, value: str) -> Iterator[bytes]:
    """En-tête puis lignes dont ``column`` vaut ``value`` (une ligne = un enregistrement, mesuré le 23/11/2026)."""
    with path.open("rb") as f:
        header = f.readline()
        yield header
        idx = _split(header).index(column)
        needle = f'"{value}"'.encode()
        buf: list[bytes] = []
        size = 0
        for line in f:
            if needle not in line:          # filtre rapide avant le découpage CSV
                continue
            fields = _split(line)
            if len(fields) > idx and fields[idx].strip() == value:
                buf.append(line)
                size += len(line)
                if size >= 1 << 20:
                    yield b"".join(buf)
                    buf, size = [], 0
        if buf:
            yield b"".join(buf)


def archive(*, force: bool = False) -> list[ArchivedFile]:
    """Archive la dernière publication de chaque fichier, dans le dossier de sa date amont."""
    resources = list_resources(DATASET)
    done = []
    for name, prefix in FILES.items():
        res = find_resource(resources, prefix)
        transform = label = None
        if name == PS:
            column, value = SUBSET_PS
            transform = lambda p, c=column, v=value: filtered_lines(p, c, v)  # noqa: E731
            label = f"{column} = {value}"
        rec = archive_url(
            RAW_DIR / "ameli" / res.date, name, res.url,
            upstream_id=res.id, upstream_modified=res.last_modified, force=force, resumable=True,
            expected_size=res.filesize, expected_checksum=res.checksum,
            transform=transform, subset=label,
        )
        if rec:
            done.append(rec)
    return done


def snapshots(name: str = PS, root: Path | None = None) -> list[Path]:
    """Dossiers d'archive qui contiennent ``name``, du plus ancien au plus récent."""
    base = root or RAW_DIR / "ameli"
    return sorted(p for p in base.glob("????-??-??") if (p / f"{name}.gz").exists())


def read_header(path: Path) -> list[str]:
    with open_archived(path) as f:
        return next(csv.reader([f.readline().lstrip("﻿")], delimiter=";"))


def _load(con, name: str, columns: dict[str, str], table: str, snapshot: Path | None) -> tuple[str, str]:
    snap = snapshot or (snapshots(name) or [None])[-1]
    if snap is None:
        raise FileNotFoundError("Aucun fichier Ameli archivé : lancer `prospection archive --source ameli`")
    path = snap / f"{name}.gz"
    header = read_header(path)
    missing = [c for c in columns if c not in header]
    if missing:
        raise KeyError(f"Colonnes absentes de {name} (Ameli) : {missing}")
    select = ", ".join(f'"{src}" AS {dst}' for src, dst in columns.items())
    p = str(path).replace("'", "''")
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT {select} FROM read_csv('{p}', delim=';', header=true, quote='"', escape='"',
                                      all_varchar=true, strict_mode=false, null_padding=true)
    """)
    return table, snap.name


def load_ps(con, snapshot: Path | None = None, table: str = "ameli_ps") -> tuple[str, str]:
    """Dentistes de l'annuaire Ameli (table, date de publication). Colonnes choisies par nom d'en-tête."""
    tbl, day = _load(con, PS, PS_COLUMNS, table, snapshot)
    con.execute(f"DELETE FROM {tbl} WHERE coalesce(trim(type_ps_code), '') <> '{TYPE_PS_DENTISTE}'")
    return tbl, day


def load_cds(con, snapshot: Path | None = None, table: str = "ameli_cds") -> tuple[str, str]:
    """Centres de santé de l'annuaire Ameli (table, date de publication)."""
    return _load(con, CDS, CDS_COLUMNS, table, snapshot)
