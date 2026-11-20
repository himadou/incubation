"""Exports tabulaires : CSV et classeurs XLSX (importables dans Google Sheets)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HEADER_FILL = PatternFill("solid", fgColor="DDE6F0")


def date_courte(iso: str) -> str:
    """« 2026-11-19 » -> « 19/11/2026 »."""
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


def source_mention(snapshot_date: str) -> str:
    return f"Source : RPPS – Annuaire Santé (ANS), extraction du {date_courte(snapshot_date)}"


def write_csv(path: Path, columns: Sequence[str], rows: Iterable[Sequence], *, preamble: Sequence[str] = ()) -> Path:
    """CSV « ; » UTF-8 avec BOM (ouverture directe dans Excel). ``preamble`` : lignes de tête commentées."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        for line in preamble:
            f.write(f"# {line}\n")
        w = csv.writer(f, delimiter=";")
        w.writerow(columns)
        for row in rows:
            w.writerow(["" if v is None else v for v in row])
    return path


def add_table_sheet(
    wb: Workbook, title: str, columns: Sequence[str], rows: Iterable[Sequence], *,
    widths: dict[str, int] | None = None, choices: dict[str, Sequence[str]] | None = None,
):
    ws = wb.create_sheet(title)
    ws.append(list(columns))
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    n = 1
    for row in rows:
        ws.append(["" if v is None else (", ".join(map(str, v)) if isinstance(v, list) else v) for v in row])
        n += 1
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{max(n, 2)}"
    for i, col in enumerate(columns, start=1):
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(col, max(12, min(40, len(col) + 4)))
    for col, values in (choices or {}).items():
        idx = list(columns).index(col) + 1
        letter = get_column_letter(idx)
        dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{letter}2:{letter}{max(n, 200)}")
    return ws


def add_cover_sheet(wb: Workbook, title: str, lines: Sequence[tuple[str, str]]):
    ws = wb.active
    ws.title = title
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 90
    for key, value in lines:
        ws.append([key, value])
        ws.cell(ws.max_row, 1).font = Font(bold=True)
        ws.cell(ws.max_row, 2).alignment = Alignment(wrap_text=True, vertical="top")
    return ws
