"""Mesure de la Phase A (§6 J1–2) : remplissage avant et après chaque étape de correction, par
département, en structures et en sites distincts ; comparaison d'extractions ; repère BODACC (A3 bis).

Sortie : ``plans/phaseA-mesures.md`` (comptages seulement, aucune donnée nominative : ce fichier est
versionné) et ``data/out/mesure/<date>/`` (échantillons à vérifier à la main, git-ignoré).
"""

from __future__ import annotations

import logging
import random
from datetime import date
from pathlib import Path

import duckdb

from . import DATA_DIR, PROJECT_ROOT
from .correction import ETAPES, resolve, run
from .enrich import ameli as ameli_enrich
from .export import date_courte, write_csv
from .ingest import bodacc, rpps
from .perimetre import Perimetre, prepare

log = logging.getLogger(__name__)

NOTE = PROJECT_ROOT / "plans" / "phaseA-mesures.md"
SEUIL_TELEPHONE = 40.0          # % de sites avec téléphone après correction (hypothèse §6)
BODACC_MOIS = 24
CONCORDANCE_MOIS = 12
INSTALLATION = ("creation", "immatriculation", "vente")
FERMETURE = ("radiation", "collective")


def _pct(a: int, n: int) -> str:
    return "—" if not n else f"{100 * a / n:.1f} %".replace(".", ",")


def national_lines(snapshot: Path) -> dict[str, int]:
    """Comptage en **lignes d'activité** (comparable à la mesure du 22/11/2026 via l'API tabulaire)."""
    con = duckdb.connect()
    con.register("d", rpps.dentistes(con, snapshot / "personne-activite.txt.gz"))
    row = con.execute("""
        SELECT count(*), count(*) FILTER (WHERE coalesce(id_structure, '') <> ''),
               count(*) FILTER (WHERE coalesce(id_structure, '') <> '' AND coalesce(telephone, '') <> ''),
               count(*) FILTER (WHERE coalesce(id_structure, '') <> '' AND coalesce(email, '') <> ''),
               count(*) FILTER (WHERE coalesce(id_structure, '') <> '' AND coalesce(siret, '') <> ''),
               count(*) FILTER (WHERE coalesce(id_structure, '') <> '' AND coalesce(code_mode_exercice, '') <> '')
        FROM d
    """).fetchall()[0]
    return dict(zip(("lignes", "avec_structure", "telephone", "email", "siret", "mode_exercice"), row))


def step_rates(pr: Perimetre, depts: list[str]) -> list[dict]:
    """Pour chaque étape et chaque département (et « France »), structures et sites avec chaque champ."""
    con = pr.con
    agg = """count(*) AS n, count(DISTINCT g.groupe_id) AS sites,
             count(c.telephone) AS tel, count(c.email) AS mail, count(c.siret) AS siret,
             count(DISTINCT g.groupe_id) FILTER (WHERE c.telephone IS NOT NULL) AS sites_tel,
             count(DISTINCT g.groupe_id) FILTER (WHERE c.email IS NOT NULL) AS sites_mail,
             count(DISTINCT g.groupe_id) FILTER (WHERE c.siret IS NOT NULL) AS sites_siret"""
    base = "FROM structures s JOIN contacts c USING (id_structure) JOIN groupes g USING (id_structure)"
    codes = ", ".join(f"'{d}'" for d in depts)
    out = []
    for etape in ETAPES:
        resolve(pr, etape, mobiles=True)      # mesures comparables à la phase A (v5.3 : mobiles non livrés)
        for sql in (f"SELECT s.departement AS dep, {agg} {base} WHERE s.departement IN ({codes}) GROUP BY 1",
                    f"SELECT 'France' AS dep, {agg} {base}"):
            res = con.execute(sql)
            cols = [d[0] for d in res.description]
            out += [{"etape": etape, **dict(zip(cols, r))} for r in res.fetchall()]
    return out


def diff_counts(pr: Perimetre, depts: list[str]) -> dict[str, dict[str, int]]:
    if not pr.previous:
        return {}
    rows = pr.con.execute("""
        SELECT coalesce(n.departement, o.departement) AS dep, d.statut, count(*)
        FROM diff d LEFT JOIN structures n USING (id_structure) LEFT JOIN old_structures o USING (id_structure)
        GROUP BY ALL
    """).fetchall()
    out: dict[str, dict[str, int]] = {}
    for dep, statut, n in rows:
        for key in (dep, "France"):
            if key in depts or key == "France":
                out.setdefault(key, {}).setdefault(statut, 0)
                out[key][statut] += n
    return out


