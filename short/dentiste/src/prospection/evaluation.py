"""Justesse des mouvements face à un jeu de référence vérifié à la main (``plans/plan-amelioration-classement-v2.md``, C1).

Trois fichiers nominatifs sous ``data/eval/`` (ignoré par git) :

- ``reference-mouvements.xlsx`` : une ligne par **paire** (le même déplacement de plusieurs titulaires se vérifie une
  fois). Seul l'auteur remplit ``verdict`` : aucune fonction n'y écrit. ``hypothese`` est une proposition de l'outil,
  comptée à part, jamais comme une vérité ;
- ``LISEZMOI-reference-mouvements.html`` : comment le remplir ;
- ``predictions/<nom>.json`` : classement figé d'une version du code. Les verdicts arrivent après : figer les
  prédictions permet de juger l'ancien code avec des verdicts donnés plus tard.

Sortie versionnée, comptages seulement : ``plans/mesure-mouvements.md``.

**Erreur affirmée** : classement faux alors que la fiabilité est « sûr » ou « probable ».
"""

from __future__ import annotations

import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from difflib import SequenceMatcher
from html import escape
from pathlib import Path
from urllib.parse import quote_plus

import duckdb
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from . import DATA_DIR, PROJECT_ROOT, categories, historique, mouvements
from .enrich.siret import address_match, split_address
from .export import add_table_sheet, date_courte
from .ingest import ameli
from .mesure_classification import ameli_jours

NOTE = PROJECT_ROOT / "plans" / "mesure-mouvements.md"
FEUILLE = "a_verifier"
GRAINE = 20261214
TAILLES = {"déménagement": 15, "départ": 10, "installation ou reprise": 15}
# toujours dans le jeu : les zones relues le 14/12/2026 (spec), à 40 km
ZONES = (mouvements.Zone("61006", 40), mouvements.Zone("31555", 40))

RIEN = "aucun changement"
INCERTAIN = "incertain"
CLASSES = ("déménagement", "deuxième site", "installation", "reprise", "nouveau praticien", "départ", RIEN)
VERDICTS = (*CLASSES[:-1], "correction d'adresse", RIEN, INCERTAIN)
_PAR_CATEGORIE = {"installation": "installation", "reprise": "reprise", "equipe": "nouveau praticien", "depart": "départ"}

COLONNES = ("n", "mouvement", "praticiens", "ancienne_adresse", "nouvelle_adresse", "commune", "date_rpps",
            "indice", "hypothese", "recherche", "carte", "verdict", "source_verification", "commentaire",
            "type_zone", "raison_sociale", "classement_depart", "nb_lignes", "cles")
# second jeu : ce que dit le fichier, Sirene et Ameli à la place de l'indice d'Ameli seul ; fiche entreprise
COLONNES_DEPARTS = ("n", "mouvement", "praticiens", "ancienne_adresse", "nouvelle_adresse", "commune", "date_rpps",
                    "ce_que_dit_le_fichier", "sirene", "ameli", "hypothese", "recherche", "fiche_entreprise", "carte",
                    "verdict", "source_verification", "commentaire", "type_zone", "raison_sociale", "classement_depart",
                    "nb_lignes", "cles")
A_REMPLIR = ("verdict", "source_verification", "commentaire")
LARGEURS = {"n": 5, "mouvement": 20, "praticiens": 30, "ancienne_adresse": 38, "nouvelle_adresse": 38, "commune": 20,
            "date_rpps": 12, "indice": 60, "hypothese": 20, "recherche": 14, "carte": 14, "verdict": 22,
            "source_verification": 40, "commentaire": 30, "raison_sociale": 30, "classement_depart": 22,
            "ce_que_dit_le_fichier": 60, "sirene": 30, "ameli": 30, "fiche_entreprise": 14}


def dossier() -> Path:
    return DATA_DIR / "eval"


def reference() -> Path:
    return dossier() / "reference-mouvements.xlsx"


def reference_neufs() -> Path:
    """Troisième jeu (16/12/2026) : cas jamais vus, sans hypothèse."""
    return dossier() / "reference-cas-neufs.xlsx"


def reference_departs() -> Path:
    """Second jeu (15/12/2026) : départs et reprises absents du premier, même format, mêmes verdicts."""
    return dossier() / "reference-departs-reprises.xlsx"


def lire_references() -> list[dict]:
    """Les deux jeux réunis ; une paire déjà dans le premier n'est pas comptée deux fois."""
    out, vues = [], set()
    for chemin in (reference(), reference_departs(), reference_neufs()):
        if chemin.exists():
            for r in lire_reference(chemin):
                if (k := tuple(r["cles"])) not in vues:
                    vues.add(k)
                    out.append(r)
    return out


# --- prédictions ------------------------------------------------------------------------------------

def classe(m: dict) -> str | None:
    """Classe évaluée d'une ligne de ``mouvements.lister`` ; None pour les arrivées, vérifiées à part (C3)."""
    if m["categorie"] == "nouveau_lieu":
        return "deuxième site" if m["sous_type"] == "deuxieme_site" else "déménagement"
    if m["categorie"] == "arrivee" or m["sous_type"] == "arrivee_ameli":     # arrivée, même sortie du masquage (C3)
        return None
    return _PAR_CATEGORIE.get(m["categorie"], RIEN)


def lire_mouvements() -> list[dict]:
    """Toute la France, administratif compris. Interne : contient des noms et des numéros RPPS."""
    return mouvements.lister(version="interne", administratif=True)["mouvements"]


def predictions(ms: list[dict]) -> list[dict]:
    return [{"id_mouvement": m["id_mouvement"], "id_structure": m["id_structure"], "jour": str(m["jour"]),
             "classe": classe(m) or "arrivée", "fiabilite": m["fiabilite"], "sous_type": m["sous_type"]} for m in ms]


# « Ferme ce cabinet, exerce ailleurs » décrit un déménagement : ce verdict compte juste (auteur, 16/12/2026).
EQUIVALENTS = {("déménagement", "départ", "autre_site")}
_LIBELLE_AUTRE_SITE = categories.SOUS_TYPES["autre_site"][1].libelle


def _juste(attendu: str, obtenu: str, sous_type: str | None) -> bool:
    return obtenu == attendu or (attendu, obtenu, sous_type) in EQUIVALENTS


