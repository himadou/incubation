"""Nature de chaque structure et rattachement des cabinets de groupe à une société Sirene (v5.3, R1.2, décision D8).

Reprend, en module reproductible, l'analyse ponctuelle du 20/12/2026 (``data/out/analyse-groupes/rapport.md``).

**Candidats** : établissements Sirene actifs, d'unités actives, d'activité 86.23Z / 86.23Y (NAF ou NAF 2025), d'une
SEL, SCP ou SCM (``CODES``), lus dans le dernier stock archivé (``ingest/sirene_stock.py``). Diffusion partielle
(« P ») : jamais rattachée (comptée seulement).

**Cabinets** : structures « cabinet de groupe » (SA08) d'un jour de l'historique (``historique`` : snapshot
``structures.parquet``).

**Classes** (adresse comparée par ``adresses.decomposer``, même code postal) :

- **A** : une seule société à l'adresse exacte (numéro, indice, voie et type de voie compatibles), dont un nom Sirene
  contient le nom d'un praticien du cabinet ;
- **B** : une seule société à l'adresse exacte, sans ce nom ;
- **C** : plusieurs sociétés à l'adresse exacte, ou seulement la même voie et le même code postal ;
- **N** : rien.

Un cabinet numéroté sans candidat exact peut être rattaché par la Base adresse nationale : même point « housenumber »
que celui d'un candidat de même numéro dans le code postal ou la commune (``ban.SCORE_RATTACHE``, et l'une des deux
adresses trouvée telle quelle). Lecture du cache BAN seulement ; ``--reseau`` complète d'abord le cache.

**Douteux** : la société trouvée figure déjà au RPPS comme société d'exercice (SA09) sans aucun praticien commun avec
le cabinet : probablement celle d'un confrère à la même adresse.

**Méthode stricte (D8)** : A ou B, et pas douteux. La structure est alors ``livrable`` sous la dénomination Sirene,
jamais sous la raison sociale RPPS. Livrables aussi : sociétés d'exercice (SA09) et centres de santé (SA05). Le reste
(cabinets individuels, cabinets de groupe non rattachés) est un ``indice`` : seulement en décompte par commune
(``agregats.py``). La même adresse ne prouve pas que le cabinet appartient à la société : méthode stricte (D8), non validée
juridiquement (D17 : pas d'avocat consulté).
"""

from __future__ import annotations

import json
import logging
import random
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

import duckdb

from . import DATA_DIR, adresses, ban, geo, historique
from .ingest import sirene_stock

log = logging.getLogger(__name__)

CODES = {6589: "SCM", 5485: "SEL", 5785: "SEL", 5585: "SEL", 5685: "SEL", 5385: "SEL", 6572: "SCP", 6585: "SCP"}
NOMS_CODES = {5485: "SELARL", 5785: "SELAS", 5585: "SELAFA", 5685: "SELAFA", 5385: "SELCA", 6589: "SCM",
              6572: "SCP de dentistes", 6585: "autre SCP"}
NAF = sirene_stock.NAF
LIVRABLES_PAR_NATURE = ("SA05", "SA09")       # centre de santé, société d'exercice
GROUPE = "SA08"
GRAINE = 20261220                              # tirage des 40 rapprochements à vérifier (celui du 20/12/2026)
PAR_CLASSE = 20
DOSSIER = DATA_DIR / "out" / "analyse-groupes"
CACHE = DATA_DIR / "cache" / "rattachement"
DENTAIRE = re.compile(r"DENT(AIRE|ISTE|AL|ISTES|AIRES)?\b|ORTHODON|ODONTO|STOMATO")
VERDICTS = ("même cabinet", "société d'un confrère", "je ne sais pas")


@dataclass
class Rattachement:
    id_structure: str
    classe: str                    # A, B, C, N
    raison: str = ""               # C : « plusieurs » ou « voie »
    siren: str | None = None
    siret: str | None = None
    type_societe: str | None = None
    categorie_juridique: int | None = None
    denomination: str | None = None
    douteux: bool = False
    par_ban: bool = False

    @property
    def strict(self) -> bool:
        return self.classe in ("A", "B") and not self.douteux


