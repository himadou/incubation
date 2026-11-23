#!/bin/sh
# Sans argument : worker local (plan v5) — file de tâches de l'API + archivage (RPPS sous-ensemble
# dentistes, BODACC, FINESS, Ameli) toutes les WORKER_INTERVAL_HOURS heures.
# Avec arguments : exécute « prospection <arguments> » une fois (ex. « api --host 0.0.0.0 »).
set -u
if [ "$#" -gt 0 ]; then
  exec prospection "$@"
fi
exec prospection worker --intervalle-h "${WORKER_INTERVAL_HOURS:-8}"
