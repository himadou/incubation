"""Audit du fichier clients d'un labo et veille sur ses clients (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R3).

Cadre : le labo est **responsable de traitement** de sa liste de clients ; l'auteur est son **sous-traitant** (art. 28
RGPD), même pour l'audit gratuit (modèle de contrat : ``templates/contrat-sous-traitance.html.j2``, modèle de
l'auteur, non relu par un avocat : D17).

**Espace étanche** (R3.1) : tout ce que fait ce module est écrit dans ``data/clients/<client>/sous-traitance/``, et
nulle part ailleurs (``Espace.chemin`` refuse tout chemin hors de l'espace). Il ne touche ni à la base maître
(``app.sqlite``), ni à ``data/contacts-manuels.csv``, ni aux oppositions : il lit le registre, jamais il ne l'enrichit
avec la liste du labo. L'espace a une date de suppression (``espace.json``), appliquée par ``purger``.

**Rapprochement** (R3.2), sur les structures livrables du dernier périmètre (``fichier.compute`` sans réseau :
oppositions et diffusion partielle Sirene déjà retirées ; jamais de mobile), dans le même code postal :

- **nom** : le prénom et le nom d'un praticien du registre dans le nom fourni (« fort »), ou son seul nom (dernier mot
  du nom au registre, au moins 3 lettres) ; à défaut, un mot distinctif de la raison sociale ou de l'enseigne ;
- **adresse** : même numéro de voie quand les deux en ont un, nom de voie proche (``siret.address_match``, la règle
  d'Ameli) ;
- nom et adresse sur une seule structure : « retrouvé » ; nom seul ou adresse seule sur une seule structure : retrouvé,
  avec la règle ; plusieurs structures : « plusieurs possibilités » ; sinon le nom complet seul et unique dans le
  département : « retrouvé à une autre adresse » ; sinon « non retrouvé ».

Le résultat ne garde que des **pseudonymes** (``pseudonyme.de`` de l'identifiant de structure et du numéro RPPS) et les
coordonnées publiées de la structure (adresse, téléphone fixe et sa source), **jamais un nom tiré du registre** (D6) :
le labo ne récupère que les noms qu'il a lui-même fournis.

**Audit** (R3.3) : classeur pré-rempli + guide HTML, une ligne par ligne fournie ; la liste importée est supprimée à la
clôture, sauf abonnement (``clore``). **Veille** (R3.4) : à chaque calcul, alertes neutres sur les seuls clients
suivis : coordonnées mises à jour, changement d'adresse d'exercice (cabinet individuel seulement), structure non
retrouvée.
"""

from __future__ import annotations

import csv
import json
import logging
import re
import shutil
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path

from . import DATA_DIR, pseudonyme
from .enrich.siret import _plain, address_match

log = logging.getLogger(__name__)

RACINE = DATA_DIR / "clients"
CONSERVATION_JOURS = 30          # audit gratuit : liste supprimée au plus tard 30 jours après l'import (hypothèse)
IDENTIFIANT = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
INDIVIDUEL = "cabinet individuel"

RETROUVE = "retrouvé"
NOM_SEUL = "retrouvé par le nom"
ADRESSE_SEULE = "retrouvé par l'adresse"
AILLEURS = "retrouvé à une autre adresse"
PLUSIEURS = "plusieurs possibilités"
ABSENT = "non retrouvé"
STATUTS = (RETROUVE, NOM_SEUL, ADRESSE_SEULE, AILLEURS, PLUSIEURS, ABSENT)
TROUVES = (RETROUVE, NOM_SEUL, ADRESSE_SEULE, AILLEURS)

A_COORDONNEES = "coordonnées du cabinet mises à jour"
A_DEMENAGE = "votre client a changé d'adresse d'exercice"
A_ABSENT = "structure non retrouvée à la dernière mise à jour, à vérifier"
VERDICTS = ("exact", "faux", "je ne sais pas")

# mots trop communs pour identifier un cabinet par sa raison sociale ou son enseigne
MOTS_VIDES = set("""CABINET CABINETS DENTAIRE DENTAIRES DENTISTE DENTISTES DOCTEUR DOCTEURS DR DRS CENTRE CENTRES SANTE
SOINS SELARL SELAS SELAFA SELCA SCM SCP SARL SAS SA SOCIETE CHIRURGIEN CHIRURGIENS CHIRURGIE ORALE ORTHODONTIE ODF
ORTHODONTISTE IMPLANTOLOGIE MEDICAL MEDICALE MAISON POLE GROUPE ASSOCIES DE DU DES LA LE LES L D ET EN AU AUX SUR
SOUS SAINT ST RUE AVENUE PLACE BD BOULEVARD""".split())

