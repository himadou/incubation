"""Types de tâches longues exécutées par le worker (plan v5, L1).

Chaque type reçoit ses paramètres (dict JSON) et une fonction ``progres(texte)`` ; il renvoie un
résultat sérialisable en JSON (chemins relatifs à ``DATA_DIR`` pour les fichiers produits). Les
fonctions appelées sont celles de la CLI : la CLI et l'interface donnent les mêmes fichiers.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from . import DATA_DIR

Progres = Callable[[str], None]


class ParametreInvalide(ValueError):
    pass


def _relatif(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(DATA_DIR.resolve()))
    except ValueError:
        return str(p)


def _fichiers(dossier: Path) -> list[str]:
    # fichiers de verrou d'un tableur ouvert (« .~lock.… », « ~$… ») exclus
    return sorted(_relatif(f) for f in Path(dossier).iterdir()
                  if f.is_file() and not f.name.startswith((".", "~$")))


def _zone(params: dict):
    from .fichier import parse_zone

    try:
        return parse_zone(depts=params.get("depts"), rayon=params.get("rayon"))
    except ValueError as exc:
        raise ParametreInvalide(str(exc)) from exc


def ping(params: dict, progres: Progres) -> dict:
    progres("pong")
    return {"pong": params.get("message", "")}


def extrait(params: dict, progres: Progres) -> dict:
    """Extrait gratuit de 20 lignes (``prospection gratuit``)."""
    from .vente import gratuit

    zone = _zone(params)
    progres(f"Calcul de la zone {zone.libelle} et recherche des SIRET (quelques minutes la première fois)")
    out = gratuit(zone, network=params.get("reseau", True), siret=params.get("siret", True),
                  docx=params.get("docx", False))
    return {"dossier": _relatif(out), "fichiers": _fichiers(out)}


def archive(params: dict, progres: Progres) -> dict:
    """Archivage RPPS (sous-ensemble dentistes), BODACC et FINESS, comme ``deploy/worker.sh``."""
    codes = {}
    for source, extra in (("rpps", ["--subset", "dentistes"]), ("bodacc", []), ("finess", [])):
        progres(f"Archivage {source}")
        r = subprocess.run([sys.executable, "-c", "import sys; from prospection.cli import main; sys.exit(main())",
                            "archive", "--source", source, *extra], capture_output=True, text=True)
        codes[source] = r.returncode
    if any(codes.values()):
        raise RuntimeError(f"échec de l'archivage : {codes}")
    return {"codes": codes}


TYPES: dict[str, Callable[[dict, Progres], Any]] = {
    "ping": ping,
    "extrait": extrait,
    "archive": archive,
}
