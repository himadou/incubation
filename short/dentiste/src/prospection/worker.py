"""Worker local (plan v5, L1) : exécute les tâches de la file (SQLite) et lance l'archivage toutes
les ``intervalle_h`` heures. Seul processus qui écrit les données RPPS ; l'API ne fait que lire et
déposer des tâches. Un battement (« worker ») est écrit dans la table ``etat`` pour l'interface.
"""

from __future__ import annotations

import logging
import os
import time
import traceback
from datetime import datetime, timedelta, timezone

from . import store, taches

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
    store.finir_tache(con, t["id"], resultat=resultat)
    log.info("Tâche %s : terminée", t["id"])
    for suite in taches.SUITES.get(t["type"], []):
        store.ajouter_tache(con, suite)


def _archive_due(con, intervalle_h: float) -> bool:
    e = store.get_etat(con, "derniere_archive")
    if not e:
        return True
    return datetime.now(timezone.utc) - datetime.fromisoformat(e[1]) >= timedelta(hours=intervalle_h)


def run(*, intervalle_h: float = 8.0, attente_s: float = 5.0, une_fois: bool = False, archiver: bool = True) -> None:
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
        t = store.prendre_tache(con)
        while t:
            executer(con, t)
            store.set_etat(con, "worker", {"pid": os.getpid(), "intervalle_h": intervalle_h})
            t = store.prendre_tache(con)
        if une_fois:
            return
        time.sleep(attente_s)
