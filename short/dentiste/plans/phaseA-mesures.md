# Phase A — Mesures de la correction gratuite (plan A3 et A3 bis)

Généré le 22/11/2026 par `uv run prospection mesure --depts 21,23,69`. Extraction RPPS du 20/11/2026, comparée à celle du 19/11/2026. Archive depuis le 19/11/2026. FINESS du 12/05/2026.
Échantillons à vérifier à la main : `data/out/mesure/2026-11-20/` (git-ignoré, données nominatives). Ce fichier ne contient que des comptages.

## Contrôle de cohérence avec la mesure du 22/11/2026 (lignes d'activité, France)

| Mesure | Lignes | Taux |
|---|---|---|
| Lignes chirurgien-dentiste | 75999 | — |
| … avec structure | 60018 | 79,0 % des lignes |
| … avec téléphone | 18742 | 31,2 % des lignes avec structure |
| … avec e-mail | 2635 | 4,4 % des lignes avec structure |
| … avec SIRET du site | 37063 | 61,8 % des lignes avec structure |
| … avec mode d'exercice renseigné | 60018 | 100,0 % des lignes avec structure |

Le mode d'exercice est renseigné sur toutes les lignes du fichier téléchargé : le « mode d'exercice vide » noté dans le dossier (§3.4) vient de l'API tabulaire, pas de l'extraction.

## Remplissage par étape (périmètre complet : individuels, groupes, sociétés, centres)

Unités : **structures** RPPS et **sites distincts** (même SIRET, ou même adresse avec numéro de voie). Un site « a » un champ si au moins une de ses structures l'a. Étapes cumulatives. L'API SIRET n'est appelée que pour les départements mesurés (21, 23, 69) : la ligne France ne la reflète pas.

### Département 21 — 216 structures, 164 sites distincts

| Étape | Téléphone (structures) | Téléphone (sites) | E-mail (sites) | SIRET (structures) | SIRET (sites) |
|---|---|---|---|---|---|
| RPPS brut (valeurs de la structure) | 10,2 % | 13,4 % | 5,5 % | 50,0 % | 54,3 % |
| + regroupement par site et propagation | 10,6 % | 13,4 % | 5,5 % | 50,0 % | 54,3 % |
| + contrôle (téléphone E.164, e-mail : syntaxe, MSSanté, MX) | 10,6 % | 13,4 % | 5,5 % | 50,0 % | 54,3 % |
| + SIRET par l'API Recherche d'entreprises | 10,6 % | 13,4 % | 5,5 % | 84,7 % | 89,0 % |
| + FINESS (centres de santé) | 10,6 % | 13,4 % | 5,5 % | 84,7 % | 89,0 % |

Téléphone après correction : 13,4 % des sites, **sous le seuil** hypothétique de 40 % (§6 : recadrage si en dessous).

### Département 23 — 30 structures, 28 sites distincts

| Étape | Téléphone (structures) | Téléphone (sites) | E-mail (sites) | SIRET (structures) | SIRET (sites) |
|---|---|---|---|---|---|
| RPPS brut (valeurs de la structure) | 16,7 % | 17,9 % | 7,1 % | 26,7 % | 28,6 % |
| + regroupement par site et propagation | 16,7 % | 17,9 % | 7,1 % | 26,7 % | 28,6 % |
| + contrôle (téléphone E.164, e-mail : syntaxe, MSSanté, MX) | 16,7 % | 17,9 % | 7,1 % | 26,7 % | 28,6 % |
| + SIRET par l'API Recherche d'entreprises | 16,7 % | 17,9 % | 7,1 % | 66,7 % | 67,9 % |
| + FINESS (centres de santé) | 16,7 % | 17,9 % | 7,1 % | 66,7 % | 67,9 % |

Téléphone après correction : 17,9 % des sites, **sous le seuil** hypothétique de 40 % (§6 : recadrage si en dessous).

### Département 69 — 928 structures, 660 sites distincts

| Étape | Téléphone (structures) | Téléphone (sites) | E-mail (sites) | SIRET (structures) | SIRET (sites) |
|---|---|---|---|---|---|
| RPPS brut (valeurs de la structure) | 36,2 % | 42,3 % | 3,5 % | 60,0 % | 67,6 % |
| + regroupement par site et propagation | 37,0 % | 42,3 % | 3,5 % | 60,0 % | 67,6 % |
| + contrôle (téléphone E.164, e-mail : syntaxe, MSSanté, MX) | 37,0 % | 42,3 % | 3,5 % | 60,0 % | 67,6 % |
| + SIRET par l'API Recherche d'entreprises | 37,0 % | 42,3 % | 3,5 % | 84,4 % | 92,0 % |
| + FINESS (centres de santé) | 37,0 % | 42,3 % | 3,5 % | 84,4 % | 92,0 % |

