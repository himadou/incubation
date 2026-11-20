"""Documents de vente : offre gratuite (§3.3.1), devis (P6), fiche d'offre (phase 2)."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from . import DATA_DIR, PROJECT_ROOT
from .documents import date_fr, euros, load_toml, render_html, render_text, write_pdf
from .export import date_courte, source_mention, write_csv
from .pack import Context, prepare

EXEMPLE_LABO = {
    "nom": "[Votre laboratoire]", "adresse": "[Adresse]", "code_postal": "[CP]", "commune": "[Commune]",
    "telephone": "[Téléphone]", "email": "[Courriel]", "site_web": "", "signataire": "[Prénom Nom]",
    "fonction": "Prothésiste dentaire, gérant(e)",
    "presentation": "[Une phrase : vos spécialités, votre technique, ce qui vous distingue.]",
    "points_forts": ["[Point fort 1]", "[Point fort 2]", "[Point fort 3]"], "numerique": "",
}
EXEMPLE_CABINET = {
    "decideurs_liste": ["[Prénom NOM]"], "nom_cabinet": "[Cabinet]", "adresse": "[Adresse]",
    "complement_adresse": None, "code_postal": "[CP]", "commune": "[Commune]", "statut": "nouveau",
    "distance_txt": "[x] km", "salutation": "Docteur", "code": "PRO-001",
}
GRATUIT_COLUMNS = ["statut", "type_structure", "raison_sociale", "enseigne", "decideurs", "specialites",
                   "adresse", "complement_adresse", "code_postal", "commune", "telephone"]


def vendeur() -> dict:
    path = DATA_DIR / "vendeur.toml"
    if not path.exists():
        path = PROJECT_ROOT / "templates" / "vendeur.example.toml"
    return load_toml(path)


def gratuit(dept: str, *, demo: bool = False, ctx: Context | None = None, out_dir: Path | None = None) -> Path:
    """CSV des nouveaux praticiens d'un département + kit modèle (1 courrier, 1 courriel, 1 script).

    Sans deuxième extraction, refuse sauf ``demo`` (liste qualifiée complète, statut « non comparé »).
    """
    ctx = ctx or prepare()
    if not ctx.old_snapshot and not demo:
        raise RuntimeError("Une seule extraction RPPS archivée : pas de nouveaux praticiens mesurables. "
                           "Attendre la prochaine extraction, ou utiliser --demo.")
    out = out_dir or DATA_DIR / "out" / "gratuit" / dept / date.today().isoformat()
    if ctx.old_snapshot:
        where = "d.statut IN ('nouveau', 'déménagé')"
        join, statut = "JOIN diff d USING (id_structure)", "d.statut"
        name = f"nouveaux-praticiens-{dept}.csv"
    else:
        where, join, statut = "s.nb_decideurs > 0", "", "'non comparé'"
        name = f"praticiens-qualifies-{dept}-DEMO.csv"
    cols = ", ".join(f"s.{c}" for c in GRATUIT_COLUMNS[1:])
    rows = ctx.con.sql(f"""
        SELECT {statut}, {cols} FROM sites s {join}
        WHERE s.departement = '{dept}' AND {where} ORDER BY s.code_postal, s.commune
    """).fetchall()
    comparaison = (f"nouveaux et déménagés entre le {ctx.old_snapshot} et le {ctx.snapshot}" if ctx.old_snapshot
                   else "DÉMONSTRATION : liste qualifiée, pas encore de comparaison d'extractions")
    write_csv(out / name, GRATUIT_COLUMNS, rows, preamble=[source_mention(ctx.snapshot), comparaison])

    common = {"labo": EXEMPLE_LABO, "vendeur": vendeur()["vendeur"],
              "source": f"RPPS – Annuaire Santé, extraction du {date_courte(ctx.snapshot)}", "date": date_fr()}
    write_pdf(render_html("courrier-nouvelle-installation.html.j2", cabinets=[EXEMPLE_CABINET], **common),
              out / "modele-courrier.pdf")
    (out / "modele-courriel.txt").write_text(render_text("email.txt.j2", c=EXEMPLE_CABINET, **common), encoding="utf-8")
    write_pdf(render_html("script-appel.html.j2", **common), out / "modele-script-appel.pdf")
    return out


def devis(labo_path: Path, numero: str, *, ouverture: bool = False, suivi: bool = True,
          out_dir: Path | None = None) -> Path:
    cfg, v = load_toml(labo_path), vendeur()
    labo, zone, prix, vend = cfg["labo"], cfg["zone"], v["prix"], v["vendeur"]
    pack_prix = prix["ouverture"] if ouverture and prix.get("ouverture") else prix["pack"]
    lignes = [{"titre": "Pack de lancement" + (" — offre d'ouverture" if ouverture else ""),
               "detail": f"Zone de {zone['rayon_km']} km autour de {labo['commune']}"
                         + (" ; en échange d'un retour d'expérience à 60 jours" if ouverture else ""),
               "qte": 1, "pu": euros(pack_prix), "total": euros(pack_prix)}]
    total = pack_prix
    if suivi:
        lignes.append({"titre": "Suivi mensuel (option, sans engagement)",
                       "detail": "Nouveaux installés et déménagements du mois, courriers, relances, rapport. Facturé mensuellement.",
                       "qte": "1 mois", "pu": euros(prix["suivi"]), "total": euros(prix["suivi"])})
        total += prix["suivi"]
    today = date.today()
    html = render_html(
        "devis.html.j2", labo=labo, vendeur=vend, numero=numero, date=today.strftime("%d/%m/%Y"),
        validite=(today + timedelta(days=30)).strftime("%d/%m/%Y"), lignes=lignes, total_ht=euros(total),
        tva_txt="TVA non applicable, art. 293 B du CGI" if vend.get("franchise_tva", True) else "",
        rayon_km=zone["rayon_km"],
    )
    out = out_dir or labo_path.parent / "devis"
    return write_pdf(html, out / f"devis-{numero}.pdf")


def fiche_offre(out: Path | None = None) -> Path:
    v = vendeur()
    html = render_html("fiche-offre.html.j2", vendeur=v["vendeur"], prix=v["prix"])
    return write_pdf(html, out or DATA_DIR / "out" / "fiche-offre.pdf")
