"""Pack de lancement (§3.4, documents P1 à P5) pour un laboratoire, en une commande.

Entrée : ``data/clients/<slug>/labo.toml`` (modèle : ``templates/labo.example.toml``) et,
s'il existe, ``data/clients/<slug>/opposition.csv`` (colonnes ``rpps``, ``id_structure``, ``siret``,
séparateur « ; » ; une seule colonne remplie suffit).
Sortie : ``data/clients/<slug>/packs/<AAAA-MM-JJ>/``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import duckdb
from openpyxl import Workbook
from openpyxl.styles import Font

from . import DATA_DIR
from .diff import compare
from .documents import date_fr, load_toml, render_html, render_text, write_docx, write_pdf
from .export import date_courte, add_cover_sheet, add_table_sheet, source_mention, write_csv
from .ingest import bodacc, rpps
from .qualify import qualify
from .score import WEIGHTS, cabinets

log = logging.getLogger(__name__)

STATUTS_CONTACT = ["à contacter", "courrier envoyé", "appelé", "RDV obtenu", "visite faite",
                   "commande", "pas intéressé", "opposition"]
LISTE_COLUMNS = [
    ("code", "Référence"), ("score", "Priorité"), ("statut", "Statut RPPS"), ("nom_cabinet", "Cabinet"),
    ("type_structure", "Type"), ("decideurs", "Décideurs"), ("nb_decideurs", "Nb décideurs"),
    ("nb_collaborateurs", "Nb collaborateurs"), ("specialites", "Spécialités"), ("adresse", "Adresse"),
    ("complement_adresse", "Complément"), ("code_postal", "Code postal"), ("commune", "Commune"),
    ("distance_km", "Distance (km)"), ("telephone", "Téléphone"), ("email", "Courriel"),
    ("bodacc_signal", "Signal BODACC"), ("bodacc_date", "Date BODACC"), ("raisons_sociales", "Raisons sociales"),
    ("siret", "SIRET"), ("finess_site", "FINESS"), ("statut_contact", "Statut de contact"),
]


@dataclass
class Context:
    con: duckdb.DuckDBPyConnection
    snapshot: str
    old_snapshot: str | None


def prepare(con: duckdb.DuckDBPyConnection | None = None) -> Context:
    """Qualifie la dernière extraction, la compare à la précédente, charge le BODACC."""
    con = con or duckdb.connect()
    snaps = rpps.snapshots()
    if not snaps:
        raise FileNotFoundError("Aucune extraction RPPS archivée : lancer `prospection archive --source rpps`")
    qualify(con, snaps[-1])
    old = None
    if len(snaps) > 1:
        old = snaps[-2]
        qualify(con, old, prefix="old_")
        compare(con, "old_sites", "sites")
    bodacc.load_notices(con)
    return Context(con, snaps[-1].name, old.name if old else None)


def load_opposition(con: duckdb.DuckDBPyConnection, path: Path | None) -> str | None:
    if not path or not path.exists():
        return None
    p = str(path).replace("'", "''")
    con.execute(f"""
        CREATE OR REPLACE TABLE opposition AS
        SELECT nullif(trim(rpps), '') AS rpps, nullif(trim(id_structure), '') AS id_structure,
               nullif(replace(trim(siret), ' ', ''), '') AS siret
        FROM read_csv('{p}', delim=';', header=true, all_varchar=true,
                      columns={{'rpps': 'VARCHAR', 'id_structure': 'VARCHAR', 'siret': 'VARCHAR'}},
                      null_padding=true, comment='#')
    """)
    return "opposition"


def _names(con: duckdb.DuckDBPyConnection) -> dict[str, str]:
    rows = con.sql("SELECT DISTINCT rpps, prenom, nom FROM activites WHERE decideur").fetchall()
    return {r: f"{(p or '').title()} {(n or '').upper()}".strip() for r, p, n in rows}


def _distance_txt(km: float) -> str:
    return "moins de 2 km" if km < 2 else f"{round(km)} km"


def _salutation(c: dict) -> str:
    n = len(c["decideurs_liste"])
    return "Madame, Monsieur" if n == 0 else ("Docteur" if n == 1 else "Docteurs")


def fetch_cabinets(ctx: Context, *, lab_commune: str, rayon_km: float, prefix: str,
                   opposition: Path | None = None) -> list[dict]:
    opp = load_opposition(ctx.con, opposition)
    cabinets(ctx.con, lab_commune=lab_commune, rayon_km=rayon_km,
             statut_table="diff" if ctx.old_snapshot else None, opposition=opp)
    rel = ctx.con.sql("SELECT * FROM cabinets")
    cols = rel.columns
    names = _names(ctx.con)
    out = []
    for i, row in enumerate(rel.fetchall(), start=1):
        c = dict(zip(cols, row))
        c["code"] = f"{prefix}-{i:03d}"
        c["decideurs_liste"] = sorted({names[r] for r in c["rpps_decideurs"] if r in names})
        c["decideurs"] = ", ".join(c["decideurs_liste"])
        c["salutation"] = _salutation(c)
        c["distance_txt"] = _distance_txt(c["distance_km"])
        c["statut_contact"] = "à contacter"
        out.append(c)
    return out


def write_liste(path: Path, cabs: list[dict], *, labo: dict, zone: dict, ctx: Context) -> Path:
    """P1 : liste qualifiée (XLSX avec feuille de garde + CSV)."""
    wb = Workbook()
    comparaison = (f"comparée à l'extraction du {ctx.old_snapshot}" if ctx.old_snapshot
                   else "une seule extraction disponible : statut « non comparé » (nouveaux installés au prochain suivi)")
    add_cover_sheet(wb, "Lisez-moi", [
        ("Laboratoire", labo["nom"]),
        ("Zone", f"{zone['rayon_km']} km autour de {labo['commune']} ({len(cabs)} cabinets)"),
        ("Mise à jour", date_fr()),
        ("Source", source_mention(ctx.snapshot) + f" ; {comparaison}. BODACC (DILA), 12 derniers mois."),
        ("Unité", "Un cabinet = une adresse. Un cabinet peut regrouper plusieurs structures RPPS (cabinet individuel, SELARL…)."),
        ("Décideurs", "Chirurgiens-dentistes libéraux titulaires ou associés, activité de soin standard (remplaçants exclus)."),
        ("Statut RPPS", "nouveau : décideur absent de l'extraction précédente ; déménagé : décideur présent ailleurs ; existant ; non comparé."),
        ("Priorité", "Score indicatif (hypothèse, à ajuster selon vos résultats) : nouveauté, signal BODACC, distance, nombre de décideurs, "
                     f"spécialité. Poids : {WEIGHTS}"),
        ("Référence", "Code à citer par le cabinet (« référence PRO-001 ») : sert à mesurer ce qui marche."),
        ("Règles", "Aucun cadeau ni avantage au dentiste. Respecter toute demande d'opposition le jour même (voir kit RGPD)."),
    ])
    keys = [k for k, _ in LISTE_COLUMNS]
    rows = [[c.get(k) for k in keys] for c in cabs]
    add_table_sheet(wb, "Cabinets", [h for _, h in LISTE_COLUMNS], rows,
                    widths={"Cabinet": 30, "Décideurs": 34, "Adresse": 30, "Raisons sociales": 30, "Spécialités": 22},
                    choices={"Statut de contact": STATUTS_CONTACT})
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    write_csv(path.with_suffix(".csv"), [h for _, h in LISTE_COLUMNS], rows, preamble=[source_mention(ctx.snapshot)])
    return path


def write_suivi(path: Path, cabs: list[dict]) -> Path:
    """P4 : tableau de suivi (relances J+7 / J+21, statuts, sources, opposition, indicateurs)."""
    wb = Workbook()
    wb.remove(wb.active)
    cols = ["Référence", "Priorité", "Cabinet", "Décideurs", "Commune", "Téléphone", "Courriel",
            "Courrier envoyé le", "Appel J+7", "Relance J+21", "Statut de contact", "Date du dernier contact",
            "Résultat / notes", "Comment nous avez-vous connus ?"]
    rows = []
    for i, c in enumerate(cabs, start=2):
        rows.append([c["code"], c["score"], c["nom_cabinet"], c["decideurs"], c["commune"], c["telephone"],
                     c["email"], None, f'=IF(H{i}="","",H{i}+7)', f'=IF(H{i}="","",H{i}+21)',
                     "à contacter", None, None, None])
    ws = add_table_sheet(wb, "Suivi", cols, rows,
                         widths={"Cabinet": 28, "Décideurs": 30, "Résultat / notes": 40,
                                 "Comment nous avez-vous connus ?": 28},
                         choices={"Statut de contact": STATUTS_CONTACT,
                                  "Comment nous avez-vous connus ?": ["courrier", "appel", "courriel", "visite",
                                                                      "bouche-à-oreille", "salon", "autre"]})
    for row in ws.iter_rows(min_row=2, min_col=8, max_col=10):
        for cell in row:
            cell.number_format = "DD/MM/YYYY"
    add_table_sheet(wb, "Opposition", ["Date", "Référence", "Cabinet", "Praticien", "RPPS", "Canal", "Remarque"], [],
                    choices={"Canal": ["courrier", "téléphone", "courriel", "visite"]})
    ind = wb.create_sheet("Indicateurs")
    ind.column_dimensions["A"].width = 34
    for label, formula in [
        ("Courriers envoyés", '=COUNTA(Suivi!H2:H2000)'),
        ("Appels faits", '=COUNTIF(Suivi!K2:K2000,"appelé")+COUNTIF(Suivi!K2:K2000,"RDV obtenu")'
                         '+COUNTIF(Suivi!K2:K2000,"visite faite")+COUNTIF(Suivi!K2:K2000,"commande")'),
        ("Demandes reçues (source renseignée)", '=COUNTA(Suivi!N2:N2000)'),
        ("Rendez-vous obtenus", '=COUNTIF(Suivi!K2:K2000,"RDV obtenu")+COUNTIF(Suivi!K2:K2000,"visite faite")'
                                '+COUNTIF(Suivi!K2:K2000,"commande")'),
        ("Visites faites", '=COUNTIF(Suivi!K2:K2000,"visite faite")+COUNTIF(Suivi!K2:K2000,"commande")'),
        ("Commandes", '=COUNTIF(Suivi!K2:K2000,"commande")'),
        ("Oppositions", '=COUNTA(Opposition!A2:A2000)'),
    ]:
        ind.append([label, formula])
        ind.cell(ind.max_row, 1).font = Font(bold=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def build(labo_path: Path, *, ctx: Context | None = None, out_dir: Path | None = None,
          docx: bool = True) -> Path:
    cfg = load_toml(labo_path)
    labo, zone = cfg["labo"], cfg["zone"]
    client_dir = labo_path.parent
    vendeur_path = DATA_DIR / "vendeur.toml"
    vendeur = load_toml(vendeur_path)["vendeur"] if vendeur_path.exists() else {"nom": "[Prestataire]"}
    ctx = ctx or prepare()
    out = out_dir or client_dir / "packs" / date.today().isoformat()
    cabs = fetch_cabinets(ctx, lab_commune=labo["commune_insee"], rayon_km=zone["rayon_km"],
                          prefix=zone.get("code_prefixe", "PRO"), opposition=client_dir / "opposition.csv")
    if not cabs:
        raise ValueError(f"Aucun cabinet à moins de {zone['rayon_km']} km de {labo['commune']}")
    source = f"RPPS – Annuaire Santé, extraction du {date_courte(ctx.snapshot)}"
    common = {"labo": labo, "vendeur": vendeur, "source": source, "date": date_fr()}

    # P1 liste, P4 suivi
    write_liste(out / "P1-liste-qualifiee.xlsx", cabs, labo=labo, zone=zone, ctx=ctx)
    write_suivi(out / "P4-tableau-de-suivi.xlsx", cabs)

    # P2 courriers : prioritaires seulement
    prio = cabs[: zone.get("courriers_max", 40)]
    groups = {
        "nouvelle-installation": [c for c in prio if c["statut"] in ("nouveau", "déménagé")],
        "presentation": [c for c in prio if c["statut"] not in ("nouveau", "déménagé")],
    }
    for name, group in groups.items():
        if not group:
            continue
        html = render_html(f"courrier-{name}.html.j2", cabinets=group, **common)
        write_pdf(html, out / "P2-courriers" / f"courriers-{name}.pdf")
        if docx:
            write_docx(html, out / "P2-courriers" / f"courriers-{name}.docx")
    emails = [render_text("email.txt.j2", c=c, **common) for c in prio if c.get("email")]
    modele_email = render_text("email.txt.j2", c={**prio[0], "statut": "existant"}, **common)
    (out / "P2-courriers").mkdir(parents=True, exist_ok=True)
    (out / "P2-courriers" / "modele-courriel.txt").write_text(modele_email, encoding="utf-8")
    if emails:
        sep = "\n\n" + "=" * 72 + "\n\n"
        (out / "P2-courriers" / "courriels-a-envoyer.txt").write_text(sep.join(emails), encoding="utf-8")

    # P3 script, P5 kit RGPD
    for code, tpl in (("P3-script-appel", "script-appel.html.j2"), ("P5-kit-rgpd", "kit-rgpd.html.j2")):
        html = render_html(tpl, **common)
        write_pdf(html, out / f"{code}.pdf")
        if docx:
            write_docx(html, out / f"{code}.docx")

    (out / "LISEZ-MOI.txt").write_text(_lisez_moi(labo, zone, cabs, prio, groups, ctx), encoding="utf-8")
    return out


def _lisez_moi(labo, zone, cabs, prio, groups, ctx) -> str:
    n_new = sum(1 for c in cabs if c["statut"] in ("nouveau", "déménagé"))
    return f"""Pack de lancement — {labo['nom']}
