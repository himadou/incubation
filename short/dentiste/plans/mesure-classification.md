# Mesures préalables de la classification (étape K0)

Généré le 03/12/2026 par `prospection mesure-classification` (`src/prospection/mesure_classification.py`). Plan : `plans/plan-classification-prospection.md`. Historique publié : 11 extractions RPPS du 19/11/2026 au 02/12/2026 (13 jours). Comptages seulement ; les échantillons nominatifs à vérifier sont dans `data/out/mesure/classification/2026-12-03/` (non versionné).

## K0.1 Reconnaissance d'adresse (`diff.meme_adresse_sql`)

Paires de successions (ancienne → nouvelle structure, adresses renseignées) : **60** ; jugées même adresse : **38** ; jugées différentes au même code postal : **15** ; autre code postal : 7.

Échantillon à vérifier à la main : 45 paires (`k0-1-adresses.csv`, colonnes `meme_adresse_verifiee`, `source_verification`). **Vérification à la main du 03/12/2026 (provisoire)** : sur les 30 paires jugées même adresse, 30 confirmées (0 faux positif ; borne haute à 95 % ≈ 10 %, règle de trois sur 30). Sur les 15 jugées différentes au même code postal, 12 confirmées différentes, 3 jugées même lieu : 2 lignes pour un même ancien cabinet scindé en deux structures au numéro voisin (23 → 21 de la même rue ; la Base Adresse Nationale place les deux numéros à quelques mètres l'un de l'autre), 1 ligne incertaine (lieu-dit réécrit en rue ; la BAN place les deux adresses à ≈ 100 m, géocodage approché). Source unique de la vérification : résumés IA de Google, **pas une source primaire** ; à confirmer sur la BAN ou l'annuaire santé Ameli avant d'en faire un chiffre du dossier.

## K0.2 Événements par labo et par mois

Labos : **1789** labos certains (IDCC 0993) présents, hors groupes et hors opposition à la diffusion commerciale, avec au moins un établissement placé (coordonnées Sirene). Un événement compte pour un labo s'il est à moins du rayon d'un de ses établissements (centroïde de la commune de l'événement). Comptes ramenés à 30 jours depuis 13 jours d'historique : **ordre de grandeur seulement**, à refaire à 60 puis 90 jours. Une reprise par un confrère extérieur compte aujourd'hui comme une installation plus un départ (étape K2).

### Rayon 40 km

| Catégorie | Événements (France) | Labos à 0 | 1er quartile / mois | Médiane / mois | 3e quartile / mois | Max / mois |
| --- | --- | --- | --- | --- | --- | --- |
| Installation | 17 | 61,7 % | 0,0 | 0,0 | 2,3 | 6,9 |
| Reprise d'un cabinet | 12 | 73,2 % | 0,0 | 0,0 | 2,3 | 6,9 |
| Nouveau lieu | 53 | 44,5 % | 0,0 | 2,3 | 4,6 | 13,8 |
| Équipe qui s'agrandit | 10 | 80,1 % | 0,0 | 0,0 | 0,0 | 18,5 |
| Départ d'un dentiste | 16 | 68,7 % | 0,0 | 0,0 | 2,3 | 6,9 |

### Rayon 50 km

| Catégorie | Événements (France) | Labos à 0 | 1er quartile / mois | Médiane / mois | 3e quartile / mois | Max / mois |
| --- | --- | --- | --- | --- | --- | --- |
| Installation | 17 | 55,4 % | 0,0 | 0,0 | 4,6 | 6,9 |
| Reprise d'un cabinet | 12 | 69,4 % | 0,0 | 0,0 | 2,3 | 6,9 |
| Nouveau lieu | 53 | 36,8 % | 0,0 | 2,3 | 6,9 | 18,5 |
| Équipe qui s'agrandit | 10 | 79,2 % | 0,0 | 0,0 | 0,0 | 20,8 |
| Départ d'un dentiste | 16 | 65,4 % | 0,0 | 0,0 | 2,3 | 9,2 |

## K0.3 Arrivées d'un praticien dans une structure déjà présente

Entre deux extractions consécutives : **456** arrivées (424 praticiens), dont 90 comme décideur, 167 dans un centre de santé, 138 qui restent aussi dans leur structure précédente (second lieu).

| Origine à l'extraction précédente | Arrivées | Part | Dont décideur | Dont centre de santé |
| --- | --- | --- | --- | --- |
| Était dans une autre structure à la même adresse (réorganisation par l'ANS probable) | 23 | 5,0 % | 5 | 0 |
| Était dans une structure à une autre adresse (arrivée réelle probable) | 151 | 33,1 % | 22 | 71 |
| Était inscrit en libéral sans structure (rattachement par l'ANS probable) | 218 | 47,8 % | 51 | 64 |
| Avait une autre ligne RPPS hors périmètre (salarié, hôpital…) | 8 | 1,8 % | 2 | 0 |
| Absent du RPPS à l'extraction précédente | 56 | 12,3 % | 10 | 32 |

Échantillon à vérifier à la main : 30 arrivées (`k0-3-arrivees.xlsx` ; verdict : vraie arrivée, réorganisation ANS, remplaçant, salarié de centre, autre). Résultat (04/12/2026, partiel) : 14 tranchées par l'annuaire Ameli archivé (6 vraies arrivées, 3 réorganisations ANS, 5 salariés de centre), 16 incertaines ; détail dans `plans/plan-classification-prospection.md` (K0.3).

## K0.5 Annuaire santé Ameli d'un fichier à l'autre

Fichiers « Dentistes » du 09/11/2026 et du 30/11/2026 ; clé nom + prénom + code postal + voie.

| | Entrées | Même nom, prénom et code postal de l'autre côté (réécriture ou déménagement dans la commune) | Autres, rapprochées d'un praticien RPPS entré / sorti au même code postal | Autres, sans rapprochement |
| --- | --- | --- | --- | --- |
| Nouvelles | 446 | 66 (14,8 %) | 43 (9,6 %) | 337 (75,6 %) |
| Disparues | 329 | 66 (20,1 %) | 41 (12,5 %) | 222 (67,5 %) |

Rapprochement par prénom + nom et code postal (aucun numéro RPPS dans Ameli) avec l'historique RPPS du 19/11/2026 au 02/12/2026 : un rapprochement est un indice, pas une identité. L'historique ne couvre pas les semaines avant son début.

## K0.4 API FHIR Annuaire Santé

Non mesuré : l'API demande une clé (compte gratuit sur le portail de l'ANS). À faire à la main.
