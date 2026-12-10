#!/usr/bin/env bash
# Sauvegarde de data/ avec restic : un dépôt local (erreurs de manipulation, restauration rapide) et un dépôt
# Google Drive par rclone (panne ou perte de la machine). Chiffré de bout en bout : Google ne voit que des blocs
# illisibles. La base SQLite est copiée par l'API de sauvegarde de SQLite (cohérente pendant que l'API et le
# worker écrivent) dans data/sauvegarde-sqlite/app.sqlite ; les fichiers vivants app.sqlite* sont exclus.
#
#   deploy/sauvegarde.sh init        crée la configuration, le mot de passe et les dépôts (une fois)
#   deploy/sauvegarde.sh             sauvegarde + rétention (+ nettoyage et contrôle le dimanche)
#   deploy/sauvegarde.sh snapshots   liste les instantanés de chaque dépôt
#   deploy/sauvegarde.sh check       contrôle complet (lit 10 % des données)
#
# Configuration : ~/.config/prospection/sauvegarde.env (DEPOTS, RESTIC_PASSWORD_FILE, RETENTION).
set -euo pipefail

PROJET="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${PROSPECTION_DATA_DIR:-$PROJET/data}"
CONF_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/prospection"
CONF="$CONF_DIR/sauvegarde.env"
HOTE="dentiste"                     # nom fixe : les instantanés se suivent d'une machine à l'autre
TAG="dentiste-data"

log() { printf '%s %s\n' "$(date '+%F %T')" "$*"; }

charger_conf() {
  [[ -f "$CONF" ]] || { echo "Configuration absente : lancer « $0 init »" >&2; exit 1; }
  # shellcheck source=/dev/null
  source "$CONF"
  export RESTIC_PASSWORD_FILE
  # Google Drive limite le nombre de requêtes par minute : rclone (lancé par restic) en envoie moins et
  # espace davantage ses appels, sinon les erreurs 403 rateLimitExceeded font échouer l'instantané.
  export RCLONE_TPSLIMIT="${RCLONE_TPSLIMIT:-4}"
  export RCLONE_TPSLIMIT_BURST="${RCLONE_TPSLIMIT_BURST:-4}"
  export RCLONE_DRIVE_PACER_MIN_SLEEP="${RCLONE_DRIVE_PACER_MIN_SLEEP:-250ms}"
  command -v restic >/dev/null || { echo "restic n'est pas installé" >&2; exit 1; }
}

# Options restic propres au dépôt : moins de connexions parallèles vers Google Drive.
options_depot() {
  [[ "$1" == rclone:* ]] && printf '%s\n' -o rclone.connections=2
  return 0
}

sauvegarde_depot() {
  local depot="$1" d
  d="$(basename "$DATA")"
  local -a opts
  mapfile -t opts < <(options_depot "$depot")
  ( cd "$DATA/.." && restic -r "$depot" "${opts[@]}" backup "$d" --host "$HOTE" --tag "$TAG" \
      --exclude "$d/app.sqlite" --exclude "$d/app.sqlite-wal" --exclude "$d/app.sqlite-shm" \
      --exclude "$d/sauvegarde-sqlite/*.tmp" )
}

init() {
  mkdir -p "$CONF_DIR"
  chmod 700 "$CONF_DIR"
  if [[ ! -f "$CONF_DIR/restic-password" ]]; then
    ( umask 077; python3 -c 'import secrets; print(secrets.token_urlsafe(32))' > "$CONF_DIR/restic-password" )
    log "Mot de passe créé : $CONF_DIR/restic-password (à copier dans un gestionnaire de mots de passe)"
  fi
  if [[ ! -f "$CONF" ]]; then
    cat > "$CONF" <<EOF
# Dépôts restic, séparés par des espaces : local puis Google Drive (remote rclone « gdrive »)
DEPOTS="$HOME/sauvegardes/dentiste-restic rclone:gdrive:sauvegardes/dentiste-restic"
RESTIC_PASSWORD_FILE="$CONF_DIR/restic-password"
RETENTION="--keep-daily 14 --keep-weekly 8 --keep-monthly 24"
EOF
    chmod 600 "$CONF"
    log "Configuration créée : $CONF"
  fi
  charger_conf
  for depot in $DEPOTS; do
    if restic -r "$depot" cat config >/dev/null 2>&1; then
      log "Dépôt déjà prêt : $depot"
    else
      [[ "$depot" == /* ]] && mkdir -p "$(dirname "$depot")"
      restic -r "$depot" init
      log "Dépôt créé : $depot"
    fi
  done
}

copie_sqlite() {
  mkdir -p "$DATA/sauvegarde-sqlite"
  local tmp="$DATA/sauvegarde-sqlite/app.sqlite.tmp"
  rm -f "$tmp"
  python3 - "$DATA/app.sqlite" "$tmp" <<'EOF'
import sqlite3, sys
src = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
dst.close(); src.close()
if ok != "ok":
    sys.exit(f"copie SQLite invalide : {ok}")
EOF
  mv "$tmp" "$DATA/sauvegarde-sqlite/app.sqlite"
}

sauvegarder() {
  charger_conf
  exec 9>"$CONF_DIR/sauvegarde.lock"
  flock -n 9 || { log "Une sauvegarde tourne déjà"; exit 0; }
  [[ -f "$DATA/app.sqlite" ]] && copie_sqlite
  local echecs=0
  for depot in $DEPOTS; do
    log "Sauvegarde vers $depot"
    if ! sauvegarde_depot "$depot"; then
      if [[ "$depot" == rclone:* ]]; then
        # Le quota de Google se compte par minute : attendre qu'il se libère, puis un second essai.
        log "Échec vers $depot, nouvel essai dans ${ATTENTE_REESSAI:-600} s"
        sleep "${ATTENTE_REESSAI:-600}"
      fi
      if [[ "$depot" != rclone:* ]] || ! sauvegarde_depot "$depot"; then
        log "ÉCHEC de la sauvegarde vers $depot"; echecs=$((echecs + 1)); continue
      fi
    fi
    local -a opts
    mapfile -t opts < <(options_depot "$depot")
    # shellcheck disable=SC2086
    if [[ "$(date +%u)" == 7 ]]; then      # dimanche : nettoyage et contrôle (plus lents sur Drive)
      restic -r "$depot" "${opts[@]}" forget --host "$HOTE" --tag "$TAG" $RETENTION --prune || echecs=$((echecs + 1))
      restic -r "$depot" "${opts[@]}" check --read-data-subset=5% || echecs=$((echecs + 1))
    else
      restic -r "$depot" "${opts[@]}" forget --host "$HOTE" --tag "$TAG" $RETENTION || echecs=$((echecs + 1))
    fi
  done
  [[ $echecs -eq 0 ]] || { log "$echecs étape(s) en échec"; exit 1; }
  log "Sauvegarde terminée"
}

case "${1:-sauvegarder}" in
  init) init ;;
  sauvegarder) sauvegarder ;;
  snapshots) charger_conf; for d in $DEPOTS; do echo "== $d"; restic -r "$d" snapshots --tag "$TAG"; done ;;
  check) charger_conf; for d in $DEPOTS; do echo "== $d"; restic -r "$d" check --read-data-subset=10%; done ;;
  *) echo "usage : $0 [init|sauvegarder|snapshots|check]" >&2; exit 2 ;;
esac
