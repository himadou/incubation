"""Annuaire Santé (RPPS) : archivage et lecture des extractions en libre accès.

Depuis le 02/11/2026, l'ANS publie trois TXT non zippés (séparateur « | », UTF-8,
ligne d'en-tête) sur data.gouv.fr. Le format ZIP est arrêté fin 2026.
L'ANS peut ajouter des colonnes : on sélectionne toujours par nom d'en-tête.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterator

import duckdb

from .. import RAW_DIR
from ..archive import ArchivedFile, archive_url, nettoyer_partiels, read_manifest
from ..datagouv import find_resource, list_resources

log = logging.getLogger(__name__)

DATASET = (
    "annuaire-sante-extractions-des-donnees-en-libre-acces-"
    "des-professionnels-intervenant-dans-le-systeme-de-sante-rpps"
)
# Nom d'archive -> préfixe du titre de la ressource data.gouv.fr
FILES = {
    "personne-activite.txt": "ps-libreacces-personne-activite",
    "savoirfaire.txt": "ps-libreacces-savoirfaire",
    "dipl-autexerc.txt": "ps-libreacces-dipl-autexerc",
}
DEFAULT_FILES = ("personne-activite.txt", "savoirfaire.txt")

CODE_PROFESSION_DENTISTE = "40"
MAIN_FILE = "personne-activite.txt"
SUBSETS = {"dentistes": ("Code profession", CODE_PROFESSION_DENTISTE)}

# Colonnes utiles (noms exacts de l'en-tête ANS) -> nom interne
PERSONNE_ACTIVITE_COLUMNS = {
    "Identifiant PP": "rpps",
    "Nom d'exercice": "nom",
    "Prénom d'exercice": "prenom",
    "Code profession": "code_profession",
    "Code catégorie professionnelle": "code_categorie",
    "Code savoir-faire": "code_savoir_faire",
    "Libellé savoir-faire": "savoir_faire",
    "Code mode exercice": "code_mode_exercice",
    "Libellé mode exercice": "mode_exercice",
    "Numéro SIRET site": "siret",
    "Numéro SIREN site": "siren",
    "Numéro FINESS site": "finess_site",
    "Numéro FINESS établissement juridique": "finess_ej",
    "Identifiant technique de la structure": "id_structure",
    "Raison sociale site": "raison_sociale",
    "Enseigne commerciale site": "enseigne",
    "Numéro Voie (coord. structure)": "num_voie",
    "Indice répétition voie (coord. structure)": "indice_voie",
    "Libellé type de voie (coord. structure)": "type_voie",
    "Libellé Voie (coord. structure)": "voie",
    "Complément point géographique (coord. structure)": "complement_geo",
    "Code postal (coord. structure)": "code_postal",
    "Code commune (coord. structure)": "code_commune",
    "Libellé commune (coord. structure)": "commune",
    "Téléphone (coord. structure)": "telephone",
    "Code Département (structure)": "code_departement_ans",
    "Code secteur d'activité": "code_secteur",
    "Libellé secteur d'activité": "secteur",
    "Code rôle": "code_role",
    "Libellé rôle": "role",
    "Code genre activité": "code_genre_activite",
    "Libellé genre activité": "genre_activite",
}


# v5.3 (R1.5, 21/12/2026) : colonnes de l'extraction qui ne sont plus lues. Elles restent dans l'archive brute, jamais
# réécrite, mais aucun traitement ne les sélectionne : la colonne de sortie existe, toujours vide. Les e-mails publiés
# au RPPS ne sont plus stockés (les détenir rendrait l'information des praticiens par e-mail attendue).
NON_LUES = {"email": "Adresse e-mail (coord. structure)"}


def filtered_lines(path: Path, column: str, value: str) -> Iterator[bytes]:
    """En-tête puis lignes du fichier brut dont ``column`` vaut ``value`` (colonne trouvée par son nom)."""
    with path.open("rb") as f:
        header = f.readline()
        yield header
        idx = header.rstrip(b"\r\n").decode("utf-8").split("|").index(column)
        target = value.encode("utf-8")
        buf: list[bytes] = []
        size = 0
        for line in f:
            parts = line.split(b"|", idx + 1)
            if len(parts) > idx and parts[idx].strip() == target:
                buf.append(line)
                size += len(line)
                if size >= 1 << 20:
                    yield b"".join(buf)
                    buf, size = [], 0
        if buf:
            yield b"".join(buf)


def month_has_full_copy(folder: Path, name: str = MAIN_FILE) -> bool:
    """Vrai si une autre extraction du même mois garde ``name`` complet (sans sous-ensemble)."""
    month = folder.name[:7]
    for other in folder.parent.glob(f"{month}-??"):
        if other == folder:
            continue
        entry = read_manifest(other).get(name)
        if entry and not entry.get("subset") and (other / f"{name}.gz").exists():
            return True
    return False


def archive(
    files: tuple[str, ...] = DEFAULT_FILES, *, force: bool = False, subset: str | None = None,
) -> list[ArchivedFile]:
    """Archive la dernière publication. Dossier daté par la date de mise à jour amont.

    ``subset="dentistes"`` (archivage quotidien, §3.5) : seules les lignes des chirurgiens-dentistes
    de ``personne-activite.txt`` sont gardées, sauf pour la première extraction du mois, archivée
    complète. Le fichier garde son nom ; le manifeste indique le filtre.
    """
    if subset and subset not in SUBSETS:
        raise ValueError(f"Sous-ensemble inconnu : {subset} (connus : {', '.join(SUBSETS)})")
    resources = list_resources(DATASET)
    done = []
    courants = {RAW_DIR / "rpps" / find_resource(resources, FILES[n]).date for n in files}
    if libere := nettoyer_partiels(RAW_DIR / "rpps", courants):     # publication remplacée pendant un arrêt
        log.info("RPPS : %.0f Mo de téléchargements partiels abandonnés supprimés", libere / 1e6)
    for name in files:
        res = find_resource(resources, FILES[name])
        folder = RAW_DIR / "rpps" / res.date
        transform = label = None
        if subset and name == MAIN_FILE and month_has_full_copy(folder):
            column, value = SUBSETS[subset]
            transform = lambda p, c=column, v=value: filtered_lines(p, c, v)  # noqa: E731
            label = f"{column} = {value}"
        rec = archive_url(
            folder, name, res.url,
            upstream_id=res.id, upstream_modified=res.last_modified, force=force, resumable=True,
            expected_size=res.filesize, expected_checksum=res.checksum,
            transform=transform, subset=label,
        )
        if rec:
            done.append(rec)
    return done


def couverture(*, client=None) -> dict | None:
    """Publications de ``personne-activite`` depuis notre première archive, comparées aux archivées.
    Une publication manquée (machine éteinte) est perdue : l'historique continue à partir de la
    dernière extraction valide, avec des dates d'événements moins précises."""
    from ..datagouv import publications

    archivees = [p.name for p in snapshots()]
    if not archivees:
        return None
    publiees = publications(DATASET, FILES[MAIN_FILE], archivees[0], client=client)
    return {"depuis": archivees[0], "publiees": publiees, "archivees": archivees,
            "manquees": sorted(set(publiees) - set(archivees))}


