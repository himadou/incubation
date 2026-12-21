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
    upstream_checksum: str | None = None  # « sha1:… » publié par data.gouv.fr pour le fichier brut
    controle_amont: str | None = None     # ok · discordant (2 téléchargements identiques) · absent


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
    upstream_checksum: str | None = None,
    controle_amont: str | None = None,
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
        upstream_checksum=upstream_checksum,
        controle_amont=controle_amont,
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
    expected_size: int | None = None, expected_checksum: dict | None = None,
    client: httpx.Client | None = None,
) -> ArchivedFile | None:
    """Télécharge ``url`` dans l'archive, sauf si cette version amont y est déjà.

    ``resumable`` : téléchargement brut dans un ``.download`` repris en cas de coupure (ou d'arrêt de
    la machine), puis compression (gros fichiers statiques) ; sinon flux direct (réponses d'API).
    Le ``.download`` est lié à sa source par ``.download.json`` : si l'amont a publié entre-temps,
    on repart de zéro au lieu de mélanger deux fichiers. Le fichier brut est comparé à la taille et à
    la somme publiées par data.gouv.fr (``expected_size``, ``expected_checksum``), voir ``_controler``.
    ``subset`` sans ``resumable`` : filtre déjà appliqué par l'API amont (``params``), noté au manifeste.
    ``transform`` (avec ``resumable``) : lit le fichier téléchargé et renvoie les octets à archiver
    (sous-ensemble décrit par ``subset`` dans le manifeste) ; la somme sha256 porte sur ces octets.
    """
    if not force and already_archived(folder, name, upstream_id, upstream_modified):
        return None
    if not resumable:
        return archive_stream(
            folder, name, http_chunks(url, params),
            source_url=str(httpx.URL(url, params=params)) if params else url,
            upstream_id=upstream_id, upstream_modified=upstream_modified, subset=subset,
        )
    folder.mkdir(parents=True, exist_ok=True)
    raw = folder / f"{name}.download"
    lien = folder / f"{name}.download.json"
    source = {"url": url, "upstream_modified": upstream_modified}
    etat = _lire_lien(lien)
    if etat.get("source") != source:
        if raw.exists():
            log.warning("%s : téléchargement partiel d'une autre publication (%s), on repart de zéro",
                        raw, etat.get("source", {}).get("upstream_modified", "?"))
        raw.unlink(missing_ok=True)
        etat = {"source": source}
        _ecrire_lien(lien, etat)
    download_resumable(url, raw, client=client)
    controle, somme = _controler(raw, lien, etat, expected_size, expected_checksum)
    rec = archive_stream(
        folder, name, (transform or _file_chunks)(raw),
        source_url=url, upstream_id=upstream_id, upstream_modified=upstream_modified,
        subset=subset if transform else None,
        upstream_checksum=somme, controle_amont=controle,
    )
    raw.unlink()
    lien.unlink(missing_ok=True)
    return rec


class TelechargementInvalide(ValueError):
    """Le fichier téléchargé ne correspond pas à ce que publie data.gouv.fr ; rien n'est archivé."""


def _lire_lien(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _ecrire_lien(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _controler(raw: Path, lien: Path, etat: dict, expected_size: int | None,
               expected_checksum: dict | None) -> tuple[str, str | None]:
    """Compare le fichier brut à la taille et à la somme publiées. Renvoie (contrôle, somme amont).

    Écart : le fichier est supprimé et l'erreur levée (la tâche échoue avec sa cause, nouvel essai
    plus tard). Si deux téléchargements complets donnent exactement le même fichier, c'est bien ce que
    sert data.gouv.fr et ce sont les métadonnées qui sont fausses : on l'archive avec
    ``controle_amont = "discordant"`` plutôt que de perdre la publication.
    """
    algo = (expected_checksum or {}).get("type")
    attendu = (expected_checksum or {}).get("value")
    if algo not in hashlib.algorithms_available:
        algo = attendu = None
    if expected_size is None and attendu is None:
        return "absent", None
    h = hashlib.new(algo or "sha256")
    with raw.open("rb") as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    obtenu = {"taille": raw.stat().st_size, "somme": h.hexdigest()}
    somme_amont = f"{algo}:{attendu}" if attendu else None
    ecarts = []
    if expected_size is not None and obtenu["taille"] != expected_size:
        ecarts.append(f"taille {obtenu['taille']} au lieu de {expected_size}")
    if attendu and obtenu["somme"] != attendu.lower():
        ecarts.append(f"{algo} {obtenu['somme']} au lieu de {attendu}")
    if not ecarts:
        return "ok", somme_amont
    if etat.get("echec") == obtenu:
        log.warning("%s : métadonnées data.gouv.fr discordantes (%s) mais deux téléchargements identiques : "
                    "fichier archivé", raw.name, " ; ".join(ecarts))
        return "discordant (2 téléchargements identiques)", somme_amont
    _ecrire_lien(lien, {**etat, "echec": obtenu})
    raw.unlink()
    raise TelechargementInvalide(f"{raw.name} : téléchargement corrompu ({' ; '.join(ecarts)}), rien n'est archivé")


def nettoyer_partiels(base: Path, garder: set[Path]) -> int:
    """Supprime les téléchargements partiels des autres dossiers de ``base`` (publication remplacée
    pendant un arrêt : ils ne seront jamais terminés). Renvoie les octets libérés."""
    libere = 0
    for p in base.glob("*/*.download*"):
        if p.parent not in garder:
            libere += p.stat().st_size
            p.unlink(missing_ok=True)
            log.info("Partiel abandonné supprimé : %s", p)
    return libere


def open_archived(path: Path):
    """Ouvre un fichier archivé (``.gz``) en texte UTF-8."""
    return gzip.open(path, "rt", encoding="utf-8", newline="")


def disk_free_gb(path: Path) -> float:
    path.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(path).free / 1e9
