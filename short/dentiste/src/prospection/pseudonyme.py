"""Pseudonymisation du numéro RPPS (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R1.8).

Le pseudonyme est le HMAC-SHA256 du numéro avec une **clé secrète** rangée hors de ``data/`` (par défaut
``~/.config/prospection/cle-pseudonyme``, ou le chemin de ``PROSPECTION_CLE_PSEUDONYME``), donc hors des sauvegardes
de ``data/``. Sans la clé, on ne retrouve pas le numéro ; avec elle, on peut seulement vérifier qu'un numéro connu
correspond à un pseudonyme. En local, le numéro reste en clair dans les traitements ; il est pseudonymisé dans tout ce
qui sort de la machine (jeu de production) et dans ce qui doit durer sans lui (liste d'opposition).

``sql(expr)`` calcule le même pseudonyme dans DuckDB (fonction ``sha256`` native, sans fonction Python : les UDF
DuckDB demandent numpy, absent), pour comparer une liste de pseudonymes aux numéros d'un périmètre.

Perdre la clé rend les pseudonymes déjà enregistrés inutilisables : la garder avec les autres secrets (gestionnaire
de mots de passe). La changer impose de repseudonymiser la liste d'opposition à partir des numéros reçus.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from functools import lru_cache
from pathlib import Path

DEFAUT = Path.home() / ".config" / "prospection" / "cle-pseudonyme"
LONGUEUR = 32                       # octets de clé


def chemin() -> Path:
    return Path(os.environ.get("PROSPECTION_CLE_PSEUDONYME") or DEFAUT)


@lru_cache(maxsize=4)
def _cle(path: Path) -> bytes:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(LONGUEUR) + "\n")
    cle = bytes.fromhex(path.read_text().strip())
    if len(cle) != LONGUEUR:
        raise ValueError(f"{path} : clé de {len(cle)} octets, {LONGUEUR} attendus")
    return cle


def cle() -> bytes:
    """La clé (créée au premier appel, droits 600)."""
    return _cle(chemin())


def de(rpps: str | None) -> str | None:
    """Pseudonyme (64 caractères hexadécimaux) d'un numéro RPPS ; None pour une valeur vide."""
    if not rpps or not str(rpps).strip():
        return None
    return hmac.new(cle(), str(rpps).strip().encode(), hashlib.sha256).hexdigest()


def sql(expr: str) -> str:
    """Expression DuckDB qui donne ``de(expr)`` (``expr`` : une expression VARCHAR, par exemple ``x`` ou
    ``trim(rpps)``) : HMAC-SHA256 écrit avec ``sha256`` et des blocs de clé précalculés."""
    k = cle().ljust(64, b"\0")
    interieur = bytes(b ^ 0x36 for b in k).hex()
    exterieur = bytes(b ^ 0x5C for b in k).hex()
    return f"sha256(unhex('{exterieur}') || unhex(sha256(unhex('{interieur}') || encode({expr}))))"
