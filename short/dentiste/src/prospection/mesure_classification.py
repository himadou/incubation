"""Mesures préalables de la classification (``plans/plan-classification-prospection.md``, étape K0).

- K0.1 : paires d'adresses jugées « même adresse » ou non par ``diff.meme_adresse_sql`` (successions de l'historique),
  tirées au hasard pour une vérification à la main ;
- K0.2 : volume d'événements par labo (rayon autour de ses établissements présents), par catégorie, ramené à 30 jours ;
- K0.3 : arrivées d'un praticien dans une structure déjà présente : d'où il vient à l'extraction précédente,
  avec un échantillon à vérifier ;
- K0.5 : entrées nouvelles et disparues de l'annuaire santé Ameli entre deux fichiers, rapprochées des
  praticiens de l'historique.

Sortie : ``plans/mesure-classification.md`` (comptages seulement, aucune donnée nominative : versionné) et
``data/out/mesure/classification/<date>/`` (échantillons nominatifs à vérifier, git-ignoré).
"""

from __future__ import annotations

import random
import re
import sqlite3
import statistics
from datetime import date
from pathlib import Path

import duckdb

from . import DATA_DIR, PROJECT_ROOT, categories, historique, labos
from .diff import meme_adresse_sql
from openpyxl import Workbook

from .export import add_table_sheet

NOTE = PROJECT_ROOT / "plans" / "mesure-classification.md"
RAYONS_KM = (40, 50)
TAILLE_ECHANTILLON = 30
GRAINE = 20261203
# catégories comptées autour des labos (l'administratif et le contact ne sont pas des signaux de prospection)
VERDICTS_ARRIVEE = ["vraie_arrivee", "reorganisation_ans", "remplacant", "salarie_centre", "autre", "incertain"]
CATEGORIES_VOLUME = ("installation", "reprise", "nouveau_lieu", "equipe", "depart")


def _pct(a: int, n: int) -> str:
    return "—" if not n else f"{100 * a / n:.1f} %".replace(".", ",")


