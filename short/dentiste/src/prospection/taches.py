"""Types de tâches longues exécutées par le worker (plan v5, L1).

Chaque type reçoit ses paramètres (dict JSON) et une fonction ``progres(texte)`` ; il renvoie un
résultat sérialisable en JSON (chemins relatifs à ``DATA_DIR`` pour les fichiers produits). Les
fonctions appelées sont celles de la CLI : la CLI et l'interface donnent les mêmes fichiers.
"""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from . import DATA_DIR

log = logging.getLogger(__name__)

Progres = Callable[[str], None]


class ParametreInvalide(ValueError):
    pass


def _relatif(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(DATA_DIR.resolve()))
    except ValueError:
        return str(p)


def _fichiers(dossier: Path) -> list[str]:
    # fichiers de verrou d'un tableur ouvert (« .~lock.… », « ~$… ») exclus
    return sorted(_relatif(f) for f in Path(dossier).iterdir()
                  if f.is_file() and not f.name.startswith((".", "~$")))


def _zone(params: dict):
    from .fichier import parse_zone

    try:
        return parse_zone(depts=params.get("depts"), rayon=params.get("rayon"))
    except ValueError as exc:
        raise ParametreInvalide(str(exc)) from exc


def zone_prospect(p: dict) -> dict:
    """Paramètres de zone d'un prospect : ``zone`` (départements ou CP:km), sinon rayon autour de son code postal."""
    z = (p["zone"] or "").strip()
    if ":" in z:
        return {"rayon": z}
    if z:
        return {"depts": z}
    return {"rayon": f"{p['code_postal']}:{p['rayon_km'] or 40:g}"}


def ping(params: dict, progres: Progres) -> dict:
    progres("pong")
    return {"pong": params.get("message", "")}


def extrait(params: dict, progres: Progres) -> dict:
    """Extrait gratuit de 20 lignes (``prospection gratuit``) ; ``apercu`` : version de vérification,
    à part et marquée « NE PAS ENVOYER » (``vente.gratuit``)."""
    from .vente import gratuit

    zone = _zone(params)
    apercu = bool(params.get("apercu"))
    progres(f"Calcul de la zone {zone.libelle} et recherche des SIRET (quelques minutes la première fois)")
    pid = params.get("prospect_id")
    out = gratuit(zone, network=params.get("reseau", True), siret=params.get("siret", True),
                  docx=params.get("docx", False), apercu=apercu,
                  sous_dossier=f"prospect-{pid}-{zone.slug}" if apercu and pid else None)
    return {"dossier": _relatif(out), "fichiers": _fichiers(out), "apercu": apercu}


FACULTATIVES = {"contexte", "sirene-flux", "bodacc-labos", "sirene-flux-labos"}     # sans clé de l'API Sirene, le flux quotidien est seulement noté absent


def archive(params: dict, progres: Progres) -> dict:
    """Archivage RPPS (sous-ensemble dentistes), BODACC, FINESS – Structures et Ameli, comme ``deploy/worker.sh``,
    puis les sources de contexte du rapport de zone (R5), le flux quotidien Sirene (R6.1) et les annonces BODACC des labos
    (R6.4) : leur échec est noté sans faire échouer la tâche, pour que
    l'historique se construise quand même."""
    codes, erreurs = {}, {}
    for source, extra in (("rpps", ["--subset", "dentistes"]), ("bodacc", []),
                          ("finess-structures", []), ("ameli", []), ("contexte", []),
                          ("sirene-flux", []), ("bodacc-labos", []), ("sirene-flux-labos", [])):
        progres(f"Archivage {source}")
        r = subprocess.run([sys.executable, "-c", "import sys; from prospection.cli import main; sys.exit(main())",
                            "archive", "--source", source, *extra], capture_output=True, text=True)
        codes[source] = r.returncode
        if r.returncode and source in FACULTATIVES:
            log.warning("Archivage %s (facultatif) : code %s\n%s", source, r.returncode,
                        _fin_sortie(r.stderr or r.stdout))
        elif r.returncode:
            erreurs[source] = _fin_sortie(r.stderr or r.stdout)
            log.error("Archivage %s : code %s\n%s", source, r.returncode, erreurs[source])
    if erreurs:
        detail = "\n".join(f"[{s}] {e}" for s, e in erreurs.items())
        raise RuntimeError(f"échec de l'archivage : {codes}\n{detail}")
    resultat: dict[str, Any] = {"codes": codes}
    try:                                    # R6.5 : silence d'une source, information seulement
        from . import fraicheur

        resultat["sources_en_retard"] = [x["source"] for x in fraicheur.alertes() if x["automatique"]]
        if resultat["sources_en_retard"]:
            log.warning("Sources en retard ou absentes : %s", ", ".join(resultat["sources_en_retard"]))
    except Exception as exc:
        log.warning("Fraîcheur des sources non mesurée : %s", exc)
    try:                                    # information seulement : n'échoue jamais l'archivage
        from .ingest import rpps

        progres("Couverture des publications RPPS")
        resultat["couverture"] = rpps.couverture()
    except Exception as exc:
        log.warning("Couverture RPPS non mesurée : %s", exc)
    return resultat


