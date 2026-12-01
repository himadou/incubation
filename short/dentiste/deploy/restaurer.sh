#!/usr/bin/env bash
# Restaure data/ depuis un dépôt restic de deploy/sauvegarde.sh.
#
#   deploy/restaurer.sh <dépôt> <dossier cible> [instantané]
#
# Exemples :
#   deploy/restaurer.sh rclone:gdrive:sauvegardes/dentiste-restic ~/dentiste/data
#   deploy/restaurer.sh ~/sauvegardes/dentiste-restic /tmp/essai/data 3f2a91c4
#
# Le dossier cible doit être vide ou absent : rien n'est jamais écrasé. La copie cohérente de la base
# (sauvegarde-sqlite/app.sqlite) est remise à sa place, app.sqlite. Mot de passe : RESTIC_PASSWORD_FILE ou
# ~/.config/prospection/restic-password, sinon restic le demande.
set -euo pipefail

[[ $# -ge 2 ]] || { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
DEPOT="$1"; CIBLE="$2"; INSTANTANE="${3:-latest}"
command -v restic >/dev/null || { echo "restic n'est pas installé" >&2; exit 1; }
if [[ -z "${RESTIC_PASSWORD_FILE:-}" && -f "${XDG_CONFIG_HOME:-$HOME/.config}/prospection/restic-password" ]]; then
  export RESTIC_PASSWORD_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/prospection/restic-password"
fi
if [[ -e "$CIBLE" && -n "$(ls -A "$CIBLE")" ]]; then
  echo "Le dossier cible n'est pas vide : $CIBLE" >&2; exit 1
fi

# chemin du dossier data/ dans l'instantané (absolu, celui de la machine d'origine)
# Google Drive limite parfois le débit (rateLimitExceeded) : trois essais avant d'abandonner
for essai in 1 2 3; do
  JSON="$(restic -r "$DEPOT" snapshots "$INSTANTANE" --tag dentiste-data --json 2>/dev/null || true)"
  [[ "$JSON" == \[* ]] && break
  echo "Liste des instantanés illisible (essai $essai/3), nouvel essai dans 30 s…" >&2
  sleep 30
done
[[ "$JSON" == \[* ]] || { echo "Impossible de lire les instantanés de $DEPOT (mot de passe, réseau ou quota Google)" >&2; exit 1; }
CHEMIN="$(python3 -c 'import json,sys; s=json.loads(sys.argv[1]); print(s[-1]["paths"][0]) if s else sys.exit("aucun instantané")' "$JSON")"
# sauvegarde.sh sauvegarde le chemin relatif « data » : dans l'arbre de l'instantané, le dossier est à la racine
SOUS_DOSSIER="/$(basename "$CHEMIN")"
echo "Restauration de $INSTANTANE:$SOUS_DOSSIER ($CHEMIN) vers $CIBLE"
mkdir -p "$CIBLE"
restic -r "$DEPOT" restore "$INSTANTANE:$SOUS_DOSSIER" --target "$CIBLE"

if [[ -f "$CIBLE/sauvegarde-sqlite/app.sqlite" ]]; then
  cp "$CIBLE/sauvegarde-sqlite/app.sqlite" "$CIBLE/app.sqlite"
  python3 - "$CIBLE/app.sqlite" <<'EOF'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1])
print("Base :", c.execute("PRAGMA integrity_check").fetchone()[0],
      "|", ", ".join(f"{t} {c.execute(f'SELECT count(*) FROM {t}').fetchone()[0]}"
                     for t in ("prospect", "conversation", "client", "commande", "labo")))
EOF
fi
echo "Fichiers restaurés : $(find "$CIBLE" -type f | wc -l) ; taille : $(du -sh "$CIBLE" | cut -f1)"
