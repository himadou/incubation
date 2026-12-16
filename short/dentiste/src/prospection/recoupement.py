"""Annuaire santé Ameli comme second avis sur les mouvements (``plans/plan-amelioration-classement-v2.md``, C3).

Ameli n'a pas de numéro RPPS : un praticien y est retrouvé par prénom + nom, puis l'adresse par
``adresses.comparer``. Un nom porté par plusieurs praticiens au RPPS ne reçoit aucun avis.

**Ameli n'est pas indépendant du RPPS** : la CNAM écrit que son système d'information est « alimenté par des
informations en provenance du répertoire RPPS » (descriptif du fichier PS). Il devance pourtant souvent le RPPS public
(mesure du 15/12/2026). D'où la règle : un accord constaté **après** le changement du RPPS est dit « aussi dans
Ameli », jamais « confirmé » ; seul un Ameli qui avait l'information **avant** le registre apporte quelque chose.

Avis (``Avis.code``) :

- ``avant_registre`` : à cette adresse dans un fichier Ameli publié avant le changement du registre. Pour un
  déménagement ou une installation, le changement est peut-être ancien : priorité la plus basse ;
- ``aussi_dans_ameli`` : à cette adresse dans Ameli, seulement après le registre. Rien ne change ;
- ``ancienne_seule`` : déménagement, Ameli ne connaît que l'ancienne adresse. « À vérifier » au-delà de
  ``FICHIERS_RETARD`` fichiers publiés depuis le changement (hypothèse : retard normal d'Ameli) ;
- ``encore_la`` : départ, le praticien est encore à l'adresse dans un fichier Ameli publié après : « à vérifier » ;
- ``aussi_ailleurs`` : déménagement ou installation, le dernier fichier Ameli a le praticien à la nouvelle adresse et à
  une autre : peut-être un deuxième site ou une correction, « à vérifier » (``AUSSI_AILLEURS``, 16/12/2026).

Interrupteur ``SECOND_AVIS`` : dans les deux versions depuis le 15/12/2026, pour tester le format avant la réponse
de l'avocat (l'auteur revient sur D1). Une arrivée masquée qu'Ameli montre à la même adresse, avant ou après le
registre, sort du masquage en sous-type ``arrivee_ameli`` (« Équipe qui s'agrandit », toujours « à vérifier ») :
``ARRIVEE_VUE``. Relecture de 15 cas le 15/12/2026 (``preparer_arrivees``) : 6 arrivées réelles, 2 déjà là, aucune
adresse fausse sur 8 cas tranchés ; vue avant ou après le registre, sans différence nette.
"""

from __future__ import annotations

import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import quote_plus

import duckdb
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from . import DATA_DIR, PROJECT_ROOT, adresses, historique
from .export import add_table_sheet, date_courte
from .ingest import ameli as ameli_ingest

SECOND_AVIS = True            # client et interne (D1 levé le 15/12/2026 pour tester le format)
ARRIVEE_VUE = ("avant_registre", "aussi_dans_ameli")   # arrivée qui sort du masquage (D4)
FICHIERS_RETARD = 2           # hypothèse : au-delà, une ancienne adresse seule dans Ameli n'est plus un simple retard
NOTE = PROJECT_ROOT / "plans" / "mesure-ameli.md"
GRAINE = 20261215
NB_RELECTURE = 15
VERDICTS_ARRIVEE = ("arrivée réelle", "déjà là avant", "pas à cette adresse", "incertain")
COLONNES_ARRIVEE = ("n", "groupe", "praticien", "cabinet", "adresse", "commune", "date_rpps", "ameli", "vient_de",
                    "recherche", "verdict", "source_verification", "commentaire", "cles")
A_REMPLIR = ("verdict", "source_verification", "commentaire")


def cle_nom(x: str | None) -> str:
    x = unicodedata.normalize("NFKD", x or "").encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z]", "", re.sub(r"^DR ", "", x))


@dataclass(frozen=True)
class Avis:
    code: str
    texte: str
    fichiers: int = 0         # ``ancienne_seule`` : fichiers Ameli publiés depuis le changement qui la donnent encore


