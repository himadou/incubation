"""BODACC (DILA, Licence Ouverte 2.0) : archivage des annonces liées aux dentistes.

API Opendatasoft v2.1. Pas de champ NAF dans les annonces : la jointure avec le RPPS
se fera par SIREN (champ ``registre``) en phase 4. En attendant, on archive chaque jour
les annonces qui mentionnent dentiste/dentaire (cabinets, SEL, SPFPL, laboratoires),
hors dépôts des comptes. Ne jamais rediffuser les avis bruts ; supprimer les avis retirés.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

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


# --- R6.4 : annonces des labos, par SIREN (dossier v5.3) -------------------------------------------------------------
#
# Les annonces d'un labo ne citent pas toujours « dentaire » : on les demande par SIREN (champ ``registre``), par lots,
# pour les labos en société de la table ``labo`` (jamais les entrepreneurs individuels, personnes physiques). Une
# annonce peut nommer un gérant ou un ancien propriétaire : seuls les champs de ``CHAMPS_LABOS`` sont demandés, jamais
# ``commercant``, ``listepersonnes``, ``acte``, ``jugement``… Organisation de ``data/raw/bodacc-labos/`` :
# - ``rattrapage-<J>/`` : SIREN vus pour la première fois le jour J, ``MOIS_RATTRAPAGE`` mois en arrière jusqu'au
#   dernier jour stable (``sirens.json`` : liste et borne) ;
# - ``<J>/`` : annonces parues le jour J pour tous les SIREN connus, archivé une fois le jour stable
#   (``REFRESH_DAYS`` jours plus tard), jamais réécrit, vide compris.

LABOS_DIR = RAW_DIR / "bodacc-labos"
CHAMPS_LABOS = ("id", "dateparution", "numeroannonce", "typeavis", "typeavis_lib", "familleavis", "familleavis_lib",
                "numerodepartement", "tribunal", "registre", "cp", "ville", "parutionavisprecedent", "url_complete")
LOT_SIRENS = 100
MOIS_RATTRAPAGE = 24
PAUSE_LABOS_S = 0.5


def _where_sirens(sirens: list[str], debut: date, fin: date) -> str:
    liste = ", ".join(f'"{s}"' for s in sirens)
    excluded = " AND ".join(f'familleavis != "{f}"' for f in EXCLUDED_FAMILIES)
    return (f"registre in ({liste}) AND dateparution >= date'{debut.isoformat()}' "
            f"AND dateparution <= date'{fin.isoformat()}' AND {excluded}")


def _minimiser(a: dict) -> dict:
    return {k: a.get(k) for k in CHAMPS_LABOS}


def _annonces_sirens(sirens: list[str], debut: date, fin: date, *, http=None, pause: float = PAUSE_LABOS_S) -> list[dict]:
    import json
    import time

    import httpx

    from ..archive import USER_AGENT

    client = http or httpx.Client(timeout=120, headers={"User-Agent": USER_AGENT}, follow_redirects=True)
    out: dict[str, dict] = {}
    try:
        for i in range(0, len(sirens), LOT_SIRENS):
            r = client.get(EXPORT_URL, params={"where": _where_sirens(sirens[i:i + LOT_SIRENS], debut, fin),
                                               "select": ", ".join(CHAMPS_LABOS)})
            r.raise_for_status()
            for ligne in r.text.splitlines():
                if ligne.strip():
                    a = _minimiser(json.loads(ligne))
                    out[a["id"]] = a
            if pause:
                time.sleep(pause)
    finally:
        if http is None:
            client.close()
    return sorted(out.values(), key=lambda a: (a["dateparution"] or "", a["id"]))


def _jsonl(rows: list[dict]):
    import json

    yield "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()


def _rattrapages(root: Path) -> list[dict]:
    import json

    return [json.loads((p / "sirens.json").read_text()) | {"dossier": p.name}
            for p in sorted(root.glob("rattrapage-*")) if (p / "sirens.json").exists() and (p / "annonces.jsonl.gz").exists()]


def _jours(root: Path) -> list[date]:
    return sorted(date.fromisoformat(p.name) for p in root.glob("????-??-??") if (p / "annonces.jsonl.gz").exists())


def archive_labos(sirens, *, today: date | None = None, http=None, pause: float = PAUSE_LABOS_S,
                  mois: int = MOIS_RATTRAPAGE) -> list[ArchivedFile]:
    """Archive les annonces des ``sirens`` (labos en société) : rattrapage des SIREN nouveaux, puis chaque jour
    stable pas encore archivé. Idempotent."""
    import json

    from ..archive import archive_stream

    today = today or date.today()
    fin = today - timedelta(days=REFRESH_DAYS + 1)
    root = LABOS_DIR
    sirens = sorted({s for s in sirens if s})
    done: list[ArchivedFile] = []
    rattr = _rattrapages(root)
    connus = {s for r in rattr for s in r["sirens"]}
    nouveaux = [s for s in sirens if s not in connus]
    if nouveaux:
        debut = today - timedelta(days=round(mois * 30.44))
        folder = root / f"rattrapage-{today.isoformat()}"
        rows = _annonces_sirens(nouveaux, debut, fin, http=http, pause=pause)
        done.append(archive_stream(folder, "annonces.jsonl", _jsonl(rows), source_url=EXPORT_URL,
                                   upstream_id="annonces-commerciales:sirens", upstream_modified=fin.isoformat(),
                                   subset=f"annonces de {len(nouveaux)} labos en société (SIREN), du {debut} au {fin},"
                                          f" champs {', '.join(CHAMPS_LABOS)}"))
        (folder / "sirens.json").write_text(json.dumps({"du": debut.isoformat(), "jusqu_au": fin.isoformat(),
                                                        "sirens": nouveaux}))
        rattr = _rattrapages(root)
    if not rattr:
        return done
    tous = sorted({s for r in rattr for s in r["sirens"]})
    jours = _jours(root)
    depart = max([min(date.fromisoformat(r["jusqu_au"]) for r in rattr), *jours]) + timedelta(days=1)
    if depart > fin:
        return done
    rows = _annonces_sirens(tous, depart, fin, http=http, pause=pause)
    par_jour: dict[str, list[dict]] = {}
    for a in rows:
        par_jour.setdefault(a["dateparution"], []).append(a)
    j = depart
    while j <= fin:
        done.append(archive_stream(root / j.isoformat(), "annonces.jsonl", _jsonl(par_jour.get(j.isoformat(), [])),
                                   source_url=EXPORT_URL, upstream_id="annonces-commerciales:sirens",
                                   upstream_modified=j.isoformat(),
                                   subset=f"annonces parues ce jour de {len(tous)} labos en société (SIREN)"))
        j += timedelta(days=1)
    return done


def annonces_labos(root: Path | None = None) -> list[dict]:
    """Annonces archivées des labos (R6.4), dédoublonnées par id, hors annulations ; ``sirens`` : SIREN sans espace."""
    import gzip
    import json

    base = root or LABOS_DIR
    out: dict[str, dict] = {}
    for f in sorted(base.glob("*/annonces.jsonl.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for ligne in fh:
                if ligne.strip():
                    a = json.loads(ligne)
                    a["sirens"] = sorted({r.replace(" ", "") for r in a.get("registre") or []})
                    out[a["id"]] = a
    return [a for a in out.values() if a.get("typeavis") != "annulation"]