# en-têtes reconnus dans la liste du labo (insensibles à la casse et aux accents)
COLONNES = {
    "nom": ("nom", "client", "cabinet", "praticien", "nom du cabinet", "nom du client", "raison sociale", "dentiste"),
    "adresse": ("adresse", "adresse 1", "rue", "voie"),
    "code_postal": ("code postal", "cp", "code_postal"),
    "commune": ("ville", "commune", "localite"),
    "telephone": ("telephone", "tel", "tél", "téléphone", "numero", "téléphone fixe"),
    "reference": ("reference", "référence", "code client", "id", "identifiant", "n client"),
}


class HorsEspace(PermissionError):
    """Écriture refusée : hors de l'espace du client."""


# --- espace étanche (R3.1) -------------------------------------------------------------------------------------------
@dataclass
class Espace:
    client: str
    cree_le: str
    supprimer_le: str
    abonnement: bool = False
    liste: str | None = None
    clos: bool = False

    @property
    def dossier(self) -> Path:
        return RACINE / self.client / "sous-traitance"

    def chemin(self, nom: str) -> Path:
        """Chemin d'un fichier de l'espace ; tout chemin qui en sortirait est refusé."""
        p = (self.dossier / nom).resolve()
        if self.dossier.resolve() not in p.parents:
            raise HorsEspace(f"{nom} : hors de l'espace du client {self.client}")
        return p

    def ecrire_meta(self) -> None:
        self.chemin("espace.json").write_text(json.dumps(asdict(self), ensure_ascii=False, indent=1), encoding="utf-8")


def _verifier_identifiant(client: str) -> str:
    if not IDENTIFIANT.match(client or ""):
        raise ValueError(f"identifiant de client invalide : {client!r} (minuscules, chiffres et tirets)")
    return client


def creer(client: str, *, conservation_jours: int = CONSERVATION_JOURS, abonnement: bool = False,
          aujourd_hui: date | None = None) -> Espace:
    _verifier_identifiant(client)
    jour = aujourd_hui or date.today()
    if not 1 <= conservation_jours <= 365:
        raise ValueError("conservation : entre 1 et 365 jours")
    e = Espace(client, jour.isoformat(), (jour + timedelta(days=conservation_jours)).isoformat(), abonnement)
    e.dossier.mkdir(parents=True, exist_ok=True)
    e.ecrire_meta()
    return e


def ouvrir(client: str) -> Espace:
    p = RACINE / _verifier_identifiant(client) / "sous-traitance" / "espace.json"
    if not p.exists():
        raise FileNotFoundError(f"aucun espace de sous-traitance pour {client} : importer d'abord sa liste")
    return Espace(**json.loads(p.read_text(encoding="utf-8")))


def purger(aujourd_hui: date | None = None) -> list[str]:
    """Supprime les espaces dont la date de suppression est passée. Renvoie les clients supprimés."""
    jour = (aujourd_hui or date.today()).isoformat()
    out = []
    for p in sorted(RACINE.glob("*/sous-traitance/espace.json")) if RACINE.exists() else []:
        e = Espace(**json.loads(p.read_text(encoding="utf-8")))
        if e.supprimer_le < jour:
            shutil.rmtree(e.dossier)
            out.append(e.client)
            log.info("Espace de sous-traitance de %s supprimé (date de suppression %s)", e.client, e.supprimer_le)
    return out


def clore(client: str) -> Espace:
    """Après la livraison de l'audit : liste importée et suivi supprimés, sauf abonnement (veille)."""
    e = ouvrir(client)
    if not e.abonnement:
        for p in e.dossier.iterdir():
            if p.name.startswith(("liste", "suivi")):
                p.unlink()
        e.liste = None
    e.clos = True
    e.ecrire_meta()
    return e


# --- import de la liste (R3.2) ---------------------------------------------------------------------------------------
def _cle_entete(x) -> str:
    return " ".join(_plain(str(x or "")).lower().split())


def _colonnes(entetes: list) -> dict[str, int]:
    vus = {_cle_entete(h): i for i, h in enumerate(entetes)}
    out = {}
    for champ, noms in COLONNES.items():
        for n in noms:
            if (k := _cle_entete(n)) in vus:
                out[champ] = vus[k]
                break
    if "nom" not in out and "adresse" not in out:
        raise ValueError("la liste doit avoir une colonne de nom (cabinet ou praticien) ou d'adresse ; en-têtes lus : "
                         + ", ".join(str(h) for h in entetes))
    return out