class Ameli:
    """Adresses de chaque dentiste dans chaque fichier Ameli archivé : {clé du nom : {jour : {(voie, code postal)}}}."""

    def __init__(self, fiches: dict[str, dict[str, set[tuple[str, str]]]], jours: list[str]):
        self.fiches, self.jours = fiches, jours

    def ailleurs(self, nom: str | None, adresse: str | None, code_postal: str | None) -> list[tuple[str, str]]:
        """Autres adresses du praticien dans le dernier fichier, s'il y est aussi à cette adresse ; sinon []."""
        f = self.fiches.get(cle_nom(nom), {}).get(self.jours[-1], set()) if self.jours else set()
        meme = [(v, c) == (adresse, code_postal) or adresses.comparer(v, c, adresse, code_postal)[0] == adresses.CORRECTION
                for v, c in f]
        return sorted(x for x, m in zip(f, meme) if not m) if adresse and any(meme) else []

    def presences(self, nom: str | None, adresse: str | None, code_postal: str | None) -> list[bool] | None:
        """Présence à cette adresse dans chaque fichier ; None si le nom n'est dans aucun."""
        f = self.fiches.get(cle_nom(nom))
        if not f or not adresse:
            return None
        return [any((v, c) == (adresse, code_postal) or adresses.comparer(v, c, adresse, code_postal)[0]
                    == adresses.CORRECTION for v, c in f.get(j, ())) for j in self.jours]


def _jours() -> list[str]:
    return [p.name for p in ameli_ingest.snapshots()]


@lru_cache(maxsize=2)
def _charger(jours: tuple[str, ...], _empreinte: tuple[int, ...]) -> Ameli:
    con = duckdb.connect()
    fiches: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    try:
        for j in jours:
            t, _ = ameli_ingest.load_ps(con, ameli_ingest.RAW_DIR / "ameli" / j, table="ps")
            for nom, prenom, voie, cp in con.execute(f"SELECT DISTINCT nom, prenom, voie, code_postal FROM {t} "
                                                     "WHERE coalesce(voie, '') <> ''").fetchall():
                fiches[cle_nom(prenom) + cle_nom(nom)][j].add((" ".join(voie.split()), cp or ""))
    finally:
        con.close()
    return Ameli({k: dict(v) for k, v in fiches.items()}, list(jours))


def charger() -> Ameli | None:
    """Fichiers Ameli archivés, gardés en mémoire tant qu'aucun n'est ajouté. None sans fichier."""
    jours = _jours()
    if not jours:
        return None
    racine = ameli_ingest.RAW_DIR / "ameli"
    return _charger(tuple(jours), tuple((racine / j / f"{ameli_ingest.PS}.gz").stat().st_mtime_ns for j in jours))


@lru_cache(maxsize=2)
def _homonymes(fichier: str, _modifie: int) -> frozenset[str]:
    con = duckdb.connect()
    try:
        noms = con.execute(f"SELECT nom, count(DISTINCT rpps) FROM read_parquet('{fichier}') GROUP BY nom").fetchall()
    finally:
        con.close()
    compte = Counter()
    for nom, n in noms:
        compte[cle_nom(nom)] += n
    return frozenset(k for k, n in compte.items() if n > 1)


def homonymes() -> frozenset[str]:
    """Clés de nom portées par plusieurs praticiens dans la dernière extraction : aucun avis pour elles."""
    fichiers = sorted((historique.racine() / "snapshots").glob(f"*/{historique.ACTIVITES}"))
    return _homonymes(str(fichiers[-1]), fichiers[-1].stat().st_mtime_ns) if fichiers else frozenset()


def _court(j: str) -> str:
    return date_courte(j)[:5]


DEPARTS = ("avec_successeur", "sans_successeur", "autre_site")
# sous-types où le praticien est **nouveau** à l'adresse : sa présence antérieure dans Ameli dit quelque chose. Une
# reprise ou un passage au statut de titulaire concerne souvent un praticien qui y exerçait déjà : aucun avis.
NOUVEAU_A_L_ADRESSE = ("demenage", "hors_zone", "nouvelle_adresse", "adresse_occupee", "deuxieme_site", "arrivee",
                       "nouveau_praticien")


