"""Normalisation des téléphones au format E.164 (libphonenumber).

Le RPPS mélange les formats (« 03 80 … », « +33 0380… », « 03.80… »). Un numéro est gardé
seulement s'il est **valide** pour la France métropolitaine ou un DROM ; sinon il n'est pas livré.
La validité est syntaxique : elle ne dit pas que le numéro répond.
"""

from __future__ import annotations

import re

import duckdb
import phonenumbers
from phonenumbers import NumberParseException, PhoneNumberFormat, PhoneNumberType

# France puis DROM et collectivités : un 0590… n'est valide qu'avec la région GP, etc.
REGIONS = ("FR", "GP", "MQ", "GF", "RE", "YT", "PM", "BL", "MF")
TYPES = {PhoneNumberType.FIXED_LINE: "fixe", PhoneNumberType.MOBILE: "mobile",
         PhoneNumberType.FIXED_LINE_OR_MOBILE: "fixe ou mobile", PhoneNumberType.VOIP: "voip",
         PhoneNumberType.SHARED_COST: "numéro spécial", PhoneNumberType.TOLL_FREE: "numéro vert"}


def _clean(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if raw.strip().startswith("+") or digits.startswith("00"):
        digits = digits[2:] if digits.startswith("00") else digits
        # « +33 0380… » : le 0 national ne doit pas suivre l'indicatif
        m = re.match(r"^(33|590|596|594|262|269|508)0(\d{9})$", digits)
        if m:
            digits = m.group(1) + m.group(2)
        return "+" + digits
    return digits


def normalise(raw: str | None) -> tuple[str | None, bool, str | None]:
    """(numéro E.164 ou None, valide, type)."""
    if not raw or not raw.strip():
        return None, False, None
    cleaned = _clean(raw)
    for region in REGIONS:
        try:
            num = phonenumbers.parse(cleaned, region)
        except NumberParseException:
            continue
        if phonenumbers.is_valid_number(num):
            return (phonenumbers.format_number(num, PhoneNumberFormat.E164), True,
                    TYPES.get(phonenumbers.number_type(num), "autre"))
    return None, False, None


def national(raw: str | None) -> str | None:
    """Numéro lisible (« 02 33 67 00 02 ») ; None s'il est absent ou invalide."""
    e164, _, _ = normalise(raw)
    return phonenumbers.format_number(phonenumbers.parse(e164), PhoneNumberFormat.NATIONAL) if e164 else None


def check_table(con: duckdb.DuckDBPyConnection, values_sql: str, table: str = "tel_check") -> str:
    """Table (valeur, e164, valide, type) pour toutes les valeurs distinctes renvoyées par ``values_sql``."""
    values = [r[0] for r in con.sql(values_sql).fetchall() if r[0]]
    con.execute(f"CREATE OR REPLACE TABLE {table} (valeur VARCHAR, e164 VARCHAR, valide BOOLEAN, type VARCHAR)")
    rows = [(v, *normalise(v)) for v in sorted(set(values))]
    if rows:
        con.executemany(f"INSERT INTO {table} VALUES (?, ?, ?, ?)", rows)
    return table
