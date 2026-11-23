"""Liste des sites encore sans téléphone, à vérifier à la main (``prospection a-completer``).

Sortie : ``data/out/a-completer/<extraction>/a-completer-<zone>.xlsx`` (+ CSV). Zone : départements,
rayon, ou **France entière** (``--national`` ; caches seulement par défaut, pas d'appel à l'API SIRET).

Chaque ligne donne ce qu'il faut pour vérifier : identité de la structure, praticiens, gestionnaire
du centre et son standard, motif Ameli, **numéros Ameli écartés** (adresse discordante ou plusieurs
numéros : à confirmer), une aide rédigée et des liens officiels (Annuaire des entreprises, FINESS).
Les colonnes à remplir portent les noms de ``data/contacts-manuels.csv`` ; ``importer`` y ajoute
les lignes remplies, après les mêmes contrôles que le pipeline. Rien n'est rempli automatiquement.

Priorités :
1. numéro Ameli trouvé mais écarté (adresse discordante, plusieurs numéros) : proposition pré-remplie
   par une règle (`regle_proposition`), importée seulement si `confirme` = « oui » ;
2. centre de santé dont le gestionnaire est connu : chercher sur son site ;
3. autre centre de santé ;
4. cabinet sans numéro publié dans Ameli : ne pas chercher un numéro non publié (retour client seulement).
"""

from __future__ import annotations

import csv
import logging
from collections import Counter
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook

from . import DATA_DIR
from .enrich import ameli as ameli_enrich
from .enrich import manuel
from .enrich.siret import address_match
from .export import add_cover_sheet, add_table_sheet, date_courte, write_csv
from .fichier import COLUMNS, Zone, compute

log = logging.getLogger(__name__)

FEUILLE = "À compléter"
INFO = ["priorite", "raison_priorite", "departement", "id_structure", "groupe_id", "type_structure",
        "raison_sociale", "enseigne", "adresse", "complement_adresse", "code_postal", "commune", "siret",
        "finess_site", "praticiens", "nb_praticiens", "gestionnaire", "telephone_gestionnaire", "motif_ameli",
        "ameli_candidats", "proposition", "regle_proposition", "aide_verification", "lien_annuaire_entreprises", "lien_finess"]
A_REMPLIR = ["confirme", "champ", "valeur", "action", "motif", "source_url", "reference_autorisation", "date_verification",
             "auteur", "commentaire"]
COLONNES = INFO + A_REMPLIR
RAISONS = {
    1: "numéro Ameli écarté par le rapprochement : à confirmer",
    2: "centre de santé : chercher sur le site du gestionnaire",
    3: "centre de santé sans gestionnaire identifié",
    4: "cabinet sans numéro publié : retour client seulement",
}
REGLE_RESTANT = "seul numéro à cette adresse une fois retirés ceux d'un autre site"
REGLE_PARTAGE = "numéro partagé par le plus de praticiens à cette adresse"
REGLE_GROUPE = "cabinet de groupe : une ligne par praticien, toutes à cette adresse (n'importe laquelle joint le cabinet)"
REGLE_DEMENAGEMENT = "seul numéro Ameli du praticien, à une autre adresse : vérifier un déménagement"
CONFIRMATIONS = ("oui", "non")
LIEN_ENTREPRISE = "https://annuaire-entreprises.data.gouv.fr/etablissement/{}"
LIEN_FINESS = "https://finess.esante.gouv.fr/fininter/jsp/actionDetailEtablissement.do?noFinessEt={}"


def zone_nationale(pr) -> Zone:
    codes = [r[0] for r in pr.con.execute(
        "SELECT DISTINCT departement FROM structures WHERE departement IS NOT NULL ORDER BY 1").fetchall()]
    return Zone(departements=codes)