# déménagement ou installation dont le praticien est, dans le dernier fichier Ameli, à la nouvelle adresse **et** à
# une autre : jamais un vrai déménagement sur 20 vérifiés, un deuxième site ou une correction sur 2 (décision de
# l'auteur, 16/12/2026 ; **hypothèse** fragile) -> « à vérifier »
AUSSI_AILLEURS = ("demenage", "nouvelle_adresse", "adresse_occupee")


def avis(a: Ameli, nom: str | None, sous_type: str, jour: str, ici: dict, avant: dict | None = None) -> Avis | None:
    """Avis d'Ameli sur une ligne de mouvement. ``jour`` : publication du registre où le changement est vu ;
    ``ici`` / ``avant`` : {adresse, code_postal}."""
    if sous_type not in (*DEPARTS, *NOUVEAU_A_L_ADRESSE):
        return None
    p = a.presences(nom, ici["adresse"], ici["code_postal"])
    if p is None:
        return None
    apres = [i for i, j in enumerate(a.jours) if j >= jour]
    if sous_type in DEPARTS:
        derniers = [i for i in apres if p[i]]
        return Avis("encore_la", f"encore à cette adresse dans Ameli le {_court(a.jours[derniers[-1]])}") if derniers else None
    if sous_type in AUSSI_AILLEURS and (autres := a.ailleurs(nom, ici["adresse"], ici["code_postal"])):
        v, c = autres[0]
        return Avis("aussi_ailleurs", f"Ameli le montre aussi au {v.title()}, {c} le {_court(a.jours[-1])} : peut-être un "
                                      "deuxième site ou une correction d'adresse")
    if any(p[i] for i, j in enumerate(a.jours) if j < jour):
        premier = a.jours[p.index(True)]
        texte = (f"à cette adresse dans Ameli dès le {_court(premier)}, avant le registre"
                 + (" (premier fichier consulté : changement peut-être ancien)" if premier == a.jours[0] else ""))
        return Avis("avant_registre", texte)
    if any(p[i] for i in apres):
        return Avis("aussi_dans_ameli", f"aussi dans Ameli depuis le {_court(a.jours[p.index(True)])}")
    if sous_type in ("demenage", "hors_zone") and avant:
        q = a.presences(nom, avant["adresse"], avant["code_postal"]) or []
        seule = [i for i in apres if q and q[i]]
        if seule and seule[-1] == len(a.jours) - 1:
            return Avis("ancienne_seule", f"Ameli donne encore l'ancienne adresse le {_court(a.jours[-1])} "
                                          f"({len(seule)} fichier{'s' if len(seule) > 1 else ''} depuis le changement)",
                        len(seule))
    return None


def effet(av: Avis | None, fiabilite: str, priorite: int | None) -> tuple[str, int | None]:
    """(fiabilité, priorité) après l'avis. Jamais « sûr » de plus : Ameli n'est pas une source indépendante."""
    if av is None:
        return fiabilite, priorite
    if av.code == "avant_registre":
        return fiabilite, 3
    if av.code in ("encore_la", "aussi_ailleurs") or (av.code == "ancienne_seule" and av.fichiers > FICHIERS_RETARD):
        return "a_verifier", priorite
    return fiabilite, priorite


# --- mesure ---------------------------------------------------------------------------------------------

def _activites() -> dict[str, dict[str, set[tuple[str, str]]]]:
    """{jour : {clé du nom : {(adresse, code postal)}}} au RPPS."""
    out = {}
    con = duckdb.connect()
    try:
        for f in sorted((historique.racine() / "snapshots").glob(f"*/{historique.ACTIVITES}")):
            d: dict[str, set] = defaultdict(set)
            for nom, adr, cp in con.execute(f"SELECT nom, adresse, code_postal FROM read_parquet('{f}') "
                                            "WHERE coalesce(adresse, '') <> ''").fetchall():
                d[cle_nom(nom)].add((adr, cp or ""))
            out[f.parent.name] = d
    finally:
        con.close()
    return out