def lire_liste(path: Path) -> list[dict]:
    """Lignes {ligne, reference, nom, adresse, code_postal, commune, telephone} d'un XLSX (première feuille) ou d'un
    CSV (``;`` ou ``,``)."""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        ws = load_workbook(path, read_only=True, data_only=True).worksheets[0]
        lignes = [list(r) for r in ws.iter_rows(values_only=True)]
    else:
        texte = path.read_text(encoding="utf-8-sig")
        sep = ";" if texte.count(";") >= texte.count(",") else ","
        lignes = list(csv.reader(texte.splitlines(), delimiter=sep))
    lignes = [r for r in lignes if any(str(x or "").strip() for x in r)]
    if not lignes:
        raise ValueError(f"{path.name} : liste vide")
    col = _colonnes(lignes[0])
    out = []
    for k, r in enumerate(lignes[1:], start=2):
        v = {c: (str(r[i]).strip() if i < len(r) and r[i] is not None else "") for c, i in col.items()}
        cp = v.get("code_postal") or ""
        if not re.fullmatch(r"\d{5}", cp):
            m = re.search(r"\b(\d{5})\b", f"{v.get('adresse', '')} {cp}")
            cp = m.group(1) if m else (cp.zfill(5) if cp.isdigit() and len(cp) == 4 else "")
        out.append({"ligne": k, "reference": v.get("reference", ""), "nom": v.get("nom", ""),
                    "adresse": v.get("adresse", ""), "code_postal": cp, "commune": v.get("commune", ""),
                    "telephone": v.get("telephone", "")})
    return out


def importer(client: str, path: Path, *, conservation_jours: int = CONSERVATION_JOURS, abonnement: bool = False,
             aujourd_hui: date | None = None) -> Espace:
    """Copie la liste du labo dans son espace (nouvel espace s'il n'existe pas) et la lit."""
    lignes = lire_liste(path)
    try:
        e = ouvrir(client)
    except FileNotFoundError:
        e = creer(client, conservation_jours=conservation_jours, abonnement=abonnement, aujourd_hui=aujourd_hui)
    nom = f"liste{path.suffix.lower()}"
    shutil.copyfile(path, e.chemin(nom))
    e.chemin("liste.json").write_text(json.dumps(lignes, ensure_ascii=False), encoding="utf-8")
    e.liste, e.clos = nom, False
    e.abonnement = e.abonnement or abonnement
    e.ecrire_meta()
    return e


# --- registre ------------------------------------------------------------------------------------------------------
@dataclass
class Structure:
    id_structure: str
    type_structure: str | None
    raison_sociale: str | None
    enseigne: str | None
    adresse: str | None
    code_postal: str | None
    commune: str | None
    telephone: str | None
    source_telephone: str | None
    praticiens: list[tuple[str, str]] = field(default_factory=list)      # (rpps, « PRENOM NOM » normalisé)
    noms: str | None = None              # noms d'exercice publiés (« Prénom NOM, … ») : livrés seulement avec D18


class Registre:
    """Structures livrables (coordonnées publiées) et leurs praticiens ; noms gardés en mémoire pour rapprocher, jamais
    écrits."""

    def __init__(self, structures: list[Structure], extraction: str | None = None):
        self.extraction = extraction
        self.structures = {s.id_structure: s for s in structures}
        self.par_cp: dict[str, list[Structure]] = defaultdict(list)
        self.par_dep_nom: dict[tuple[str, str], set[str]] = defaultdict(set)
        self.par_rpps: dict[str, set[str]] = defaultdict(set)
        for s in structures:
            self.par_cp[s.code_postal or ""].append(s)
            for rpps, nom in s.praticiens:
                self.par_dep_nom[((s.code_postal or "")[:2], nom)].add(s.id_structure)
                self.par_rpps[rpps].add(s.id_structure)
        self._pseudo_structure = {pseudonyme.de(i): i for i in self.structures}
        self._pseudo_rpps = {pseudonyme.de(r): r for r in self.par_rpps}

    def structure_de(self, pseudo: str | None) -> Structure | None:
        i = self._pseudo_structure.get(pseudo or "")
        return self.structures.get(i) if i else None

    def structures_du_praticien(self, pseudo: str | None) -> list[Structure]:
        r = self._pseudo_rpps.get(pseudo or "")
        return [self.structures[i] for i in sorted(self.par_rpps.get(r, ()))] if r else []