def bodacc_indicators(pr: Perimetre, depts: list[str], out_dir: Path) -> dict:
    """A3 bis : jointure SIREN, concordance avec la comparaison, délais, BODACC seul, échantillons."""
    con = pr.con
    bodacc.load_notices(con)
    resolve(pr, ETAPES[-1], mobiles=True)
    con.execute(f"""
        CREATE OR REPLACE TABLE _b AS
        SELECT id, dateparution, familleavis, cible, numerodepartement AS dep, commercant, ville,
               unnest(sirens) AS siren
        FROM bodacc WHERE dateparution >= DATE '{pr.snapshot}' - INTERVAL {BODACC_MOIS} MONTH
    """)
    con.execute("""
        CREATE OR REPLACE TABLE _s AS
        SELECT s.id_structure, s.departement AS dep, g.groupe_id,
               left(s.siret_rpps, 9) AS siren_rpps, left(c.siret, 9) AS siren
        FROM structures s JOIN contacts c USING (id_structure) JOIN groupes g USING (id_structure)
    """)
    res: dict = {"periode": (con.execute("SELECT min(dateparution), max(dateparution) FROM bodacc").fetchall()[0])}
    archive_start = pr.archive_start
    for dep in depts:
        r: dict = {}
        r["sites"], r["sites_siren_rpps"], r["sites_siren"] = con.execute("""
            SELECT count(DISTINCT groupe_id), count(DISTINCT groupe_id) FILTER (WHERE siren_rpps IS NOT NULL),
                   count(DISTINCT groupe_id) FILTER (WHERE siren IS NOT NULL) FROM _s WHERE dep = ?
        """, [dep]).fetchall()[0]
        r["sites_annonce_rpps"], r["sites_annonce"] = con.execute("""
            SELECT count(DISTINCT s.groupe_id) FILTER (WHERE EXISTS (SELECT 1 FROM _b b WHERE b.siren = s.siren_rpps)),
                   count(DISTINCT s.groupe_id) FILTER (WHERE EXISTS (SELECT 1 FROM _b b WHERE b.siren = s.siren))
            FROM _s s WHERE dep = ?
        """, [dep]).fetchall()[0]
        if pr.previous:
            inst = ", ".join(f"'{f}'" for f in INSTALLATION)
            ferm = ", ".join(f"'{f}'" for f in FERMETURE)
            r["nouveaux"], r["nouveaux_annonce"] = con.execute(f"""
                SELECT count(*), count(*) FILTER (WHERE EXISTS (
                    SELECT 1 FROM _b b WHERE b.siren = s.siren AND b.familleavis IN ({inst})
                      AND b.dateparution >= DATE '{pr.snapshot}' - INTERVAL {CONCORDANCE_MOIS} MONTH))
                FROM diff d JOIN _s s USING (id_structure) WHERE d.statut = 'nouveau' AND s.dep = ?
            """, [dep]).fetchall()[0]
            r["disparus"], r["disparus_annonce"] = con.execute(f"""
                SELECT count(*), count(*) FILTER (WHERE EXISTS (
                    SELECT 1 FROM _b b WHERE b.siren = left(o.siret_rpps, 9) AND b.familleavis IN ({ferm})
                      AND b.dateparution >= DATE '{pr.snapshot}' - INTERVAL {CONCORDANCE_MOIS} MONTH))
                FROM diff d JOIN old_structures o USING (id_structure) WHERE d.statut = 'disparu' AND o.departement = ?
            """, [dep]).fetchall()[0]
            delais = con.execute(f"""
                SELECT b.dateparution, a.apparu_le
                FROM diff d JOIN _s s USING (id_structure) JOIN apparitions a USING (id_structure)
                JOIN _b b ON b.siren = s.siren AND b.familleavis IN ({inst})
                WHERE d.statut = 'nouveau' AND s.dep = ?
                QUALIFY row_number() OVER (PARTITION BY s.id_structure ORDER BY b.dateparution DESC) = 1
            """, [dep]).fetchall()
            r["delais_jours"] = [(a - b).days for b, a in delais if b >= date.fromisoformat(archive_start)]
            r["anterieurs_archive"] = sum(1 for b, _ in delais if b < date.fromisoformat(archive_start))
        seul = con.execute(f"""
            SELECT DISTINCT b.id, b.dateparution, b.familleavis, b.commercant, b.ville, b.siren FROM _b b
            WHERE b.dep = ? AND b.cible = 'cabinet' AND b.familleavis IN ('creation', 'immatriculation')
              AND b.dateparution >= DATE '{pr.snapshot}' - INTERVAL {CONCORDANCE_MOIS} MONTH
              AND NOT EXISTS (SELECT 1 FROM _s s WHERE s.siren = b.siren)
            ORDER BY b.dateparution DESC
        """, [dep]).fetchall()
        r["bodacc_seul"] = len({x[0] for x in seul})
        write_csv(out_dir / f"bodacc-seul-{dep}.csv",
                  ["id_annonce", "date", "famille", "denomination", "ville", "siren", "verification_manuelle"],
                  [list(x) + [""] for x in seul[:10]],
                  preamble=["Échantillon : créations BODACC « cabinet » dont le SIREN est absent du RPPS",
                            "verification_manuelle : signal précoce / jointure manquée / hors cible"])
        notices = con.execute("""
            SELECT DISTINCT id, dateparution, familleavis, cible, commercant, ville FROM _b WHERE dep = ?
            ORDER BY id
        """, [dep]).fetchall()
        rnd = random.Random(f"bodacc-{dep}")
        sample = rnd.sample(notices, min(20, len(notices)))
        r["classement_echantillon"] = len(sample)
        write_csv(out_dir / f"bodacc-classement-{dep}.csv",
                  ["id_annonce", "date", "famille", "cible_calculee", "denomination", "ville", "cible_verifiee"],
                  [list(x) + [""] for x in sample],
                  preamble=["Échantillon pour vérifier le classement par mots-clés (hypothèse)",
                            "cible_verifiee : cabinet / labo / autre, à remplir à la main"])
        res[dep] = r
    for t in ("_b", "_s"):
        con.execute(f"DROP TABLE IF EXISTS {t}")
    return res