def _dans(x: tuple[str, str], ens) -> tuple[str, str] | None:
    return next((y for y in ens if y == x or adresses.comparer(y[0], y[1], x[0], x[1])[0] == adresses.CORRECTION), None)


def independance(a: Ameli, rpps: dict[str, dict[str, set]], exclus: frozenset[str]) -> dict:
    """Comptages : qui a une adresse nouvelle le premier, et comment elle est écrite."""
    jr, ja = sorted(rpps), a.jours
    r0, r1 = rpps[jr[0]], rpps[jr[-1]]
    noms = (set(r1) | set(r0)) & set(a.fiches) - exclus      # praticiens qu'Ameli connaît, au nom unique
    am = {j: {k: f[j] for k, f in a.fiches.items() if j in f} for j in ja}
    res = {"rpps": Counter(), "ameli": Counter(), "avance_jours": Counter(), "ecriture": Counter(),
           "periode": (jr[0], jr[-1], ja)}
    for k in noms & set(am[ja[-1]]):
        for x in r1.get(k, ()):
            if (y := _dans(x, am[ja[-1]][k])):
                res["ecriture"]["identique" if " ".join(x[0].upper().split()) == y[0].upper() else "réécrite"] += 1
    for k in noms:
        for x in r1.get(k, ()):
            if _dans(x, r0.get(k, ())):
                continue
            vu = next(j for j in jr if _dans(x, rpps[j].get(k, ())))
            dans_ameli = next((j for j in ja if _dans(x, am[j].get(k, ()))), None)
            if dans_ameli is None:
                res["rpps"]["absente d'Ameli à la fin"] += 1
            elif dans_ameli < vu:
                res["rpps"]["dans Ameli avant le registre"] += 1
                res["avance_jours"][vu] += 1
            else:
                res["rpps"]["dans Ameli après le registre"] += 1
    for k in noms & set(am[ja[-1]]):
        for x in am[ja[-1]][k]:
            if _dans(x, am[ja[0]].get(k, ())):
                continue
            vu = next(j for j in ja if _dans(x, am[j].get(k, ())))
            au_rpps = next((j for j in jr if _dans(x, rpps[j].get(k, ()))), None)
            res["ameli"]["absente du registre à la fin" if au_rpps is None else
                         "déjà au registre au début" if au_rpps == jr[0] else
                         "au registre après Ameli" if au_rpps > vu else "au registre avant Ameli"] += 1
    return res


def _tableau(titre: str, c: Counter) -> list[str]:
    return [f"| {titre} | Adresses |", "| --- | --- |", *(f"| {k} | {v} |" for k, v in c.most_common()),
            f"| **Total** | {sum(c.values())} |", ""]


def rapport(ind: dict, effets: Counter) -> str:
    j0, j1, ja = ind["periode"]
    ecr = ind["ecriture"]
    n = sum(ecr.values())
    lignes = [
        "# Ameli face au RPPS", "",
        f"Généré par `prospection mesure-ameli` (plan `plans/plan-amelioration-classement-v2.md`, C3). Registre du "
        f"{date_courte(j0)} au {date_courte(j1)} ; fichiers Ameli du {', '.join(_court(j) for j in ja[:-1])} et du "
        f"{date_courte(ja[-1])}. Praticiens au nom unique au registre et présents dans au moins un fichier Ameli ; même adresse au sens de `adresses.comparer`. "
        "Comptages seulement.", "",
        "Source officielle : le système d'information de la CNAM est « alimenté par des informations en provenance du "
        "répertoire RPPS, du répertoire FINESS et des ARS » ([descriptif du fichier PS](https://static.data.gouv.fr/"
        "resources/annuaire-sante-ameli/20251222-112026/annuaire-sante-ameli-descriptif-du-fichier-professionnels-de-"
        "sante-ps-.pdf)). Ameli n'est donc pas une source indépendante ; la mesure dit seulement qui a l'information le "
        "premier.", "",
        "## Adresses apparues au registre pendant la période", "", *_tableau("Dans Ameli", ind["rpps"]),
        "Date de publication au registre des adresses qu'Ameli avait avant :", "",
        "| Registre | Adresses |", "| --- | --- |", *(f"| {date_courte(j)} | {v} |" for j, v in sorted(ind["avance_jours"].items())), "",
        "## Adresses apparues dans Ameli pendant la période", "", *_tableau("Au registre", ind["ameli"]),
        "## Écriture", "",
        f"Même lieu dans les deux sources au {date_courte(ja[-1])} : {n} couples praticien-adresse, écrits pareil "
        f"dans {ecr['identique']} cas ({round(100 * ecr['identique'] / n) if n else 0} %). Ameli normalise les adresses "
        "(indice collé, abréviations) : cela ne dit pas d'où il les tient.", "",
        "## Avis donnés aux mouvements (version interne)", "",
        "| Mouvement | Avis | Lignes |", "| --- | --- | --- |",
        *(f"| {m} | {a} | {v} |" for (m, a), v in sorted(effets.items())), "",
    ]
    return "\n".join(lignes)


