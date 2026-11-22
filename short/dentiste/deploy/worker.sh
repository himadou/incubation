#!/bin/sh
# Sans argument : boucle d'archivage (RPPS sous-ensemble dentistes, BODACC, FINESS) toutes les
# WORKER_INTERVAL_HOURS heures. Avec arguments : exécute « prospection <arguments> » une fois.
set -u
if [ "$#" -gt 0 ]; then
  exec prospection "$@"
fi
interval_h="${WORKER_INTERVAL_HOURS:-8}"
while true; do
  echo "worker : archivage $(date -Iseconds)"
  prospection archive --source rpps --subset dentistes || echo "worker : échec RPPS"
  prospection archive --source bodacc || echo "worker : échec BODACC"
  prospection archive --source finess || echo "worker : échec FINESS"
  sleep "$((interval_h * 3600))"
done