def _fin_sortie(texte: str, lignes: int = 15, car: int = 2000) -> str:
    """Fin de la sortie d'erreur d'une sous-commande (la trace Python finit par la cause)."""
    fin = "\n".join((texte or "").strip().splitlines()[-lignes:])
    return fin[-car:] or "(aucune sortie)"


def historique(params: dict, progres: Progres) -> dict:
    """Snapshots des nouvelles extractions, garde-fous, différentiel et publication (worker seul)."""
    from . import historique as h

    return h.publier(progres)


def fichier(params: dict, progres: Progres) -> dict:
    """Fichier d'une spécification de segment (``params`` : spec, commande facultative)."""
    from . import segment

    try:
        spec = segment.charger(params.get("spec") or {})
    except ValueError as exc:
        raise ParametreInvalide(str(exc)) from exc
    from . import store

    progres(f"Fichier : {spec.libelle_zone()}")
    con = store.connect()
    try:
        # liste d'opposition de la base, ajoutée à la liste commune data/opposition.csv
        opp = store.exporter_oppositions(con, DATA_DIR / "cache" / "opposition-base.csv")
        # v5.3 (R4.7) : un fichier livré (commande_id) a un destinataire, le client de la commande (filigrane), et
        # chacune de ses lignes est inscrite au journal des livraisons ; sans commande : fichier de contrôle
        client = None
        if params.get("commande_id"):
            client = con.execute("SELECT cl.id, cl.nom FROM commande c JOIN client cl ON cl.id = c.client_id "
                                 "WHERE c.id = ?", (params["commande_id"],)).fetchone()
            if client is None:
                raise ParametreInvalide("commande sans client : un fichier livré a un destinataire")
        principal, stats = segment.produire(spec, commande=params.get("commande"), opposition=opp,
                                            network=params.get("reseau", True), siret=params.get("siret", True),
                                            apercu=client is None, destinataire=client["nom"] if client else None)
        livraison = None
        if client is not None:
            from . import tracabilite

            empreinte = _sha256(principal)
            livraison = store.enregistrer_livraison(con, params["commande_id"], fichier=_relatif(principal),
                                                    extraction=stats["extraction"], ids=stats["ids"],
                                                    sha256=empreinte)
            tracabilite.enregistrer(con, "fichier", destinataire=client["nom"], client_id=client["id"],
                                    commande_id=params["commande_id"], commande=params.get("commande") or "",
                                    extraction=stats["extraction"], fichier=_relatif(principal), sha256=empreinte,
                                    lignes=stats["lignes"])
    finally:
        con.close()
    return {"fichier": _relatif(principal), "fichiers": _fichiers(principal.parent), "livraison_id": livraison,
            "structures": stats["structures"], "sites": stats["sites"], "extraction": stats["extraction"],
            "retirees_opposition": stats["retirees_opposition"]}


def _sha256(path: Path) -> str:
    import hashlib

    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def labos_import(params: dict, progres: Progres) -> dict:
    """Import des labos Sirene (``params`` : departements, liste ; absent : toute la France)."""
    from . import labos, store

    depts = params.get("departements")
    if depts is not None and (not isinstance(depts, list) or not depts):
        raise ParametreInvalide("departements : liste non vide, ou absent pour toute la France")
    con = store.connect()
    try:
        return labos.importer(con, departements=depts, progres=progres)
    finally:
        con.close()


def ban(params: dict, progres: Progres) -> dict:
    """Géocode (BAN) les adresses utiles aux mouvements qui manquent au cache ; adresses seules envoyées (plan
    amélioration v2, C5). Suite de ``historique`` : les nouveaux mouvements sont géocodés sans y penser."""
    from . import ban as b
    from . import mouvements

    progres("BAN : adresses des mouvements")
    lignes = mouvements.lister(version="interne", administratif=True)["mouvements"]
    return b.completer(b.a_geocoder(lignes))


