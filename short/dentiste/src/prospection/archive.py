"""Archivage immuable des extractions brutes.

Chaque extraction est stockée compressée dans ``data/raw/<source>/<AAAA-MM-JJ>/``,
où la date est celle de publication amont (pas celle du téléchargement), avec un
``manifest.json`` qui décrit chaque fichier. L'historique sert aux comparaisons
mensuelles : on ne réécrit jamais un fichier déjà archivé.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import logging
import shutil
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator

import httpx

log = logging.getLogger(__name__)

CHUNK = 1 << 20
TIMEOUT = httpx.Timeout(30.0, read=60.0)
USER_AGENT = "prospection-archiver/0.1"


@dataclass
class ArchivedFile:
    name: str
    source_url: str
    upstream_id: str
    upstream_modified: str
    sha256: str
    bytes: int
    downloaded_at: str
    subset: str | None = None  # filtre appliqué avant archivage (None = fichier amont complet)


def manifest_path(folder: Path) -> Path:
    return folder / "manifest.json"


def read_manifest(folder: Path) -> dict[str, dict]:
    path = manifest_path(folder)
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def write_manifest(folder: Path, manifest: dict[str, dict]) -> None:
    tmp = manifest_path(folder).with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True))
    tmp.replace(manifest_path(folder))


def already_archived(folder: Path, name: str, upstream_id: str, upstream_modified: str) -> bool:
    entry = read_manifest(folder).get(name)
    return bool(
        entry
        and entry["upstream_id"] == upstream_id
        and entry["upstream_modified"] == upstream_modified
        and (folder / f"{name}.gz").exists()
    )


def _store_chunks(chunks: Iterator[bytes], dest: Path) -> tuple[str, int]:
    """Écrit les octets compressés dans ``dest`` (atomique) ; renvoie sha256 et taille non compressés."""
    digest = hashlib.sha256()
    size = 0
    tmp = dest.with_suffix(dest.suffix + ".part")
    with gzip.open(tmp, "wb", compresslevel=6) as out:
        for chunk in chunks:
            digest.update(chunk)
            size += len(chunk)
            out.write(chunk)
    tmp.replace(dest)
    return digest.hexdigest(), size


def archive_stream(
    folder: Path,
    name: str,
    chunks: Iterator[bytes],
    *,
    source_url: str,
    upstream_id: str,
    upstream_modified: str,
    subset: str | None = None,
) -> ArchivedFile:
    folder.mkdir(parents=True, exist_ok=True)
    sha, size = _store_chunks(chunks, folder / f"{name}.gz")
    record = ArchivedFile(
        name=name,
        source_url=source_url,
        upstream_id=upstream_id,
        upstream_modified=upstream_modified,
        sha256=sha,
        bytes=size,
        downloaded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        subset=subset,
    )
    manifest = read_manifest(folder)
    manifest[name] = asdict(record)
    write_manifest(folder, manifest)
    return record


def http_chunks(url: str, params: dict | None = None) -> Iterator[bytes]:
    with httpx.stream(
        "GET", url, params=params, timeout=TIMEOUT, follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    ) as resp:
        resp.raise_for_status()
        yield from resp.iter_bytes(CHUNK)


def download_resumable(
    url: str, dest: Path, *, retries: int = 8, client: httpx.Client | None = None, backoff: float = 5.0,
) -> None:
    """Télécharge ``url`` dans ``dest`` en reprenant (en-tête Range) après coupure ou blocage.

    static.data.gouv.fr est lent (≈ 1,5 Mo/s) et coupe parfois les longs transferts.
    """
    attempt = 0
    while True:
        done = dest.stat().st_size if dest.exists() else 0
        headers = {"User-Agent": USER_AGENT}
        if done:
            headers["Range"] = f"bytes={done}-"
        try:
            with (client or httpx).stream(
                "GET", url, headers=headers, timeout=TIMEOUT, follow_redirects=True,
            ) as resp:
                if resp.status_code == 416:  # déjà complet
                    return
                resp.raise_for_status()
                if done and resp.status_code != 206:
                    done = 0  # le serveur ignore Range : on repart de zéro
                with dest.open("ab" if done else "wb") as out:
                    for chunk in resp.iter_bytes(CHUNK):
                        out.write(chunk)
                expected = resp.headers.get("content-length")
                if expected is None or dest.stat().st_size >= done + int(expected):
                    return
                raise httpx.ReadError("transfert incomplet")
        except (httpx.TransportError, httpx.RemoteProtocolError) as exc:
            attempt += 1
            if attempt > retries:
                raise
            log.warning("%s : %s, reprise à %.0f Mo (essai %d/%d)",
                        dest.name, exc.__class__.__name__, dest.stat().st_size / 1e6 if dest.exists() else 0,
                        attempt, retries)
            time.sleep(min(60.0, backoff * attempt))


def _file_chunks(path: Path) -> Iterator[bytes]:
    with path.open("rb") as f:
        while chunk := f.read(CHUNK):
            yield chunk


def archive_url(
    folder: Path, name: str, url: str, *, upstream_id: str, upstream_modified: str,
    params: dict | None = None, force: bool = False, resumable: bool = False,
    transform: Callable[[Path], Iterator[bytes]] | None = None, subset: str | None = None,
) -> ArchivedFile | None:
    """Télécharge ``url`` dans l'archive, sauf si cette version amont y est déjà.

    ``resumable`` : téléchargement brut dans un ``.download`` repris en cas de coupure,
    puis compression (gros fichiers statiques) ; sinon flux direct (réponses d'API).
    ``transform`` (avec ``resumable``) : lit le fichier téléchargé et renvoie les octets à archiver
    (sous-ensemble décrit par ``subset`` dans le manifeste) ; la somme sha256 porte sur ces octets.
    """
    if not force and already_archived(folder, name, upstream_id, upstream_modified):
        return None
    if not resumable:
        return archive_stream(
            folder, name, http_chunks(url, params),
            source_url=url, upstream_id=upstream_id, upstream_modified=upstream_modified,
        )
    folder.mkdir(parents=True, exist_ok=True)
    raw = folder / f"{name}.download"
    download_resumable(url, raw)
    rec = archive_stream(
        folder, name, (transform or _file_chunks)(raw),
        source_url=url, upstream_id=upstream_id, upstream_modified=upstream_modified,
        subset=subset if transform else None,
    )
    raw.unlink()
    return rec


def open_archived(path: Path):
    """Ouvre un fichier archivé (``.gz``) en texte UTF-8."""
    return gzip.open(path, "rt", encoding="utf-8", newline="")


def disk_free_gb(path: Path) -> float:
    path.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(path).free / 1e9
