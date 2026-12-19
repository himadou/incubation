# Évaluation du fichier des changements par un labo, pas à pas

Rédigé le 18/12/2026, simplifié le 19/12/2026 (dossier v4.16, `plans/plan-evaluation-labos.md`). Pour l'auteur seul : rien n'est envoyé par l'outil, tout se copie à la main.

**But.** Savoir, pour chaque labo, s'il **se sert** du fichier et s'il **paierait**, pas s'il le trouve « intéressant ». Un avis poli ne fait pas avancer la décision : le GO dépend de **3 préventes sur 30 conversations** (dossier, section 0 ; `docs/script-conversations.md`).

**Une prévente** = un devis signé, ou un accord écrit et daté de démarrer l'abonnement. Avant le GO et l'avis de l'avocat, aucun paiement réel n'est encaissé (Stripe en mode test seulement). « Intéressant », « rappelez-moi », « envoyez-moi une doc » ne comptent pas.

---

## Ce qui compte, du plus fort au plus faible

Notez pour chaque labo **le niveau le plus haut atteint** (page Prospects, ou la fiche de notes en bas de ce document).

| Niveau | Signal | Compte pour le GO ? |
|---|---|---|
| 5 | S'engage à payer (devis signé, accord écrit de démarrage) | **Oui : prévente** |
| 4 | Veut recevoir les changements chaque mois (« oui » ou « oui si… »), ou accepte l'appel | Non, mais signal fort |
| 3 | Répond avec des numéros sur les 5 lignes | Non : c'est l'évaluation elle-même |
| 2 | Pose une question ou commente le fichier, sans juger les lignes | Non |
| 1 | Répond « exemple » et reçoit le fichier | Non |
| 0 | Pas de réponse, ou « STOP » | Non |

---

## Étape 0 — Choisir le labo et vérifier sa zone (10 minutes)

1. Page **Recrutement** : de préférence un labo certain (convention collective des prothésistes), avec une **zone active** élevée. L'ajouter aux prospects (bouton « Recruter »).
2. Page **Historique**, vue « Mouvements » : saisir le code postal du labo, choisir sa commune, rayon 40 km. Lire la carte **« Résumé de la zone »**.
3. **Accroche faible** (moins de 8 changements) : élargir le rayon, ou passer à un autre labo. Un message qui annonce « 1 déménagement » fait fuir. Le seuil de 8 est une **hypothèse**.
4. Trouver une adresse courriel ou un profil LinkedIn du gérant (site du labo, LinkedIn). Noter d'où vient l'adresse : le premier courriel le dit.

## Étape 1 — Premier contact : la valeur d'abord (J0)

Un seul canal par labo.

- **LinkedIn** : carte « Résumé de la zone » → « Copier l'invitation LinkedIn ». Une fois l'invitation acceptée, « Voir les messages » → « LinkedIn : message après acceptation ».
- **Courriel** : « Copier le courriel ». Remplacer `{prenom}` et `{source_adresse}`. Texte simple, sans pièce jointe, sans suivi d'ouverture, quelques envois par jour.

Les deux textes ne contiennent que des comptes et des noms de communes, aucune donnée personnelle. Ils demandent de répondre « exemple » (sur LinkedIn : avec une adresse courriel).

Noter l'envoi dans la page Prospects (date, canal).

## Étape 2 — Le labo répond « exemple » : 5 lignes à juger (le jour même)

1. Régénérer le dossier **le jour même** :

   ```bash
   uv run prospection presentation --code-postal <CP> --rayon 40
   ```

   (ou `--commune <code INSEE>` si le code postal couvre plusieurs communes). Dossier : `data/out/presentation/<date>-<commune>-40km/`. Le garder : les numéros des réponses en dépendent.
2. Si `LISEZMOI.html` dit « Évaluation impossible » (moins de 5 changements à juger) : élargir le rayon ou choisir un autre labo.
3. Envoyer `4-message-envoi.txt` en remplaçant [Prénom], avec `3-exemple-….xlsx` joint. Le labo répond avec des numéros, sur trois lignes : « À contacter », « Déjà connu », « Faux », et une remarque libre et facultative sur le fichier. Ne pas joindre la fiche PDF : elle porte les prix.

**Avant le premier envoi d'un fichier** : le courriel et le fichier contiennent des noms de praticiens. Réutilisation **à faire valider par un avocat** (dossier, section 3.14 ; question 27 bis). Vérifier aussi que la liste d'opposition est à jour.

## Étape 3 — Relance (J+7)

Sans réponse : envoyer `5-relance.txt` du même dossier, une seule fois. Ensuite, on s'arrête là (niveau 1). « STOP » ou refus : ajouter le labo à la liste d'opposition, ne plus le relancer.

## Étape 4 — Lire la réponse et remercier (sous 2 jours)

1. Retrouver les 5 lignes dans `LISEZMOI.html` (numéro, changement, fiabilité, `id_mouvement`).
2. Vérifier les lignes « Faux » : un signalement n'est pas une preuve.
3. Un numéro non cité se note « sans avis », jamais « inutile » ni « juste ».
4. Envoyer `6-merci.txt` en remplaçant [Prénom] et le passage sur la ligne vérifiée. Il demande si le labo veut un envoi chaque mois. Noter aussi sa remarque sur le fichier, s'il en a fait une.

## Étape 5 — L'appel de 10 minutes, s'il répond « oui » ou « oui si… »

1. « Avez-vous appelé un de ces cabinets ? Que s'est-il passé ? »
2. « Sans ce fichier, comment l'auriez-vous appris ? »
3. « On démarre à [prix testeur] par mois ? » (prix à décider : `plans/plan-evaluation-labos.md`, section 9)

- **Oui** : devis à signer ou confirmation écrite datée, avec la fiche PDF. C'est une prévente : niveau 5.
- **« Oui, mais… »** : noter la condition exacte, mot pour mot.
- **Non** : « Qu'est-ce qui ferait que ça vaille le coup pour vous ? »

## Étape 6 — Noter, puis faire le bilan

Remplir la page Conversations le jour même. Bilan après 10 labos avec le tableau du plan (`plans/plan-evaluation-labos.md`, section 7). Chiffre principal : les lignes « À contacter » que le labo ne connaissait pas.

**Décision à 30 conversations** (dossier) : ≥ 3 préventes : **GO** (Phase B) ; 1 ou 2 : **AJUSTER** ; 0 : **STOP**.

---

## Fiche de notes (une par labo)

```text
Labo :                          SIREN :
Gérant :                        Canal : LinkedIn / courriel
Zone : CP          commune             rayon     km     Dossier :
Premier contact le :            Réponse « exemple » le :         Courriel 2 envoyé le :
Relance le :                    Merci le :                       Appel le :

À contacter :          Déjà connu :          Faux :          Sans avis :
Lignes « Faux » vérifiées (id_mouvement, résultat) :

Ce qui a manqué ou gêné :
Envoi chaque mois : oui / non / oui si…
A-t-il appelé un cabinet ?
Réponse au prix (mot pour mot) :

Niveau atteint (0 à 5) :
Prochaine action et date :
```