def write_note(pr: Perimetre, depts: list[str], lines: dict, rates: list[dict], siret_motifs: dict,
               diffs: dict, bod: dict, stats: dict, out_dir: Path, network: bool, path: Path = NOTE,
               ameli_motifs: dict | None = None) -> Path:
    L: list[str] = []
    add = L.append
    add("# Phase A — Mesures de la correction gratuite (plan A3 et A3 bis)")
    add("")
    add(f"Généré le {date_courte(date.today().isoformat())} par `uv run prospection mesure --depts {','.join(depts)}`. "
        f"Extraction RPPS du {date_courte(pr.snapshot)}"
        + (f", comparée à celle du {date_courte(pr.previous)}" if pr.previous else " (une seule extraction)")
        + f". Archive depuis le {date_courte(pr.archive_start)}."
        + (f" {pr.sources.get('FINESS_libelle') or 'FINESS du ' + date_courte(pr.sources['FINESS'])}."
           if "FINESS" in pr.sources else "")
        + (f" Annuaire santé Ameli du {date_courte(pr.sources['Ameli'])}." if "Ameli" in pr.sources else ""))
    add(f"Échantillons à vérifier à la main : `{out_dir.relative_to(DATA_DIR.parent) if out_dir.is_relative_to(DATA_DIR.parent) else out_dir}/` "
        "(git-ignoré, données nominatives). Ce fichier ne contient que des comptages.")
    if not network:
        add("")
        add("**Mesure hors ligne** : appels à l'API et contrôles MX limités aux caches existants.")
    add("")
    add("## Contrôle de cohérence avec la mesure du 22/11/2026 (lignes d'activité, France)")
    add("")
    n = lines["avec_structure"]
    add("| Mesure | Lignes | Taux |")
    add("|---|---|---|")
    add(f"| Lignes chirurgien-dentiste | {lines['lignes']} | — |")
    add(f"| … avec structure | {n} | {_pct(n, lines['lignes'])} des lignes |")
    for k, lib in (("telephone", "téléphone"), ("email", "e-mail"), ("siret", "SIRET du site"),
                   ("mode_exercice", "mode d'exercice renseigné")):
        add(f"| … avec {lib} | {lines[k]} | {_pct(lines[k], n)} des lignes avec structure |")
    add("")
    add("Le mode d'exercice est renseigné sur toutes les lignes du fichier téléchargé : le « mode d'exercice "
        "vide » noté dans le dossier (§3.4) vient de l'API tabulaire, pas de l'extraction.")
    add("")
    add("## Remplissage par étape (périmètre complet : individuels, groupes, sociétés, centres)")
    add("")
    add("Unités : **structures** RPPS et **sites distincts** (même SIRET, ou même adresse avec numéro de voie). "
        "Un site « a » un champ si au moins une de ses structures l'a. Étapes cumulatives. "
        f"L'API SIRET n'est appelée que pour les départements mesurés ({', '.join(depts)}) : "
        "la ligne France ne la reflète pas.")
    for dep in depts + ["France"]:
        rs = [r for r in rates if r["dep"] == dep]
        if not rs:
            continue
        add("")
        add(f"### {('Département ' + dep) if dep != 'France' else 'France entière'} "
            f"— {rs[0]['n']} structures, {rs[0]['sites']} sites distincts")
        add("")
        add("| Étape | Téléphone (structures) | Téléphone (sites) | E-mail (sites) | SIRET (structures) | SIRET (sites) |")
        add("|---|---|---|---|---|---|")
        for r in rs:
            add(f"| {r['etape'].libelle} | {_pct(r['tel'], r['n'])} | {_pct(r['sites_tel'], r['sites'])} | "
                f"{_pct(r['sites_mail'], r['sites'])} | {_pct(r['siret'], r['n'])} | {_pct(r['sites_siret'], r['sites'])} |")
        last = rs[-1]
        tel = 100 * last["sites_tel"] / last["sites"] if last["sites"] else 0
        if dep != "France":
            verdict = "**sous le seuil**" if tel < SEUIL_TELEPHONE else "au-dessus du seuil"
            add("")
            add(f"Téléphone après correction : {f'{tel:.1f}'.replace('.', ',')} % des sites, {verdict} hypothétique de "
                f"{SEUIL_TELEPHONE:.0f} % (§6 : recadrage si en dessous).")
    add("")
    add("### Détail des étapes")
    add("")
    add(f"- Propagation dans un même site (lien strict : même SIRET, ou même adresse et un praticien commun) : "
        f"{stats['propagation']['telephone']} téléphones, {stats['propagation']['email']} e-mails ajoutés (France).")
    if "finess" in stats:
        add(f"- FINESS, centres de santé sans valeur RPPS : {stats['finess']['telephone']} téléphones, "
            f"{stats['finess']['siret']} SIRET ajoutés (France).")
        if stats["finess"].get("gestionnaire"):
            add(f"- Standard de l'organisme gestionnaire (FINESS, entité juridique) : {stats['finess']['gestionnaire']} "
                "centres (France), livré dans « telephone_gestionnaire », **non compté** dans le téléphone.")
    if "ameli" in stats:
        a = stats["ameli"]
        add(f"- Annuaire santé Ameli (structures sans téléphone RPPS ; nom, premier prénom et code postal, puis "
            f"adresse concordante) : {a['telephone']} téléphones, {a['propagation']} propagés dans le même site "
            f"(France).")
        if ameli_motifs:
            motifs_a = [m for m in ameli_enrich.MOTIFS if any(m in d for d in ameli_motifs.values())]
            add("")
            add("| Département | " + " | ".join(motifs_a) + " |")
            add("|---|" + "---|" * len(motifs_a))
            for dep, d in ameli_motifs.items():
                add(f"| {dep} | " + " | ".join(str(d.get(m, 0)) for m in motifs_a) + " |")
            add("")
    if stats.get("manuel") and any(stats["manuel"].values()):
        m = stats["manuel"]
        add(f"- Vérification manuelle (`data/contacts-manuels.csv`, confiance B) : {m['ajoutes']} valeurs ajoutées, "
            f"{m['invalides']} invalidées, {m['rejetes']} lignes rejetées, {m['conflits']} désaccords avec une "
            "valeur officielle (France).")
    add("- Contrôle : un téléphone invalide, un e-mail mal formé, MSSanté ou sans enregistrement MX ne sont pas livrés.")
    if siret_motifs:
        add("- API Recherche d'entreprises (structures sans SIRET, hors centres) :")
        add("")
        add("| Département | " + " | ".join(sorted({m for d in siret_motifs.values() for m in d})) + " |")
        motifs = sorted({m for d in siret_motifs.values() for m in d})
        add("|---|" + "---|" * len(motifs))
        for dep, d in siret_motifs.items():
            add(f"| {dep} | " + " | ".join(str(d.get(m, 0)) for m in motifs) + " |")
    add("")
    add("## Comparaison d'extractions (structures)")
    add("")
    if diffs:
        add(f"Entre le {date_courte(pr.previous)} et le {date_courte(pr.snapshot)}. Le délai avant « disparu » "
            "(2 à 3 jours d'absence, §3.6) n'est pas encore appliqué : ces chiffres sont bruts.")
        add("")
        add("| Zone | nouveau | déménagé | disparu | existant |")
        add("|---|---|---|---|---|")
        for dep in depts + ["France"]:
            d = diffs.get(dep, {})
            add(f"| {dep} | {d.get('nouveau', 0)} | {d.get('déménagé', 0)} | {d.get('disparu', 0)} | {d.get('existant', 0)} |")
    else:
        add("Une seule extraction archivée : pas de comparaison.")
    add("")
    add("## BODACC — repère de test, non livré (A3 bis)")
    add("")
    p0, p1 = bod.get("periode", (None, None))
    add(f"Annonces archivées du {p0} au {p1} ; fenêtre de jointure : {BODACC_MOIS} mois ; concordance : "
        f"{CONCORDANCE_MOIS} mois. Classement cabinet / labo / autre par mots-clés : **hypothèse**. "
        "Annonces annulées exclues.")
    add("")
    add("| Indicateur | " + " | ".join(depts) + " |")
    add("|---|" + "---|" * len(depts))

    def row(label, fn):
        add(f"| {label} | " + " | ".join(fn(bod[d]) for d in depts) + " |")

    row("Sites avec SIREN, avant / après l'étape SIRET",
        lambda r: f"{_pct(r['sites_siren_rpps'], r['sites'])} / {_pct(r['sites_siren'], r['sites'])}")
    row(f"Sites avec ≥ 1 annonce ({BODACC_MOIS} mois), avant / après",
        lambda r: f"{r['sites_annonce_rpps']} / {r['sites_annonce']}")
    if pr.previous:
        row("Structures « nouveau » avec création, immatriculation ou vente",
            lambda r: f"{r['nouveaux_annonce']} sur {r['nouveaux']}")
        row("Structures « disparu » avec radiation ou procédure collective",
            lambda r: f"{r['disparus_annonce']} sur {r['disparus']}")
        row("Délai annonce → apparition dans l'archive (jours)",
            lambda r: (", ".join(map(str, sorted(r["delais_jours"]))) or "—")
            + (f" ; {r['anterieurs_archive']} antérieure(s) à l'archive" if r["anterieurs_archive"] else ""))
    row(f"Créations « cabinet » sans SIREN dans le RPPS ({CONCORDANCE_MOIS} mois)", lambda r: str(r["bodacc_seul"]))
    row("Annonces tirées pour vérifier le classement", lambda r: str(r["classement_echantillon"]))
    add("")
    add("Lecture (seuil **hypothétique**) : l'option « alerte reprises et cessions » n'est proposée en conversation "
        "que si le BODACC précède le RPPS de plusieurs jours sur une part notable des créations, ou confirme une "
        "part notable des « disparu ». Avec deux extractions à un jour d'écart, la concordance et les délais sont "
        "presque vides : relancer chaque semaine. Échantillons « BODACC seul » et classement : à vérifier à la main.")
    add("")
    add("## À reporter dans le dossier")
    add("")
    add("- Taux de remplissage **par structure et par site** (le dossier ne donne que des lignes d'activité).")
    add("- Mode d'exercice renseigné dans l'extraction (correction du §3.4, « Limites »).")
    add("- Nombre réel de sites distincts (le dossier estime 30 000 à 38 000 d'après les fichiers concurrents).")
    add("- Effet réel de chaque étape gratuite (§3.4, « Degré de correction attendu ») et statut du point 11 (section 0).")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path