Téléphone après correction : 42,3 % des sites, au-dessus du seuil hypothétique de 40 % (§6 : recadrage si en dessous).

### France entière — 30266 structures, 23257 sites distincts

| Étape | Téléphone (structures) | Téléphone (sites) | E-mail (sites) | SIRET (structures) | SIRET (sites) |
|---|---|---|---|---|---|
| RPPS brut (valeurs de la structure) | 17,3 % | 19,9 % | 4,9 % | 43,5 % | 48,7 % |
| + regroupement par site et propagation | 17,7 % | 19,9 % | 4,9 % | 43,5 % | 48,7 % |
| + contrôle (téléphone E.164, e-mail : syntaxe, MSSanté, MX) | 17,7 % | 19,8 % | 4,9 % | 43,5 % | 48,7 % |
| + SIRET par l'API Recherche d'entreprises | 17,7 % | 19,8 % | 4,9 % | 44,6 % | 49,7 % |
| + FINESS (centres de santé) | 17,7 % | 19,8 % | 4,9 % | 44,6 % | 49,7 % |

### Détail des étapes

- Propagation dans un même site (lien strict : même SIRET, ou même adresse et un praticien commun) : 123 téléphones, 41 e-mails ajoutés (France).
- FINESS, centres de santé sans valeur RPPS : 0 téléphones, 0 SIRET ajoutés (France).
- Contrôle : un téléphone invalide, un e-mail mal formé, MSSanté ou sans enregistrement MX ne sont pas livrés.
- API Recherche d'entreprises (structures sans SIRET, hors centres) :

| Département | accepté | adresse discordante | aucun établissement actif au code postal | opposition à la diffusion commerciale | plusieurs établissements |
|---|---|---|---|---|---|
| 21 | 75 | 5 | 12 | 10 | 6 |
| 23 | 12 | 1 | 4 | 5 | 0 |
| 69 | 226 | 24 | 67 | 40 | 13 |

## Comparaison d'extractions (structures)

Entre le 19/11/2026 et le 20/11/2026. Le délai avant « disparu » (2 à 3 jours d'absence, §3.6) n'est pas encore appliqué : ces chiffres sont bruts.

| Zone | nouveau | déménagé | disparu | existant |
|---|---|---|---|---|
| 21 | 0 | 0 | 0 | 216 |
| 23 | 0 | 0 | 0 | 30 |
| 69 | 1 | 1 | 1 | 926 |
| France | 36 | 13 | 26 | 30217 |

## BODACC — repère de test, non livré (A3 bis)

Annonces archivées du 2024-11-02 au 2026-11-20 ; fenêtre de jointure : 24 mois ; concordance : 12 mois. Classement cabinet / labo / autre par mots-clés : **hypothèse**. Annonces annulées exclues.

| Indicateur | 21 | 23 | 69 |
|---|---|---|---|
| Sites avec SIREN, avant / après l'étape SIRET | 54,3 % / 89,0 % | 28,6 % / 67,9 % | 67,6 % / 92,0 % |
| Sites avec ≥ 1 annonce (24 mois), avant / après | 12 / 12 | 1 / 1 | 47 / 47 |
| Structures « nouveau » avec création, immatriculation ou vente | 0 sur 0 | 0 sur 0 | 0 sur 1 |
| Structures « disparu » avec radiation ou procédure collective | 0 sur 0 | 0 sur 0 | 0 sur 1 |
| Délai annonce → apparition dans l'archive (jours) | — | — | — |
| Créations « cabinet » sans SIREN dans le RPPS (12 mois) | 3 | 0 | 21 |
| Annonces tirées pour vérifier le classement | 20 | 2 | 20 |

Lecture (seuil **hypothétique**) : l'option « alerte reprises et cessions » n'est proposée en conversation que si le BODACC précède le RPPS de plusieurs jours sur une part notable des créations, ou confirme une part notable des « disparu ». Avec deux extractions à un jour d'écart, la concordance et les délais sont presque vides : relancer chaque semaine. Échantillons « BODACC seul » et classement : à vérifier à la main.

## À reporter dans le dossier

- Taux de remplissage **par structure et par site** (le dossier ne donne que des lignes d'activité).
- Mode d'exercice renseigné dans l'extraction (correction du §3.4, « Limites »).
- Nombre réel de sites distincts (le dossier estime 30 000 à 38 000 d'après les fichiers concurrents).
- Effet réel de chaque étape gratuite (§3.4, « Degré de correction attendu ») et statut du point 11 (section 0).