def snapshots(root: Path | None = None) -> list[Path]:
    """Dossiers d'extraction archivés, du plus ancien au plus récent."""
    base = root or RAW_DIR / "rpps"
    return sorted(p for p in base.glob("????-??-??") if (p / "personne-activite.txt.gz").exists())


def _sql_str(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def read_header(path: Path) -> list[str]:
    import gzip

    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        return f.readline().rstrip("\r\n").split("|")


def relation(
    con: duckdb.DuckDBPyConnection,
    path: Path,
    columns: dict[str, str] = PERSONNE_ACTIVITE_COLUMNS,
    *,
    where: str | None = None,
) -> duckdb.DuckDBPyRelation:
    """Relation DuckDB sur une extraction, colonnes sélectionnées par nom d'en-tête.

    Toutes les colonnes sont lues en texte (identifiants à zéros initiaux).
    Les colonnes inconnues de l'ANS sont ignorées ; une colonne attendue absente lève une erreur.
    """
    header = read_header(path)
    missing = [c for c in columns if c not in header]
    if missing:
        raise KeyError(f"Colonnes absentes de {path.name} : {missing}")
    select = ", ".join([*(f"{_quote_ident(src)} AS {dst}" for src, dst in columns.items()),
                        *(f"NULL::VARCHAR AS {dst}" for dst in NON_LUES if columns is PERSONNE_ACTIVITE_COLUMNS)])
    sql = (
        f"SELECT {select} FROM read_csv({_sql_str(str(path))}, delim='|', header=true, "
        "all_varchar=true, quote='', escape='', strict_mode=false, null_padding=true)"
    )
    rel = con.sql(sql)
    return rel.filter(where) if where else rel


def dentistes(con: duckdb.DuckDBPyConnection, path: Path) -> duckdb.DuckDBPyRelation:
    """Lignes d'activité des chirurgiens-dentistes."""
    return relation(con, path, where=f"code_profession = '{CODE_PROFESSION_DENTISTE}'")
