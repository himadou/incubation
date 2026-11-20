"""Phase 1 : test des données sur les départements test (§6 J1–2 du dossier).

Produit, pour chaque département : le stock de sites qualifiés, le flux BODACC des
sociétés d'exercice dentaire, et (si deux extractions existent) les nouveaux sites.
Écrit les CSV dans ``data/out/phase1/<date>/`` et la note ``plans/phase1-results.md``.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import duckdb

from . import DATA_DIR, PROJECT_ROOT
from .diff import compare
from .export import source_mention, write_csv
from .ingest import bodacc, rpps
from .qualify import qualify

# Primo-inscriptions 2025 / praticiens en exercice (ONCD, cité au §3.8 du dossier)
PRIMO_INSCRIPTIONS = 2567
PRATICIENS_EN_EXERCICE = 49913
BODACC_INSTALLATION = ("creation", "immatriculation", "vente")
SITE_COLUMNS = [
    "id_structure", "departement", "type_structure", "raison_sociale", "enseigne", "adresse",
    "complement_adresse", "code_postal", "commune", "nb_decideurs", "nb_collaborateurs",
    "nb_praticiens", "decideurs", "specialites", "siret", "finess_site",
]


def run(depts: list[str], *, months: int = 24, out_root: Path | None = None,
        note_path: Path | None = None) -> dict:
    snaps = rpps.snapshots()
    if not snaps:
        raise FileNotFoundError("Aucune extraction RPPS archivée : lancer `prospection archive --source rpps`")
    new = snaps[-1]
    old = snaps[-2] if len(snaps) > 1 else None
    con = duckdb.connect()
    qualify(con, new)
    if old:
        qualify(con, old, prefix="old_")
        compare(con, "old_sites", "sites")
    bodacc.load_notices(con)

    dept_list = ", ".join(f"'{d}'" for d in depts)
    out = (out_root or DATA_DIR / "out" / "phase1") / new.name
    mention = source_mention(new.name)

    # Stock par département
    stock = con.sql(f"""
        SELECT departement,
               count(*) FILTER (WHERE nb_decideurs > 0) AS sites_liberaux,
               sum(nb_decideurs) AS decideurs,
               sum(nb_collaborateurs) AS collaborateurs,
               count(*) FILTER (WHERE centre) AS centres_de_sante,
               count(*) FILTER (WHERE type_structure = 'cabinet individuel') AS cabinets_individuels,
               count(*) FILTER (WHERE specialites ILIKE '%Orthopédie%') AS sites_odf
        FROM sites WHERE departement IN ({dept_list}) GROUP BY departement ORDER BY departement
    """).fetchall()
    stock_cols = ["departement", "sites_liberaux", "decideurs", "collaborateurs", "centres_de_sante",
                  "cabinets_individuels", "sites_odf"]

    # Flux BODACC (sociétés d'exercice dentaire), moyenne mensuelle sur les mois complets
    flux = con.sql(f"""
        WITH b AS (
            SELECT numerodepartement AS departement, familleavis, date_trunc('month', dateparution) AS mois
            FROM bodacc
            WHERE cible = 'cabinet' AND numerodepartement IN ({dept_list})
              AND dateparution >= date_trunc('month', current_date) - INTERVAL {months} MONTH
              AND dateparution < date_trunc('month', current_date)
        )
        SELECT departement,
               round(count(*) FILTER (WHERE familleavis IN {BODACC_INSTALLATION}) / {months}, 2) AS installations_mois,
               round(count(*) FILTER (WHERE familleavis = 'radiation') / {months}, 2) AS radiations_mois,
               round(count(*) FILTER (WHERE familleavis = 'collective') / {months}, 2) AS procedures_mois,
               round(count(*) / {months}, 2) AS annonces_mois
        FROM b GROUP BY departement ORDER BY departement
    """).fetchall()
    flux_cols = ["departement", "installations_mois", "radiations_mois", "procedures_mois", "annonces_mois"]

    # Nouveaux sites (si deux extractions)
    nouveaux = {}
    if old:
        for d, statut, n in con.sql(f"""
            SELECT s.departement, d.statut, count(*) FROM diff d JOIN sites s USING (id_structure)
            WHERE s.departement IN ({dept_list}) GROUP BY ALL
        """).fetchall():
            nouveaux.setdefault(d, {})[statut] = n

    # Fichiers par département
    for d in depts:
        status_col = "d.statut" if old else "'non comparé'"
        join = "LEFT JOIN diff d USING (id_structure)" if old else ""
        rows = con.sql(f"""
            SELECT {status_col} AS statut, {", ".join("s." + c for c in SITE_COLUMNS)}
            FROM sites s {join} WHERE s.departement = '{d}'
            ORDER BY statut, s.code_postal, s.commune
        """).fetchall()
        write_csv(out / f"sites_{d}.csv", ["statut"] + SITE_COLUMNS, rows, preamble=[mention])
    write_csv(out / "stock.csv", stock_cols, stock, preamble=[mention])
    write_csv(out / "flux_bodacc.csv", flux_cols, flux,
              preamble=[f"BODACC (DILA), {months} derniers mois complets, sociétés d'exercice dentaire"])

    result = {
        "snapshot": new.name, "old_snapshot": old.name if old else None, "depts": depts, "months": months,
        "stock": [dict(zip(stock_cols, r)) for r in stock],
        "flux": [dict(zip(flux_cols, r)) for r in flux],
        "nouveaux": nouveaux, "out": out,
        "bodacc_range": con.sql("SELECT min(dateparution), max(dateparution) FROM bodacc").fetchall()[0],
    }
    write_note(result, note_path or PROJECT_ROOT / "plans" / "phase1-results.md")
    return result


def _estimate_flux(decideurs: int) -> float:
    """Hypothèse : taux national de primo-inscription appliqué au stock de décideurs."""
    return decideurs * PRIMO_INSCRIPTIONS / PRATICIENS_EN_EXERCICE / 12


def write_note(r: dict, path: Path) -> None:
    flux = {f["departement"]: f for f in r["flux"]}
    lines = [
        "# Phase 1 — Résultats du test des données",
        "",
        f"Généré le {date.today():%d/%m/%Y} par `uv run prospection phase1`. Extraction RPPS du {r['snapshot']}"
        + (f", comparée à celle du {r['old_snapshot']}." if r["old_snapshot"] else " (**une seule extraction : pas encore de comparaison**)."),
        f"BODACC archivé du {r['bodacc_range'][0]} au {r['bodacc_range'][1]}. Fichiers détaillés : `{r['out'].relative_to(PROJECT_ROOT)}/`.",
        "",
        "## Stock qualifié (sites avec au moins un décideur libéral, plus les centres de santé)",
        "",
        "| Dépt | Sites libéraux | Décideurs | Collaborateurs | Centres de santé | Cabinets individuels | Sites ODF |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in r["stock"]:
        lines.append(f"| {s['departement']} | {s['sites_liberaux']} | {s['decideurs']} | {s['collaborateurs']} | "
                     f"{s['centres_de_sante']} | {s['cabinets_individuels']} | {s['sites_odf']} |")
    lines += [
        "",
        "Décideur : libéral, activité standard de soin, titulaire de cabinet ou associé (remplaçants exclus).",
        "",
        f"## Flux mensuel estimé ({r['months']} derniers mois complets)",
        "",
        "| Dépt | BODACC : créations, immatriculations, cessions / mois | BODACC : radiations / mois | Estimation taux national (**hypothèse**) / mois |",
        "|---|---|---|---|",
    ]
    for s in r["stock"]:
        f = flux.get(s["departement"], {})
        lines.append(f"| {s['departement']} | {f.get('installations_mois', 0)} | {f.get('radiations_mois', 0)} | "
                     f"{_estimate_flux(s['decideurs'] or 0):.2f} |")
    lines += [
        "",
        "- **BODACC** ne voit que les sociétés (SEL, SPFPL, SCM) : c'est un **minimum**. Les praticiens en nom propre n'y figurent pas.",
        f"- **Estimation taux national** : décideurs × {PRIMO_INSCRIPTIONS} primo-inscriptions / {PRATICIENS_EN_EXERCICE} praticiens / 12. "
        "**Hypothèse** : les primo-inscrits commencent souvent comme collaborateurs ou remplaçants, ce taux surestime donc les nouveaux décideurs.",
        "- Classement des annonces BODACC (cabinet / labo / autre) par mots-clés : **hypothèse** à vérifier sur échantillon.",
        "",
        "## Nouveaux sites (comparaison d'extractions)",
        "",
    ]
    if r["nouveaux"]:
        lines += ["| Dépt | Nouveau | Déménagé | Disparu | Existant |", "|---|---|---|---|---|"]
        for d in r["depts"]:
            n = r["nouveaux"].get(d, {})
            lines.append(f"| {d} | {n.get('nouveau', 0)} | {n.get('déménagé', 0)} | {n.get('disparu', 0)} | {n.get('existant', 0)} |")
    else:
        lines.append("Pas encore mesuré : une seule extraction archivée. Relancer après la prochaine extraction hebdomadaire.")
    lines += [
        "",
        "## Règle d'arrêt J1–2 (§6)",
        "",
        "STOP si < 1 décideur indépendant actionnable par mois hors métropoles, ou si le fichier Sirene couvre déjà ≥ 90 % de la liste qualifiée.",
        "",
        "- **Volume** : provisoire tant que la comparaison d'extractions n'est pas faite (voir tableaux ci-dessus).",
        "- **Couverture Sirene** : non mesurée. Nécessite l'achat d'un fichier easyfichiers « Période de Création » (79 €) sur un des départements.",
        "",
        "Décision : **à compléter**.",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