def _sql(p: Path) -> str:
    return "'" + str(p).replace("'", "''") + "'"


def _dicts(con, sql: str) -> list[dict]:
    c = con.execute(sql)
    noms = [d[0] for d in c.description]
    return [dict(zip(noms, r)) for r in c.fetchall()]


def _adresse(*parts) -> str:
    return " ".join(x for x in parts if x and x != "[ND]")


def candidats(con, f: dict[str, Path]) -> list[dict]:
    naf = ", ".join(f"'{x}'" for x in NAF)
    rows = _dicts(con, f"""
      SELECT e.siren, e.siret, e.statutDiffusionEtablissement = 'P' OR u.statutDiffusionUniteLegale = 'P' AS partiel,
        TRY_CAST(u.categorieJuridiqueUniteLegale AS INTEGER) cj,
        e.numeroVoieEtablissement::VARCHAR num, e.indiceRepetitionEtablissement ind, e.typeVoieEtablissement typ,
        e.libelleVoieEtablissement voie, e.codePostalEtablissement cp, e.codeCommuneEtablissement com,
        u.denominationUniteLegale denomination,
        concat_ws(' | ', u.denominationUniteLegale, u.denominationUsuelle1UniteLegale, u.denominationUsuelle2UniteLegale,
          u.denominationUsuelle3UniteLegale, e.denominationUsuelleEtablissement, e.enseigne1Etablissement,
          e.enseigne2Etablissement, e.enseigne3Etablissement) AS noms
      FROM read_parquet({_sql(f['etablissements'])}) e JOIN read_parquet({_sql(f['unites'])}) u USING (siren)
      WHERE e.etatAdministratifEtablissement = 'A' AND u.etatAdministratifUniteLegale = 'A'
        AND (e.activitePrincipaleEtablissement IN ({naf}) OR e.activitePrincipaleNAF25Etablissement IN ({naf}))
        AND TRY_CAST(u.categorieJuridiqueUniteLegale AS INTEGER) IN ({','.join(map(str, CODES))})""")
    for c in rows:
        c["adresse"] = _adresse(c["num"], c["ind"], c["typ"], c["voie"])
        c["a"] = adresses.decomposer(c["adresse"], c["cp"])
        c["type"] = CODES[c["cj"]]
        c["txt"] = " " + adresses._plain((c["noms"] or "").replace("|", " ")) + " "
    return rows


def scm_toutes(con, f: dict[str, Path]) -> list[dict]:
    """SCM actives et diffusibles, tous codes d'activité (variante SCM, hors méthode validée)."""
    rows = _dicts(con, f"""
      SELECT e.siren, e.activitePrincipaleEtablissement naf, e.numeroVoieEtablissement::VARCHAR num,
        e.indiceRepetitionEtablissement ind, e.typeVoieEtablissement typ, e.libelleVoieEtablissement voie,
        e.codePostalEtablissement cp,
        concat_ws(' ', u.denominationUniteLegale, u.denominationUsuelle1UniteLegale, u.denominationUsuelle2UniteLegale,
          u.denominationUsuelle3UniteLegale, e.denominationUsuelleEtablissement, e.enseigne1Etablissement,
          e.enseigne2Etablissement, e.enseigne3Etablissement) noms
      FROM read_parquet({_sql(f['etablissements'])}) e JOIN read_parquet({_sql(f['unites'])}) u USING (siren)
      WHERE e.etatAdministratifEtablissement = 'A' AND u.etatAdministratifUniteLegale = 'A'
        AND TRY_CAST(u.categorieJuridiqueUniteLegale AS INTEGER) = 6589
        AND e.statutDiffusionEtablissement = 'O' AND u.statutDiffusionUniteLegale = 'O'""")
    for c in rows:
        c["a"] = adresses.decomposer(_adresse(c["num"], c["ind"], c["typ"], c["voie"]), c["cp"])
        c["txt"] = " " + adresses._plain(c["noms"] or "") + " "
    return rows


