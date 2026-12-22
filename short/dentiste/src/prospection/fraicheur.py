"""Fraîcheur des sources archivées (dossier v5.3, plan R6.5).

Pour chaque source, la date amont de la dernière copie archivée (nom du dossier ``data/raw/<source>/<AAAA-MM-JJ>/``)
est comparée à un délai d'alerte : au-delà, la source est « en retard » (silence de l'amont, clé absente, archivage
arrêté…). Les délais sont des **hypothèses** tirées du rythme de publication de chaque source. Lecture seule : rien
n'est téléchargé. Utilisé par ``GET /v1/sources/fraicheur``, la page Historique, la commande ``fraicheur`` et la
tâche d'archivage du worker (avertissement au journal).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import RAW_DIR

JOUR = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class Source:
    code: str
    libelle: str
    rythme: str
    alerte_jours: int          # hypothèse
    dossier: str | None = None  # sous-dossier de RAW_DIR (``code`` par défaut)
    automatique: bool = True    # archivée par le worker (sinon : à la main, comme le stock Sirene)


SOURCES = (
    Source("rpps", "RPPS (Annuaire santé, ANS)", "quotidien", 4),
    Source("ameli", "Annuaire santé Ameli (CNAM)", "hebdomadaire", 10),
    Source("finess-structures", "FINESS – Structures (ANS)", "une copie par semaine", 12),
    Source("bodacc", "BODACC, annonces dentaires (DILA)", "quotidien", 5),
    Source("bodacc-labos", "BODACC, annonces des labos (DILA)", "quotidien, quatre jours après parution", 8),
    Source("sirene-flux", "Flux quotidien Sirene (Insee)", "quotidien", 4),
    Source("sirene-flux-labos", "Flux quotidien Sirene des labos (Insee)", "quotidien", 4),
    Source("sirene-stock", "Stock mensuel Sirene et liens de succession (Insee)", "mensuel", 40, automatique=False),
    Source("zonage", "Zonage dentistes des ARS (Atlasanté)", "irrégulier (≈ annuel)", 400),
    Source("cnam", "Dentistes libéraux par département (data.ameli.fr)", "annuel", 400),
    Source("drees", "Démographie des dentistes (DREES)", "annuel", 400),
)


def derniere(s: Source, root: Path | None = None) -> date | None:
    base = (root or RAW_DIR) / (s.dossier or s.code)
    if not base.is_dir():
        return None
    jours = [date.fromisoformat(p.name) for p in base.iterdir()
             if p.is_dir() and JOUR.match(p.name) and any(p.glob("*.gz"))]
    if s.code == "bodacc-labos":           # le rattrapage couvre jusqu'à sa borne
        for p in base.glob("rattrapage-*/sirens.json"):
            jours.append(date.fromisoformat(json.loads(p.read_text())["jusqu_au"]))
    return max(jours) if jours else None


def etat(today: date | None = None, root: Path | None = None) -> list[dict]:
    """Une ligne par source : dernière copie, âge, délai d'alerte, statut (``a_jour``, ``en_retard``, ``absente``)."""
    today = today or date.today()
    out = []
    for s in SOURCES:
        d = derniere(s, root)
        age = (today - d).days if d else None
        statut = "absente" if d is None else ("en_retard" if age > s.alerte_jours else "a_jour")
        out.append({"source": s.code, "libelle": s.libelle, "rythme": s.rythme, "derniere": d.isoformat() if d else None,
                    "age_jours": age, "alerte_jours": s.alerte_jours, "statut": statut,
                    "automatique": s.automatique})
    return out


def alertes(today: date | None = None, root: Path | None = None) -> list[dict]:
    """Sources en retard ou absentes."""
    return [x for x in etat(today, root) if x["statut"] != "a_jour"]
