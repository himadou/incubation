#!/usr/bin/env bash
# Sauvegarde simple de data/ : une archive .tar.gz par jour, envoyée telle quelle sur Google Drive par rclone.
# But : pouvoir relancer l'application sur une autre machine. Pas de chiffrement ni d'historique fin.
#
#   deploy/sauvegarde-simple.sh             crée l'archive, l'envoie, garde les GARDER_DRIVE dernières sur Drive
#   deploy/sauvegarde-simple.sh liste       liste les archives présentes sur Drive
#
# Restauration sur une autre machine (rclone configuré avec le même remote) :
#   rclone copy gdrive:sauvegardes/dentiste-simple/dentiste-data-AAAA-MM-JJ.tar.gz .
#   tar -xzf dentiste-data-AAAA-MM-JJ.tar.gz      # recrée data/ (app.sqlite compris) dans le dossier courant
#
# L'archive contient data/ sans data/cache/ (reconstruit à la demande) ni les fichiers vivants app.sqlite* :
# la base est copiée par l'API de sauvegarde de SQLite (cohérente même si l'API écrit) et rangée sous
# data/app.sqlite dans l'archive.
set -euo pipefail

PROJET="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${PROSPECTION_DATA_DIR:-$PROJET/data}"
REMOTE="${REMOTE:-gdrive:sauvegardes/dentiste-simple}"
LOCAL="${LOCAL:-$HOME/sauvegardes/dentiste-simple}"
GARDER_DRIVE="${GARDER_DRIVE:-3}"
GARDER_LOCAL="${GARDER_LOCAL:-1}"

log() { printf '%s %s\n' "$(date '+%F %T')" "$*"; }

# Garde les N archives les plus récentes (les noms datés se trient dans l'ordre chronologique).
elaguer_local() {
  find "$LOCAL" -maxdepth 1 -name 'dentiste-data-*.tar.gz' | sort | head -n "-$GARDER_LOCAL" | xargs -r rm -f --
}
elaguer_drive() {
  rclone lsf "$REMOTE" --files-only --include 'dentiste-data-*.tar.gz' | sort | head -n "-$GARDER_DRIVE" |
    while read -r f; do log "Suppression sur Drive : $f"; rclone deletefile "$REMOTE/$f"; done
}

sauvegarder() {
  mkdir -p "$LOCAL"
  exec 9>"$LOCAL/.lock"
  flock -n 9 || { log "Une sauvegarde tourne déjà"; exit 0; }

  local d nom etape archive
  d="$(basename "$DATA")"
  nom="dentiste-data-$(date +%F).tar.gz"
  archive="$LOCAL/$nom"
  etape="$(mktemp -d "$LOCAL/.etape.XXXXXX")"
  # Valeurs figées maintenant : à la sortie du script, les variables locales n'existent plus.
  # shellcheck disable=SC2064
  trap "rm -rf '$etape' '$archive.tmp'" EXIT

  if [[ -f "$DATA/app.sqlite" ]]; then
    log "Copie cohérente de la base SQLite"
    python3 - "$DATA/app.sqlite" "$etape/app-copie.sqlite" <<'EOF'
import sqlite3, sys
src = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
dst.close(); src.close()
if ok != "ok":
    sys.exit(f"copie SQLite invalide : {ok}")
EOF
  fi

  log "Archive $archive"
  local -a base=()
  [[ -f "$etape/app-copie.sqlite" ]] && base=(-C "$etape" app-copie.sqlite)
  tar -czf "$archive.tmp" \
      --exclude="$d/cache" --exclude="$d/sauvegarde-sqlite" \
      --exclude="$d/app.sqlite" --exclude="$d/app.sqlite-wal" --exclude="$d/app.sqlite-shm" \
      --transform="s|^app-copie\.sqlite\$|$d/app.sqlite|" \
      -C "$DATA/.." "$d" "${base[@]}"
  gzip -t "$archive.tmp"
  mv "$archive.tmp" "$archive"
  log "Taille : $(du -h "$archive" | cut -f1)"

  # Peu de requêtes : un seul fichier, gros morceaux ; rclone vérifie la somme MD5 après l'envoi.
  log "Envoi vers $REMOTE"
  rclone copy "$archive" "$REMOTE" --drive-chunk-size 64M --tpslimit 4 --retries 5 --low-level-retries 20
  rclone lsf "$REMOTE" --files-only | grep -qx "$nom" || { log "ÉCHEC : $nom absent de Drive"; exit 1; }

  elaguer_drive
  elaguer_local
  log "Sauvegarde terminée : $REMOTE/$nom"
}

case "${1:-sauvegarder}" in
  sauvegarder) sauvegarder ;;
  liste) rclone lsl "$REMOTE" --include 'dentiste-data-*.tar.gz' | sort -k2,3 ;;
  *) echo "usage : $0 [sauvegarder|liste]" >&2; exit 2 ;;
esac