def structures(jour: str | None = None) -> tuple[str, list[dict]]:
    jour = jour or historique.couverture()[1]
    p = historique.racine() / "snapshots" / jour / "structures.parquet"
    if not p.exists():
        raise FileNotFoundError(f"Pas de snapshot d'historique pour le {jour} : {p}")
    con = duckdb.connect()
    try:
        return jour, _dicts(con, f"SELECT * FROM read_parquet({_sql(p)})")
    finally:
        con.close()


def _type_ok(a, b) -> bool:
    return not a.type_voie or not b.type_voie or a.type_voie == b.type_voie


def niveau(a, b) -> str | None:
    """« exact », « voie » (même voie et code postal) ou None."""
    if not (adresses._meme_voie(a.voie, b.voie) and _type_ok(a, b)):
        return None
    return "exact" if a.numero is not None and a.numero == b.numero and a.indice == b.indice else "voie"


def _praticiens(g: dict) -> list[str]:
    return [adresses._plain(p.get("nom")) for p in (g.get("praticiens_liste") or []) if p.get("nom")]


def nomme(g: dict, c: dict, partie: bool = False) -> bool:
    for n in _praticiens(g):
        if n and f" {n} " in c["txt"]:
            return True
        if partie and any(len(m) >= 4 and f" {m} " in c["txt"] for m in n.split()):
            return True
    return False