def charger_registre(departements: list[str], *, pr=None) -> Registre:
    """Registre des départements de la liste : ``fichier.compute`` sans réseau, puis les praticiens du périmètre."""
    from . import fichier

    pr, rows, _ = fichier.compute(fichier.Zone(departements=sorted(set(departements))), network=False, pr=pr)
    i = {c: k for k, c in enumerate(fichier.COLUMNS)}
    structures = {}
    for r in rows:
        sid = r[i["id_structure"]]
        structures[sid] = Structure(sid, r[i["type_structure"]], r[i["raison_sociale"]], r[i["enseigne"]],
                                    r[i["adresse"]], r[i["code_postal"]], r[i["commune"]], r[i["telephone"]],
                                    r[i["source_telephone"]], noms=r[i["praticiens"]] or None)
    if structures:
        pr.con.execute("CREATE OR REPLACE TEMP TABLE _st_ids (id VARCHAR)")
        pr.con.executemany("INSERT INTO _st_ids VALUES (?)", [(x,) for x in structures])
        for sid, rpps, prenom, nom in pr.con.execute(
                "SELECT DISTINCT id_structure, rpps, prenom, nom FROM activites "
                "WHERE id_structure IN (SELECT id FROM _st_ids) AND rpps IS NOT NULL").fetchall():
            structures[sid].praticiens.append((rpps, _plain(f"{prenom or ''} {nom or ''}")))
    return Registre(list(structures.values()), pr.snapshot)


# --- rapprochement -------------------------------------------------------------------------------------------------
def _mots(texte: str | None) -> set[str]:
    return set(_plain(texte or "").split())


def _nom_praticien(fourni: set[str], s: Structure) -> tuple[int, str | None]:
    """(2 nom complet, 1 nom seul, 0 rien ; rpps du praticien reconnu)."""
    meilleur, rpps_vu = 0, None
    for rpps, nom in s.praticiens:
        mots = nom.split()
        if not mots:
            continue
        if set(mots) <= fourni and len(mots) >= 2:
            return 2, rpps
        if len(mots[-1]) >= 3 and mots[-1] in fourni and mots[-1] not in MOTS_VIDES:
            meilleur, rpps_vu = 1, rpps if meilleur == 0 else None     # deux praticiens au même nom : pas de choix
    return meilleur, rpps_vu


def _nom_structure(fourni: set[str], s: Structure) -> bool:
    distinctifs = (_mots(s.raison_sociale) | _mots(s.enseigne)) - MOTS_VIDES
    return any(len(m) >= 4 and m in fourni for m in distinctifs)


@dataclass
class Rapprochement:
    statut: str
    regle: str = ""
    structure: Structure | None = None
    rpps: str | None = None


def rapprocher(ligne: dict, reg: Registre) -> Rapprochement:
    fourni = _mots(ligne.get("nom")) - {"DR", "DOCTEUR", "CABINET"}
    cp, adresse = ligne.get("code_postal") or "", ligne.get("adresse") or ""
    noms, adresses = {}, set()
    for s in reg.par_cp.get(cp, ()):
        force, rpps = _nom_praticien(fourni, s) if fourni else (0, None)
        if not force and fourni and _nom_structure(fourni, s):
            force = 1
        if force:
            noms[s.id_structure] = (force, rpps)
        if adresse and address_match(s.adresse, adresse, cp):
            adresses.add(s.id_structure)

    def un(ids, statut, regle):
        sid = next(iter(ids))
        s = reg.structures[sid]
        rpps = noms.get(sid, (0, None))[1]
        if rpps is None and len(s.praticiens) == 1:
            rpps = s.praticiens[0][0]
        return Rapprochement(statut, regle, s, rpps)

    deux = set(noms) & adresses
    if len(deux) == 1:
        return un(deux, RETROUVE, "nom et adresse")
    if len(deux) > 1:
        forts = {i for i in deux if noms[i][0] == 2}
        return un(forts, RETROUVE, "nom complet et adresse") if len(forts) == 1 else \
            Rapprochement(PLUSIEURS, "même nom et même adresse pour plusieurs structures")
    if noms:
        forts = {i for i in noms if noms[i][0] == 2} or set(noms)
        if len(forts) == 1:
            return un(forts, NOM_SEUL, "nom, adresse différente" if adresse else "nom, sans adresse fournie")
        return Rapprochement(PLUSIEURS, "même nom pour plusieurs structures du code postal")
    if adresses:
        if len(adresses) == 1:
            return un(adresses, ADRESSE_SEULE, "adresse, nom non reconnu")
        return Rapprochement(PLUSIEURS, "plusieurs structures à cette adresse")
    # nom complet, unique dans le département : peut-être un changement d'adresse
    vus = {(sid, nom) for (dep, nom), ids in reg.par_dep_nom.items()
           if dep == cp[:2] and len(nom.split()) >= 2 and set(nom.split()) <= fourni for sid in ids}
    if len({sid for sid, _ in vus}) == 1 and len({nom for _, nom in vus}) == 1:
        (sid, nom), = vus
        r = un({sid}, AILLEURS, "nom complet, unique dans le département, autre code postal")
        r.rpps = next(rp for rp, n in r.structure.praticiens if n == nom)
        return r
    return Rapprochement(ABSENT, "aucune structure du registre à ce nom ou à cette adresse")