def sirene(params: dict, progres: Progres) -> dict:
    """Cherche dans Sirene les établissements des mouvements qui manquent au cache ; SIRET seul envoyé. Suite de
    ``historique``, comme ``ban``."""
    from . import mouvements
    from . import sirene as s

    progres("Sirene : établissements des mouvements")
    lignes = mouvements.lister(version="interne", administratif=True)["mouvements"]
    return s.completer(m["siret"] for m in lignes if m.get("siret"))


def rapport_zone(params: dict, progres: Progres) -> dict:
    """Rapport de zone mensuel (R5). ``params`` : zone (``commune`` + ``rayon_km``, ``code_postal`` ou
    ``departements``) et ``mois`` facultatif : aperçu en comptes seulement ; ou ``abonnement_id`` : rapport livré au
    client de l'abonnement, avec les signaux du mois inscrits au journal des livraisons."""
    import json
    from datetime import date

    from . import rapport_zone as rz
    from . import store

    con = store.connect()
    try:
        abo = None
        if params.get("abonnement_id"):
            abo = next((a for a in rz.abonnements_actifs(con, date.today()) if a["id"] == params["abonnement_id"]),
                       None)
            if abo is None:
                raise ParametreInvalide(f"abonnement {params['abonnement_id']} introuvable ou inactif")
        try:
            z = rz.zone_de_spec(json.loads(abo["spec"])) if abo else rz.zone_de(
                commune=params.get("commune"), code_postal=params.get("code_postal"),
                rayon_km=params.get("rayon_km"), departements=params.get("departements"))
        except ValueError as exc:
            raise ParametreInvalide(str(exc)) from exc
        progres(f"Rapport de zone{' pour ' + abo['client'] if abo else ''}")
        opp = store.exporter_oppositions(con, DATA_DIR / "cache" / "opposition-base.csv")
        o = rz.produire(z, params.get("mois"), client=abo["client"] if abo else None,
                        commande=abo["commande"] if abo else None, con=con if abo else None,
                        client_id=abo["client_id"] if abo else None, commande_id=abo["commande_id"] if abo else None,
                        oppositions=[opp], labos=con)
    finally:
        con.close()
    r = o["rapport"]
    return {"zone": r["zone"], "mois": r["mois"], "pdf": _relatif(o["pdf"]), "xlsx": _relatif(o["xlsx"]),
            "signaux": _relatif(o["signaux"]) if o["signaux"] else None, "envoi_id": o["envoi_id"],
            "nb_signaux": r["signaux"]["total"], "client": abo["client"] if abo else None}


def rapports_mensuels(params: dict, progres: Progres) -> dict:
    """Suite de ``historique`` : une fois par mois (le dernier mois terminé que l'historique couvre), dépose un
    ``rapport_zone`` pour chaque abonnement en cours. Le mois traité est noté dans ``etat`` (``rapports_mensuels``)."""
    from datetime import date

    from . import historique as h
    from . import rapport_zone as rz
    from . import store

    couvert = h.couverture()
    if not couvert:
        return {"mois": None, "deposes": 0}
    mois = rz.mois_par_defaut(couvert)
    con = store.connect()
    try:
        fait = store.get_etat(con, "rapports_mensuels")
        if fait and fait[0].get("mois") == mois and not params.get("force"):
            return {"mois": mois, "deposes": 0, "deja_fait": True}
        progres(f"Rapports de zone de {mois}")
        ids = [store.ajouter_tache(con, "rapport_zone", {"abonnement_id": a["id"], "mois": mois})
               for a in rz.abonnements_actifs(con, date.today())]
        store.set_etat(con, "rapports_mensuels", {"mois": mois, "taches": ids})
    finally:
        con.close()
    return {"mois": mois, "deposes": len(ids)}


TYPES: dict[str, Callable[[dict, Progres], Any]] = {
    "ping": ping,
    "extrait": extrait,
    "archive": archive,
    "historique": historique,
    "fichier": fichier,
    "labos_import": labos_import,
    "ban": ban,
    "sirene": sirene,
    "rapport_zone": rapport_zone,
    "rapports_mensuels": rapports_mensuels,
}
# Après une tâche réussie, le worker dépose ces tâches de suite.
SUITES: dict[str, list[str]] = {"archive": ["historique"], "historique": ["ban", "sirene", "rapports_mensuels"]}