class Analyse:
    """Calcul complet sur un jour de l'historique et le dernier stock Sirene archivé."""

    def __init__(self, jour: str | None = None, *, reseau: bool = False):
        f = sirene_stock.fichiers()
        if not f:
            raise FileNotFoundError("Aucun stock Sirene archivé : lancer `prospection archive --source sirene-stock`")
        self.stock = sirene_stock.date_stock()
        self.con = duckdb.connect()
        self.fichiers = f
        self.cands = candidats(self.con, f)
        self.jour, self.rpps = structures(jour)
        self.groupes = {s["id_structure"]: s for s in self.rpps if s["code_secteur"] == GROUPE}
        self.soc_prat: dict[str, set] = defaultdict(set)
        for s in self.rpps:
            if s["code_secteur"] == "SA09" and s["siret_rpps"]:
                self.soc_prat[s["siret_rpps"][:9]] |= set(s["rpps_praticiens"] or [])
        self.par_cp, self.par_com = defaultdict(list), defaultdict(list)
        for c in self.cands:
            self.par_cp[c["cp"]].append(c)
            if c["com"]:
                self.par_com[c["com"]].append(c)
        self._adresses_exactes()
        self._ban(reseau)
        self._classer()

    def _adresses_exactes(self) -> None:
        for g in self.groupes.values():
            g["a"] = adresses.decomposer(g["adresse"], g["code_postal"])
            g["exact"], g["voie"], g["exact_p"], g["ban"] = [], [], [], []
            for c in self.par_cp[g["code_postal"]]:
                n = niveau(g["a"], c["a"])
                if n == "exact":
                    g["exact_p" if c["partiel"] else "exact"].append(c)
                elif n == "voie" and not c["partiel"]:
                    g["voie"].append(c)

    def _ban(self, reseau: bool) -> None:
        a_voir = {}
        for i, g in self.groupes.items():
            if g["exact"] or g["a"].numero is None:
                continue
            proches = {c["siret"]: c for c in (*self.par_cp[g["code_postal"]], *self.par_com[g["code_commune"] or "-"])
                       if not c["partiel"] and c["a"].numero == g["a"].numero and c["a"].indice == g["a"].indice
                       and c["a"].voie}
            if proches:
                a_voir[i] = list(proches.values())
        paires = [(self.groupes[i]["adresse"], self.groupes[i]["code_postal"]) for i in a_voir]
        paires += [(c["adresse"], c["cp"]) for v in a_voir.values() for c in v]
        self.adresses_ban = len({k for a, cp in paires if (k := ban.cle(a, cp))})
        if reseau:
            log.info("BAN : %s", ban.completer(paires))
        res = ban.cache()
        self.ban_manquantes = sum(1 for a, cp in paires if (k := ban.cle(a, cp)) and k not in res)
        for i, proches in a_voir.items():
            g = self.groupes[i]
            rg = res.get(ban.cle(g["adresse"], g["code_postal"]))
            if not rg or rg.type != "housenumber" or rg.score < ban.SCORE_RATTACHE:
                continue
            for c in proches:
                rc = res.get(ban.cle(c["adresse"], c["cp"]))
                if rc and rc.type == "housenumber" and rc.id == rg.id and rc.score >= ban.SCORE_RATTACHE and (
                        ban._telle_quelle(g["adresse"], g["code_postal"], rg)
                        or ban._telle_quelle(c["adresse"], c["cp"], rc)):
                    g["ban"].append(c)

    def douteuse(self, g: dict, siren: str) -> bool:
        return siren in self.soc_prat and not (self.soc_prat[siren] & set(g["rpps_praticiens"] or []))

    def _classer(self) -> None:
        self.resultats: dict[str, Rattachement] = {}
        for i, g in self.groupes.items():
            ex = g["exact"] or g["ban"]
            sir = defaultdict(list)
            for c in ex:
                sir[c["siren"]].append(c)
            g["flou"] = g["nom_partiel"] = False
            if len(sir) == 1:
                (s, cs), = sir.items()
                c = cs[0]
                classe = "A" if any(nomme(g, x) for x in cs) else "B"
                r = Rattachement(i, classe, siren=s, siret=c["siret"], type_societe=c["type"],
                                 categorie_juridique=c["cj"], denomination=c["denomination"],
                                 douteux=self.douteuse(g, s), par_ban=not g["exact"])
                g["nom_partiel"] = classe == "B" and any(nomme(g, x, True) for x in cs)
                g["flou"] = all(x["a"].voie != g["a"].voie for x in cs)
            elif sir:
                r = Rattachement(i, "C", "plusieurs")
                g["c_nom"] = sum(any(nomme(g, x) for x in cs) for cs in sir.values())
            elif g["voie"]:
                r = Rattachement(i, "C", "voie")
            else:
                r = Rattachement(i, "N")
            self.resultats[i] = r

    # --- sorties -------------------------------------------------------------------------------------------
    def nature(self) -> dict[str, str]:
        """{id_structure : « livrable » ou « indice »} pour toutes les structures du jour (secteurs du périmètre)."""
        out = {}
        for s in self.rpps:
            if s["code_secteur"] in LIVRABLES_PAR_NATURE:
                out[s["id_structure"]] = "livrable"
            elif s["code_secteur"] == GROUPE:
                out[s["id_structure"]] = "livrable" if self.resultats[s["id_structure"]].strict else "indice"
            elif s["code_secteur"] == "SA07":
                out[s["id_structure"]] = "indice"
        return out

    def enregistrer(self) -> Path:
        """Rattachements (sans aucun nom de praticien) dans ``data/cache/rattachement/<jour>.json``."""
        CACHE.mkdir(parents=True, exist_ok=True)
        p = CACHE / f"{self.jour}.json"
        data = {"jour": self.jour, "stock": self.stock, "nature": self.nature(),
                "rattachements": {i: {**asdict(r), "strict": r.strict} for i, r in self.resultats.items()
                                  if r.classe in ("A", "B")}}
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(p)
        return p

    def echantillon(self) -> list[dict]:
        """20 rapprochements A et 20 B tirés au hasard (même graine que le 20/12/2026)."""
        alea = random.Random(GRAINE)
        out = []
        for k in ("A", "B"):
            ids = sorted(i for i, r in self.resultats.items() if r.classe == k)
            for i in alea.sample(ids, min(PAR_CLASSE, len(ids))):
                g, r = self.groupes[i], self.resultats[i]
                out.append({"classe": k, "id_structure": i, "commune": g["commune"] or "", "adresse": g["adresse"],
                            "code_postal": g["code_postal"], "type_societe": r.type_societe, "siren": r.siren,
                            "denomination_sirene": r.denomination, "douteux": "oui" if r.douteux else "non"})
        return out


def charger(jour: str | None = None) -> dict | None:
    """Dernier calcul enregistré (``Analyse.enregistrer``) pour ``jour`` (le plus récent si None)."""
    if not CACHE.is_dir():
        return None
    fichiers = sorted(CACHE.glob("*.json"))
    if jour:
        fichiers = [p for p in fichiers if p.stem == jour]
    return json.loads(fichiers[-1].read_text(encoding="utf-8")) if fichiers else None


