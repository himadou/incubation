"""Contrôle des e-mails : syntaxe, exclusion MSSanté, enregistrement MX du domaine.

L'ANS signale quelques adresses mal formatées. Le contrôle MX dit seulement que le domaine
peut recevoir du courrier, pas que la boîte existe. Les adresses MSSanté (messagerie de santé)
sont exclues du produit (§3.3). Cache par domaine dans ``data/cache/mx.json``.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

import duckdb

from .. import DATA_DIR

log = logging.getLogger(__name__)

CACHE = DATA_DIR / "cache" / "mx.json"
SYNTAX = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@([A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,}$")
MSSANTE = re.compile(r"(^|\.)mssante\.fr$", re.IGNORECASE)


def syntax_ok(value: str) -> bool:
    return bool(SYNTAX.match(value.strip()))


def domain(value: str) -> str:
    return value.strip().rsplit("@", 1)[-1].lower()


def _load_cache(path: Path) -> dict[str, bool | None]:
    return json.loads(path.read_text()) if path.exists() else {}


def mx_lookup(domains: set[str], *, network: bool = True, cache_path: Path | None = None,
              resolver=None) -> dict[str, bool | None]:
    """Domaine -> True (MX présent), False (domaine sans MX ou inexistant), None (non vérifié)."""
    cache_path = cache_path or CACHE
    cache = _load_cache(cache_path)
    todo = sorted(d for d in domains if d not in cache)
    if todo and network:
        import dns.exception
        import dns.resolver

        res = resolver or dns.resolver.Resolver()
        res.lifetime = 5.0
        for d in todo:
            try:
                cache[d] = len(res.resolve(d, "MX")) > 0
            except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                cache[d] = False
            except (dns.exception.DNSException, OSError) as exc:
                log.warning("MX %s : %s", d, exc.__class__.__name__)  # non mis en cache : réessayé
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return {d: cache.get(d) for d in domains}


def check_table(con: duckdb.DuckDBPyConnection, values_sql: str, *, network: bool = True,
                table: str = "email_check", resolver=None) -> str:
    """Table (valeur, syntaxe_ok, mssante, domaine, mx_ok, valide)."""
    values = sorted({r[0].strip() for r in con.sql(values_sql).fetchall() if r[0] and r[0].strip()})
    good = [v for v in values if syntax_ok(v)]
    mx = mx_lookup({domain(v) for v in good if not MSSANTE.search(domain(v))}, network=network, resolver=resolver)
    rows = []
    for v in values:
        ok = syntax_ok(v)
        d = domain(v) if ok else None
        ms = bool(d and MSSANTE.search(d))
        mx_ok = mx.get(d) if ok and not ms else None
        rows.append((v, ok, ms, d, mx_ok, ok and not ms and mx_ok is not False))
    con.execute(f"""CREATE OR REPLACE TABLE {table} (valeur VARCHAR, syntaxe_ok BOOLEAN, mssante BOOLEAN,
                    domaine VARCHAR, mx_ok BOOLEAN, valide BOOLEAN)""")
    if rows:
        con.executemany(f"INSERT INTO {table} VALUES (?, ?, ?, ?, ?, ?)", rows)
    return table
