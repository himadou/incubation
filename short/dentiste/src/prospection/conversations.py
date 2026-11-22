"""Tableur de suivi des 30 conversations du test de demande (docs/script-conversations.md, §7–8).

Depuis le plan v5, la **base locale** (``store``, table ``conversation``) est la seule source : le
tableur est un **export** (``exporter``), à ouvrir ou partager, dont les modifications ne sont pas
relues. Il contient des données personnelles (prospects) : il est écrit sous ``data/`` (non versionné).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from . import DATA_DIR
from .export import add_cover_sheet, add_table_sheet

CHEMIN = DATA_DIR / "conversations" / "suivi-conversations.xlsx"
OBJECTIF = 30
SEUIL_GO = 3

SEGMENTS = {"labo": 15, "agent": 6, "freelance": 3, "prestataire RDV": 3, "agence": 3}
PREVENTE = ["non", "devis envoyé", "devis signé", "payé"]
PREVENTE_COMPTEE = ("devis signé", "payé")
OBJECTIONS = ["prix", "téléphone", "zone", "confiance", "timing", "besoin", "autre", "aucune"]
OUI_NON = ["oui", "non", "neutre"]
FREQUENCES = ["quotidienne", "hebdomadaire", "mensuelle", "jamais"]
ACTIONS = ["relancer", "envoyer extrait", "envoyer documentation", "relancer devis", "rien"]
CANAUX = ["LinkedIn", "annuaire", "recommandation", "courriel", "téléphone", "autre"]

# (colonne, largeur) — ordre de la fiche de notes du script, §7
COLONNES = [
    ("n°", 5), ("date", 11), ("segment", 16), ("entreprise", 24), ("interlocuteur", 20), ("courriel", 26), ("telephone", 15), ("zone", 14),
    ("sites_zone", 10), ("prix_annonce", 11), ("canal_origine", 14), ("cinq_derniers_cabinets", 40),
    ("delai_connaissance_installation", 22), ("fichier_deja_achete", 20), ("prix_paye", 10),
    ("temps_prospection_mois", 14), ("valeur_cabinet_an", 16), ("zone_voulue", 16), ("interets", 24),
    ("frequence", 13), ("interet_alerte_cessions", 12), ("interet_licence", 12), ("utile", 30), ("manque", 30),
    ("reaction_prix", 36), ("objection_principale", 14), ("prevente", 14), ("montant", 10),
    ("recommandations", 24), ("opposition", 11), ("prochaine_action", 22), ("date_relance", 11),
    ("relance_envoyee", 11), ("notes", 40),
]
CHOIX = {
    "segment": list(SEGMENTS), "canal_origine": CANAUX, "frequence": FREQUENCES,
    "interet_alerte_cessions": OUI_NON, "interet_licence": OUI_NON, "objection_principale": OBJECTIONS,
    "prevente": PREVENTE, "opposition": ["oui", "non"], "relance_envoyee": ["oui", "non"],
    "prochaine_action": ACTIONS,
}


def _col(name: str) -> str:
    return get_column_letter([c for c, _ in COLONNES].index(name) + 1)


def build(path: Path | None = None, *, force: bool = False, lignes: list[dict] | None = None) -> Path:
    """Tableur vide (30 lignes numérotées), ou rempli avec ``lignes`` (format ``store.lignes_conversations``)."""
    path = path or CHEMIN
    if path.exists() and not force:
        raise FileExistsError(f"{path} existe déjà (il contient peut-être vos notes) ; --force pour le remplacer")
    wb = Workbook()
    add_cover_sheet(wb, "Lisez-moi", [
        ("Objet", "Suivi des 30 conversations du test de demande (dossier v4.2, §6 J5–14)."),
        ("Guide", "docs/script-conversations.md : questions A à E, objections, à ne pas dire."),
        ("Prévente", "Seuls « devis signé » et « payé » comptent. « Devis envoyé » n'est pas une prévente."),
        ("Décision", f"GO si ≥ {SEUIL_GO} préventes sur {OBJECTIF} ; AJUSTER si 1 ou 2 ; STOP si 0 (onglet Synthèse)."),
        ("Opposition", "« oui » = la personne refuse d'être recontactée : ne plus la contacter, par aucun canal."),
        ("Confidentialité", "Données personnelles de prospects : ne pas partager ni versionner ce fichier. "
                            "Le report dans le dossier se fait sans nom (onglet Synthèse seulement)."),
        ("Créé le", date.today().strftime("%d/%m/%Y")),
        ("Source", "Export de la base locale (data/app.sqlite) : les modifications faites dans ce tableur ne "
                   "sont pas relues ; saisir dans l'interface ou l'API." if lignes else "Tableur vierge."),
    ])
    if lignes:
        rows = [[int(r["n°"])] + [r.get(c) or None for c, _ in COLONNES[1:]] for r in lignes]
        dernier = max(int(r["n°"]) for r in lignes)
        rows += [[i] + [None] * (len(COLONNES) - 1) for i in range(dernier + 1, max(OBJECTIF, dernier) + 1)]
    else:
        rows = [[i] + [None] * (len(COLONNES) - 1) for i in range(1, OBJECTIF + 1)]
    ws = add_table_sheet(wb, "Conversations", [c for c, _ in COLONNES], rows,
                         widths=dict(COLONNES), choices=CHOIX)
    for name in ("date", "date_relance"):
        for r in range(2, 201):
            ws[f"{_col(name)}{r}"].number_format = "DD/MM/YYYY"
    _synthese(wb)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def _synthese(wb: Workbook) -> None:
    ws = wb.create_sheet("Synthèse")
    rng = lambda name: f"Conversations!{_col(name)}2:{_col(name)}200"  # noqa: E731
    seg, prev, obj = rng("segment"), rng("prevente"), rng("objection_principale")
    tenues = f'COUNTIF({rng("date")},"<>")'
    preventes = "+".join(f'COUNTIF({prev},"{p}")' for p in PREVENTE_COMPTEE)
    ws.column_dimensions["A"].width = 34
    for c in "BCDE":
        ws.column_dimensions[c].width = 16
    bold = Font(bold=True)

    ws.append(["Indicateur", "Valeur"])
    for label, formula in [
        ("Conversations tenues (date remplie)", f"={tenues}"),
        ("Préventes (devis signé + payé)", f"={preventes}"),
        ("Montant prévendu (€ HT)", f'=SUMIF({prev},"devis signé",{rng("montant")})'
                                     f'+SUMIF({prev},"payé",{rng("montant")})'),
        ("Devis envoyés, sans réponse", f'=COUNTIF({prev},"devis envoyé")'),
        ("Oppositions", f'=COUNTIF({rng("opposition")},"oui")'),
        ("Intérêt alerte reprises et cessions (oui)", f'=COUNTIF({rng("interet_alerte_cessions")},"oui")'),
        ("Intérêt licence multi-clients (oui)", f'=COUNTIF({rng("interet_licence")},"oui")'),
        ("Décision", f'=IF(B3>={SEUIL_GO},"GO",IF(B3>=1,"AJUSTER",IF(B2>={OBJECTIF},"STOP","en cours")))'),
    ]:
        ws.append([label, formula])
    for r in range(1, ws.max_row + 1):
        ws.cell(r, 1).font = bold
    ws["B9"].font = bold

    ws.append([])
    ws.append(["Segment", "Objectif", "Tenues", "Préventes"])
    for cell in ws[ws.max_row]:
        cell.font = bold
    for s, objectif in SEGMENTS.items():
        r = ws.max_row + 1
        prev_seg = "+".join(f'COUNTIFS({seg},A{r},{prev},"{p}")' for p in PREVENTE_COMPTEE)
        ws.append([s, objectif, f'=COUNTIFS({seg},A{r},{rng("date")},"<>")', f"={prev_seg}"])

    ws.append([])
    ws.append(["Objection principale", "Nombre"])
    for cell in ws[ws.max_row]:
        cell.font = bold
    for o in OBJECTIONS:
        r = ws.max_row + 1
        ws.append([o, f"=COUNTIF({obj},A{r})"])


def exporter(con=None, path: Path | None = None) -> Path:
    """Export daté du suivi depuis la base locale (la base reste la seule source)."""
    from . import store

    con = con or store.connect()
    path = path or DATA_DIR / "out" / "conversations" / f"suivi-conversations-{date.today().isoformat()}.xlsx"
    return build(path, force=True, lignes=store.lignes_conversations(con))