def mesurer(mouvements_: list[dict]) -> Path:
    a = charger()
    if a is None:
        raise FileNotFoundError("Aucun fichier Ameli archivé : lancer `prospection archive --source ameli`")
    ind = independance(a, _activites(), homonymes())
    effets = Counter((m["sous_type"], m.get("ameli_avis") or "aucun") for m in mouvements_
                     if m["categorie"] not in ("administratif", "contact"))
    NOTE.write_text(rapport(ind, effets), encoding="utf-8")
    return NOTE


# --- relecture des arrivées (D4) ------------------------------------------------------------------------

def arrivees_a_relire(mouvements_: list[dict]) -> list[dict]:
    """Arrivées masquées que montre Ameli : toutes celles vues avant le registre, complétées au hasard (graine fixe)
    par celles vues après, jusqu'à ``NB_RELECTURE``."""
    arr = [m for m in mouvements_ if m["sous_type"] in ("arrivee", "arrivee_ameli") and m.get("ameli_avis")]
    avant = [m for m in arr if m["ameli_avis"] == "avant_registre" and "premier fichier" not in m["ameli"]]
    apres = [m for m in arr if m["ameli_avis"] == "aussi_dans_ameli"]
    rng = random.Random(GRAINE)
    reste = rng.sample(apres, min(len(apres), max(0, NB_RELECTURE - len(avant))))
    return ([{**m, "groupe": "Ameli avant le registre"} for m in avant]
            + [{**m, "groupe": "Ameli après le registre"} for m in reste])


def fichier_arrivees() -> Path:
    return DATA_DIR / "eval" / "arrivees-ameli.xlsx"


def preparer_arrivees(mouvements_: list[dict]) -> Path:
    """Classeur pré-rempli et son guide. Jamais par-dessus un fichier existant : il peut contenir des verdicts."""
    chemin = fichier_arrivees()
    if chemin.exists():
        raise FileExistsError(f"{chemin} existe déjà et peut contenir des verdicts : le déplacer d'abord")
    lignes = []
    for i, m in enumerate(arrivees_a_relire(mouvements_), 1):
        lieu = f"{m['adresse'] or ''}, {m['code_postal'] or ''} {m['commune'] or ''}".strip()
        lignes.append({
            "n": i, "groupe": m["groupe"], "praticien": m["praticien"], "cabinet": m["raison_sociale"], "adresse": lieu,
            "commune": m["commune"], "date_rpps": date_courte(str(m["jour"])), "ameli": m["ameli"],
            "vient_de": m["ancien_cabinet"],
            "recherche": "https://www.google.com/search?q=" + quote_plus(
                f"{(m['praticien'] or '').removeprefix('Dr ')} dentiste {m['commune'] or m['code_postal'] or ''}"),
            "cles": json.dumps([m["id_mouvement"], m["id_structure"], str(m["jour"])])})
    wb = Workbook()
    ws = add_table_sheet(wb, "a_verifier", COLONNES_ARRIVEE, [[l.get(c) for c in COLONNES_ARRIVEE] for l in lignes],
                         widths={"n": 5, "groupe": 22, "praticien": 26, "cabinet": 30, "adresse": 38, "commune": 18,
                                 "date_rpps": 12, "ameli": 45, "vient_de": 38, "recherche": 14, "verdict": 22,
                                 "source_verification": 40, "commentaire": 30},
                         choices={"verdict": VERDICTS_ARRIVEE})
    wb.remove(wb["Sheet"])
    col = {c: i for i, c in enumerate(COLONNES_ARRIVEE, 1)}
    jaune = PatternFill("solid", fgColor="FFF6D6")
    for ligne in range(2, ws.max_row + 1):
        for c in ws[ligne]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        cell = ws.cell(ligne, col["recherche"])
        cell.hyperlink, cell.value = cell.value, "Rechercher"
        cell.font = Font(color="0563C1", underline="single")
        for c in A_REMPLIR:
            ws.cell(ligne, col[c]).fill = jaune
    ws.freeze_panes = "D2"
    ws.column_dimensions[ws.cell(1, col["cles"]).column_letter].hidden = True
    chemin.parent.mkdir(parents=True, exist_ok=True)
    wb.save(chemin)
    (chemin.parent / "LISEZMOI-arrivees-ameli.html").write_text(_guide(lignes), encoding="utf-8")
    return chemin


