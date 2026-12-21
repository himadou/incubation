# Archivage planifié (systemd, utilisateur)

Le dossier v4.1 (§3.5) demande un traitement **quotidien** : on archive plus souvent qu'on ne livre, pour dater l'apparition des cabinets.

| Timer | Fréquence | Remarque |
|---|---|---|
| `prospection-archive@rpps.timer` | 8 h et 16 h | Ne télécharge que si l'ANS a publié une nouvelle extraction (≈ 830 Mo brut). Avec `--subset dentistes`, seules les lignes des chirurgiens-dentistes sont gardées (quelques Mo), sauf la **première extraction de chaque mois**, archivée complète. |
| `prospection-archive@bodacc.timer` | 7 h | Annonces des 7 derniers jours (les 3 derniers sont toujours relus). |
| `prospection-archive@finess.timer` | lundi 16 h | Publication environ semestrielle. |
| `prospection-archive@finess-structures.timer` | lundi 16 h 30 | FINESS – Structures (ANS, JSON quotidien, ≈ 52 Mo compressé) : une copie par semaine ; téléphone des établissements et standard de leur organisme gestionnaire. |
| `prospection-archive@ameli.timer` | lundi 17 h | Annuaire santé Ameli (CNAM), publication hebdomadaire : seuls les dentistes du fichier PS (≈ 150 Mo brut) sont gardés ; fichier des centres de santé complet. |

```bash
mkdir -p ~/.config/systemd/user
cp deploy/prospection-archive@* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now prospection-archive@bodacc.timer prospection-archive@rpps.timer prospection-archive@finess.timer prospection-archive@finess-structures.timer prospection-archive@ameli.timer
systemctl --user list-timers 'prospection-*'
journalctl --user -u 'prospection-archive@*' -n 50
```

Pour que les timers tournent sans session ouverte : `loginctl enable-linger $USER`.
`Persistent=true` rattrape les exécutions manquées (machine éteinte).

Après une modification des fichiers de `deploy/`, recopier puis `systemctl --user daemon-reload`.

Alternative : le service `worker` de `docker-compose.yml` fait le même travail dans un conteneur (voir le README principal). N'activer qu'une des deux méthodes.

# Sauvegarde de data/ (systemd, utilisateur)

`prospection-sauvegarde.timer` lance `deploy/sauvegarde-simple.sh` chaque jour à 22 h 30 (archive de data/ chiffrée par gpg, `.tar.gz.gpg`, envoyée sur Google Drive par rclone ; phrase de passe `~/.config/prospection/cle-sauvegarde`, à créer avant). Mise en place et restauration : README principal, section « Sauvegarde et restauration ». Indépendant de la méthode d'archivage (timers ci-dessus ou worker Docker).

```bash
cp deploy/prospection-sauvegarde.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now prospection-sauvegarde.timer
```