# --- rapport (comptes seulement) -------------------------------------------------------------------------------
def _nb(x: int) -> str:
    return f"{x:,}".replace(",", " ")


def _pc(a: int, b: int) -> str:
    return (f"{100 * a / b:.1f}".replace(".", ",") + " %") if b else "–"


def _cel(a: int, b: int) -> str:
    return f"{_nb(a)} ({_pc(a, b)})"


def _ventile(an: Analyse, ids) -> dict:
    rs = [an.resultats[i] for i in ids]
    v = {"n": len(rs), **{k: sum(r.classe == k for r in rs) for k in "ABCN"}}
    v["douteux"] = {k: sum(r.classe == k and r.douteux for r in rs) for k in "AB"}
    v["types"] = {k: Counter(r.type_societe for r in rs if r.classe == k) for k in "AB"}
    v["cj"] = Counter(r.categorie_juridique for r in rs if r.classe in "AB")
    return v


def _signaux(an: Analyse) -> dict[str, list[dict]]:
    from . import mouvements

    m = mouvements.lister(zone=None)["mouvements"]
    pos = ("installation", "reprise", "nouveau_lieu", "equipe")
    return {"Installations et reprises": [x for x in m if x["categorie"] in pos[:2]],
            "Installations et reprises, hors « à vérifier »":
                [x for x in m if x["categorie"] in pos[:2] and x["fiabilite"] != "a_verifier"],
            "Tous les signaux positifs": [x for x in m if x["categorie"] in pos],
            "Signaux positifs hors « à vérifier »": [x for x in m if x["categorie"] in pos and x["fiabilite"] != "a_verifier"]}


def _rappel(an: Analyse) -> dict:
    """La comparaison d'adresses retrouve-t-elle la société d'exercice du RPPS dont le SIREN est connu ?"""
    connus = {c["siren"] for c in an.cands if not c["partiel"]}
    n = Counter()
    for s in an.rpps:
        if s["code_secteur"] != "SA09" or not s["siret_rpps"]:
            continue
        vrai = s["siret_rpps"][:9]
        if vrai not in connus:
            continue
        a = adresses.decomposer(s["adresse"], s["code_postal"])
        ex = {c["siren"] for c in an.par_cp[s["code_postal"]] if not c["partiel"] and niveau(a, c["a"]) == "exact"}
        n["candidat"] += 1
        n["retrouve"] += vrai in ex
    return n


def _variante_scm(an: Analyse) -> dict[str, tuple[bool, bool]]:
    par_cp = defaultdict(list)
    for c in scm_toutes(an.con, an.fichiers):
        par_cp[c["cp"]].append(c)
    out = {}
    for i, g in an.groupes.items():
        bons: dict[str, bool] = {}
        for c in par_cp[g["code_postal"]]:
            if c["a"].voie and niveau(g["a"], c["a"]) == "exact" and (DENTAIRE.search(c["txt"]) or nomme(g, c)):
                bons[c["siren"]] = bons.get(c["siren"], False) or nomme(g, c)
        out[i] = (len(bons) == 1, len(bons) == 1 and next(iter(bons.values())))
    return out


