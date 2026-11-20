"""Rendu des documents : gabarits Jinja2 (``templates/``) -> HTML -> PDF (WeasyPrint), DOCX (LibreOffice)."""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
import tomllib
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

from . import PROJECT_ROOT

log = logging.getLogger(__name__)
TEMPLATES = PROJECT_ROOT / "templates"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


def date_fr(d: date | None = None) -> str:
    d = d or date.today()
    return f"{d.day}{'er' if d.day == 1 else ''} {MOIS[d.month - 1]} {d.year}"


def euros(x: float) -> str:
    return f"{x:,.2f} €".replace(",", " ").replace(".", ",")


def env() -> Environment:
    e = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True, undefined=StrictUndefined,
                    trim_blocks=True, lstrip_blocks=True)
    return e


def text_env() -> Environment:
    return Environment(loader=FileSystemLoader(TEMPLATES), autoescape=False, undefined=StrictUndefined,
                       trim_blocks=True, lstrip_blocks=True)


def render_html(template: str, **ctx) -> str:
    return env().get_template(template).render(css=Markup((TEMPLATES / "base.css").read_text()), **ctx)


def render_text(template: str, **ctx) -> str:
    return text_env().get_template(template).render(**ctx)


def write_pdf(html: str, dest: Path) -> Path:
    from weasyprint import HTML

    dest.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html, base_url=str(TEMPLATES)).write_pdf(dest)
    return dest


def write_docx(html: str, dest: Path) -> Path | None:
    """Version modifiable via LibreOffice (si installé) ; sinon ``None``."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        log.warning("LibreOffice absent : %s non généré (le PDF reste disponible)", dest.name)
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / f"{dest.stem}.html"
        src.write_text(html, encoding="utf-8")
        subprocess.run(
            [soffice, f"-env:UserInstallation=file://{tmp}/profile", "--headless",
             "--convert-to", "docx:MS Word 2007 XML", "--outdir", tmp, str(src)],
            check=True, capture_output=True, timeout=180,
        )
        shutil.move(Path(tmp) / f"{dest.stem}.docx", dest)
    return dest


def load_toml(path: Path) -> dict:
    with path.open("rb") as f:
        return tomllib.load(f)
