"""Annuaire Santé (RPPS) : archivage et lecture des extractions en libre accès.

Depuis le 02/11/2026, l'ANS publie trois TXT non zippés (séparateur « | », UTF-8,
ligne d'en-tête) sur data.gouv.fr. Le format ZIP est arrêté fin 2026.
L'ANS peut ajouter des colonnes : on sélectionne toujours par nom d'en-tête.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from .. import RAW_DIR
from ..archive import ArchivedFile, archive_url
from ..datagouv import find_resource, list_resources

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
    "Adresse e-mail (coord. structure)": "email",
    "Code Département (structure)": "code_departement_ans",
    "Code secteur d'activité": "code_secteur",
    "Libellé secteur d'activité": "secteur",
    "Code rôle": "code_role",
    "Libellé rôle": "role",
    "Code genre activité": "code_genre_activite",
    "Libellé genre activité": "genre_activite",
}


def archive(files: tuple[str, ...] = DEFAULT_FILES, *, force: bool = False) -> list[ArchivedFile]:
    """Archive la dernière publication. Dossier daté par la date de mise à jour amont."""
    resources = list_resources(DATASET)
    done = []
    for name in files:
        res = find_resource(resources, FILES[name])
        rec = archive_url(
            RAW_DIR / "rpps" / res.date, name, res.url,
            upstream_id=res.id, upstream_modified=res.last_modified, force=force, resumable=True,
        )
        if rec:
            done.append(rec)
    return done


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
    select = ", ".join(f"{_quote_ident(src)} AS {dst}" for src, dst in columns.items())
    sql = (
        f"SELECT {select} FROM read_csv({_sql_str(str(path))}, delim='|', header=true, "
        "all_varchar=true, quote='', escape='', strict_mode=false, null_padding=true)"
    )
    rel = con.sql(sql)
    return rel.filter(where) if where else rel


def dentistes(con: duckdb.DuckDBPyConnection, path: Path) -> duckdb.DuckDBPyRelation:
    """Lignes d'activité des chirurgiens-dentistes."""
    return relation(con, path, where=f"code_profession = '{CODE_PROFESSION_DENTISTE}'")
