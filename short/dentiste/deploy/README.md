# Archivage planifié (systemd, utilisateur)

```bash
mkdir -p ~/.config/systemd/user
cp deploy/prospection-archive@* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now prospection-archive@bodacc.timer prospection-archive@rpps.timer prospection-archive@finess.timer
systemctl --user list-timers 'prospection-*'
journalctl --user -u 'prospection-archive@*' -n 50
```

Pour que les timers tournent sans session ouverte : `loginctl enable-linger $USER`.
`Persistent=true` rattrape les exécutions manquées (machine éteinte).
