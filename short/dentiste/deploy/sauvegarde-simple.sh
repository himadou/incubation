#!/usr/bin/env bash
# Sauvegarde simple de data/ : une archive chiffrée par jour, envoyée sur Google Drive par rclone.
# But : pouvoir relancer l'application sur une autre machine. Pas d'historique fin.
#
#   deploy/sauvegarde-simple.sh                   crée l'archive chiffrée, l'envoie, garde les GARDER_DRIVE dernières
#   deploy/sauvegarde-simple.sh liste             liste les archives présentes sur Drive
#   deploy/sauvegarde-simple.sh anciennes         liste les anciennes archives NON chiffrées encore sur Drive
#   deploy/sauvegarde-simple.sh purger-anciennes  les supprime de Drive (à lancer à la main, une fois)
#
# Chiffrement (v5.3, décision D13 de plans/plan-conformite-rgpd-v5.md) : gpg symétrique AES-256, dans un tube depuis
# tar (aucune archive en clair n'est écrite). La phrase de passe est dans CLE (par défaut
# ~/.config/prospection/cle-sauvegarde, droits 600), hors de data/ et donc hors de la sauvegarde. Sans elle, les
# archives sont illisibles : la garder aussi dans un gestionnaire de mots de passe. Création, une fois :
#   install -d -m 700 ~/.config/prospection && (umask 077; openssl rand -base64 48 > ~/.config/prospection/cle-sauvegarde)
# Google Drive (prestataire) est cité au registre des traitements.
#
# Restauration sur une autre machine (rclone configuré avec le même remote, phrase de passe recopiée) :
#   rclone copy gdrive:sauvegardes/dentiste-simple/dentiste-data-AAAA-MM-JJ.tar.gz.gpg .
#   gpg --batch --decrypt --passphrase-file ~/.config/prospection/cle-sauvegarde dentiste-data-AAAA-MM-JJ.tar.gz.gpg | tar -xz
#
# L'archive contient data/ sans data/cache/ (reconstruit à la demande) ni les fichiers vivants app.sqlite* :
# la base est copiée par l'API de sauvegarde de SQLite (cohérente même si l'API écrit) et rangée sous
# data/app.sqlite dans l'archive.
set -euo pipefail

PROJET="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${PROSPECTION_DATA_DIR:-$PROJET/data}"
REMOTE="${REMOTE:-gdrive:sauvegardes/dentiste-simple}"
LOCAL="${LOCAL:-$HOME/sauvegardes/dentiste-simple}"
GARDER_DRIVE="${GARDER_DRIVE:-2}"
GARDER_LOCAL="${GARDER_LOCAL:-1}"
CLE="${CLE:-$HOME/.config/prospection/cle-sauvegarde}"
MOTIF='dentiste-data-*.tar.gz.gpg'

log() { printf '%s %s\n' "$(date '+%F %T')" "$*"; }

# Garde les N archives les plus récentes (les noms datés se trient dans l'ordre chronologique).
elaguer_local() {
  find "$LOCAL" -maxdepth 1 -name "$MOTIF" | sort | head -n "-$GARDER_LOCAL" | xargs -r rm -f --
  # anciennes archives locales en clair : remplacées par la copie chiffrée
  find "$LOCAL" -maxdepth 1 -name 'dentiste-data-*.tar.gz' -delete
}
elaguer_drive() {
  rclone lsf "$REMOTE" --files-only --include "$MOTIF" | sort | head -n "-$GARDER_DRIVE" |
    while read -r f; do log "Suppression sur Drive : $f"; rclone deletefile "$REMOTE/$f"; done
}
anciennes() { rclone lsf "$REMOTE" --files-only --include 'dentiste-data-*.tar.gz'; }

verifier_cle() {
  [[ -s "$CLE" ]] || { log "ÉCHEC : phrase de passe absente ($CLE). Voir l'en-tête du script pour la créer."; exit 1; }
  [[ "$(stat -c %a "$CLE")" == 600 ]] || { log "ÉCHEC : $CLE doit avoir les droits 600 (chmod 600)"; exit 1; }
}

sauvegarder() {
  verifier_cle
  mkdir -p "$LOCAL"
  exec 9>"$LOCAL/.lock"
  flock -n 9 || { log "Une sauvegarde tourne déjà"; exit 0; }

  local d nom etape archive
  d="$(basename "$DATA")"
  nom="dentiste-data-$(date +%F).tar.gz.gpg"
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

  log "Archive chiffrée $archive"
  local -a base=()
  [[ -f "$etape/app-copie.sqlite" ]] && base=(-C "$etape" app-copie.sqlite)
  tar -cz \
      --exclude="$d/cache" --exclude="$d/sauvegarde-sqlite" \
      --exclude="$d/app.sqlite" --exclude="$d/app.sqlite-wal" --exclude="$d/app.sqlite-shm" \
      --transform="s|^app-copie\.sqlite\$|$d/app.sqlite|" \
      -C "$DATA/.." "$d" "${base[@]}" |
    gpg --batch --yes --quiet --symmetric --cipher-algo AES256 --passphrase-file "$CLE" -o "$archive.tmp"
  # relecture complète : déchiffrement puis contrôle gzip
  gpg --batch --quiet --decrypt --passphrase-file "$CLE" "$archive.tmp" | gzip -t
  rm -f "$etape/app-copie.sqlite"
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
  liste) rclone lsl "$REMOTE" --include "$MOTIF" | sort -k2,3 ;;
  anciennes) anciennes ;;
  purger-anciennes)
    anciennes | while read -r f; do log "Suppression sur Drive (non chiffrée) : $f"; rclone deletefile "$REMOTE/$f"; done ;;
  *) echo "usage : $0 [sauvegarder|liste|anciennes|purger-anciennes]" >&2; exit 2 ;;
esac