def rapport(an: Analyse) -> str:
    S = list(an.groupes)
    st = _ventile(an, S)
    N0, AB = st["n"], st["A"] + st["B"]
    dtx = sum(st["douteux"].values())
    strict = AB - dtx
    scm = _variante_scm(an)
    scm_n, scm_nom = sum(v[0] for v in scm.values()), sum(v[1] for v in scm.values())
    reg = {d: n for n, ds in geo.REGIONS.values() for d in ds}
    region = lambda i: reg.get(an.groupes[i]["departement"], "Collectivités d’outre-mer (98)")  # noqa: E731
    R = an.resultats
    attaches = Counter(R[i].siren for i in S if R[i].classe in "AB")
    L = ["# Rattachement des cabinets de groupe du RPPS à une société Sirene", "",
         f"Calcul de `rattachement.py` (v5.3, R1.2). RPPS : extraction du {an.jour}. Sirene : stock du {an.stock} "
         "(Insee). Comptes seulement, aucune donnée nominative.", "",
         "## L'essentiel", "",
         f"- **{_cel(AB, N0)} des {_nb(N0)} cabinets de groupe sont rattachés** (A ou B). La classe sûre (A) en compte "
         f"{st['A']}.",
         f"- **{_cel(dtx, AB)} de ces rattachements sont douteux** (société d'exercice d'un confrère au RPPS). "
         f"**Méthode stricte (D8) : {_cel(strict, N0)}.**",
         f"- Variante SCM (hors méthode validée) : {_cel(scm_n, N0)} des cabinets ont à leur adresse exacte une seule "
         "SCM au nom dentaire ou au nom d'un de leurs praticiens.", "",
         "## 1. Stock", "", "| Classe | Cabinets | Dont douteux |", "|---|---|---|",
         f"| A (sûr) | {_cel(st['A'], N0)} | {st['douteux']['A']} |",
         f"| B (probable) | {_cel(st['B'], N0)} | {_nb(st['douteux']['B'])} |",
         f"| C (ambigu) | {_cel(st['C'], N0)} | – |", f"| Non rattaché | {_cel(st['N'], N0)} | – |",
         f"| **Rattachés (A + B)** | **{_cel(AB, N0)}** | **{_nb(dtx)}** |",
         f"| **Méthode stricte (A + B, sans les douteux)** | **{_cel(strict, N0)}** | – |", "",
         f"Classe C : {sum(R[i].raison == 'plusieurs' for i in S)} cabinets avec plusieurs sociétés à l'adresse, "
         f"{sum(R[i].raison == 'voie' for i in S)} avec une correspondance sur la voie et le code postal seulement.", "",
         "| Type de société | A | B | Total |", "|---|---|---|---|"]
    for t in ("SCM", "SEL", "SCP"):
        a, b = st["types"]["A"].get(t, 0), st["types"]["B"].get(t, 0)
        L.append(f"| {t} | {a} | {_nb(b)} | {_nb(a + b)} |")
    L += ["", "Détail : " + ", ".join(f"{n} {_nb(st['cj'].get(c, 0))}" for c, n in NOMS_CODES.items()
                                      if c != 5685) + ".", "",
          "| Région | Cabinets | A | B | C | Non rattachés | A + B | Dont douteux |", "|---|---|---|---|---|---|---|---|"]
    for n in sorted({region(i) for i in S}):
        v = _ventile(an, [i for i in S if region(i) == n])
        L.append(f"| {n} | {v['n']} | {v['A']} | {v['B']} | {v['C']} | {v['N']} | {_pc(v['A'] + v['B'], v['n'])} | "
                 f"{sum(v['douteux'].values())} |")
    ens = _signaux(an)
    L += ["", "## 2. Signaux", "", "| Signaux | Total | Livrables avant | Cabinets de groupe | A | B | C | Non rattachés | "
          "Dont douteux (B) | Livrables, méthode stricte |", "|---|---|---|---|---|---|---|---|---|---|"]
    for nom, ms in ens.items():
        t = len(ms)
        avant = sum(m["type_structure"] in ("société d'exercice", "centre de santé") or not m["type_structure"]
                    for m in ms)
        gs = [m["id_structure"] for m in ms if m["type_structure"] == "cabinet de groupe" and m["id_structure"] in R]
        v = _ventile(an, gs)
        apres = avant + sum(R[i].strict for i in gs)
        L.append(f"| {nom} | {t} | {_cel(avant, t)} | {v['n']} | {v['A']} | {_cel(v['B'], v['n'])} | "
                 f"{_cel(v['C'], v['n'])} | {_cel(v['N'], v['n'])} | {v['douteux']['B']} | {_cel(apres, t)} |")
    rap = _rappel(an)
    L += ["", "## 3. Contrôle de la méthode", "",
          f"Sur les {_nb(rap['candidat'])} sociétés d'exercice du RPPS dont le SIREN est connu et figure parmi les "
          f"candidats, la comparaison d'adresses retrouve la bonne société pour {_cel(rap['retrouve'], rap['candidat'])}.",
          "", f"{2 * PAR_CLASSE} rapprochements (20 A, 20 B, tirés au hasard) sont à vérifier à la main : "
          "`data/out/analyse-groupes/verification-rattachements.xlsx` et son guide.", "",
          "## 4. Limites", "", "| Limite | Cas |", "|---|---|",
          f"| Variante SCM : une seule SCM au nom dentaire ou d'un praticien à l'adresse exacte | {_nb(scm_n)}, dont "
          f"{_nb(scm_nom)} avec le nom d'un praticien |",
          f"| Même société rattachée à plusieurs cabinets | {sum(v > 1 for v in attaches.values())} sociétés, "
          f"{_nb(sum(v for v in attaches.values() if v > 1))} cabinets |",
          f"| Rattachés avec un seul praticien inscrit au RPPS | "
          f"{_nb(sum(R[i].classe in 'AB' and an.groupes[i]['nb_praticiens'] == 1 for i in S))} sur {_nb(AB)} |",
          f"| Plusieurs sociétés à l'adresse, une seule portant le nom d'un praticien (laissés en C) | "
          f"{sum(an.groupes[i].get('c_nom') == 1 for i in S)} |",
          f"| Cabinets sans adresse / sans numéro de voie (jamais A ni B) | "
          f"{sum(not an.groupes[i]['adresse'] for i in S)} / "
          f"{sum(bool(an.groupes[i]['adresse']) and an.groupes[i]['a'].numero is None for i in S)} |",
          f"| Rattachés grâce à la Base adresse nationale | {sum(R[i].classe in 'AB' and R[i].par_ban for i in S)} |",
          f"| Rattachés malgré une orthographe de voie différente | "
          f"{sum(R[i].classe in 'AB' and an.groupes[i]['flou'] and not R[i].par_ban for i in S)} |",
          f"| Classés B, mais une partie d'un nom composé correspond | {sum(an.groupes[i]['nom_partiel'] for i in S)} |",
          f"| Établissements candidats en diffusion partielle (jamais rattachés) | "
          f"{sum(c['partiel'] for c in an.cands)} |",
          f"| Adresses BAN utiles absentes du cache (`--reseau` pour les demander) | {an.ban_manquantes} sur "
          f"{an.adresses_ban} |", "",
          "La même adresse ne prouve pas que le cabinet appartient à la société. Une SCM partage des moyens : ses "
          "membres peuvent exercer en leur nom : ces cabinets restent en indice (méthode stricte D8 ; non validé juridiquement, D17).", "",
          "## 5. Méthode et sources", "",
          f"- Candidats : {_nb(sum(not c['partiel'] for c in an.cands))} établissements actifs, diffusibles, 86.23Z ou "
          "86.23Y, d'une SEL, SCP ou SCM.",
          "- Codes juridiques : SCM 6589 ; SELARL 5485 ; SELAS 5785 ; SELAFA 5585 et 5685 ; SELCA 5385 ; SCP 6572 et "
          "6585. Source : [Insee, catégories juridiques](https://www.insee.fr/fr/information/2028129).",
          "- [Base Sirene, data.gouv.fr](https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-"
          "etablissements-siren-siret) ; RPPS, Annuaire Santé (ANS) ; géocodage IGN (Base adresse nationale).", ""]
    return "\n".join(L)