def run_mesure(depts: list[str], *, network: bool = True, siret: bool = True, note: Path | None = None,
               out_root: Path | None = None) -> Path:
    pr = prepare()
    out_dir = (out_root or DATA_DIR / "out" / "mesure") / pr.snapshot
    out_dir.mkdir(parents=True, exist_ok=True)
    stats = run(pr, departements=depts, network=network, siret=siret)
    lines = national_lines(next(s for s in rpps.snapshots() if s.name == pr.snapshot))
    rates = step_rates(pr, depts)
    motifs = {}
    for dep, motif, n in pr.con.execute("""
        SELECT s.departement, e.motif, count(*) FROM siret_essais e JOIN structures s USING (id_structure)
        GROUP BY ALL ORDER BY 1, 2
    """).fetchall():
        motifs.setdefault(dep, {})[motif] = n
    ameli_motifs: dict = {}
    if "ameli" in stats:
        codes = ", ".join(f"'{d}'" for d in depts)
        for dep, motif, n in pr.con.execute(f"""
            SELECT s.departement, e.motif, count(*) FROM ameli_essais e JOIN structures s USING (id_structure)
            WHERE s.departement IN ({codes}) GROUP BY ALL ORDER BY 1, 2
        """).fetchall():
            ameli_motifs.setdefault(dep, {})[motif] = n
    diffs = diff_counts(pr, depts)
    try:
        bod = bodacc_indicators(pr, depts, out_dir)
    except FileNotFoundError as exc:
        log.warning("%s", exc)
        bod = {d: {} for d in depts}
    return write_note(pr, depts, lines, rates, motifs, diffs, bod, stats, out_dir, network, note or NOTE,
                      ameli_motifs)
