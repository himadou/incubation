"""Résolution des ressources data.gouv.fr (les URL de fichiers changent à chaque publication)."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

API = "https://www.data.gouv.fr/api/1/datasets/{dataset}/"
ACTIVITE = "https://www.data.gouv.fr/api/1/activity/"
STABLE = "https://www.data.gouv.fr/api/1/datasets/r/{resource}"


@dataclass(frozen=True)
class Resource:
    id: str
    title: str
    url: str
    last_modified: str  # ISO 8601
    filesize: int | None
    checksum: dict | None = None  # {"type": "sha1", "value": "…"} quand data.gouv.fr le publie

    @property
    def date(self) -> str:
        return self.last_modified[:10]


def lien_stable(resource_id: str) -> str:
    """Lien permanent d'une ressource : data.gouv.fr redirige vers son fichier actuel (utile quand l'URL publiée
    de la ressource ne répond plus)."""
    return STABLE.format(resource=resource_id)


def list_resources(dataset: str) -> list[Resource]:
    resp = httpx.get(API.format(dataset=dataset), timeout=30, follow_redirects=True)
    resp.raise_for_status()
    return [
        Resource(
            id=r["id"], title=r["title"], url=r["url"],
            last_modified=r["last_modified"], filesize=r.get("filesize"), checksum=r.get("checksum"),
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


def publications(dataset: str, title_prefix: str, depuis: str, *, client: httpx.Client | None = None) -> list[str]:
    """Jours (AAAA-MM-JJ, UTC) où la ressource ``title_prefix`` a été republiée depuis ``depuis`` inclus,
    d'après l'historique d'activité du jeu. data.gouv.fr ne garde que la dernière version d'un fichier :
    c'est la seule trace des publications passées."""
    http = client or httpx
    ident = http.get(API.format(dataset=dataset), timeout=30, follow_redirects=True).json()["id"]
    jours: set[str] = set()
    url, params = ACTIVITE, {"related_to": ident, "page_size": 100}
    while url:
        resp = http.get(url, params=params, timeout=30, follow_redirects=True)
        resp.raise_for_status()
        page = resp.json()
        for a in page["data"]:
            jour = a["created_at"][:10]
            if jour < depuis:
                return sorted(jours)
            titre = (a.get("extras") or {}).get("resource_title") or ""
            if (a.get("key") == "dataset:resource:updated" and titre.lower().startswith(title_prefix.lower())
                    and {"url", "checksum"} & set(a.get("changes") or [])):
                jours.add(jour)
        url, params = page.get("next_page"), None
    return sorted(jours)
