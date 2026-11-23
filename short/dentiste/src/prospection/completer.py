"""Liste des sites encore sans téléphone, à vérifier à la main (``prospection a-completer``).

Sortie : ``data/out/a-completer/<extraction>/a-completer-<zone>.xlsx``. Les centres de santé
sont regroupés par organisme gestionnaire (une page du gestionnaire couvre souvent plusieurs
centres). Les colonnes ``valeur``, ``source_url`` et ``date_verification`` sont à recopier
dans ``data/contacts-manuels.csv`` après vérification : rien n'est rempli automatiquement.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from openpyxl import Workbook

from . import DATA_DIR
from .enrich import manuel
from .export import add_cover_sheet, add_table_sheet, date_courte
from .fichier import COLUMNS, Zone, compute

COLONNES = ["id_structure", "groupe_id", "type_structure", "raison_sociale", "adresse", "code_postal", "commune",
            "finess_site", "siret", "praticiens", "gestionnaire", "telephone_gestionnaire", "motif_ameli",
            "champ", "valeur", "action", "motif", "source_url", "date_verification"]


def lignes(zone: Zone, *, centres: bool = False, network: bool = False) -> tuple[list[list], object]:
    pr, rows, _ = compute(zone, network=network)
    idx = {c: i for i, c in enumerate(COLUMNS)}
    motifs = dict(pr.con.execute("SELECT id_structure, motif FROM ameli_essais").fetchall())
    avec_tel = {r[idx["groupe_id"]] for r in rows if r[idx["telephone"]]}
    out = []
    for r in rows:
        if r[idx["groupe_id"]] in avec_tel:                     # le site a déjà un numéro
            continue
        if centres and r[idx["est_centre"]] != "oui":
            continue
        out.append([r[idx[c]] for c in COLONNES[:12]] + [motifs.get(r[idx["id_structure"]]),
                                                        "telephone", None, "ajouter", None, None, None])
    gest, rs = COLONNES.index("gestionnaire"), COLONNES.index("raison_sociale")
    out.sort(key=lambda r: (r[gest] is None, r[gest] or "", r[COLONNES.index("code_postal")] or "", r[rs] or ""))
    return out, pr


def ecrire(zone: Zone, *, centres: bool = False, network: bool = False, out_dir: Path | None = None) -> Path:
    rows, pr = lignes(zone, centres=centres, network=network)
    out = out_dir or DATA_DIR / "out" / "a-completer" / pr.snapshot
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"a-completer-{zone.slug}{'-centres' if centres else ''}.xlsx"
    wb = Workbook()
    add_cover_sheet(wb, "Lisez-moi", [
        ("Objet", "Sites sans téléphone après toutes les sources officielles ; à vérifier à la main."),
        ("Extraction RPPS", date_courte(pr.snapshot)),
        ("Généré le", date_courte(date.today().isoformat())),
        ("Lignes", str(len(rows))),
        ("Où chercher", "Centres de santé : site public de l'organisme gestionnaire (colonne « gestionnaire »), "
                        "ou fichier qu'il transmet avec une autorisation écrite. Jamais Google, Pages Jaunes, "
                        "Doctolib ni l'annuaire de l'Ordre."),
        ("Ensuite", f"Recopier chaque valeur vérifiée dans {manuel.FICHIER.name} (colonnes champ, valeur, action, "
                    f"motif, source_url, date_verification, auteur). Motifs admis : {' ; '.join(manuel.MOTIFS)}."),
        ("Cabinets libéraux", "La plupart n'ont publié aucun numéro dans l'annuaire Ameli (« motif_ameli »). "
                              "Ne pas chercher un numéro non publié ; un retour client reste possible."),
    ])
    add_table_sheet(wb, "À compléter", COLONNES, rows, widths={"raison_sociale": 32, "adresse": 30,
                                                                "praticiens": 30, "gestionnaire": 30,
                                                                "source_url": 40},
                    choices={"motif": manuel.MOTIFS, "action": manuel.ACTIONS})
    wb.save(path)
    manuel.ensure_file()
    return path