def _propositions(pr, ids: set[str]) -> dict[str, tuple[str, str | None, str | None]]:
    """id_structure -> (numéros Ameli candidats, proposition, règle) pour les structures ``ids``.

    Candidats : numéros Ameli des praticiens de la structure (même nom, prénom, code postal), sauf
    ceux qui sont à l'adresse d'une autre structure RPPS du même praticien ou déjà livrés à un autre
    site. Une structure sans candidat restant n'est pas en priorité 1.
    """
    con = pr.con
    try:
        con.execute("SELECT 1 FROM ameli_ps LIMIT 1").fetchall()
    except Exception:                       # Ameli non archivé
        return {}
    index = ameli_enrich._index(con, "ameli_ps")
    autres = ameli_enrich.autres_sites(con, "structures")
    livres: dict[str, set[str]] = {}
    for sid, tel in con.execute("SELECT id_structure, telephone FROM contacts WHERE telephone IS NOT NULL").fetchall():
        livres.setdefault(ameli_enrich._digits(tel)[-9:], set()).add(sid)
    out = {}
    for sid, adresse, cp, praticiens in con.execute(
            "SELECT id_structure, adresse, code_postal, praticiens_liste FROM structures").fetchall():
        if sid not in ids:
            continue
        cands: dict[str, dict] = {}
        for p in praticiens or []:
            for a_prenom, tel, voie in index.get((ameli_enrich._plain(p["nom"]), cp or ""), []):
                d = ameli_enrich._digits(tel)
                if not d or ameli_enrich._prenom(a_prenom) != ameli_enrich._prenom(p["prenom"]):
                    continue
                if any(address_match(o, voie, cp) for o in autres.get(sid, [])) or livres.get(d[-9:], set()) - {sid}:
                    continue                                    # numéro d'un autre site
                c = cands.setdefault(d, {"tel": tel, "voie": voie, "praticiens": set()})
                c["praticiens"].add((p["nom"], p["prenom"]))
        if not cands:
            continue
        texte = " | ".join(f"{c['tel']} ({c['voie'] or 'adresse vide'})" for c in cands.values())
        ici = {d: c for d, c in cands.items() if address_match(adresse, c["voie"], cp)}
        prop = regle = None
        if len(ici) == 1:
            prop, regle = next(iter(ici.values()))["tel"], REGLE_RESTANT
        elif ici:
            rang = sorted(ici.values(), key=lambda c: (-len(c["praticiens"]), ameli_enrich._digits(c["tel"])))
            prop = rang[0]["tel"]
            regle = REGLE_PARTAGE if len(rang[0]["praticiens"]) > len(rang[1]["praticiens"]) else REGLE_GROUPE
        elif len(cands) == 1:
            prop, regle = next(iter(cands.values()))["tel"], REGLE_DEMENAGEMENT
        out[sid] = (texte, prop, regle)
    return out


def _aide(priorite: int, r: dict) -> str:
    if priorite == 1:
        if r.get("proposition"):
            return (f"Proposition pré-remplie dans « valeur » ({r['regle_proposition']}). La vérifier avec "
                    "ameli_candidats et l'adresse, puis mettre « oui » dans « confirme » ; sinon corriger « valeur » "
                    "ou mettre « non ».")
        return ("Ameli a plusieurs numéros pour les praticiens de la structure, à d'autres adresses (colonne "
                "ameli_candidats). Vérifier l'adresse actuelle du cabinet puis reporter le bon numéro.")
    if priorite == 2:
        return (f"Centre géré par {r['gestionnaire']}"
                + (f" (standard {r['telephone_gestionnaire']})" if r.get("telephone_gestionnaire") else "")
                + ". Chercher la page du centre sur le site public du gestionnaire ; noter l'URL dans source_url. "
                  "Ou demander au gestionnaire un fichier de ses centres avec une autorisation écrite.")
    if priorite == 3:
        return "Centre de santé : vérifier la fiche FINESS (lien) et le site de la structure, s'il existe."
    return ("Le praticien n'a publié aucun numéro dans l'annuaire Ameli. Ne pas chercher un numéro non publié "
            "(Google, Pages Jaunes, Doctolib exclus) ; renseigner seulement un retour ou un appel d'un client.")