def figer(nom: str, ms: list[dict]) -> Path:
    if not re.fullmatch(r"[\w-]+", nom):
        raise ValueError(f"nom de prédictions invalide : {nom}")
    p = dossier() / "predictions" / f"{nom}.json"
    if p.exists():
        raise FileExistsError(f"{p} existe déjà : des prédictions figées ne sont jamais réécrites")
    p.parent.mkdir(parents=True, exist_ok=True)
    etat = historique.etat_courant() or {}
    p.write_text(json.dumps({"nom": nom, "figees_le": date.today().isoformat(), "derniere_extraction": etat.get("derniere"),
                             "lignes": predictions(ms)}, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


# --- jeu de référence -------------------------------------------------------------------------------

def _cle_nom(x: str | None) -> str:
    x = unicodedata.normalize("NFKD", x or "").encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z]", "", re.sub(r"^DR ", "", x))


def ameli_par_nom(jour: str) -> dict[str, list[tuple[str, str]]]:
    """{prénom + nom : [(voie, code postal)]}. Ameli n'a pas de numéro RPPS : un indice, pas une identité."""
    con = duckdb.connect()
    out: dict[str, list[tuple[str, str]]] = defaultdict(list)
    try:
        t, _ = ameli.load_ps(con, DATA_DIR / "raw" / "ameli" / jour)
        for nom, prenom, voie, cp in con.execute(f"SELECT DISTINCT nom, prenom, voie, code_postal FROM {t} ORDER BY ALL").fetchall():
            out[_cle_nom(prenom) + _cle_nom(nom)].append((voie or "", cp or ""))
    finally:
        con.close()
    return out


def _present(fiches: list[tuple[str, str]], adresse: str | None, cp: str | None) -> bool:
    n = split_address(adresse)[0]
    return any(c == cp and (not n or split_address(v)[0] == n) and address_match(adresse, v, cp) for v, c in fiches)


def comparer_adresses(a: str | None, cp_a: str | None, b: str | None, cp_b: str | None) -> str | None:
    """Hypothèse grossière pour le jeu de référence ; **pas** une règle de classement. None : à l'humain de trancher."""
    (n1, v1), (n2, v2) = split_address(a), split_address(b)
    if not v1 or not v2:
        return None
    proche = SequenceMatcher(None, v1, v2).ratio()
    if n1 == n2 and (proche >= 0.85 or (cp_a == cp_b and (v1 in v2 or v2 in v1))):
        indice = [bool(re.match(r"\s*\d+\s*(BIS|TER|QUATER|[A-Z])\b", (x or "").upper())) for x in (a, b)]
        return "correction d'adresse" if indice[0] == indice[1] else None
    return "déménagement" if proche < 0.6 else None


def _fiches(fiches: list[tuple[str, str]]) -> str:
    return " ; ".join(f"{' '.join(v.split())}, {c}" for v, c in fiches) or "absent"


def hypothese(m: dict, avant: list[tuple[str, str]], apres: list[tuple[str, str]], jours: tuple[str, str]) -> tuple[str | None, str]:
    """(hypothèse ou None, indice en clair) d'après les adresses et les fichiers Ameli du début et de la fin."""
    d0, d1 = (date_courte(j)[:5] for j in jours)
    ici = (m["adresse"], m["code_postal"])
    av, ap = _present(avant, *ici), _present(apres, *ici)
    texte = f"Ameli le {d0} : {_fiches(avant)}. Le {d1} : {_fiches(apres)}."
    c = classe(m)
    if c == "départ":
        return ("départ" if av and not ap else None), texte + (" Encore à l'adresse quittée : retard d'Ameli ou faux départ." if ap else "")
    if c == "déménagement":
        # « 11 » et « 11 bis », ou une adresse réécrite : Ameli ne distingue pas l'ancienne de la nouvelle
        distinctes = not _present([(m["ancienne_adresse"] or "", m["ancien_code_postal"] or "")], *ici)
        if av and distinctes:
            texte += f" Déjà à la nouvelle adresse le {d0}, avant le début du suivi."
        return comparer_adresses(m["ancienne_adresse"], m["ancien_code_postal"], *ici), texte
    return ("installation" if c == "installation" and ap and not av else None), texte


def _paires(ms: list[dict]) -> list[list[dict]]:
    g: dict[tuple, list[dict]] = {}
    for m in ms:
        c = classe(m)
        if c in (None, RIEN):
            continue
        cle = ((c, m["ancienne_adresse"], m["ancien_code_postal"], m["adresse"], m["code_postal"]) if c == "déménagement"
               else (c, m["id_structure"], m["id_mouvement"]))
        g.setdefault(cle, []).append(m)
    return list(g.values())


def type_zone(code_commune: str | None, cabinets: Counter) -> str:
    """Métropole, ville ou petite commune d'après le nombre de cabinets inscrits dans la commune (seuils : hypothèse)."""
    if not code_commune:
        return "inconnu"
    if re.match(r"75|6938|132", code_commune) or cabinets[code_commune] >= 100:
        return "métropole"
    return "ville" if cabinets[code_commune] >= 10 else "petite commune"


def choisir(paires: list[list[dict]], zones: dict[int, str], obligatoires: set[str], rng: random.Random) -> list[list[dict]]:
    """Toutes les paires ambiguës ou jugées « correction », celles des zones relues, puis un tirage par groupe, réparti
    entre métropoles, villes et petites communes."""
    groupes: dict[str, list[list[dict]]] = {k: [] for k in TAILLES}
    pris = []
    for p in paires:
        m, c = p[0], classe(p[0])
        ambigue = c == "déménagement" and comparer_adresses(m["ancienne_adresse"], m["ancien_code_postal"],
                                                            m["adresse"], m["code_postal"]) != "déménagement"
        if ambigue or obligatoires & {x["id_mouvement"] for x in p}:
            pris.append(p)
        elif (g := "installation ou reprise" if c in ("installation", "reprise") else c) in groupes:
            groupes[g].append(p)
    for g, ps in groupes.items():
        par_zone: dict[str, list] = defaultdict(list)
        for p in rng.sample(ps, len(ps)):
            par_zone[zones[id(p)]].append(p)
        files = [par_zone[z] for z in sorted(par_zone)]
        tires = []
        while len(tires) < TAILLES[g] and any(files):
            tires += [f.pop() for f in files if f]
        pris += tires[:TAILLES[g]]
    return pris


def _lignes(ms: list[dict]) -> list[dict]:
    d = historique.courant()
    con = duckdb.connect()
    try:
        cabinets = Counter(dict(con.execute(f"SELECT code_commune, count(*) FROM read_parquet('{d / 'structure.parquet'}') "
                                            "WHERE code_commune IS NOT NULL GROUP BY 1").fetchall()))
    finally:
        con.close()
    paires = _paires(ms)
    zones = {id(p): type_zone(p[0]["code_commune"], cabinets) for p in paires}
    obligatoires = {m["id_mouvement"] for z in ZONES for m in mouvements.lister(zone=z, version="interne")["mouvements"]}
    js = ameli_jours()
    jours = (js[0], js[-1])
    fiches = [ameli_par_nom(j) for j in jours]
    ordre = {c: i for i, c in enumerate(CLASSES)}
    out = []
    for p in choisir(paires, zones, obligatoires, random.Random(GRAINE)):
        m = p[0]
        avis = [hypothese(x, *(f.get(_cle_nom(x["praticien"]), []) for f in fiches), jours) for x in p]
        noms = list(dict.fromkeys(x["praticien"] or "(cabinet, sans praticien nommé)" for x in p))
        textes = list(dict.fromkeys(t for _, t in avis))
        nouvelle = f"{m['adresse'] or ''}, {m['code_postal'] or ''} {m['commune'] or ''}".strip()
        depart = classe(m) == "départ"
        ancienne = (f"{m['ancienne_adresse'] or ''}, {m['ancien_code_postal'] or ''}" if m["ancienne_adresse"] else "")
        out.append({
            "mouvement": classe(m), "praticiens": " ; ".join(noms),
            "ancienne_adresse": nouvelle if depart else ancienne, "nouvelle_adresse": "" if depart else nouvelle,
            "commune": m["commune"] or "", "date_rpps": date_courte(str(m["jour"])),
            "indice": textes[0] if len(textes) == 1 else " ".join(f"{n} : {t}" for n, (_, t) in zip(noms, avis)),
            "hypothese": avis[0][0] if len({h for h, _ in avis}) == 1 else None,
            "recherche": "https://www.google.com/search?q=" + quote_plus(
                f"{noms[0].removeprefix('Dr ') if m['praticien'] else m['raison_sociale'] or ''} dentiste {m['commune'] or m['code_postal'] or ''}"),
            "carte": (f"https://www.google.com/maps/dir/?api=1&origin={quote_plus(ancienne)}&destination={quote_plus(nouvelle)}"
                      if ancienne and not depart else f"https://www.google.com/maps/search/?api=1&query={quote_plus(nouvelle)}"),
            "type_zone": zones[id(p)], "raison_sociale": m["raison_sociale"], "classement_depart": f"{m['sous_type_libelle']} ({m['fiabilite_libelle']})",
            "nb_lignes": len(p), "cles": json.dumps([[x["id_mouvement"], x["id_structure"], str(x["jour"])] for x in p])})
    # ce que l'outil ne sait pas trancher d'abord
    out.sort(key=lambda r: (r["hypothese"] is not None, ordre[r["mouvement"]], r["type_zone"], r["praticiens"]))
    return [{"n": i, **r} for i, r in enumerate(out, 1)]


def preparer(ms: list[dict]) -> Path:
    """Écrit le jeu à vérifier et son guide. Jamais par-dessus un fichier existant : il contient des verdicts."""
    chemin = reference()
    if chemin.exists():
        raise FileExistsError(f"{chemin} existe déjà et peut contenir des verdicts : le déplacer d'abord")
    lignes = _lignes(ms)
    wb = Workbook()
    ws = add_table_sheet(wb, FEUILLE, COLONNES, [[l.get(c) for c in COLONNES] for l in lignes], widths=LARGEURS,
                         choices={"verdict": VERDICTS})
    wb.remove(wb["Sheet"])
    col = {c: i for i, c in enumerate(COLONNES, 1)}
    jaune = PatternFill("solid", fgColor="FFF6D6")
    for ligne in range(2, ws.max_row + 1):
        for c in ws[ligne]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for c, libelle in (("recherche", "Rechercher"), ("carte", "Voir la carte")):
            cell = ws.cell(ligne, col[c])
            cell.hyperlink, cell.value = cell.value, libelle
            cell.font = Font(color="0563C1", underline="single")
        for c in A_REMPLIR:
            ws.cell(ligne, col[c]).fill = jaune
    ws.freeze_panes = "D2"
    ws.column_dimensions[ws.cell(1, col["cles"]).column_letter].hidden = True
    chemin.parent.mkdir(parents=True, exist_ok=True)
    wb.save(chemin)
    (chemin.parent / "LISEZMOI-reference-mouvements.html").write_text(_guide(lignes), encoding="utf-8")
    return chemin


def _guide(lignes: list[dict]) -> str:
    sans = sum(not l["hypothese"] for l in lignes)
    cas = [("Le cabinet a vraiment changé d'adresse", "déménagement"),
           ("C'est le même cabinet : l'adresse est seulement écrite autrement, ou le code postal a été corrigé", "correction d'adresse"),
           ("Le dentiste garde son ancien cabinet et en ouvre un autre", "deuxième site"),
           ("Le dentiste ouvre son propre cabinet", "installation"),
           ("Il prend la suite d'un confrère, ou devient titulaire ou associé là où il travaillait déjà", "reprise"),
           ("Un dentiste débutant rejoint le cabinet", "nouveau praticien"),
           ("Le cabinet a fermé, ou le dentiste n'y est plus", "départ"),
           ("Rien n'a bougé", RIEN), ("Rien de clair après 3 minutes", INCERTAIN)]
    tableau = "".join(f"<tr><td>{escape(a)}</td><td><code>{escape(b)}</code></td></tr>" for a, b in cas)
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comment remplir reference-mouvements.xlsx</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:44em;margin:2em auto;padding:0 1em;color:#1a1a1a;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.4em .6em;text-align:left;vertical-align:top}}
code{{background:#f1f1f1;padding:0 .25em}}.ex{{background:#fff6d6;padding:.6em 1em}}</style></head><body>
<h1>Comment remplir <code>reference-mouvements.xlsx</code></h1>
<p><strong>But :</strong> dire, pour chaque ligne, ce qui s'est vraiment passé. Ces réponses servent à mesurer si l'outil
classe bien, avant et après les corrections.</p>
<p>Il y a <strong>{len(lignes)} lignes</strong>. Commencez par le haut : sur les {sans} premières, l'outil n'a aucune
hypothèse, votre réponse y vaut le plus. Vous pouvez vous arrêter quand vous voulez, une ligne vide est ignorée.</p>
<h2>Pour chaque ligne</h2>
<ol><li>Lisez <code>mouvement</code> (ce que l'outil affirme), les adresses et <code>indice</code>.</li>
<li>Cliquez sur <strong>Rechercher</strong>. Ouvrez une page <strong>du cabinet, Doctolib ou l'annuaire Ameli</strong>, pas le
résumé IA de Google. <strong>Voir la carte</strong> montre les deux adresses.</li>
<li>Choisissez le <code>verdict</code> dans la liste (cases jaunes).</li>
<li>Collez l'adresse de la page dans <code>source_verification</code>.</li></ol>
<table><tr><th>Vous constatez…</th><th><code>verdict</code></th></tr>{tableau}</table>
<p>Trois minutes par ligne au plus : <code>{INCERTAIN}</code> est une bonne réponse. N'appelez pas les cabinets.</p>
<h2>Exemple (inventé)</h2>
<div class="ex"><p>Dr Anne Exemple, « 12 route de Lyon » → « 12 avenue de Lyon », même ville. La carte montre un seul
bâtiment, et le site du cabinet donne « 12 avenue de Lyon » depuis des années.</p>
<p><code>verdict</code> : <code>correction d'adresse</code>. <code>source_verification</code> : l'adresse de la page du site.</p></div>
<h2>À savoir</h2>
<ul><li><code>hypothese</code> est une supposition de l'outil. Ne la recopiez pas sans vérifier.</li>
<li>Plusieurs praticiens sur une ligne : ils ont fait le même déplacement. Si un seul diffère, écrivez-le dans <code>commentaire</code>
et mettez <code>{INCERTAIN}</code>.</li>
<li>Pour un départ, l'adresse quittée est dans <code>ancienne_adresse</code>.</li></ul>
<h2>Quand c'est fini</h2>
<p>Enregistrez au format <strong>.xlsx</strong>, sous le même nom, puis dites à Claude : « la référence est remplie ».</p>
</body></html>
"""


def _cabinets() -> Counter:
    d = historique.courant()
    con = duckdb.connect()
    try:
        return Counter(dict(con.execute(f"SELECT code_commune, count(*) FROM read_parquet('{d / 'structure.parquet'}') "
                                        "WHERE code_commune IS NOT NULL GROUP BY 1").fetchall()))
    finally:
        con.close()


def _ligne_jeu(p: list[dict], cabinets: Counter, hyp: str | None) -> dict:
    """Une paire au format ``COLONNES_DEPARTS`` (second et troisième jeux)."""
    m = p[0]
    c = classe(m)
    depart = c == "départ"
    lieu = f"{m['adresse'] or ''}, {m['code_postal'] or ''} {m['commune'] or ''}".strip()
    ancienne = f"{m['ancienne_adresse'] or ''}, {m['ancien_code_postal'] or ''}" if m["ancienne_adresse"] else ""
    noms = list(dict.fromkeys(x["praticien"] or "(cabinet, sans praticien nommé)" for x in p))
    return {
        "mouvement": c, "praticiens": " ; ".join(noms),
        "ancienne_adresse": lieu if depart else ancienne, "nouvelle_adresse": "" if depart else lieu,
        "commune": m["commune"] or "", "date_rpps": date_courte(str(m["jour"])),
        "ce_que_dit_le_fichier": m["detail"], "sirene": m["sirene"] or ("pas de SIRET" if not m["siret"] else ""),
        "ameli": m["ameli"] or "", "hypothese": hyp,
        "recherche": "https://www.google.com/search?q=" + quote_plus(
            f"{noms[0].removeprefix('Dr ') if m['praticien'] else m['raison_sociale'] or ''} dentiste "
            f"{m['commune'] or m['code_postal'] or ''}"),
        "fiche_entreprise": f"https://annuaire-entreprises.data.gouv.fr/etablissement/{m['siret']}" if m["siret"] else None,
        "carte": (f"https://www.google.com/maps/dir/?api=1&origin={quote_plus(ancienne)}&destination={quote_plus(lieu)}"
                  if ancienne and not depart else f"https://www.google.com/maps/search/?api=1&query={quote_plus(lieu)}"),
        "type_zone": type_zone(m["code_commune"], cabinets), "raison_sociale": m["raison_sociale"],
        "classement_depart": f"{m['sous_type_libelle']} ({m['fiabilite_libelle']})", "nb_lignes": len(p),
        "cles": json.dumps([[x["id_mouvement"], x["id_structure"], str(x["jour"])] for x in p])}


def _lignes_departs(ms: list[dict], deja: set[str]) -> list[dict]:
    """Tous les départs et reprises (dont passages au statut de titulaire) absents du premier jeu. L'hypothèse vient de
    Sirene seulement (fermé : départ ; créé : reprise) ; ce qui reste sans hypothèse vient d'abord."""
    cabinets = _cabinets()
    out = []
    for p in _paires(ms):
        m = p[0]
        c = classe(m)
        if c not in ("départ", "reprise") or deja & {x["id_mouvement"] for x in p} or m["categorie"] == "administratif":
            continue
        hyp = {"ferme": "départ"}.get(m["sirene_avis"]) if c == "départ" else ("reprise" if m["sirene_avis"] == "cree" else None)
        out.append(_ligne_jeu(p, cabinets, hyp))
    out.sort(key=lambda r: (r["hypothese"] is not None, r["mouvement"] != "départ", r["type_zone"], r["praticiens"]))
    return [{"n": i, **r} for i, r in enumerate(out, 1)]


def _ecrire_jeu(chemin: Path, lignes: list[dict], guide: str, html: str) -> Path:
    if chemin.exists():
        raise FileExistsError(f"{chemin} existe déjà et peut contenir des verdicts : le déplacer d'abord")
    wb = Workbook()
    ws = add_table_sheet(wb, FEUILLE, COLONNES_DEPARTS, [[l.get(c) for c in COLONNES_DEPARTS] for l in lignes],
                         widths=LARGEURS, choices={"verdict": VERDICTS})
    wb.remove(wb["Sheet"])
    col = {c: i for i, c in enumerate(COLONNES_DEPARTS, 1)}
    jaune = PatternFill("solid", fgColor="FFF6D6")
    for ligne in range(2, ws.max_row + 1):
        for c in ws[ligne]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for c, libelle in (("recherche", "Rechercher"), ("fiche_entreprise", "Fiche entreprise"), ("carte", "Voir la carte")):
            cell = ws.cell(ligne, col[c])
            if cell.value:
                cell.hyperlink, cell.value = cell.value, libelle
                cell.font = Font(color="0563C1", underline="single")
        for c in A_REMPLIR:
            ws.cell(ligne, col[c]).fill = jaune
    ws.freeze_panes = "D2"
    ws.column_dimensions[ws.cell(1, col["cles"]).column_letter].hidden = True
    chemin.parent.mkdir(parents=True, exist_ok=True)
    wb.save(chemin)
    (chemin.parent / guide).write_text(html, encoding="utf-8")
    return chemin


def _deja_vus(*chemins: Path) -> set[str]:
    return {i for c in chemins if c.exists() for r in lire_reference(c) for i, _, _ in r["cles"]}


def preparer_departs(ms: list[dict]) -> Path:
    """Second jeu à vérifier et son guide. Jamais par-dessus un fichier existant : il contient des verdicts."""
    if reference_departs().exists():
        raise FileExistsError(f"{reference_departs()} existe déjà et peut contenir des verdicts : le déplacer d'abord")
    lignes = _lignes_departs(ms, _deja_vus(reference()))
    return _ecrire_jeu(reference_departs(), lignes, "LISEZMOI-departs-reprises.html", _guide_departs(lignes))


# troisième jeu (16/12/2026) : cas jamais vus, pour juger les règles tirées des deux premiers jeux
NEUFS_PAR_STRATE = {"déménagement": None, "installation": 1, "deuxième site": 1, "nouveau praticien": 1,
                    "reprise": 1, "départ": None}       # None : toutes les paires ; sinon tant par (sous-type, fiabilité, Sirene)


def _choisir_neufs(ms: list[dict], deja: set[str], rng: random.Random) -> list[list[dict]]:
    """Toutes les paires neuves des classes dont une règle a changé (déménagement, départ), une par strate
    (sous-type, fiabilité, avis Sirene) ailleurs. Ordre tiré au hasard : rien ne dit au vérificateur ce qu'on attend."""
    strates: dict[tuple, list] = defaultdict(list)
    for p in _paires(ms):
        m = p[0]
        c = classe(m)
        if c in NEUFS_PAR_STRATE and not deja & {x["id_mouvement"] for x in p} and m["categorie"] != "administratif":
            strates[(c, m["sous_type"], m["fiabilite"], m["sirene_avis"])].append(p)
    pris = []
    for k in sorted(strates, key=str):
        ps = sorted(strates[k], key=lambda p: p[0]["id_mouvement"])
        n = NEUFS_PAR_STRATE[k[0]]
        pris += ps if n is None else rng.sample(ps, min(n, len(ps)))
    rng.shuffle(pris)
    return pris


def preparer_neufs(ms: list[dict]) -> Path:
    """Troisième jeu : cas neufs, sans hypothèse, même format que le second. Jamais réécrit."""
    if reference_neufs().exists():
        raise FileExistsError(f"{reference_neufs()} existe déjà et peut contenir des verdicts : le déplacer d'abord")
    cabinets = _cabinets()
    paires = _choisir_neufs(ms, _deja_vus(reference(), reference_departs()), random.Random(GRAINE))
    lignes = [{"n": i, **_ligne_jeu(p, cabinets, None)} for i, p in enumerate(paires, 1)]
    return _ecrire_jeu(reference_neufs(), lignes, "LISEZMOI-cas-neufs.html", _guide_neufs(lignes))


def _guide_neufs(lignes: list[dict]) -> str:
    cas = [("Le cabinet a vraiment changé d'adresse", "déménagement"),
           ("C'est le même cabinet : l'adresse est seulement écrite autrement, ou la rue a été renumérotée", "correction d'adresse"),
           ("Le dentiste garde son cabinet et en ouvre un autre", "deuxième site"),
           ("Le dentiste ouvre son propre cabinet", "installation"),
           ("Il prend la suite d'un confrère, ou devient titulaire ou associé là où il travaillait déjà", "reprise"),
           ("Un dentiste débutant ou venu d'ailleurs rejoint un cabinet", "nouveau praticien"),
           ("Le cabinet a fermé, ou le dentiste n'y est plus", "départ"),
           ("Rien n'a bougé", RIEN), ("Rien de clair après 3 minutes", INCERTAIN)]
    tableau = "".join(f"<tr><td>{escape(a)}</td><td><code>{escape(b)}</code></td></tr>" for a, b in cas)
    par = Counter(l["mouvement"] for l in lignes)
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comment remplir reference-cas-neufs.xlsx</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:44em;margin:2em auto;padding:0 1em;color:#1a1a1a;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.4em .6em;text-align:left;vertical-align:top}}
code{{background:#f1f1f1;padding:0 .25em}}.ex{{background:#fff6d6;padding:.6em 1em}}</style></head><body>
<h1>Comment remplir <code>reference-cas-neufs.xlsx</code></h1>
<p><strong>But :</strong> juger les dernières règles sur des cas qu'elles n'ont jamais vus. Les règles récentes ont été
tirées de vos premiers verdicts : seuls des cas neufs disent si elles tiennent.</p>
<p>Il y a <strong>{len(lignes)} lignes</strong> ({", ".join(f"{n} {escape(c)}" for c, n in par.most_common())}), dans un
ordre tiré au hasard. <strong>Aucune hypothèse de l'outil</strong> cette fois. Une ligne vide est ignorée ; arrêtez-vous
quand vous voulez.</p>
<h2>Pour chaque ligne</h2>
<ol><li>Lisez <code>mouvement</code> et <code>ce_que_dit_le_fichier</code> (ce que l'outil affirme), puis
<code>sirene</code> et <code>ameli</code>.</li>
<li>Cliquez sur <strong>Rechercher</strong> : une page <strong>du cabinet, Doctolib ou l'annuaire Ameli</strong>, pas le
résumé IA de Google. <strong>Voir la carte</strong> montre les deux adresses d'un déménagement ;
<strong>Fiche entreprise</strong> ouvre l'établissement (date de création, adresse).</li>
<li>Choisissez le <code>verdict</code> (cases jaunes) et collez l'adresse de la page dans
<code>source_verification</code>.</li></ol>
<table><tr><th>Vous constatez…</th><th><code>verdict</code></th></tr>{tableau}</table>
<p>Trois minutes par ligne au plus : <code>{INCERTAIN}</code> est une bonne réponse. <strong>N'appelez pas les
cabinets.</strong></p>
<h2>Exemple (inventé)</h2>
<div class="ex"><p>Déménagement du Dr Anne Exemple, « 3 rue Haute » → « 18 avenue Foch », même ville. Le site du cabinet
annonce « nouveau cabinet avenue Foch depuis octobre ».</p>
<p><code>verdict</code> : <code>déménagement</code>. <code>source_verification</code> : l'adresse de la page.</p></div>
<h2>Quand c'est fini</h2>
<p>Enregistrez au format <strong>.xlsx</strong>, sous le même nom, puis dites à Claude : « les cas neufs sont
vérifiés ».</p>
</body></html>
"""


def _guide_departs(lignes: list[dict]) -> str:
    nd = sum(l["mouvement"] == "départ" for l in lignes)
    sans = sum(not l["hypothese"] for l in lignes)
    cas = [("Le cabinet a fermé, ou le dentiste n'y exerce plus (retraite, vente, salariat, ailleurs)", "départ"),
           ("Le dentiste a seulement changé d'adresse et exerce toujours, ailleurs", "déménagement"),
           ("Le dentiste est toujours là, à la même adresse", RIEN),
           ("Un nouveau titulaire a repris le cabinet, ou un collaborateur est devenu titulaire ou associé", "reprise"),
           ("Le dentiste ouvre son propre cabinet, sans prendre la suite de personne", "installation"),
           ("Rien de clair après 3 minutes", INCERTAIN)]
    tableau = "".join(f"<tr><td>{escape(a)}</td><td><code>{escape(b)}</code></td></tr>" for a, b in cas)
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comment remplir reference-departs-reprises.xlsx</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:44em;margin:2em auto;padding:0 1em;color:#1a1a1a;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.4em .6em;text-align:left;vertical-align:top}}
code{{background:#f1f1f1;padding:0 .25em}}.ex{{background:#fff6d6;padding:.6em 1em}}</style></head><body>
<h1>Comment remplir <code>reference-departs-reprises.xlsx</code></h1>
<p><strong>But :</strong> vérifier des départs et des reprises que les règles n'ont jamais vus. Vos réponses mesurent si
l'outil classe bien ces cas, aujourd'hui les plus faibles.</p>
<p>Il y a <strong>{len(lignes)} lignes</strong> : {nd} départs, puis {len(lignes) - nd} reprises. Les {sans} premières
n'ont aucune hypothèse de l'outil : votre réponse y vaut le plus. Une ligne vide est ignorée ; arrêtez-vous quand vous
voulez.</p>
<h2>Pour chaque ligne</h2>
<ol><li>Lisez <code>mouvement</code> et <code>ce_que_dit_le_fichier</code> (ce que l'outil affirme), puis
<code>sirene</code> et <code>ameli</code> (ce que disent les deux autres sources).</li>
<li>Cliquez sur <strong>Rechercher</strong> : ouvrez une page <strong>du cabinet, Doctolib ou l'annuaire Ameli</strong>, pas
le résumé IA de Google. <strong>Fiche entreprise</strong> ouvre l'établissement dans l'annuaire des entreprises (actif,
fermé, date de création, dirigeant).</li>
<li>Choisissez le <code>verdict</code> dans la liste (cases jaunes) et collez l'adresse de la page dans
<code>source_verification</code>.</li></ol>
<table><tr><th>Vous constatez…</th><th><code>verdict</code></th></tr>{tableau}</table>
<p>Trois minutes par ligne au plus : <code>{INCERTAIN}</code> est une bonne réponse. <strong>N'appelez pas les
cabinets.</strong></p>
<h2>Exemple (inventé)</h2>
<div class="ex"><p>Départ « sans successeur » du Dr Paul Exemple, 8 rue des Écoles. <code>sirene</code> : « établissement encore
actif ». Sa page de rendez-vous en ligne propose des créneaux la semaine prochaine, au 8 rue des Écoles.</p>
<p><code>verdict</code> : <code>{RIEN}</code>. <code>source_verification</code> : l'adresse de la page.</p></div>
<h2>À savoir</h2>
<ul><li><code>hypothese</code> vient de Sirene seulement (établissement fermé : départ ; créé : reprise). Ne la recopiez pas
sans vérifier.</li>
<li>Un départ « encore actif » dans Sirene n'est pas forcément faux : Sirene peut être en retard. Cherchez une trace
récente (créneaux de rendez-vous, avis datés).</li>
<li>Pour un départ, l'adresse quittée est dans <code>ancienne_adresse</code>.</li></ul>
<h2>Quand c'est fini</h2>
<p>Enregistrez au format <strong>.xlsx</strong>, sous le même nom, puis dites à Claude : « les départs sont vérifiés ».</p>
</body></html>
"""


def lire_reference(chemin: Path) -> list[dict]:
    """Lignes du classeur ; ``verdict`` inconnu : erreur, plutôt qu'une ligne ignorée en silence."""
    wb = load_workbook(chemin, read_only=True)
    try:
        lignes = list(wb[FEUILLE].iter_rows(values_only=True))
    finally:
        wb.close()
    tetes = list(lignes[0])
    out = []
    for l in lignes[1:]:
        r = dict(zip(tetes, l))
        if not r.get("cles"):
            continue
        r["verdict"] = (r["verdict"] or "").strip().lower().replace("’", "'") or None
        if r["verdict"] and r["verdict"] not in VERDICTS:
            raise ValueError(f"ligne {r['n']} : verdict inconnu « {r['verdict']} » (attendu : {', '.join(VERDICTS)})")
        r["cles"] = [tuple(c) for c in json.loads(r["cles"])]
        out.append(r)
    return out


# --- mesure -----------------------------------------------------------------------------------------

def evaluer(ref: list[dict], preds: list[dict], colonne: str) -> dict:
    """Compare les prédictions à ``colonne`` (« verdict » ou « hypothese »), par paire et par ligne. Un mouvement que le
    code ne sort plus, ou sort en administratif sous un autre identifiant, vaut « aucun changement »."""
    par_id = {p["id_mouvement"]: p for p in preds}
    matrice: Counter = Counter()
    r = Counter()
    par_classe: dict[str, Counter] = defaultdict(Counter)
    for ligne in ref:
        attendu = ligne[colonne]
        if not attendu:
            continue
        if attendu == INCERTAIN:
            r["incertains"] += 1
            continue
        attendu = RIEN if attendu == "correction d'adresse" else attendu
        # prédictions figées avant le 16/12/2026 : sans sous-type, celui affiché quand le jeu a été écrit
        defaut = "autre_site" if str(ligne.get("classement_depart") or "").startswith(_LIBELLE_AUTRE_SITE) else None
        obtenus = [(p["classe"], p["fiabilite"], p.get("sous_type", defaut)) if (p := par_id.get(i)) else (RIEN, "sur", None)
                   for i, _, _ in ligne["cles"]]
        faux = [(c, f) for c, f, s in obtenus if not _juste(attendu, c, s)]
        obtenus = [(c, f) for c, f, _ in obtenus]
        affirmes = [x for x in faux if x[1] != "a_verifier"]
        r["paires"] += 1
        r["lignes"] += len(obtenus)
        r["paires_justes"] += not faux
        r["lignes_justes"] += len(obtenus) - len(faux)
        r["paires_affirmees"] += bool(affirmes)
        r["lignes_affirmees"] += len(affirmes)
        r["paires_a_verifier"] += any(f == "a_verifier" for _, f in obtenus)
        obtenu = faux[0][0] if faux else attendu       # une équivalence admise compte dans la colonne attendue
        matrice[attendu, obtenu] += 1
        par_classe[attendu]["paires"] += 1
        par_classe[attendu]["justes"] += not faux
    return {**{k: r[k] for k in ("paires", "lignes", "paires_justes", "lignes_justes", "paires_affirmees", "lignes_affirmees",
                                 "paires_a_verifier", "incertains")}, "matrice": matrice, "par_classe": dict(par_classe)}


def _part(a: int, n: int) -> str:
    return f"{a} sur {n} ({100 * a / n:.0f} %)" if n else "—"


def _section(titre: str, resultats: dict[str, dict]) -> list[str]:
    out = [f"### {titre}", "", "| Classement | Paires justes | Lignes justes | **Erreurs affirmées** (paires) | Erreurs affirmées (lignes) | Paires « à vérifier » |",
           "| --- | --- | --- | --- | --- | --- |"]
    for nom, r in resultats.items():
        out.append(f"| {nom} | {_part(r['paires_justes'], r['paires'])} | {_part(r['lignes_justes'], r['lignes'])} | "
                   f"{r['paires_affirmees']} | {r['lignes_affirmees']} | {r['paires_a_verifier']} |")
    nom, r = list(resultats.items())[-1]
    vues = [c for c in (*CLASSES, "arrivée") if any(c in k for k in r["matrice"])]
    out += ["", f"Matrice de confusion, classement « {nom} », en paires (lignes : attendu ; colonnes : obtenu).", "",
            "| Attendu | " + " | ".join(vues) + " | Justes |", "| --- " * (len(vues) + 2) + "|"]
    for a in vues:
        if a in r["par_classe"]:
            c = r["par_classe"][a]
            out.append(f"| {a} | " + " | ".join(str(r["matrice"][a, o] or "") for o in vues) + f" | {_part(c['justes'], c['paires'])} |")
    return out + [""]


def rapport(ref: list[dict], jeux: dict[str, list[dict]]) -> str:
    """Note en Markdown : comptages seulement."""
    n = len(ref)
    humains = [l for l in ref if l["verdict"]]
    sans_source = sum(not l["source_verification"] for l in humains if l["verdict"] != INCERTAIN)
    etat = historique.etat_courant() or {}
    out = ["# Justesse des mouvements", "",
           f"Généré le {date_courte(date.today().isoformat())} par `prospection evaluer-mouvements`. Plan : `plans/plan-amelioration-classement-v2.md`, étape C1. "
           f"Historique du {date_courte(etat['premiere'])} au {date_courte(etat['derniere'])}. Comptages seulement ; le jeu nominatif est dans "
           "`data/eval/` (non versionné)." if etat else "", "",
           f"Jeu de référence : **{n} paires**, {sum(len(l['cles']) for l in ref)} lignes. Par zone : "
           + ", ".join(f"{z} {c}" for z, c in Counter(l["type_zone"] for l in ref).most_common()) + ". Par mouvement affiché au départ : "
           + ", ".join(f"{z} {c}" for z, c in Counter(l["mouvement"] for l in ref).most_common()) + ".", "",
           f"Vérifiées à la main : **{len(humains)}** (dont {sum(l['verdict'] == INCERTAIN for l in humains)} incertaines, {sans_source} sans source). "
           f"Avec une hypothèse de l'outil : {sum(bool(l['hypothese']) for l in ref)}.", "",
           "« Erreur affirmée » : classement faux alors que la fiabilité est « sûr » ou « probable ». Les paires douteuses sont toutes dans le jeu, "
           "pas les autres : ces taux ne sont **pas** ceux de l'export entier.", "", "## Résultats", ""]
    if any(l["verdict"] not in (None, INCERTAIN) for l in ref):
        out += _section("Verdicts humains", {k: evaluer(ref, p, "verdict") for k, p in jeux.items()})
        communs = [l for l in humains if l["hypothese"] and l["verdict"] != INCERTAIN]
        accord = sum((RIEN if l["hypothese"] == "correction d'adresse" else l["hypothese"])
                     == (RIEN if l["verdict"] == "correction d'adresse" else l["verdict"]) for l in communs)
        out += [f"Hypothèses confirmées par un humain : {_part(accord, len(communs))}.", ""]
    else:
        out += ["### Verdicts humains", "", "Aucun pour l'instant : **la justesse réelle n'est pas encore mesurée.**", ""]
    out += _section("Hypothèses de l'outil (indicatif, pas une vérité)", {k: evaluer(ref, p, "hypothese") for k, p in jeux.items()})
    return "\n".join(out).rstrip() + "\n"


BILAN = PROJECT_ROOT / "plans" / "bilan-classement-v2.md"
HORS_UTILES = ("administratif", "contact", "arrivee")     # hors « À faire » : écritures, contacts, arrivées masquées


def _utile(m: dict) -> bool:
    return m["categorie"] not in HORS_UTILES


def bilan(ms: list[dict], ref: list[dict] | None = None) -> Path:
    """Mesure finale du plan d'amélioration v2 (C6) : classement de départ figé face au code actuel, sur les mêmes
    extractions ; lignes joignables ; ce qui reste ambigu. Comptages seulement."""
    depart = json.loads((dossier() / "predictions" / "depart.json").read_text(encoding="utf-8"))
    fin = depart["derniere_extraction"]
    meme = [m for m in ms if str(m["jour"]) <= fin]
    avant = Counter(p["classe"] for p in depart["lignes"])
    apres = Counter(classe(m) or "arrivée" for m in meme)
    affichees = Counter(m["sous_type"] == "arrivee_ameli" for m in meme if (classe(m) or "arrivée") == "arrivée")
    fa = Counter(p["fiabilite"] for p in depart["lignes"] if p["classe"] not in (RIEN, "arrivée"))
    fb = Counter(m["fiabilite"] for m in meme if (classe(m) or "arrivée") not in (RIEN, "arrivée"))
    lignes = [
        "# Bilan du plan d'amélioration du classement (v2)", "",
        f"Généré par `prospection evaluer-mouvements --bilan` (plan `plans/plan-amelioration-classement-v2.md`, C6), le "
        f"{date_courte(date.today().isoformat())}. France entière, administratif compris. Comparaison sur les mêmes "
        f"extractions : classement de départ figé le {date_courte(depart['figees_le'])} (dernière extraction "
        f"{date_courte(fin)}) face au code actuel, mouvements publiés jusqu'au {date_courte(fin)}. Comptages seulement.", "",
        "## Mouvements par classe", "", "| Classe | Départ | Code actuel |", "| --- | --- | --- |"]
    for c in (*CLASSES, "arrivée"):
        lignes.append(f"| {c} | {avant.get(c, 0)} | {apres.get(c, 0)} |")
    lignes += ["", f"Arrivées : {affichees[True]} affichées (vues aussi dans Ameli, « à vérifier »), {affichees[False]} "
               "restent masquées ; au départ, toutes l'étaient.", "",
               "## Fiabilité des changements (hors « aucun changement » et arrivées)", "",
               "| Fiabilité | Départ | Code actuel |", "| --- | --- | --- |"]
    for f in ("sur", "probable", "a_verifier"):
        lignes.append(f"| {categories.FIABILITES[f][0]} | {fa.get(f, 0)} | {fb.get(f, 0)} |")
    utiles = [m for m in ms if _utile(m)]
    joignables = Counter()
    for m in utiles:
        joignables[(classe(m) or "arrivée", m["telephone_source"] == "RPPS", bool(m["telephone"]))] += 1
    lignes += ["", f"## Lignes joignables (lignes de « À faire », toutes extractions : {len(utiles)})", "",
               "| Classe | Lignes | Numéro du RPPS | Avec les numéros complétés |", "| --- | --- | --- | --- |"]
    for c in sorted({k[0] for k in joignables}, key=lambda c: (*CLASSES, "arrivée").index(c)):
        n = sum(v for k, v in joignables.items() if k[0] == c)
        rpps = sum(v for k, v in joignables.items() if k[0] == c and k[1])
        tous = sum(v for k, v in joignables.items() if k[0] == c and k[2])
        lignes.append(f"| {c} | {n} | {_part(rpps, n)} | {_part(tous, n)} |")
    n = len(utiles)
    lignes.append(f"| **Total** | {n} | {_part(sum(m['telephone_source'] == 'RPPS' for m in utiles), n)} | "
                  f"{_part(sum(bool(m['telephone']) for m in utiles), n)} |")
    ambigus = [m for m in utiles if m["fiabilite"] == "a_verifier"]
    doutes = [m for m in ambigus if m["regle_classement"] in mouvements.DOUTES]
    par_mois = Counter(str(m["jour"])[:7] for m in doutes)
    sources = Counter("règle d'adresse" if m in doutes else "Ameli" if m["ameli_avis"] in ("encore_la", "ancienne_seule")
                      else "arrivée" if m["sous_type"] == "arrivee_ameli" else "commune inconnue" if not m["commune"]
                      else "autre (départ sans lieu connu…)" for m in ambigus)
    lignes += ["", "## Ce qui reste ambigu", "",
               f"{len(ambigus)} lignes de « À faire » sur {n} sont « à vérifier » :", "",
               "| Pourquoi | Lignes |", "| --- | --- |", *(f"| {k} | {v} |" for k, v in sources.most_common()), "",
               f"Déménagements à l'adresse douteuse (même rue autre numéro, code postal ou type de voie) : {len(doutes)} "
               "lignes, " + (", ".join(f"{v} en {k[5:]}/{k[:4]}" for k, v in sorted(par_mois.items())) or "aucune") +
               ". Critère pour rouvrir la question d'un LLM : plus de 20 paires ambiguës par mois (hypothèse du plan)."]
    if ref:
        rd = evaluer(ref, depart["lignes"], "verdict")
        ra = evaluer(ref, predictions(ms), "verdict")
        lignes += ["", "## Justesse sur les verdicts de l'auteur", "",
                   "| Classement | Paires justes | Erreurs affirmées (paires) |", "| --- | --- | --- |",
                   f"| départ | {_part(rd['paires_justes'], rd['paires'])} | {rd['paires_affirmees']} |",
                   f"| code actuel | {_part(ra['paires_justes'], ra['paires'])} | {ra['paires_affirmees']} |", "",
                   "Les règles d'adresse ont été réglées sur une partie de ces paires : ce n'est pas une mesure "
                   "indépendante."]
    BILAN.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return BILAN


def run(*, prepare: bool = False, fige: str | None = None, bilan_: bool = False, departs: bool = False,
        neufs: bool = False) -> list[Path]:
    """``prepare`` : écrit le jeu à vérifier ; ``fige`` : garde le classement actuel sous ce nom. Puis la note ; avec
    ``bilan_``, aussi le bilan du plan (C6)."""
    if not historique.courant():
        raise ValueError("aucun historique publié")
    ms = lire_mouvements()
    ecrits = []
    if prepare:
        ecrits.append(preparer(ms))
    if departs:
        ecrits.append(preparer_departs(ms))
    if neufs:
        ecrits.append(preparer_neufs(ms))
    if fige:
        ecrits.append(figer(fige, ms))
    if not reference().exists():
        raise ValueError("pas de jeu de référence : lancer d'abord avec --preparer")
    figees = [json.loads(p.read_text(encoding="utf-8")) for p in (dossier() / "predictions").glob("*.json")]
    figees.sort(key=lambda j: (j["figees_le"], j["nom"]))
    jeux = {f"{j['nom']} ({date_courte(j['figees_le'])})": j["lignes"] for j in figees}
    jeux["code actuel"] = predictions(ms)
    ref = lire_references()
    NOTE.write_text(rapport(ref, jeux), encoding="utf-8")
    return [*ecrits, NOTE, *([bilan(ms, ref)] if bilan_ else [])]