def _sans_noms(an: Analyse, texte: str) -> set[str]:
    """Mots en capitales du rapport qui sont aussi des noms de praticiens (garde-fou)."""
    noms = {n for g in an.groupes.values() for n in _praticiens(g)}
    return set(re.findall(r"\b[A-Z]{3,}\b", texte)) & noms


def ecrire_verification(lignes: list[dict], dossier: Path | None = None) -> tuple[Path, Path] | None:
    """XLSX pré-rempli + guide HTML. Jamais réécrit si un verdict y est déjà saisi."""
    dossier = dossier or DOSSIER
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    dossier.mkdir(parents=True, exist_ok=True)
    xlsx, guide = dossier / "verification-rattachements.xlsx", dossier / "verification-rattachements.html"
    if xlsx.exists():
        ws = load_workbook(xlsx)["À vérifier"]
        col = [c.value for c in ws[1]].index("verdict")
        if any(r[col] for r in ws.iter_rows(min_row=2, values_only=True)):
            log.warning("%s contient déjà des verdicts : non réécrit", xlsx)
            return None
    entetes = ["classe", "id_structure", "commune", "adresse", "code_postal", "type_societe", "siren",
               "denomination_sirene", "douteux", "fiche société", "verdict", "remarque"]
    wb = Workbook()
    ws = wb.active
    ws.title = "À vérifier"
    ws.append(entetes)
    for i, e in enumerate(lignes, 2):
        ws.append([e[k] for k in entetes[:9]] + ["ouvrir", None, None])
        c = ws.cell(i, 10)
        c.hyperlink = f"https://annuaire-entreprises.data.gouv.fr/entreprise/{e['siren']}"
        c.font = Font(color="0563C1", underline="single")
        ws.cell(i, 11).fill = PatternFill("solid", fgColor="FFF2CC")
    dv = DataValidation(type="list", formula1='"' + ",".join(VERDICTS) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"K2:K{len(lignes) + 1}")
    for c in ws[1]:
        c.font = Font(bold=True)
    for col, w in zip("ABCDEFGHIJKL", (8, 18, 22, 34, 11, 12, 11, 30, 9, 13, 22, 36)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"
    wb.save(xlsx)
    guide.write_text(GUIDE_HTML.format(n=len(lignes), verdicts=" / ".join(f"« {v} »" for v in VERDICTS)),
                     encoding="utf-8")
    return xlsx, guide


GUIDE_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Vérifier les rattachements cabinet de groupe → société</title>
<style>body{{font-family:system-ui,sans-serif;max-width:46rem;margin:2rem auto;line-height:1.5;padding:0 1rem}}
code{{background:#f3f3f3;padding:0 .25rem}}li{{margin:.3rem 0}}</style></head><body>
<h1>Vérifier {n} rattachements</h1>
<p>Fichier : <code>verification-rattachements.xlsx</code>. Chaque ligne est un cabinet de groupe du RPPS rattaché par
l'outil à une société Sirene trouvée à la même adresse (classe A : un nom de la société contient le nom d'un praticien
du cabinet ; B : non).</p>
<h2>Pour chaque ligne</h2>
<ol>
<li>Cliquer sur « ouvrir » : la fiche de la société dans l'Annuaire des entreprises.</li>
<li>Comparer l'adresse de l'établissement avec celle de la ligne, et les dirigeants ou associés avec les praticiens du
cabinet (page Historique, ou fiche RPPS de l'Annuaire santé).</li>
<li>Choisir le <b>verdict</b> dans la liste : {verdicts}.</li>
<li>Une remarque courte si besoin (ex. « SCM de moyens, praticiens en nom propre »).</li>
</ol>
<p><b>douteux = oui</b> : la société est déjà la société d'exercice d'un autre praticien au RPPS. C'est le cas à
regarder en premier.</p>
<p>Le classeur n'est jamais réécrit par l'outil une fois un verdict saisi. Il reste local : ne pas l'envoyer.</p>
</body></html>
"""


def executer(jour: str | None = None, *, reseau: bool = False, dossier: Path | None = None) -> dict:
    """Calcul, enregistrement, rapport ``rapport-rattachement.md`` et classeur de vérification."""
    dossier = dossier or DOSSIER
    an = Analyse(jour, reseau=reseau)
    cache = an.enregistrer()
    texte = rapport(an)
    if noms := _sans_noms(an, texte):
        raise RuntimeError(f"Le rapport contiendrait des noms de praticiens : {sorted(noms)[:5]}")
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "rapport-rattachement.md").write_text(texte, encoding="utf-8")
    verif = ecrire_verification(an.echantillon(), dossier)
    st = _ventile(an, list(an.groupes))
    return {"jour": an.jour, "stock": an.stock, "groupes": st["n"], "A": st["A"], "B": st["B"], "C": st["C"],
            "N": st["N"], "douteux": sum(st["douteux"].values()),
            "strict": sum(r.strict for r in an.resultats.values()), "cache": str(cache),
            "rapport": str(dossier / "rapport-rattachement.md"),
            "verification": [str(p) for p in verif] if verif else None}