def lignes(zone: Zone | None, *, centres: bool = False, network: bool = False) -> tuple[list[list], object]:
    """Lignes de la liste (format ``COLONNES``) ; ``zone=None`` = France entière."""
    pr = None
    if zone is None:
        from .perimetre import prepare

        pr = prepare()
        zone = zone_nationale(pr)
    pr, rows, _ = compute(zone, network=network, siret=network, pr=pr)
    idx = {c: i for i, c in enumerate(COLUMNS)}
    motifs = dict(pr.con.execute("SELECT id_structure, motif FROM ameli_essais").fetchall())
    avec_tel = {r[idx["groupe_id"]] for r in rows if r[idx["telephone"]]}
    sans = [r for r in rows if r[idx["groupe_id"]] not in avec_tel
            and (not centres or r[idx["est_centre"]] == "oui")]
    a_verifier = {r[idx["id_structure"]] for r in sans
                  if motifs.get(r[idx["id_structure"]]) in ("adresse discordante", "plusieurs numéros")}
    propositions = _propositions(pr, a_verifier)
    out = []
    for r in sans:
        d = {c: r[idx[c]] for c in COLUMNS if c in INFO}
        sid = d["id_structure"]
        d["motif_ameli"] = motifs.get(sid)
        d["ameli_candidats"], d["proposition"], d["regle_proposition"] = propositions.get(sid, (None, None, None))
        if d["ameli_candidats"]:
            prio = 1
        elif r[idx["est_centre"]] == "oui":
            prio = 2 if d.get("gestionnaire") else 3
        else:
            prio = 4
        d["priorite"], d["raison_priorite"] = prio, RAISONS[prio]
        d["aide_verification"] = _aide(prio, d)
        d["lien_annuaire_entreprises"] = LIEN_ENTREPRISE.format(d["siret"]) if d.get("siret") else None
        d["lien_finess"] = LIEN_FINESS.format(d["finess_site"]) if d.get("finess_site") else None
        d.update(champ="telephone", action="ajouter")
        if d["proposition"]:
            d.update(valeur=d["proposition"], motif=manuel.MOTIF_AMELI)
        out.append([d.get(c) for c in COLONNES])
    k = {c: COLONNES.index(c) for c in ("priorite", "departement", "gestionnaire", "code_postal", "raison_sociale")}
    out.sort(key=lambda r: (r[k["priorite"]], r[k["departement"]] or "", r[k["gestionnaire"]] or "",
                            r[k["code_postal"]] or "", r[k["raison_sociale"]] or ""))
    return out, pr


def _synthese(rows: list[list]) -> list[list]:
    dep, prio, gid = COLONNES.index("departement"), COLONNES.index("priorite"), COLONNES.index("groupe_id")
    par: dict[str, Counter] = {}
    sites: dict[str, set] = {}
    for r in rows:
        par.setdefault(r[dep], Counter())[r[prio]] += 1
        sites.setdefault(r[dep], set()).add(r[gid])
    out = [[d, len(sites[d]), sum(c.values())] + [c.get(p, 0) for p in RAISONS] for d, c in sorted(par.items())]
    total = Counter()
    for c in par.values():
        total.update(c)
    out.append(["France", sum(len(s) for s in sites.values()), len(rows)] + [total.get(p, 0) for p in RAISONS])
    return out


