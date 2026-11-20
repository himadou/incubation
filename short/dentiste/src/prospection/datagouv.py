"""Résolution des ressources data.gouv.fr (les URL de fichiers changent à chaque publication)."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

API = "https://www.data.gouv.fr/api/1/datasets/{dataset}/"


@dataclass(frozen=True)
class Resource:
    id: str
    title: str
    url: str
    last_modified: str  # ISO 8601
    filesize: int | None

    @property
    def date(self) -> str:
        return self.last_modified[:10]


def list_resources(dataset: str) -> list[Resource]:
    resp = httpx.get(API.format(dataset=dataset), timeout=30, follow_redirects=True)
    resp.raise_for_status()
    return [
        Resource(
            id=r["id"], title=r["title"], url=r["url"],
            last_modified=r["last_modified"], filesize=r.get("filesize"),
        )
        for r in resp.json()["resources"]
    ]


def find_resource(resources: list[Resource], title_prefix: str) -> Resource:
    """Ressource la plus récente dont le titre commence par ``title_prefix`` (insensible à la casse)."""
    matches = [r for r in resources if r.title.lower().startswith(title_prefix.lower())]
    if not matches:
        titles = ", ".join(r.title for r in resources)
        raise LookupError(f"Aucune ressource « {title_prefix} » parmi : {titles}")
    return max(matches, key=lambda r: r.last_modified)
