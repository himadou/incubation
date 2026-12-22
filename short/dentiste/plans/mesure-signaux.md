# Mesure des signaux par mois (R6.6)

France, du 2026-11-20 au 2026-12-19 (un mois : le premier de l'historique RPPS et du flux Sirene archivés). Comptes seulement. Écrit par `uv run prospection mesure-signaux`.

## Base de la v4 et estimation du dossier

- Mouvements positifs hors « à vérifier », tous cabinets (base des « 164 signaux positifs fiables ») : **161** (installation 27, reprise 20, nouveau_lieu 90, equipe 24) ; « à vérifier » : 85. Cette base nomme des praticiens : la v5.3 ne la livre plus telle quelle.
- Estimation du dossier avec Sirene, le RNE, FINESS et les marchés publics : environ 280 signaux fiables par mois (**estimation**).

## Ce que la v5.3 livre sur le même mois

| Source | Confirmé par Sirene | Lu au registre | À confirmer | Total |
|---|---:|---:|---:|---:|
| Registre RPPS (structures livrables) | 12 | 9 | 7 | 28 |
| Flux Sirene (sociétés inconnues du registre) | 0 | 0 | 65 | 65 |
| **Total** | | | | **93** (dont 21 confirmés ou lus au registre) |

Signaux Sirene : Société d'exercice dentaire créée 46, Nouveau site de la structure 15, Centre de santé dentaire ouvert 4.
Signaux RPPS : Structure inscrite à une nouvelle adresse 14, La structure compte désormais 4 à 9 praticiens 6, Centre de santé dentaire ouvert 2, Nouveau site de la structure 2, La structure compte désormais 2 à 3 praticiens 2, Nouvelle structure inscrite 1, Nouveau titulaire dans la structure 1.

Indices par commune (cabinets individuels et de groupe sans société) : 8 cases publiées (25 événements), 31 cases non publiées (moins de 3 événements dans le département).

Par département : médiane de **0** signal par mois ; 53 départements sur 101 sans aucun signal.

Écartés du registre (motif : nombre) : aucun signal pour ce type d'événement : 352; diffusion Sirene partielle ou opposition commerciale : 53; même signal pour un autre praticien de la structure : 12; nature inconnue : 1; à vérifier (jamais livré) : 29; équipe d'une structure en indice : 2.

Écartés du flux Sirene (motif : nombre) : diffusion partielle ou opposition commerciale : 46; durée de conservation dépassée : 25; déjà connu du registre RPPS : 73; entrepreneur individuel (compté par le RPPS) : 1326; établissement fermé : 72.

## Lecture

- En unités livrées par la v5.3, le mois compte **93 signaux de structures**, dont **21** confirmés par Sirene ou lus au registre, contre 161 mouvements positifs de la base v4. Les deux ne se comparent pas directement : la v4 comptait chaque praticien, la v5.3 ne livre que des structures, les cabinets individuels allant en indices par commune.
- L'estimation de 280 signaux fiables par mois n'est **pas atteinte** dans l'unité de la v5.3 : Sirene ajoute 65 signaux, tous « à confirmer » ; le RNE (pas de compte INPI), FINESS (rien de plus mesuré en v4.6) et les marchés publics (R10) ne sont pas branchés.
- Créations d'établissements par une société, 12 derniers mois (API Sirene) : 63 à 137 par mois, médiane 90 ; le mois mesuré en compte 69. **Hypothèse** : signaux Sirene proportionnels, soit environ 85 par mois en moyenne annuelle (janvier au plus haut).
- Limites : un seul mois, en fin d'année ; le flux Sirene démarre le 20/11/2026 (des créations de novembre arrivent encore) ; la fiabilité « à confirmer » des signaux Sirene est une **hypothèse** prudente, à mesurer quand ces sociétés apparaîtront au registre ; refaire cette mesure chaque mois (`mesure-signaux --du --au`).
