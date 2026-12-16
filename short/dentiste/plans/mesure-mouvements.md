# Justesse des mouvements

Généré le 16/12/2026 par `prospection evaluer-mouvements`. Plan : `plans/plan-amelioration-classement-v2.md`, étape C1. Historique du 19/11/2026 au 15/12/2026. Comptages seulement ; le jeu nominatif est dans `data/eval/` (non versionné).

Jeu de référence : **128 paires**, 154 lignes. Par zone : petite commune 58, ville 39, métropole 25, inconnu 6. Par mouvement affiché au départ : déménagement 55, départ 34, reprise 18, installation 14, nouveau praticien 4, deuxième site 3.

Vérifiées à la main : **76** (dont 26 incertaines, 5 sans source). Avec une hypothèse de l'outil : 37.

« Erreur affirmée » : classement faux alors que la fiabilité est « sûr » ou « probable ». Les paires douteuses sont toutes dans le jeu, pas les autres : ces taux ne sont **pas** ceux de l'export entier.

## Résultats

### Verdicts humains

| Classement | Paires justes | Lignes justes | **Erreurs affirmées** (paires) | Erreurs affirmées (lignes) | Paires « à vérifier » |
| --- | --- | --- | --- | --- | --- |
| depart (14/12/2026) | 28 sur 50 (56 %) | 34 sur 69 (49 %) | 15 | 27 | 9 |
| v2 (15/12/2026) | 33 sur 50 (66 %) | 43 sur 69 (62 %) | 9 | 10 | 16 |
| code actuel | 35 sur 50 (70 %) | 52 sur 69 (75 %) | 7 | 8 | 14 |

Matrice de confusion, classement « code actuel », en paires (lignes : attendu ; colonnes : obtenu).

| Attendu | déménagement | deuxième site | installation | reprise | nouveau praticien | départ | aucun changement | Justes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| déménagement | 12 |  |  |  |  |  |  | 12 sur 12 (100 %) |
| deuxième site |  | 2 | 2 |  |  |  |  | 2 sur 4 (50 %) |
| installation |  |  | 2 |  |  |  |  | 2 sur 2 (100 %) |
| reprise |  |  |  | 2 |  |  |  | 2 sur 2 (100 %) |
| nouveau praticien |  |  | 1 |  | 3 |  |  | 3 sur 4 (75 %) |
| départ |  |  |  |  |  | 7 |  | 7 sur 7 (100 %) |
| aucun changement | 7 | 1 |  |  | 1 | 3 | 7 | 7 sur 19 (37 %) |

Hypothèses confirmées par un humain : 2 sur 2 (100 %).

### Hypothèses de l'outil (indicatif, pas une vérité)

| Classement | Paires justes | Lignes justes | **Erreurs affirmées** (paires) | Erreurs affirmées (lignes) | Paires « à vérifier » |
| --- | --- | --- | --- | --- | --- |
| depart (14/12/2026) | 29 sur 37 (78 %) | 31 sur 42 (74 %) | 7 | 9 | 3 |
| v2 (15/12/2026) | 33 sur 37 (89 %) | 36 sur 42 (86 %) | 2 | 2 | 6 |
| code actuel | 33 sur 37 (89 %) | 36 sur 42 (86 %) | 2 | 2 | 10 |

Matrice de confusion, classement « code actuel », en paires (lignes : attendu ; colonnes : obtenu).

| Attendu | déménagement | installation | reprise | départ | aucun changement | Justes |
| --- | --- | --- | --- | --- | --- | --- |
| déménagement | 18 |  |  |  |  | 18 sur 18 (100 %) |
| installation |  | 3 |  |  |  | 3 sur 3 (100 %) |
| reprise |  |  | 3 |  |  | 3 sur 3 (100 %) |
| départ |  |  |  | 5 |  | 5 sur 5 (100 %) |
| aucun changement | 4 |  |  |  | 4 | 4 sur 8 (50 %) |