Préparé le {date_fr()} · {source_mention(ctx.snapshot)}

Zone : {zone['rayon_km']} km autour de {labo['commune']} — {len(cabs)} cabinets, dont {n_new} nouveaux ou déménagés.
Courriers prioritaires : {len(prio)} ({len(groups['nouvelle-installation'])} « nouvelle installation », {len(groups['presentation'])} « présentation »).

P1-liste-qualifiee.xlsx   Tous les cabinets de la zone, triés par priorité (feuille « Lisez-moi » : définitions).
P2-courriers/             Courriers personnalisés prêts à imprimer (PDF) et modifiables (DOCX), courriels.
P3-script-appel.pdf       Script pour l'appel J+7 et réponses aux objections.
P4-tableau-de-suivi.xlsx  Suivi des relances (J+7, J+21), statuts, oppositions, indicateurs.
P5-kit-rgpd.pdf           Mention d'information, procédure d'opposition, règles anti-cadeaux, registre.

Mode d'emploi
1. Relire et signer les courriers ; les poster (lettre verte).
2. Saisir la date d'envoi dans P4 (colonne « Courrier envoyé le ») : les dates d'appel et de relance se calculent.
3. Appeler à J+7 avec le script ; noter chaque résultat.
4. Toute demande « ne plus me contacter » : feuille « Opposition » le jour même.
5. Demander à chaque nouveau contact « comment nous avez-vous connus ? » et la référence citée.

Rappel : aucun cadeau, aucun travail gratuit, aucun avantage au dentiste. Aucune garantie de résultat.
"""
