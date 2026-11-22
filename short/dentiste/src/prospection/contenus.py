"""Contenus d'accompagnement v4.1 (§3.7) : C1 courriers modèles, C2 tableau de suivi, C3 kit.

Les courriers sont des **modèles** que le client adapte et envoie lui-même : l'auteur n'envoie rien
au nom du labo. Aucune offre d'essai, aucun cadeau, aucun avantage ; mention d'information (art. 14)
et moyen d'opposition en pied ; code à citer pour mesurer d'où viennent les contacts.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from . import DATA_DIR
from .documents import date_fr, render_html, write_docx, write_pdf
from .export import add_table_sheet

MODELES = {
    "nouvel_installe": "C1-courrier-nouvel-installe",
    "groupe": "C1-courrier-cabinet-de-groupe",
    "centre": "C1-courrier-centre-de-sante",
}
LABO_MODELE = {
    "nom": "[Votre laboratoire]", "adresse": "[Adresse]", "code_postal": "[CP]", "commune": "[Commune]",
    "telephone": "[Téléphone]", "email": "[Courriel]", "site_web": "", "signataire": "[Prénom Nom]",
    "fonction": "Prothésiste dentaire, gérant(e)",
    "presentation": "[Une phrase : vos spécialités, votre technique, ce qui vous distingue.]",
    "points_forts": ["[Point fort 1]", "[Point fort 2]", "[Point fort 3]"],
}
DESTINATAIRE_MODELE = {
    "nouvel_installe": "Docteur [Prénom NOM]",
    "groupe": "Docteurs [NOM] et [NOM]",
    "centre": "À l'attention du/de la responsable du service dentaire",
}
SOURCE = "RPPS (Annuaire Santé, Agence du Numérique en Santé)"

STATUTS = ["à contacter", "courrier envoyé", "appelé", "RDV obtenu", "visite faite", "commande",
           "pas intéressé", "opposition"]
CANAUX = ["courrier", "téléphone", "courriel", "visite"]
CONNUS = ["courrier", "appel", "courriel", "visite", "bouche-à-oreille", "salon", "autre"]
SUIVI_COLUMNS = ["Référence", "id_structure", "Cabinet", "Praticien(s)", "Commune", "Téléphone", "Courriel",
                 "Statut", "Date du dernier contact", "Canal", "Prochaine relance", "Comment nous avez-vous connus ?",
                 "Opposition reçue", "Notes"]


def courrier(modele: str, *, labo: dict | None = None, code: str = "[CODE-01]") -> str:
    if modele not in MODELES:
        raise ValueError(f"Modèle inconnu : {modele} ({', '.join(MODELES)})")
    return render_html(
        "courrier-modele.html.j2", modele=modele, labo=labo or LABO_MODELE, code=code, date=date_fr(),
        source=SOURCE, salutation="Docteur" if modele == "nouvel_installe" else "Docteurs",
        destinataire={"ligne1": DESTINATAIRE_MODELE[modele], "nom": "[Nom du cabinet]",
                      "adresse": "[Adresse]", "cp_commune": "[CP] [COMMUNE]", "commune": "[commune]"},
    )


def write_courriers(out: Path, *, modeles: list[str] | None = None, docx: bool = True) -> list[Path]:
    paths = []
    for m in modeles or list(MODELES):
        html = courrier(m)
        paths.append(write_pdf(html, out / f"{MODELES[m]}.pdf"))
        if docx:
            p = write_docx(html, out / f"{MODELES[m]}.docx")
            if p:
                paths.append(p)
    return paths


def write_suivi(path: Path, cabinets: list[dict] | None = None) -> Path:
    """C2 : tableau de suivi (à importer dans Google Sheets), onglets Opposition et Synthèse. Aucun pixel."""
    wb = Workbook()
    wb.remove(wb.active)
    rows = []
    for i, c in enumerate(cabinets or [], start=1):
        rows.append([c.get("code") or f"[CODE]-{i:02d}", c.get("id_structure"),
                     c.get("raison_sociale") or c.get("enseigne"), c.get("praticiens"), c.get("commune"),
                     c.get("telephone"), c.get("email"), "à contacter", None, None, None, None, None, None])
    ws = add_table_sheet(wb, "Suivi", SUIVI_COLUMNS, rows,
                         widths={"Cabinet": 28, "Praticien(s)": 30, "Notes": 40, "Comment nous avez-vous connus ?": 26},
                         choices={"Statut": STATUTS, "Canal": CANAUX, "Comment nous avez-vous connus ?": CONNUS,
                                  "Opposition reçue": ["oui", "non"]})
    for row in ws.iter_rows(min_row=2, max_row=max(ws.max_row, 200), min_col=9, max_col=11):
        for cell in row:
            if cell.column in (9, 11):
                cell.number_format = "DD/MM/YYYY"
    add_table_sheet(wb, "Opposition", ["Date", "Référence", "Cabinet", "Praticien", "Canal", "Remarque"], [],
                    choices={"Canal": CANAUX})
    syn = wb.create_sheet("Synthèse")
    syn.column_dimensions["A"].width = 34
    for label, formula in [
        ("Cabinets suivis", '=COUNTA(Suivi!B2:B5000)'),
        ("Courriers envoyés", '=COUNTIF(Suivi!J2:J5000,"courrier")'),
        ("Appels", '=COUNTIF(Suivi!J2:J5000,"téléphone")'),
        ("Rendez-vous obtenus", '=COUNTIF(Suivi!H2:H5000,"RDV obtenu")+COUNTIF(Suivi!H2:H5000,"visite faite")'
                                '+COUNTIF(Suivi!H2:H5000,"commande")'),
        ("Commandes", '=COUNTIF(Suivi!H2:H5000,"commande")'),
        ("Demandes avec source renseignée", '=COUNTA(Suivi!L2:L5000)'),
        ("Oppositions", '=COUNTA(Opposition!A2:A5000)'),
    ]:
        syn.append([label, formula])
        syn.cell(syn.max_row, 1).font = Font(bold=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def write_kit(path: Path, vendeur: dict) -> Path:
    return write_pdf(render_html("kit-information.html.j2", vendeur=vendeur), path)


def build(*, out_dir: Path | None = None, docx: bool = True) -> Path:
    from .vente import vendeur

    out = out_dir or DATA_DIR / "out" / "contenus" / date.today().isoformat()
    write_courriers(out, docx=docx)
    write_suivi(out / "C2-tableau-de-suivi.xlsx")
    write_kit(out / "C3-kit-information-et-opposition.pdf", vendeur()["vendeur"])
    return out