# --- audit (R3.3) ---------------------------------------------------------------------------------------------------
def _chiffres(tel: str | None) -> str:
    return re.sub(r"\D", "", tel or "")[-9:]


def constats(ligne: dict, r: Rapprochement) -> list[str]:
    if r.structure is None:
        return []
    s, out = r.structure, []
    if ligne.get("adresse") and not address_match(s.adresse, ligne["adresse"], s.code_postal):
        out.append("adresse différente de la vôtre")
    if (ligne.get("code_postal") or "") != (s.code_postal or ""):
        out.append("code postal différent du vôtre")
    tel = _chiffres(ligne.get("telephone"))
    if s.telephone and not tel:
        out.append("téléphone publié ajouté")
    elif s.telephone and tel and tel != _chiffres(s.telephone):
        out.append("téléphone publié différent du vôtre")
    elif tel and not s.telephone:
        out.append("aucun téléphone publié : le vôtre n'est pas vérifiable")
    return out


ENTETES = ["ligne", "reference", "nom fourni", "adresse fournie", "code postal fourni", "téléphone fourni",
           "rapprochement", "règle", "adresse au registre", "code postal", "commune", "téléphone publié",
           "source du téléphone", "constats", "verdict", "remarque"]


def auditer(client: str, *, registre: Registre | None = None, pr=None, aujourd_hui: date | None = None) -> dict:
    """Rapproche la liste importée, écrit ``audit-<date>.xlsx`` + ``guide-audit.html`` et le suivi (pseudonymes) dans
    l'espace du client. Renvoie les comptes."""
    e = ouvrir(client)
    if not e.liste:
        raise FileNotFoundError(f"{client} : aucune liste importée (ou espace clos)")
    lignes = json.loads(e.chemin("liste.json").read_text(encoding="utf-8"))
    reg = registre or charger_registre([x["code_postal"][:2] for x in lignes if x["code_postal"]], pr=pr)
    jour = (aujourd_hui or date.today()).isoformat()
    resultats, suivi = [], []
    for x in lignes:
        r = rapprocher(x, reg)
        resultats.append((x, r, constats(x, r)))
        s = r.structure
        suivi.append({"ligne": x["ligne"], "reference": x["reference"], "nom": x["nom"], "statut": r.statut,
                      "structure": pseudonyme.de(s.id_structure) if s else None,
                      "praticien": pseudonyme.de(r.rpps) if r.rpps else None,
                      "individuel": bool(s and s.type_structure == INDIVIDUEL),
                      "adresse": s.adresse if s else None, "code_postal": s.code_postal if s else None,
                      "telephone": s.telephone if s else None})
    xlsx = e.chemin(f"audit-{jour}.xlsx")
    from . import obligations

    zone = penetration(resultats, reg) if obligations.individuels_livres() else None      # D18.7
    _classeur_audit(xlsx, resultats, reg.extraction, zone=zone)
    e.chemin("guide-audit.html").write_text(GUIDE_AUDIT.format(extraction=reg.extraction or "?"), encoding="utf-8")
    e.chemin("suivi.json").write_text(json.dumps({"calcule_le": jour, "extraction": reg.extraction, "lignes": suivi},
                                                 ensure_ascii=False), encoding="utf-8")
    par_statut = {st: sum(r.statut == st for _, r, _ in resultats) for st in STATUTS}
    return {"lignes": len(resultats), "par_statut": par_statut,
            "retrouves": sum(par_statut[s] for s in TROUVES), "classeur": xlsx, "guide": e.chemin("guide-audit.html"),
            "non_clients": len(zone["non_clients"]) if zone else None}


ENTETES_PART = ["Code postal", "Commune", "Cabinets au registre", "Vos clients", "Part de vos clients (%)"]
ENTETES_NON_CLIENTS = ["Structure", "Type", "Praticiens du cabinet", "Adresse", "Code postal", "Commune",
                       "Téléphone du cabinet", "Source du numéro"]


