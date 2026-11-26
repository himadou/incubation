"""Périmètre de l'extraction courante gardé en mémoire par l'API (≈ 3 s à charger), rechargé quand
une nouvelle extraction est archivée. Une connexion DuckDB n'est pas partagée entre threads : toute
utilisation passe par ``VERROU``."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from .. import DATA_DIR, store

VERROU = threading.Lock()
_CACHE: dict[str, Any] = {}


def perimetre():
    from ..ingest import rpps
    from ..perimetre import prepare

    from .. import historique

    snaps = rpps.snapshots()
    if not snaps:
        raise HTTPException(503, "Aucune extraction RPPS archivée")
    # l'historique est publié après l'archivage : les structures détachées arrivent avec lui
    cle = (snaps[-1].name, historique.version_pour(snaps[-1].name))
    if _CACHE.get("cle") != cle:
        _CACHE.clear()
        _CACHE["pr"], _CACHE["cle"] = prepare(), cle
    return _CACHE["pr"]


def vider() -> None:
    _CACHE.clear()


def oppositions(db_path: Path | None) -> Path:
    """La liste d'opposition de la base, exportée pour ``opposition.load`` (ajoutée à la liste commune)."""
    con = store.connect(db_path)
    try:
        return store.exporter_oppositions(con, DATA_DIR / "cache" / "opposition-base-api.csv")
    finally:
        con.close()
