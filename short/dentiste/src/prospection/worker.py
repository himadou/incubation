"""Worker local (plan v5, L1) : exécute les tâches de la file (SQLite) et lance l'archivage toutes
les ``intervalle_h`` heures, et l'import des labos Sirene (toute la France) une fois par semaine
(``labos.import_du``). Seul processus qui écrit les données RPPS ; l'API ne fait que lire et
déposer des tâches. Un battement (« worker ») est écrit dans la table ``etat`` pour l'interface.
"""

from __future__ import annotations

import json
import logging
import os
import time
import traceback
from datetime import datetime, timedelta, timezone

from . import labos, store, taches

log = logging.getLogger(__name__)


def executer(con, t: dict) -> None:
    fn = taches.TYPES.get(t["type"])
    if fn is None:
        store.finir_tache(con, t["id"], erreur=f"type de tâche inconnu : {t['type']}")
        return
    log.info("Tâche %s (%s) : début", t["id"], t["type"])
    try:
        resultat = fn(t["params"], lambda texte: store.progresser(con, t["id"], texte))
    except Exception as exc:  # la tâche échoue, le worker continue
        log.error("Tâche %s : échec\n%s", t["id"], traceback.format_exc())
        store.finir_tache(con, t["id"], erreur=f"{type(exc).__name__} : {exc}")
        return
    # suites déposées avant de terminer la tâche : un bouton qui vérifie entre les deux ne voit jamais un
    # moment sans tâche en cours, et ne lance pas une reconstruction en double
    for suite in taches.SUITES.get(t["type"], []):
        store.ajouter_tache(con, suite)
    store.finir_tache(con, t["id"], resultat=resultat)
    log.info("Tâche %s : terminée", t["id"])


def couverture(con) -> dict | None:
    """Dernière couverture RPPS mesurée (résultat du dernier archivage réussi qui l'a calculée)."""
    for (res, fin) in con.execute("SELECT resultat, fin FROM tache WHERE type = 'archive' AND statut = 'termine' "
                                  "ORDER BY id DESC LIMIT 20").fetchall():
        c = (json.loads(res or "null") or {}).get("couverture")
        if c:
            return {"depuis": c["depuis"], "publiees": len(c["publiees"]), "archivees": len(c["archivees"]),
                    "manquees": c["manquees"], "mesuree_le": fin}
    return None


def alertes(con, *, aujourd_hui=None) -> list[str]:
    """Alertes de l'état des données pour l'auteur : jours bloqués, silence du RPPS archivé, dernier
    archivage en échec (la cause est dans l'erreur de la tâche)."""
    from . import historique

    etat = historique.etat_courant(aujourd_hui)
    if etat is not None:
        res = list(etat["alertes"])
    else:
        res = [a] if (a := historique.alerte_silence(aujourd_hui)) else []
    t = con.execute("SELECT id, statut, erreur, fin FROM tache WHERE type = 'archive' AND statut IN ('termine', 'echec') "
                    "ORDER BY id DESC LIMIT 1").fetchone()
    if t and t["statut"] == "echec":
        cause = (t["erreur"] or "").splitlines()
        res.append(f"dernier archivage en échec (tâche {t['id']}, {t['fin']}) : {cause[-1] if cause else 'cause inconnue'}")
    return res


REESSAIS_MIN = (15, 30, 60)   # après 1, 2, 3 archivages en échec d'affilée ; ensuite l'intervalle normal


def echecs_archive(con) -> list[dict]:
    """Archivages terminés en échec depuis le dernier succès, du plus récent au plus ancien."""
    res = []
    for t in con.execute("SELECT statut, fin FROM tache WHERE type = 'archive' AND statut IN ('termine', 'echec') "
                         "ORDER BY id DESC LIMIT 20"):
        if t["statut"] != "echec":
            break
        res.append(dict(t))
    return res


def _archive_due(con, intervalle_h: float, maintenant: datetime | None = None) -> bool:
    """Un archivage est dû au démarrage après un arrêt (quelle qu'en soit la durée), puis toutes les
    ``intervalle_h`` heures ; après un échec (réseau pas encore prêt au démarrage…), nouvel essai
    après 15, 30 puis 60 min. Jamais deux archivages en file."""
    maintenant = maintenant or datetime.now(timezone.utc)
    if con.execute("SELECT 1 FROM tache WHERE type = 'archive' AND statut IN ('en_attente', 'en_cours')").fetchone():
        return False
    e = store.get_etat(con, "derniere_archive")
    if not e:
        return True
    echecs = echecs_archive(con)
    if echecs and len(echecs) <= len(REESSAIS_MIN) and echecs[0]["fin"]:
        delai = timedelta(minutes=REESSAIS_MIN[len(echecs) - 1])
        return maintenant - datetime.fromisoformat(echecs[0]["fin"]) >= delai
    return maintenant - datetime.fromisoformat(e[1]) >= timedelta(hours=intervalle_h)


def run(*, intervalle_h: float = 2.0, attente_s: float = 5.0, une_fois: bool = False, archiver: bool = True) -> None:
    con = store.connect()
    n = store.reprendre_taches_interrompues(con)
    if n:
        log.warning("%d tâche(s) interrompue(s) remise(s) en attente", n)
    if archiver:
        from . import historique

        if historique.courant() is None:        # premier démarrage : construire l'historique existant
            store.ajouter_tache(con, "historique")
    while True:
        store.set_etat(con, "worker", {"pid": os.getpid(), "intervalle_h": intervalle_h})
        if archiver and _archive_due(con, intervalle_h):
            store.ajouter_tache(con, "archive")
            store.set_etat(con, "derniere_archive", {"programmee": True})
        if archiver and labos.import_du(con):            # labos Sirene : toute la France, une fois par semaine
            store.ajouter_tache(con, "labos_import", {})
        t = store.prendre_tache(con)
        while t:
            executer(con, t)
            store.set_etat(con, "worker", {"pid": os.getpid(), "intervalle_h": intervalle_h})
            t = store.prendre_tache(con)
        if une_fois:
            return
        time.sleep(attente_s)