def penetration(resultats, reg: Registre) -> dict:
    """D18.7 : dans les codes postaux où le labo a des clients retrouvés, la part de ses clients parmi les cabinets du
    registre, et la liste des cabinets non clients (données élémentaires publiées ; aucun nom pour un centre de santé,
    jamais de mobile). ``resultats`` : [(ligne, Rapprochement, constats)]."""
    from . import conformite

    clients = {r.structure.id_structure for _, r, _ in resultats if r.structure and r.statut in TROUVES}
    cps = sorted({reg.structures[s].code_postal for s in clients if reg.structures[s].code_postal})
    part, non_clients = [], []
    for cp in cps:
        par_commune: dict[str, list[Structure]] = defaultdict(list)
        for s in reg.par_cp.get(cp, []):
            par_commune[s.commune or ""].append(s)
        for commune, ss in sorted(par_commune.items()):
            n_cl = sum(s.id_structure in clients for s in ss)
            part.append([cp, commune or None, len(ss), n_cl, round(100 * n_cl / len(ss)) if ss else None])
            for s in sorted(ss, key=lambda x: (x.adresse or "", x.id_structure)):
                if s.id_structure in clients:
                    continue
                tel = s.telephone if s.telephone and not conformite.est_mobile(s.telephone) else None
                non_clients.append([s.raison_sociale or s.enseigne, s.type_structure,
                                    None if s.type_structure == "centre de santé" else s.noms, s.adresse,
                                    s.code_postal, s.commune, tel, s.source_telephone if tel else None])
    return {"part": part, "non_clients": non_clients}