def _num(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def ecrire_echantillon(path: Path, colonnes: list[str], lignes: list[list], *, a_remplir: dict[str, list[str]]) -> Path:
    """Échantillon à vérifier à la main, en XLSX (une feuille, en-tête figé, filtres).

    ``a_remplir`` : colonnes ajoutées à droite, avec leur liste déroulante (liste vide = texte libre) ; vides, sauf
    si une ligne porte déjà des valeurs au-delà de ``colonnes`` (pré-remplissage). Un CSV obligeait à choisir les
    séparateurs à l'ouverture : les adresses avec une virgule décalaient les colonnes."""
    n = len(colonnes) + len(a_remplir)
    wb = Workbook()
    add_table_sheet(wb, "a_verifier", colonnes + list(a_remplir), [ligne + [""] * (n - len(ligne)) for ligne in lignes],
                    choices={c: v for c, v in a_remplir.items() if v})
    wb.remove(wb["Sheet"])   # feuille vide créée par Workbook()
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def _jours(version: Path) -> list[str]:
    con = duckdb.connect()
    try:
        return [str(r[0]) for r in con.execute(
            f"SELECT jour FROM read_parquet('{version / 'snapshot.parquet'}') ORDER BY jour").fetchall()]
    finally:
        con.close()


# --- K0.1 : adresses ---------------------------------------------------------------------------------

def paires_adresses(version: Path) -> list[dict]:
    """Successions de l'historique (ancienne et nouvelle structure) avec le verdict de ``meme_adresse_sql``."""
    con = duckdb.connect()
    try:
        cur = con.execute(f"""
            SELECT s.id_ancien, s.id_nouveau, s.jour_nouveau, a.raison_sociale AS rs_ancienne,
                   a.adresse AS adresse_ancienne, a.code_postal AS cp_ancien,
                   n.raison_sociale AS rs_nouvelle, n.adresse AS adresse_nouvelle, n.code_postal AS cp_nouveau,
                   {meme_adresse_sql('a', 'n')} AS meme_adresse_regle
            FROM (SELECT DISTINCT id_ancien, id_nouveau, jour_nouveau FROM read_parquet('{version / 'succession.parquet'}')) s
            JOIN read_parquet('{version / 'structure.parquet'}') a ON a.id_structure = s.id_ancien
            JOIN read_parquet('{version / 'structure.parquet'}') n ON n.id_structure = s.id_nouveau
            WHERE coalesce(a.adresse, '') <> '' AND coalesce(n.adresse, '') <> ''
            ORDER BY 1, 2""")
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()


def echantillon_adresses(paires: list[dict], rng: random.Random) -> list[dict]:
    """Jusqu'à ``TAILLE_ECHANTILLON`` paires jugées identiques et autant jugées différentes **au même code postal**
    (les cas où la règle peut se tromper)."""
    memes = [p for p in paires if p["meme_adresse_regle"]]
    autres = [p for p in paires if not p["meme_adresse_regle"] and p["cp_ancien"] == p["cp_nouveau"]]
    return (rng.sample(memes, min(TAILLE_ECHANTILLON, len(memes)))
            + rng.sample(autres, min(TAILLE_ECHANTILLON, len(autres))))


# --- K0.2 : volume par labo ----------------------------------------------------------------------------

def labos_cibles(con: sqlite3.Connection) -> list[dict]:
    """Labos certains (IDCC 0993), présents, hors groupes et hors opposition, avec leurs établissements placés."""
    labs = {r[0]: [] for r in con.execute(
        "SELECT siren FROM labo WHERE present = 1 AND est_labo_certain = 1 AND coalesce(est_groupe, 0) = 0 "
        "AND coalesce(opposition_diffusion_commerciale, 0) = 0")}
    for siren, lat, lon in con.execute(
            "SELECT siren, latitude, longitude FROM labo_etablissement WHERE present = 1 AND latitude IS NOT NULL"):
        if siren in labs:
            labs[siren].append({"latitude": lat, "longitude": lon})
    return [{"siren": s, "etablissements": e} for s, e in labs.items() if e]


def volume_par_labo(evenements: list[dict], labs: list[dict], *, rayon_km: float, jours: int,
                    placer) -> dict[str, dict]:
    """Par catégorie : distribution du nombre d'événements à moins de ``rayon_km`` d'un établissement du labo,
    ramené à 30 jours (``jours`` = durée couverte par l'historique)."""
    out = {}
    du = au = date.today()
    for cat in CATEGORIES_VOLUME:
        evs = [e for e in evenements if e["categorie"] == cat]
        za = labos.ZoneActive(evs, placer, rayon_km=rayon_km, du=du, au=au, couvert=("", ""))
        comptes = sorted(sum(za.points[k]["n"] for k in za.pour(lab["etablissements"])) * 30 / jours for lab in labs)
        if not comptes:
            continue
        q = statistics.quantiles(comptes, n=4) if len(comptes) > 1 else [comptes[0]] * 3
        out[cat] = {"evenements": len(evs), "zero": sum(1 for c in comptes if c == 0), "labos": len(comptes),
                    "p25": q[0], "mediane": q[1], "p75": q[2], "max": comptes[-1]}
    return out


# --- K0.3 : arrivées dans une structure existante ------------------------------------------------------

ORIGINES = {
    "meme_adresse": "Était dans une autre structure à la même adresse (réorganisation par l'ANS probable)",
    "autre_adresse": "Était dans une structure à une autre adresse (arrivée réelle probable)",
    "sans_structure": "Était inscrit en libéral sans structure (rattachement par l'ANS probable)",
    "autre_activite": "Avait une autre ligne RPPS hors périmètre (salarié, hôpital…)",
    "nouveau_rpps": "Absent du RPPS à l'extraction précédente",
}


def arrivees(version: Path, snapshots: Path) -> list[dict]:
    """Praticiens entrés dans une structure présente à l'extraction précédente (premier jour de l'archive exclu),
    avec leur origine à l'extraction précédente, leur rôle (décideur ou non) et s'ils restent dans l'ancienne
    structure (second lieu) ou la quittent."""
    jours = _jours(version)
    prec = dict(zip(jours[1:], jours[:-1]))
    con = duckdb.connect()

    def snap(j: str, f: str) -> str:
        return f"read_parquet('{snapshots / j / f}')"

    lignes: list[dict] = []
    try:
        for j, p in prec.items():
            con.execute(f"""
                CREATE OR REPLACE TEMP TABLE avant AS
                SELECT id_structure, adresse, code_postal, unnest(rpps_praticiens) AS rpps FROM {snap(p, 'structures.parquet')}""")
            con.execute(f"""
                CREATE OR REPLACE TEMP TABLE apres AS
                SELECT id_structure, adresse, code_postal, raison_sociale, est_centre, nb_praticiens, rpps_decideurs,
                       unnest(rpps_praticiens) AS rpps FROM {snap(j, 'structures.parquet')}""")
            cur = con.execute(f"""
                SELECT '{j}' AS jour, n.id_structure, n.raison_sociale, n.adresse, n.code_postal, n.est_centre,
                       n.nb_praticiens, n.rpps, list_contains(n.rpps_decideurs, n.rpps) AS decideur,
                       (SELECT min(act.nom) FROM {snap(j, 'activites.parquet')} act WHERE act.rpps = n.rpps) AS nom,
                       (SELECT string_agg(DISTINCT act.mode, '') FROM {snap(j, 'activites.parquet')} act
                         WHERE act.rpps = n.rpps AND act.id_structure = n.id_structure) AS mode,
                       (SELECT min(a.id_structure) FROM avant a WHERE a.rpps = n.rpps AND {meme_adresse_sql('a', 'n')}) AS ancienne_meme,
                       (SELECT min(a.id_structure) FROM avant a WHERE a.rpps = n.rpps) AS ancienne,
                       (SELECT min(a.adresse || ' ' || a.code_postal) FROM avant a WHERE a.rpps = n.rpps) AS ancienne_adresse,
                       EXISTS (SELECT 1 FROM apres x JOIN avant a ON a.id_structure = x.id_structure AND a.rpps = x.rpps
                               WHERE x.rpps = n.rpps AND x.id_structure <> n.id_structure) AS reste_ailleurs,
                       EXISTS (SELECT 1 FROM {snap(p, 'sans-structure.parquet')} s WHERE s.rpps = n.rpps) AS sans_structure,
                       EXISTS (SELECT 1 FROM {snap(p, 'activites.parquet')} act WHERE act.rpps = n.rpps) AS au_rpps
                FROM apres n
                WHERE n.id_structure IN (SELECT id_structure FROM avant)
                  AND NOT EXISTS (SELECT 1 FROM avant a WHERE a.id_structure = n.id_structure AND a.rpps = n.rpps)""")
            cols = [c[0] for c in cur.description]
            lignes += [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()
    for l in lignes:
        l["origine"] = ("meme_adresse" if l["ancienne_meme"] else "autre_adresse" if l["ancienne"]
                        else "sans_structure" if l["sans_structure"] else "autre_activite" if l["au_rpps"]
                        else "nouveau_rpps")
    return lignes


# --- K0.5 : Ameli d'une semaine à l'autre ---------------------------------------------------------------

def _ameli_ps(jour: str) -> str:
    return (f"read_csv('{DATA_DIR / 'raw' / 'ameli' / jour / 'liste-ps.csv.gz'}', delim=';', quote='\"', "
            "all_varchar=true, header=true)")


def _meme_lieu(adresse: str, cp: str, voie: str, cp_ameli: str) -> bool:
    """Même code postal et même numéro de voie ; sans numéro d'un côté, mêmes deux derniers mots de la voie."""
    if (cp or "").strip() != (cp_ameli or "").strip():
        return False
    norm = [re.sub(r"[^A-Z0-9 ]", " ", (s or "").upper()).split() for s in (adresse, voie)]
    nums = [re.match(r"\d+", " ".join(w)) for w in norm]
    if all(nums):
        return nums[0].group() == nums[1].group()
    return norm[0][-2:] == norm[1][-2:] and bool(norm[0])


def indice_arrivee(a: dict, avant: list[tuple[str, str]], apres: list[tuple[str, str]], jours: tuple[str, str]) -> dict:
    """Indice Ameli pour une arrivée de l'échantillon K0.3 : adresses (voie, code postal) du praticien dans le fichier
    Ameli d'avant l'historique et dans le dernier, et une proposition de verdict quand elles tranchent.

    Déjà à cette adresse avant l'arrivée RPPS → réorganisation ; absent avant et présent après → vraie arrivée ;
    salarié d'un centre de santé → salarie_centre. Sinon pas de proposition : la ligne reste à vérifier à la main."""
    d_av, d_ap = (f"{j[8:10]}/{j[5:7]}" for j in jours)
    ici_av = any(_meme_lieu(a["adresse"], a["code_postal"], v, c) for v, c in avant)
    ici_ap = any(_meme_lieu(a["adresse"], a["code_postal"], v, c) for v, c in apres)
    if a["est_centre"] and a["mode"] == "S":
        prop, txt = "salarie_centre", "Salarié d'un centre de santé (RPPS)."
    elif ici_av:
        prop, txt = "reorganisation_ans", f"Ameli le montrait déjà à cette adresse le {d_av}, avant le changement RPPS."
    elif ici_ap:
        prop, txt = "vraie_arrivee", f"Absent de cette adresse dans Ameli le {d_av}, présent le {d_ap}."
        if a["reste_ailleurs"]:
            txt += " Garde aussi son ancien cabinet (second lieu)."
    else:
        prop = ""
        txt = (f"Ameli ne le montre pas à cette adresse ({d_av} ni {d_ap}) : à vérifier à la main."
               + ("" if avant or apres else " Absent d'Ameli (collaborateur ou salarié souvent non listés)."))
    return {f"ameli_{d_av.replace('/', '_')}": " ; ".join(f"{v} {c}" for v, c in avant),
            f"ameli_{d_ap.replace('/', '_')}": " ; ".join(f"{v} {c}" for v, c in apres),
            "indice": txt, "proposition": prop}


def indices_ameli(arr: list[dict], premier_jour: str) -> list[dict] | None:
    """``indice_arrivee`` pour chaque arrivée, avec le dernier fichier Ameli d'avant ``premier_jour`` (début de
    l'historique) et le dernier archivé ; None s'il n'y a pas deux tels fichiers. Rapprochement par prénom + nom
    (aucun numéro RPPS dans Ameli) : un indice, pas une identité."""
    jours = ameli_jours()
    avant = [j for j in jours if j < premier_jour]
    if not avant or jours[-1] == avant[-1]:
        return None
    js = (avant[-1], jours[-1])
    con = duckdb.connect()
    try:
        adr = []
        for j in js:
            rows = con.execute(f"""
                SELECT upper(strip_accents(trim(ps_activite_prenom))) || ' ' || upper(strip_accents(trim(ps_activite_nom))),
                       coalesce(coordonnees_voie, ''), coalesce(coordonnees_code_postal, '')
                FROM {_ameli_ps(j)} WHERE type_ps_code = '5'""").fetchall()
            par_nom: dict[str, list] = {}
            for n, v, c in rows:
                if (v, c) not in par_nom.setdefault(n, []):
                    par_nom[n].append((v, c))
            adr.append(par_nom)
        noms = {a["nom"]: con.execute("SELECT upper(strip_accents(trim(?)))", [a["nom"]]).fetchall()[0][0] for a in arr}
    finally:
        con.close()
    return [indice_arrivee(a, adr[0].get(noms[a["nom"]], []), adr[1].get(noms[a["nom"]], []), js) for a in arr]


def ameli_jours() -> list[str]:
    racine = DATA_DIR / "raw" / "ameli"
    return sorted(p.name for p in racine.glob("*") if (p / "liste-ps.csv.gz").exists()) if racine.exists() else []


def ameli_diff(avant: str, apres: str, version: Path) -> dict:
    """Entrées de dentistes (nom, prénom, code postal, voie) nouvelles et disparues entre deux fichiers Ameli.
    Une entrée dont le même nom + prénom + code postal existe de l'autre côté avec une autre voie est une
    réécriture d'adresse (ou un déménagement dans la commune). Les autres sont rapprochées, par prénom + nom
    et code postal, des praticiens entrés dans une structure (ou sortis) de l'historique entre les deux dates."""
    con = duckdb.connect()
    try:
        for nom, j in (("a", avant), ("b", apres)):
            con.execute(f"""
                CREATE TEMP TABLE {nom} AS SELECT DISTINCT upper(strip_accents(trim(ps_activite_nom))) AS nom,
                       upper(strip_accents(trim(ps_activite_prenom))) AS prenom, coordonnees_code_postal AS cp,
                       upper(coalesce(coordonnees_voie, '')) AS voie
                FROM {_ameli_ps(j)} WHERE type_ps_code = '5'""")
        con.execute("CREATE TEMP TABLE nouv AS SELECT * FROM b EXCEPT SELECT * FROM a")
        con.execute("CREATE TEMP TABLE disp AS SELECT * FROM a EXCEPT SELECT * FROM b")
        # praticiens (nom de famille, code postal) d'une structure apparue ou rejointe / quittée entre les deux dates
        con.execute(f"""
            CREATE TEMP TABLE ps AS
            SELECT ps.rpps, ps.id_structure, ps.first_seen, ps.last_seen, s.code_postal
            FROM read_parquet('{version / 'praticien_structure.parquet'}') ps
            JOIN read_parquet('{version / 'structure.parquet'}') s USING (id_structure)""")
        snaps = historique.racine() / "snapshots"
        jours = _jours(version)
        dernier = jours[-1]
        con.execute(f"""
            CREATE TEMP TABLE noms AS
            SELECT DISTINCT rpps, upper(strip_accents(trim(nom))) AS nom
            FROM read_parquet([{', '.join(repr(str(snaps / j / 'activites.parquet')) for j in jours)}])""")
        premier = jours[0]
        con.execute(f"""
            CREATE TEMP TABLE entres AS SELECT n.nom, p.code_postal FROM ps p JOIN noms n USING (rpps)
            WHERE p.first_seen > DATE '{premier}' AND p.first_seen <= DATE '{apres}'""")
        con.execute(f"""
            CREATE TEMP TABLE sortis AS SELECT n.nom, p.code_postal FROM ps p JOIN noms n USING (rpps)
            WHERE p.last_seen < DATE '{dernier}' AND p.last_seen >= DATE '{avant}'""")

        def compte(t: str, autre: str, rpps: str) -> dict:
            tot = con.execute(f"SELECT count(*) FROM {t}").fetchall()[0][0]
            reecrit = con.execute(f"SELECT count(*) FROM {t} x WHERE EXISTS (SELECT 1 FROM {autre} y "
                                  f"WHERE y.nom = x.nom AND y.prenom = x.prenom AND y.cp = x.cp)").fetchall()[0][0]
            # l'activité RPPS archivée donne « PRÉNOM NOM » en un seul champ
            rapproche = con.execute(f"""
                SELECT count(*) FROM {t} x WHERE NOT EXISTS (SELECT 1 FROM {autre} y
                      WHERE y.nom = x.nom AND y.prenom = x.prenom AND y.cp = x.cp)
                  AND EXISTS (SELECT 1 FROM {rpps} r WHERE r.code_postal = x.cp AND r.nom = x.prenom || ' ' || x.nom)
            """).fetchall()[0][0]
            return {"total": tot, "reecritures": reecrit, "rapprochees": rapproche}
        return {"avant": avant, "apres": apres, "couvert_rpps": (premier, dernier),
                "nouvelles": compte("nouv", "disp", "entres"), "disparues": compte("disp", "nouv", "sortis")}
    finally:
        con.close()


# --- note -----------------------------------------------------------------------------------------------

def run(db: Path | None = None) -> Path:
    version = historique.courant()
    if version is None:
        raise SystemExit("aucun historique publié")
    jours = _jours(version)
    premier, dernier = date.fromisoformat(jours[0]), date.fromisoformat(jours[-1])
    duree = (dernier - premier).days
    rng = random.Random(GRAINE)
    out = DATA_DIR / "out" / "mesure" / "classification" / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    L: list[str] = [
        "# Mesures préalables de la classification (étape K0)", "",
        f"Généré le {date.today():%d/%m/%Y} par `prospection mesure-classification` "
        "(`src/prospection/mesure_classification.py`). Plan : `plans/plan-classification-prospection.md`. "
        f"Historique publié : {len(jours)} extractions RPPS du {premier:%d/%m/%Y} au {dernier:%d/%m/%Y} "
        f"({duree} jours). Comptages seulement ; les échantillons nominatifs à vérifier sont dans "
        f"`data/out/mesure/classification/{date.today().isoformat()}/` (non versionné).", ""]

    # K0.1
    paires = paires_adresses(version)
    ech = echantillon_adresses(paires, rng)
    cols = ["id_ancien", "id_nouveau", "jour_nouveau", "rs_ancienne", "adresse_ancienne", "cp_ancien", "rs_nouvelle",
            "adresse_nouvelle", "cp_nouveau", "meme_adresse_regle"]
    ecrire_echantillon(out / "k0-1-adresses.xlsx", cols, [[p[c] for c in cols] for p in ech],
                       a_remplir={"meme_adresse_verifiee": ["oui", "non", "incertain"], "source_verification": [],
                                  "remarque": []})
    n_meme = sum(1 for p in paires if p["meme_adresse_regle"])
    n_cp = sum(1 for p in paires if not p["meme_adresse_regle"] and p["cp_ancien"] == p["cp_nouveau"])
    L += ["## K0.1 Reconnaissance d'adresse (`diff.meme_adresse_sql`)", "",
          f"Paires de successions (ancienne → nouvelle structure, adresses renseignées) : **{len(paires)}** ; "
          f"jugées même adresse : **{n_meme}** ; jugées différentes au même code postal : **{n_cp}** ; "
          f"autre code postal : {len(paires) - n_meme - n_cp}.", "",
          f"Échantillon à vérifier à la main : {len(ech)} paires (`k0-1-adresses.xlsx`, colonnes "
          "`meme_adresse_verifiee`, `source_verification`). Taux d'erreur : résultat des vérifications à la main "
          "dans `plans/plan-classification-prospection.md` (K0.1).", ""]

    # K0.2
    con = sqlite3.connect(db or DATA_DIR / "app.sqlite")
    try:
        labs = labos_cibles(con)
    finally:
        con.close()
    evs = historique.evenements(categories_=list(CATEGORIES_VOLUME), limite=None)
    placer = labos.placement_defaut()
    L += ["## K0.2 Événements par labo et par mois", "",
          f"Labos : **{len(labs)}** labos certains (IDCC 0993) présents, hors groupes et hors opposition à la "
          "diffusion commerciale, avec au moins un établissement placé (coordonnées Sirene). Un événement compte "
          "pour un labo s'il est à moins du rayon d'un de ses établissements (centroïde de la commune de "
          f"l'événement). Comptes ramenés à 30 jours depuis {duree} jours d'historique : **ordre de grandeur "
          "seulement**, à refaire à 60 puis 90 jours. Une reprise par un confrère extérieur compte aujourd'hui "
          "comme une installation plus un départ (étape K2).", ""]
    for rayon in RAYONS_KM:
        vol = volume_par_labo(evs, labs, rayon_km=rayon, jours=duree, placer=placer)
        L += [f"### Rayon {rayon} km", "",
              "| Catégorie | Événements (France) | Labos à 0 | 1er quartile / mois | Médiane / mois | 3e quartile / mois | Max / mois |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for cat, v in vol.items():
            L.append(f"| {categories.PAR_CODE[cat].libelle} | {v['evenements']} | {_pct(v['zero'], v['labos'])} | "
                     f"{_num(v['p25'])} | {_num(v['mediane'])} | {_num(v['p75'])} | {_num(v['max'])} |")
        L.append("")

    # K0.3
    arr = arrivees(version, historique.racine() / "snapshots")
    L += ["## K0.3 Arrivées d'un praticien dans une structure déjà présente", "",
          f"Entre deux extractions consécutives : **{len(arr)}** arrivées ({len({a['rpps'] for a in arr})} praticiens), "
          f"dont {sum(1 for a in arr if a['decideur'])} comme décideur, "
          f"{sum(1 for a in arr if a['est_centre'])} dans un centre de santé, "
          f"{sum(1 for a in arr if a['reste_ailleurs'])} qui restent aussi dans leur structure précédente (second lieu).", "",
          "| Origine à l'extraction précédente | Arrivées | Part | Dont décideur | Dont centre de santé |",
          "| --- | --- | --- | --- | --- |"]
    for code, lib in ORIGINES.items():
        sous = [a for a in arr if a["origine"] == code]
        L.append(f"| {lib} | {len(sous)} | {_pct(len(sous), len(arr))} | {sum(1 for a in sous if a['decideur'])} | "
                 f"{sum(1 for a in sous if a['est_centre'])} |")
    # échantillon : les arrivées réelles probables d'abord (autre adresse, nouveau au RPPS), puis le reste
    prioritaires = [a for a in arr if a["origine"] in ("autre_adresse", "nouveau_rpps") and not a["est_centre"]]
    ech3 = rng.sample(prioritaires, min(20, len(prioritaires)))
    reste = [a for a in arr if a not in ech3]
    ech3 += rng.sample(reste, min(TAILLE_ECHANTILLON - len(ech3), len(reste)))
    # colonnes utiles à la vérification d'abord, l'indice Ameli juste avant les colonnes à remplir
    cols3 = ["nom", "raison_sociale", "adresse", "code_postal", "ancienne_adresse", "reste_ailleurs", "origine",
             "est_centre", "mode", "decideur", "nb_praticiens", "jour", "rpps", "id_structure", "ancienne"]
    lignes3 = [[a[c] for c in cols3] for a in ech3]
    indices = indices_ameli(ech3, _jours(version)[0])
    if indices:
        cols3 += [k for k in indices[0] if k != "proposition"]
        lignes3 = [ligne + [v for k, v in i.items() if k != "proposition"]
                   + ([i["proposition"], "Annuaire santé Ameli (fichiers archivés)"] if i["proposition"] else [])
                   for ligne, i in zip(lignes3, indices)]
    ecrire_echantillon(out / "k0-3-arrivees.xlsx", cols3, lignes3,
                       a_remplir={"verdict": VERDICTS_ARRIVEE, "source_verification": [], "remarque": []})
    L += ["", f"Échantillon à vérifier à la main : {len(ech3)} arrivées (`k0-3-arrivees.xlsx` ; verdict : vraie "
          "arrivée, réorganisation ANS, remplaçant, salarié de centre, autre). Le verdict est pré-rempli quand "
          "l'annuaire Ameli archivé tranche (`indice_arrivee`) ; les autres lignes sont à vérifier à la main. Résultats "
          "des vérifications : `plans/plan-classification-prospection.md` (K0.3).", ""]

    # K0.5
    aj = ameli_jours()
    L += ["## K0.5 Annuaire santé Ameli d'un fichier à l'autre", ""]
    if len(aj) >= 2:
        d = ameli_diff(aj[-2], aj[-1], version)
        L += [f"Fichiers « Dentistes » du {date.fromisoformat(d['avant']):%d/%m/%Y} et du "
              f"{date.fromisoformat(d['apres']):%d/%m/%Y} ; clé nom + prénom + code postal + voie.", "",
              "| | Entrées | Même nom, prénom et code postal de l'autre côté (réécriture ou déménagement dans la commune) | "
              "Autres, rapprochées d'un praticien RPPS entré / sorti au même code postal | Autres, sans rapprochement |",
              "| --- | --- | --- | --- | --- |"]
        for k, lib in (("nouvelles", "Nouvelles"), ("disparues", "Disparues")):
            v = d[k]
            sans = v["total"] - v["reecritures"] - v["rapprochees"]
            L.append(f"| {lib} | {v['total']} | {v['reecritures']} ({_pct(v['reecritures'], v['total'])}) | "
                     f"{v['rapprochees']} ({_pct(v['rapprochees'], v['total'])}) | {sans} ({_pct(sans, v['total'])}) |")
        L += ["", f"Rapprochement par prénom + nom et code postal (aucun numéro RPPS dans Ameli) "
              f"avec l'historique RPPS du {premier:%d/%m/%Y} au {dernier:%d/%m/%Y} : un rapprochement est un indice, "
              "pas une identité. L'historique ne couvre pas les semaines avant son début.", ""]
    else:
        L += ["Moins de deux fichiers « Dentistes » archivés : non mesuré.", ""]
    L += ["## K0.4 API FHIR Annuaire Santé", "",
          "Non mesuré : l'API demande une clé (compte gratuit sur le portail de l'ANS). À faire à la main.", ""]
    NOTE.write_text("\n".join(L), encoding="utf-8")
    return NOTE