def _guide(lignes: list[dict]) -> str:
    avant = sum(l["groupe"] == "Ameli avant le registre" for l in lignes)
    cas = [("Le dentiste exerce bien dans ce cabinet, et depuis peu (site, Doctolib ou annonce récente)", "arrivée réelle"),
           ("Il y exerce, mais depuis longtemps (bien avant la date du registre)", "déjà là avant"),
           ("Il n'exerce pas à cette adresse", "pas à cette adresse"), ("Rien de clair après 3 minutes", "incertain")]
    tableau = "".join(f"<tr><td>{escape(a)}</td><td><code>{escape(b)}</code></td></tr>" for a, b in cas)
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comment remplir arrivees-ameli.xlsx</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:44em;margin:2em auto;padding:0 1em;color:#1a1a1a;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.4em .6em;text-align:left;vertical-align:top}}
code{{background:#f1f1f1;padding:0 .25em}}.ex{{background:#fff6d6;padding:.6em 1em}}</style></head><body>
<h1>Comment remplir <code>arrivees-ameli.xlsx</code></h1>
<p><strong>But :</strong> savoir si les arrivées dans une équipe que montre aussi l'annuaire Ameli sont réelles. Elles sont
masquées aujourd'hui ; vos réponses décident si on les affiche.</p>
<p>Il y a <strong>{len(lignes)} lignes</strong>. Les {avant} premières (« Ameli avant le registre ») comptent le plus : Ameli les
connaissait avant le registre. Les autres servent de comparaison.</p>
<h2>Pour chaque ligne</h2>
<ol><li>Lisez le praticien, le cabinet et la colonne <code>ameli</code>.</li>
<li>Cliquez sur <strong>Rechercher</strong>. Ouvrez une page <strong>du cabinet, Doctolib ou l'annuaire Ameli</strong>, pas le
résumé IA de Google.</li>
<li>Choisissez le <code>verdict</code> (case jaune) et collez l'adresse de la page dans <code>source_verification</code>.</li></ol>
<table><tr><th>Vous constatez…</th><th><code>verdict</code></th></tr>{tableau}</table>
<p>Trois minutes par ligne au plus. N'appelez pas les cabinets.</p>
<h2>Exemple (inventé)</h2>
<div class="ex"><p>Dr Anne Exemple, Cabinet des Tilleuls, registre du 02/12. Sa fiche Doctolib au cabinet des Tilleuls dit
« nouvelle praticienne depuis novembre ».</p><p><code>verdict</code> : <code>arrivée réelle</code>.</p></div>
<h2>Quand c'est fini</h2>
<p>Enregistrez au format <strong>.xlsx</strong>, sous le même nom, puis dites à Claude : « les arrivées sont relues ».</p>
</body></html>
"""