def ecrire(zone: Zone | None, *, centres: bool = False, network: bool = False, out_dir: Path | None = None) -> Path:
    """XLSX (Lisez-moi, Synthèse, À compléter) + CSV ; ``zone=None`` = France entière."""
    rows, pr = lignes(zone, centres=centres, network=network)
    slug = "france" if zone is None else zone.slug
    out = out_dir or DATA_DIR / "out" / "a-completer" / pr.snapshot
    out.mkdir(parents=True, exist_ok=True)
    base = f"a-completer-{slug}{'-centres' if centres else ''}"
    path = out / f"{base}.xlsx"
    wb = Workbook()
    add_cover_sheet(wb, "Lisez-moi", [
        ("Objet", "Sites sans téléphone après toutes les sources officielles (RPPS, FINESS, Ameli) ; "
                  "à vérifier à la main. Une ligne = une structure ; un site peut avoir plusieurs lignes."),
        ("Zone", "France entière" if zone is None else zone.libelle),
        ("Extraction RPPS", date_courte(pr.snapshot)),
        ("Généré le", date_courte(date.today().isoformat())),
        ("Lignes", str(len(rows))),
        ("Priorités", " ; ".join(f"{p} = {t}" for p, t in RAISONS.items())),
        ("Aide à la vérification", "« ameli_candidats » : numéros de l'annuaire Ameli écartés par le rapprochement "
                                   "automatique (adresse ou numéros multiples). « aide_verification » : quoi "
                                   "vérifier. Liens officiels : Annuaire des entreprises (identité, état de "
                                   "l'établissement) et FINESS (centres) ; à ouvrir dans un navigateur."),
        ("Sources admises", f"Motifs : {' ; '.join(manuel.MOTIFS)}. Jamais Google, Pages Jaunes, Doctolib, "
                            "l'annuaire de l'Ordre, Facebook ni LinkedIn (rejetés à l'import)."),
        ("Propositions", "Priorité 1 : « valeur » est pré-remplie avec un numéro Ameli choisi par une règle "
                         "(colonne regle_proposition). Elle n'est importée que si « confirme » vaut « oui ». "
                         "Une valeur modifiée à la main est importée sans confirmation."),
        ("Remplir", "Colonnes à droite (champ … commentaire) : valeur, motif, source_url ou "
                    "reference_autorisation, date_verification (vide = date de l'import), auteur. "
                    "Action « invalider » pour signaler un numéro faux déjà livré."),
        ("Importer", f"uv run prospection a-completer --importer <ce fichier> : ajoute les lignes remplies à "
                     f"{manuel.FICHIER.name} après contrôle ; les refus sont listés avec leur motif."),
        ("Validation", "Sites des gestionnaires et fichiers transmis par eux : à faire valider par un avocat "
                       "avant toute vente."),
    ])
    add_table_sheet(wb, "Synthèse", ["departement", "sites", "lignes"] + [f"priorité {p}" for p in RAISONS],
                    _synthese(rows))
    add_table_sheet(wb, FEUILLE, COLONNES, rows,
                    widths={"raison_priorite": 28, "raison_sociale": 32, "adresse": 30, "praticiens": 30,
                            "gestionnaire": 30, "ameli_candidats": 40, "aide_verification": 50,
                            "lien_annuaire_entreprises": 30, "lien_finess": 30, "source_url": 40, "commentaire": 30},
                    choices={"motif": manuel.MOTIFS, "action": manuel.ACTIONS, "champ": manuel.CHAMPS,
                             "confirme": CONFIRMATIONS})
    wb.save(path)
    write_csv(out / f"{base}.csv", COLONNES, rows)
    manuel.ensure_file()
    return path


def importer(source: Path, *, auteur: str | None = None, today: date | None = None,
             cible: Path | None = None) -> tuple[int, list[tuple[int, str]]]:
    """Ajoute à ``contacts-manuels.csv`` les lignes remplies (valeur, ou action « invalider »).

    Contrôles de ``manuel.controler`` ; une ligne déjà présente n'est pas ajoutée deux fois. Une
    proposition pré-remplie et non modifiée n'est ajoutée que si ``confirme`` vaut « oui ».
    Renvoie (lignes ajoutées, [(numéro de ligne, motif de refus)]).
    """
    today = today or date.today()
    cible = manuel.ensure_file(cible)
    ws = load_workbook(source, read_only=True)[FEUILLE]
    it = ws.iter_rows(values_only=True)
    hdr = [str(c) if c is not None else "" for c in next(it)]
    existantes = {tuple(r.get(c, "") for c in manuel.COLONNES) for r in manuel.lire(cible)}
    ajout, refus = [], []
    for n, vals in enumerate(it, start=2):
        r = {h: ("" if v is None else str(v).strip()) for h, v in zip(hdr, vals)}
        if not r.get("valeur") and r.get("action") != "invalider":
            continue
        if (r.get("proposition") and manuel.cle("telephone", r["valeur"]) == manuel.cle("telephone", r["proposition"])
                and r.get("confirme", "").lower() != "oui"):
            continue                                       # proposition non confirmée
        ligne = {c: r.get(c, "") for c in manuel.COLONNES}
        ligne["finess"] = ""                                   # l'id_structure suffit
        ligne["date_verification"] = ligne["date_verification"][:10] or today.isoformat()
        ligne["auteur"] = ligne["auteur"] or (auteur or "")
        motif = manuel.controler(ligne, today)
        if motif:
            refus.append((n, motif))
            continue
        cle = tuple(ligne[c] for c in manuel.COLONNES)
        if cle not in existantes:
            existantes.add(cle)
            ajout.append(ligne)
    if ajout:
        with cible.open("a", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";")
            for ligne in ajout:
                w.writerow([ligne[c] for c in manuel.COLONNES])
    for n, motif in refus:
        log.warning("ligne %d refusée : %s", n, motif)
    return len(ajout), refus
