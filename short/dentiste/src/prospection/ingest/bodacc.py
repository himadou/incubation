"""BODACC (DILA, Licence Ouverte 2.0) : archivage des annonces liées aux dentistes.

API Opendatasoft v2.1. Pas de champ NAF dans les annonces : la jointure avec le RPPS
se fera par SIREN (champ ``registre``) en phase 4. En attendant, on archive chaque jour
les annonces qui mentionnent dentiste/dentaire (cabinets, SEL, SPFPL, laboratoires),
hors dépôts des comptes. Ne jamais rediffuser les avis bruts ; supprimer les avis retirés.
"""

from __future__ import annotations

from datetime import date, timedelta

from .. import RAW_DIR
from ..archive import ArchivedFile, archive_url

BASE = "https://bodacc-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/annonces-commerciales"
EXPORT_URL = f"{BASE}/exports/jsonl"
KEYWORDS = ("dentiste", "dentaire")
EXCLUDED_FAMILIES = ("dpc",)  # dépôts des comptes


def where_clause(start: date, end: date) -> str:
    text = " OR ".join(f'search("{k}")' for k in KEYWORDS)
    excluded = " AND ".join(f'familleavis != "{f}"' for f in EXCLUDED_FAMILIES)
    return (
        f"dateparution >= date'{start.isoformat()}' AND dateparution <= date'{end.isoformat()}' "
        f"AND ({text}) AND {excluded}"
    )


def archive_day(day: date, *, force: bool = False) -> ArchivedFile | None:
    return archive_url(
        RAW_DIR / "bodacc" / day.isoformat(), "annonces.jsonl", EXPORT_URL,
        params={"where": where_clause(day, day)},
        upstream_id="annonces-commerciales", upstream_modified=day.isoformat(), force=force,
    )


REFRESH_DAYS = 3  # les parutions récentes peuvent encore être complétées en amont


def archive(days: int = 7, *, force: bool = False, today: date | None = None) -> list[ArchivedFile]:
    """Archive les ``days`` derniers jours de parution.

    Le jour courant est exclu. Les ``REFRESH_DAYS`` derniers jours sont toujours
    retéléchargés ; les plus anciens déjà archivés sont ignorés.
    """
    end = (today or date.today()) - timedelta(days=1)
    done = []
    for i in range(days):
        rec = archive_day(end - timedelta(days=i), force=force or i < REFRESH_DAYS)
        if rec:
            done.append(rec)
    return done


# --- Historique mensuel (volumes de la phase 1, signaux de la phase 4) ---------------

HISTORY_DIR = RAW_DIR / "bodacc" / "mois"


def _month_bounds(month: date) -> tuple[date, date]:
    start = month.replace(day=1)
    nxt = (start + timedelta(days=32)).replace(day=1)
    return start, nxt - timedelta(days=1)


def archive_months(months: int = 24, *, today: date | None = None, force: bool = False) -> list[ArchivedFile]:
    """Archive les ``months`` derniers mois complets, plus le mois en cours (toujours rafraîchi)."""
    today = today or date.today()
    current = today.replace(day=1)
    done = []
    for i in range(months + 1):
        month = current
        for _ in range(i):
            month = (month - timedelta(days=1)).replace(day=1)
        start, end = _month_bounds(month)
        rec = archive_url(
            HISTORY_DIR / start.strftime("%Y-%m"), "annonces.jsonl", EXPORT_URL,
            params={"where": where_clause(start, min(end, today))},
            upstream_id="annonces-commerciales", upstream_modified=start.strftime("%Y-%m"),
            force=force or i == 0,
        )
        if rec:
            done.append(rec)
    return done


LABO_PATTERN = r"(?i)proth[eèé]s\w* dentaire|laboratoire de proth|laboratoire dentaire|proth[eèé]siste"
CABINET_STRICT = r"(?i)chirurgien[s]?[- ]dentiste|chirurgie dentaire|cabinet dentaire|centre dentaire"
HORS_CIBLE = r"(?i)blanchiment|beaut[eé]|cosm[eé]ti|fournitures? dentaire|mat[eé]riel(s)? dentaire|n[eé]goce|commerce de gros"
CABINET_PATTERN = r"(?i)dentiste|dentaire|dental|odontolog|orthodont|bucco"


def load_notices(con, table: str = "bodacc") -> str:
    """Charge toutes les annonces archivées (mensuelles et quotidiennes), dédoublonnées par id.

    ``cible`` : ``labo`` (prothèse/laboratoire), ``cabinet`` (exercice dentaire), sinon ``autre``.
    Classement par mots-clés : **hypothèse** à vérifier sur échantillon.
    """
    files = sorted(str(p) for p in (RAW_DIR / "bodacc").rglob("annonces.jsonl.gz"))
    if not files:
        raise FileNotFoundError("Aucune annonce BODACC archivée : lancer `prospection archive --source bodacc`")
    file_list = ", ".join("'" + f.replace("'", "''") + "'" for f in files)
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        WITH raw AS (
            SELECT * FROM read_json([{file_list}], format='newline_delimited', union_by_name=true,
                                    columns={{id: 'VARCHAR', dateparution: 'DATE', numerodepartement: 'VARCHAR',
                                              familleavis: 'VARCHAR', familleavis_lib: 'VARCHAR',
                                              commercant: 'VARCHAR', registre: 'VARCHAR[]', cp: 'VARCHAR',
                                              ville: 'VARCHAR', typeavis: 'VARCHAR', listepersonnes: 'VARCHAR',
                                              acte: 'VARCHAR', jugement: 'VARCHAR', modificationsgenerales: 'VARCHAR',
                                              listeprecedentexploitant: 'VARCHAR', listeprecedentproprietaire: 'VARCHAR',
                                              listeetablissements: 'VARCHAR'}})
        ), dedup AS (
            SELECT *, concat_ws(' ', commercant, listepersonnes, listeetablissements, acte, modificationsgenerales) AS _texte
            FROM raw QUALIFY row_number() OVER (PARTITION BY id ORDER BY dateparution DESC) = 1
        )
        SELECT * EXCLUDE (_texte),
            CASE
              WHEN regexp_matches(_texte, '{LABO_PATTERN}') THEN 'labo'
              WHEN regexp_matches(_texte, '{CABINET_STRICT}') THEN 'cabinet'
              WHEN regexp_matches(_texte, '{HORS_CIBLE}') THEN 'autre'
              WHEN regexp_matches(_texte, '{CABINET_PATTERN}') THEN 'cabinet'
              ELSE 'autre'
            END AS cible,
            list_distinct(list_transform(registre, lambda r: replace(r, ' ', ''))) AS sirens
        FROM dedup
        WHERE typeavis IS DISTINCT FROM 'annulation'
    """)
    return table
