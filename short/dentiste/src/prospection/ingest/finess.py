"""FINESS : archivage de l'extraction des établissements géolocalisés (centres de santé).

Publication environ semestrielle sur data.gouv.fr (CSV « ; », sans ligne d'en-tête :
voir la notice etalab_cs1100507.pdf). Le parsing viendra en phase 1.
"""

from __future__ import annotations

from .. import RAW_DIR
from ..archive import ArchivedFile, archive_url
from ..datagouv import find_resource, list_resources

DATASET = "finess-extraction-du-fichier-des-etablissements"
RESOURCE_PREFIX = "Extraction Finess des Etablissements géolocalisés"
NAME = "etablissements-geolocalises.csv"


def archive(*, force: bool = False) -> list[ArchivedFile]:
    res = find_resource(list_resources(DATASET), RESOURCE_PREFIX)
    rec = archive_url(
        RAW_DIR / "finess" / res.date, NAME, res.url,
        upstream_id=res.id, upstream_modified=res.last_modified, force=force, resumable=True,
    )
    return [rec] if rec else []