def _classeur_audit(path: Path, resultats, extraction: str | None, zone: dict | None = None) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Audit"
    ws.append(ENTETES)
    for k, (x, r, cs) in enumerate(resultats, start=2):
        s = r.structure
        ws.append([x["ligne"], x["reference"], x["nom"], x["adresse"], x["code_postal"], x["telephone"], r.statut,
                   r.regle, s.adresse if s else None, s.code_postal if s else None, s.commune if s else None,
                   s.telephone if s else None, s.source_telephone if s else None, " ; ".join(cs) or None, None, None])
        ws.cell(k, ENTETES.index("verdict") + 1).fill = PatternFill("solid", fgColor="FFF2CC")
    dv = DataValidation(type="list", formula1='"' + ",".join(VERDICTS) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    col = "ABCDEFGHIJKLMNOP"[ENTETES.index("verdict")]
    dv.add(f"{col}2:{col}{len(resultats) + 1}")
    for c in ws[1]:
        c.font = Font(bold=True)
    for lettre, w in zip("ABCDEFGHIJKLMNOP", (6, 12, 28, 30, 9, 15, 24, 30, 30, 9, 18, 15, 26, 40, 14, 30)):
        ws.column_dimensions[lettre].width = w
    ws.freeze_panes = "D2"
    info = wb.create_sheet("Lisez-moi")
    for ligne in (("Audit de votre fichier clients", ""),
                  ("Registre", f"RPPS – Annuaire Santé (ANS), extraction du {extraction or '?'} ; téléphones : RPPS, "
                               "FINESS, annuaire santé Ameli (CNAM) ; numéros fixes seulement"),
                  ("Cadre", "Traitement en sous-traitance (art. 28 RGPD) pour votre compte : votre liste reste dans un "
                            "espace séparé et est supprimée après la livraison, sauf abonnement à la veille."),
                  ("Ce que contient ce fichier", "Pour chaque ligne de votre liste : le rapprochement avec le registre, "
                                                 "l'adresse et le téléphone publiés, et ce qui diffère de vos données. "
                                                 + ("« Part par commune » et « Cabinets non clients » : dans les codes "
                                                    "postaux de vos clients, les cabinets du registre (nom d'exercice, "
                                                    "adresse et téléphone fixe publiés) que vous ne servez pas encore."
                                                    if zone is not None else
                                                    "Aucun nom ne vient du registre : seuls les noms que vous avez "
                                                    "fournis y figurent.")),
                  ("Verdict", "Facultatif : « exact », « faux » ou « je ne sais pas », pour nous aider à améliorer le "
                              "rapprochement.")):
        info.append(list(ligne))
    info.column_dimensions["A"].width, info.column_dimensions["B"].width = 26, 110
    if zone is not None:
        for titre, entetes, lignes, largeurs in (
                ("Part par commune", ENTETES_PART, zone["part"], (11, 26, 18, 12, 20)),
                ("Cabinets non clients", ENTETES_NON_CLIENTS, zone["non_clients"], (36, 18, 30, 32, 10, 22, 15, 24))):
            ws2 = wb.create_sheet(titre)
            ws2.append(entetes)
            for ligne in lignes:
                ws2.append(ligne)
            for c in ws2[1]:
                c.font = Font(bold=True)
            for lettre, w in zip("ABCDEFGH", largeurs):
                ws2.column_dimensions[lettre].width = w
            ws2.freeze_panes = "A2"
    wb.save(path)


GUIDE_AUDIT = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Lire l'audit de votre fichier clients</title>
<style>body{{font:16px/1.55 system-ui,sans-serif;max-width:46em;margin:2em auto;padding:0 1em}}
td,th{{border:1px solid #bbb;padding:.3em .6em;text-align:left;vertical-align:top}}table{{border-collapse:collapse}}</style>
</head><body>
<h1>Lire l'audit de votre fichier clients</h1>
<p>Registre public des dentistes (RPPS), extraction du {extraction}. Une ligne du classeur par ligne de votre liste.</p>
<h2>Colonne « rapprochement »</h2>
<table>
<tr><th>retrouvé</th><td>le nom et l'adresse correspondent à un seul cabinet du registre</td></tr>
<tr><th>retrouvé par le nom</th><td>le nom correspond à un seul cabinet du code postal ; l'adresse diffère ou manque</td></tr>
<tr><th>retrouvé par l'adresse</th><td>un seul cabinet à cette adresse ; le nom n'a pas été reconnu</td></tr>
<tr><th>retrouvé à une autre adresse</th><td>le nom complet existe une seule fois dans le département, à un autre code
postal : votre client a peut-être changé d'adresse</td></tr>
<tr><th>plusieurs possibilités</th><td>plusieurs cabinets possibles : rien n'est proposé</td></tr>
<tr><th>non retrouvé</th><td>aucun cabinet de ce nom ou à cette adresse dans le registre publié</td></tr>
</table>
<h2>Colonne « constats »</h2>
<p>Ce qui diffère entre vos données et le registre : adresse, code postal, téléphone publié ajouté ou différent.
Le téléphone publié est un numéro fixe, avec sa source ; un mobile n'est jamais proposé.</p>
<h2>Ce que vous pouvez faire</h2>
<ol><li>Commencez par les lignes « retrouvé par le nom », « retrouvé à une autre adresse » et celles qui ont un constat.</li>
<li>Vérifiez avant de corriger votre fichier : le registre peut avoir du retard.</li>
<li>Si vous le souhaitez, indiquez un verdict (« exact », « faux », « je ne sais pas ») et renvoyez-nous le classeur.</li></ol>
<p>Votre liste est traitée pour votre compte (sous-traitance, art. 28 RGPD) dans un espace séparé, et supprimée après la
livraison, sauf abonnement à la veille de vos clients.</p>
</body></html>
"""


# --- veille (R3.4) --------------------------------------------------------------------------------------------------
def veiller(client: str, *, registre: Registre | None = None, pr=None, aujourd_hui: date | None = None) -> dict:
    """Alertes neutres sur les clients suivis depuis le dernier calcul ; met le suivi à jour. Abonnement requis."""
    e = ouvrir(client)
    if not e.abonnement:
        raise PermissionError(f"{client} : la veille demande un abonnement")
    data = json.loads(e.chemin("suivi.json").read_text(encoding="utf-8"))
    suivis = [x for x in data["lignes"] if x["structure"]]
    if registre is None:
        registre = charger_registre([x["code_postal"][:2] for x in suivis if x["code_postal"]], pr=pr)
    jour = (aujourd_hui or date.today()).isoformat()
    alertes = []
    for x in suivis:
        s = registre.structure_de(x["structure"])
        if s is not None:
            avant = (x["adresse"], x["code_postal"], _chiffres(x["telephone"]))
            if avant != (s.adresse, s.code_postal, _chiffres(s.telephone)):
                alertes.append(_alerte(x, A_COORDONNEES, s))
                x.update(adresse=s.adresse, code_postal=s.code_postal, telephone=s.telephone)
            continue
        ailleurs = registre.structures_du_praticien(x["praticien"]) if x["individuel"] else []
        if len(ailleurs) == 1:
            n = ailleurs[0]
            alertes.append(_alerte(x, A_DEMENAGE, n))
            x.update(structure=pseudonyme.de(n.id_structure), individuel=n.type_structure == INDIVIDUEL,
                     adresse=n.adresse, code_postal=n.code_postal, telephone=n.telephone)
        else:
            alertes.append(_alerte(x, A_ABSENT, None))
    data.update(calcule_le=jour, extraction=registre.extraction)
    e.chemin("suivi.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    xlsx = None
    if alertes:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Alertes"
        ws.append(list(alertes[0]))
        for a in alertes:
            ws.append(list(a.values()))
        xlsx = e.chemin(f"alertes-{jour}.xlsx")
        wb.save(xlsx)
    return {"suivis": len(suivis), "alertes": alertes, "classeur": xlsx}


def _alerte(x: dict, quoi: str, s: Structure | None) -> dict:
    return {"reference": x["reference"], "nom fourni": x["nom"], "alerte": quoi,
            "adresse au registre": s.adresse if s else None, "code postal": s.code_postal if s else None,
            "commune": s.commune if s else None, "téléphone publié": s.telephone if s else None,
            "source du téléphone": s.source_telephone if s else None}


def mesurer(resultats: list[Rapprochement]) -> dict:
    n = len(resultats)
    t = sum(r.statut in TROUVES for r in resultats)
    return {"lignes": n, "retrouves": t, "part": round(100 * t / n, 1) if n else None}


# --- contrat (R3.5) -------------------------------------------------------------------------------------------------
def contrat(client: str, *, labo: dict, formule: str = "gratuit", hebergeurs: str | None = None) -> Path:
    """Modèle de contrat art. 28 (PDF) dans l'espace du client ; non relu par un avocat (D17), relu par les deux parties
    avant signature."""
    from . import documents
    from .vente import vendeur

    if formule not in ("gratuit", "abonnement"):
        raise ValueError("formule : gratuit ou abonnement")
    e = ouvrir(client)
    html = documents.render_html("contrat-sous-traitance.html.j2", labo=labo, vendeur=vendeur()["vendeur"],
                                 formule=formule, hebergeurs=hebergeurs,
                                 conservation_jours=CONSERVATION_JOURS)
    return documents.write_pdf(html, e.chemin(f"contrat-sous-traitance-{formule}.pdf"))


# --- mesure sur un jeu d'essai --------------------------------------------------------------------------------------
VARIANTES = ("nom complet et adresse", "Dr + nom, adresse", "nom seul, sans adresse", "nom complet, adresse abrégée",
             "cabinet + nom, mauvais numéro")


def jeu_essai(reg: Registre, n: int = 200, graine: int = 20261221) -> list[tuple[dict, str, str]]:
    """Lignes (ligne, id_structure attendu, variante) imitant un fichier de labo, tirées des structures à un seul
    praticien du registre. Gardé en mémoire seulement (noms du registre) : n'écrire que des comptes."""
    import random

    alea = random.Random(graine)
    pool = sorted((s for s in reg.structures.values() if len(s.praticiens) == 1 and s.adresse and s.code_postal),
                  key=lambda s: s.id_structure)
    out = []
    for k, s in enumerate(alea.sample(pool, min(n, len(pool)))):
        nom = s.praticiens[0][1].title()
        mots = nom.split()
        v = VARIANTES[k % len(VARIANTES)]
        adresse = s.adresse
        if v == "Dr + nom, adresse":
            nom = f"Dr {mots[-1]}"
        elif v == "nom seul, sans adresse":
            nom, adresse = mots[-1], ""
        elif v == "nom complet, adresse abrégée":
            adresse = re.sub(r"\bAVENUE\b", "AV", re.sub(r"\bBOULEVARD\b", "BD", adresse))
        elif v == "cabinet + nom, mauvais numéro":
            nom = f"Cabinet {mots[-1]}"
            adresse = re.sub(r"^\d+", lambda m: str(int(m.group()) + 2), adresse)
        out.append(({"ligne": k + 2, "reference": "", "nom": nom, "adresse": adresse, "code_postal": s.code_postal,
                     "commune": "", "telephone": ""}, s.id_structure, v))
    return out


def mesurer_jeu(reg: Registre, jeu: list[tuple[dict, str, str]]) -> dict:
    """Retrouvées, justes (bonne structure) et fausses, en tout et par variante."""
    par = defaultdict(lambda: {"lignes": 0, "retrouvees": 0, "justes": 0, "fausses": 0})
    for ligne, attendu, v in jeu:
        r = rapprocher(ligne, reg)
        for k in (v, "total"):
            par[k]["lignes"] += 1
            if r.statut in TROUVES:
                par[k]["retrouvees"] += 1
                juste = r.structure.id_structure == attendu
                par[k]["justes" if juste else "fausses"] += 1
    return dict(par)
