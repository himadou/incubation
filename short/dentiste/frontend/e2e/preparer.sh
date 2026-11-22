#!/usr/bin/env bash
# Répertoire de données isolé pour le parcours Playwright : base SQLite et sorties neuves ;
# archive RPPS, référentiels, historique et caches réels en lien symbolique (lecture seule en pratique).
set -euo pipefail
ici="$(cd "$(dirname "$0")/.." && pwd)"
reel="$(cd "$ici/../data" && pwd)"
d="$ici/.e2e-data"
rm -rf "$d"
mkdir -p "$d/cache" "$d/out"
for x in raw ref historique vendeur.toml; do
  [ -e "$reel/$x" ] && ln -s "$reel/$x" "$d/$x"
done
for x in "$reel"/cache/*; do
  case "$(basename "$x")" in opposition*) ;; *) ln -s "$x" "$d/cache/$(basename "$x")" ;; esac
done
echo "$d"
