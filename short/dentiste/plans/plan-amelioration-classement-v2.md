# Plan : améliorer le classement des mouvements (amélioration v2)

Rédigé le 14/12/2026. **Décisions D1 à D5 prises par l'auteur le 14/12/2026, comme proposé en section 6. C1 : outil fait, verdicts à la main en attente.** Source : `docs/simulation-labo/personas/amelioration-v2.md`, appelée ci-dessous **la spec**. Ce document tient lieu du rapport demandé à son étape 0.

Mesures faites en lecture seule sur la version d'historique du 14/12/2026 (23 extractions, du 19/11 au 14/12/2026), France entière. Comptages seulement, aucun nom de praticien. « Lignes à faire » : installation, reprise, nouveau lieu, équipe, départ, soit **193 lignes**. Les verdicts « correction » sont des **hypothèses** tirées des adresses, pas des vérifications.

## 1. En bref

- **La spec a raison sur le fond** : environ 10 des 68 déménagements « probables » ressemblent à de simples corrections d'adresse. Cela se corrige avec quelques règles, sans outil nouveau.
- **Elle ne vise pas le plus gros défaut.** Pour prospecter, le manque principal est le téléphone : 47 lignes sur 193 ont un numéro (nouveau ou ancien cabinet). L'annuaire santé Ameli, déjà archivé, porterait ce nombre à **96**.
- **Une erreur affirmée lui échappe** : « devient salarié », affiché « sûr », est faux dans les **11 cas sur 11** mesurés. Le praticien était déjà salarié à cet endroit ; il a seulement fermé son cabinet.
- **Ameli est le meilleur second avis**, pas la BAN ni le téléphone. Il confirme des déménagements, en date d'autres d'avant notre historique, et confirme 41 des 160 arrivées aujourd'hui masquées.
- **Pas de LLM.** Il resterait 4 paires d'adresses ambiguës en 25 jours pour toute la France, et un modèle n'a aucune information de plus que les règles pour les trancher.

Ordre proposé : jeu de référence, règles d'adresse et texte des départs, recoupement Ameli, puis BAN réduite. Environ **6,5 à 9,5 jours** (hypothèse), hors vérifications à la main.

## 2. État des lieux (étape 0 de la spec)

| Brique demandée | Existe ? | Où |
| --- | --- | --- |
| Classement des événements | oui | `historique._CATEGORIE` et `_SOUS_TYPE` (bruts) ; `mouvements._rassembler` (une ligne par praticien) |
| `fiabilite` | oui | `categories.fiabilite`, précisée par `mouvements._fiabilite` |
| Normalisation d'adresse | oui, en **quatre versions** | `diff.NUMERO`, `historique._adresse_canonique`, `mouvements._rue`, `enrich/siret.split_address` (la seule qui développe les abréviations) |
| Tolérance aux fautes de frappe | oui | `siret.address_match` (`difflib`, seuil 0,6), non utilisée pour les déménagements. `rapidfuzz` inutile |
| « Adresse voisine » | oui | `mouvements._adresse_voisine` : même voie, même code postal, écart de 2 numéros au plus |
| Géocodage | non | centres de communes seulement (`geo.py`) |
| Recoupement Ameli | partiel | sert à trouver la commune (`Communes.resoudre`) ; pas à confirmer un mouvement |
| Comparaison des téléphones | non | |
| Source Sirene sur les mouvements | non | reste une piste, comme le dit la spec |
| Cas vérifiés | partiel | 30 arrivées relues le 04/12/2026, dont **14 tranchées** et 16 incertaines ; 45 paires d'adresses relues à partir de résumés IA, pas d'une source primaire |
| Tests | oui | `uv run pytest` : 193 réussis le 14/12/2026 |

Lancement de l'export : `uv run prospection historique-export --commune 31555 --rayon 40`, ou la page Historique. Il lit toutes les extractions acceptées depuis le 19/11/2026. La spec citée dans le document existe, mais dans le sous-dossier `personas/` ; elle est déjà réalisée (`plan-export-historique-labo.md`, lots 1 à 3).

## 3. Ce que disent les mesures

### 3.1 Les 80 déménagements

| Comparaison des deux adresses | Lignes | Paires | Classement proposé |
| --- | --- | --- | --- |
| Même numéro et même voie, à l'orthographe ou au bâtiment près | 5 | 4 | correction |
| Lieu-dit complété, sans numéro | 2 | 2 | correction |
| Même numéro et même voie, seul le code postal change | 4 | 2 | correction, si la commune est confirmée |
| Même numéro, type de voie différent | 1 | 1 | correction, si la BAN la confirme |
| Numéro ajouté à la même voie | 2 | 2 | correction |
| Indice ajouté (« 11 » → « 11 bis ») | 2 | 2 | à vérifier |
| Même voie, écart de 1 à 10 numéros | 9 | 2 | à vérifier |
| Même voie, écart plus grand | 9 | 6 | déménagement, probable |
| Autre voie ou autre commune | 46 | 33 | déménagement, probable |

Donc 14 lignes sortiraient de « À faire » (10 « probables », 4 déjà « à vérifier »). Les 7 cas de la spec se retrouvent tous dans ce tableau avec le classement qu'elle attend.

### 3.2 Les signaux de recoupement

| Signal | Mesure | Conclusion |
| --- | --- | --- |
| Même téléphone avant et après | les deux numéros connus sur **2 lignes sur 80** (égaux les 2 fois) | gratuit, mais presque toujours muet |
| Ameli, 55 lignes de vrai déménagement | nouvelle adresse seule au 14/12 : **28** ; ancienne seule : 17 ; les deux : 1 ; introuvable : 9 | confirme la moitié des lignes ; « ancienne seule » peut être un simple retard d'Ameli |
| Ameli, 11 lignes ambiguës | **7 (un seul cabinet) étaient déjà à la nouvelle adresse le 09/11** ; 2 confirmées depuis ; 2 (indice ajouté) ont changé dans Ameli aussi, entre le 09/11 et le 14/12 | utile, à condition de comparer l'adresse **avec son indice** (`address_match` l'ignore) |
| BAN (fichiers départementaux) | confirme le code postal de deux paires et le type de voie d'une troisième | utile dans peu de cas |

### 3.3 Ce que la spec ne voit pas

1. **Fraîcheur.** 13 des 66 lignes de déménagement restantes (vrais ou ambigus) étaient déjà à la nouvelle adresse, et plus à l'ancienne, dans Ameli le 09/11. Pour le labo, ce n'est pas une nouvelle. La date affichée est celle du RPPS.
2. **Téléphones.**

   | Zone, 40 km | Lignes à faire | Avec numéro du cabinet | Avec numéro, ancien cabinet compris |
   | --- | --- | --- | --- |
   | Toulouse | 9 | 0 | 1 |
   | Argentan | 5 | 0 | 3 |
   | Marseille | 15 | 1 | 1 |
   | Besançon | 3 | 0 | 0 |

   France : 47 sur 193 aujourd'hui, 96 avec Ameli.
3. **Départs.** Outre « devient salarié », 9 des 21 praticiens partis « sans successeur » sont encore à la même adresse dans Ameli le 14/12. Retard d'Ameli ou faux départ : à vérifier, car ces lignes sont en tête du fichier.
4. **Volume.** 160 arrivées sont masquées faute de preuve. Ameli en confirme **41** (absentes de l'adresse le 09/11, présentes le 14/12), soit 21 % de lignes utiles en plus. 8 autres y étaient déjà : à écarter.

Limite commune : Ameli n'a pas de numéro RPPS. Le rapprochement se fait par prénom, nom et adresse ; c'est un indice, sensible aux homonymes.

## 4. Où la spec est à corriger

1. **« Ignorer le type de voie » est dangereux.** Dans une commune du jeu, la BAN connaît un 14 rue **et** un 14 place du même nom. Un type différent ne vaut correction que si la BAN ne connaît qu'une des deux adresses.
2. **« Seul le code postal change » ne suffit pas.** Une route peut traverser deux communes avec les mêmes numéros. Il faut la même commune, ou le même identifiant BAN.
3. **Trois cas manquent à la table** : numéro ajouté, bâtiment ajouté, lieu-dit complété (7 lignes).
4. **« Proche » n'est pas défini.** Le seuil actuel est 2 ; un écart de 3 concerne un cabinet de 7 praticiens. Proposition : 10, à régler sur le jeu de référence.
5. **Compter des lignes trompe.** 80 lignes ne font que 54 paires d'adresses. Les taux se calculent par **paire**, avec le nombre de lignes à côté.
6. **« Sûr » change de sens.** Aujourd'hui : « lu tel quel dans le RPPS ». Spec : « deux sources concordent ». Voir la décision D2. La BAN ne compte pas comme source : elle dit qu'une adresse existe, pas que le praticien y est.
7. **Zéro erreur sur 7 cas ne prouve rien.** Même sur 50 cas sans erreur, le taux réel peut encore atteindre environ 6 % (règle de trois).
8. **Le jeu de référence contient des noms.** Le dépôt ne garde que des comptages : les lignes nominatives vont dans `data/eval/` (ignoré par git), pas dans `eval/`.
9. **`id_mouvement` peut changer** quand une ligne passe en administratif : le code crée alors une ligne de cabinet, sans praticien. À corriger avant de mesurer, sinon l'avant / après ne se compare pas.
10. **Le rôle du LLM se contredit** : il peut répondre « correction », mais n'a pas le droit de changer le type. De plus, les adresses indiquées sont des services distants (`services.demsforall.com`, OpenAI), pas un modèle local, et aucune image n'est à lire ici.

## 5. Étapes

### C1 — Jeu de référence et point de départ (1 à 1,5 jour, plus la relecture)

1. `src/prospection/evaluation.py` et commande `prospection evaluer-mouvements` : plus cohérent avec le projet qu'un script isolé. Lignes nominatives dans `data/eval/`, résultats dans `plans/mesure-mouvements.md` (comptages).
2. Colonnes de la spec, plus `id_paire`, `structure`, `jour`. `verifie_par` vaut `hypothese` ou `humain` ; **seul l'auteur écrit `humain`**.
3. Liste à vérifier en **XLSX pré-rempli** (listes déroulantes, liens de recherche) avec un guide HTML. 60 paires environ : les 21 paires de correction ou de même voie, 15 vrais déménagements, 10 départs, 15 installations ou reprises, dans trois types de zone.
4. Mesures : lignes justes par type, matrice de confusion, « à vérifier », **erreurs affirmées** ; `humain` et `hypothese` séparés.
5. Stabiliser `id_mouvement`, puis figer le point de départ.

Fin de l'étape : point de départ publié avant toute modification des règles.

**Fait le 14/12/2026, sauf la relecture** : `evaluation.py`, commande `evaluer-mouvements`, jeu de **72 paires** (87 lignes), classement de départ figé (`data/eval/predictions/depart.json`), note `mesure-mouvements.md`. Écarts avec le texte ci-dessus :

- 72 paires au lieu de 60 : toutes les paires douteuses et toutes celles d'Argentan et de Toulouse y sont d'office ;
- pas de colonne `verifie_par` : une ligne est « humaine » si `verdict` est rempli, et l'outil n'y écrit jamais ;
- les verdicts jugent aussi le classement figé : ils peuvent arriver après le début de C2 ;
- `id_mouvement` n'est pas modifié : un mouvement disparu ou passé en administratif compte comme « aucun changement » ;
- les 15 arrivées à relire sont laissées à C3.

D'après les hypothèses seules (33 paires, **pas une vérité**) : 7 erreurs affirmées, soit 9 lignes.

### C2 — Règles d'adresse et texte des départs (1,5 à 2 jours)

1. `adresses.py` : une seule décomposition (numéro, indice, type, nom de voie, complément), reprise de `split_address`. Les autres usages (`diff`, `siret`) **ne changent pas** : la règle de `diff` n'a donné aucune voie discordante sur 57 successions.
2. `comparer(avant, après)` → décision et nom de règle, d'après la table 3.1. Colonne technique `regle_classement` en fin de « Détail ».
3. Appliquée dans `mouvements.py`. À la lecture de `historique.evenements()` aussi, si D3 est acceptée.
4. Départs : distinguer « déjà salarié là » de « nouveau poste » dans `Devenir`. Texte : « ferme son cabinet ; reste salarié à … ».
5. Tests avec des praticiens fictifs : la forme des 7 cas, la rue et la place homonymes, la route qui traverse deux communes.

Résultat attendu : 11 lignes retirées et 11 textes de départ corrigés. Les 3 autres corrections attendent la BAN (C5).

**Fait le 15/12/2026** : `adresses.py` (`decomposer`, `comparer`, `REGLES`), appliqué dans `mouvements.py` à tout déménagement et dans `historique.evenements()` (table temporaire `adresse_corrigee`, D3) ; colonne `regle_classement` (API, fin de « Détail ») ; `Devenir.salarie_deja`. 216 tests réussis. Écarts avec le texte ci-dessus, tirés des **20 premiers verdicts** de l'auteur (15 tranchés) :

- même rue, autre numéro : « à vérifier » **quel que soit l'écart**, plus de seuil. Les verdicts contredisent la table 3.1 : des écarts de 2, 3, 19, 94 et 95 n'étaient pas des déménagements (renumérotation, agrandissement), un écart de 30 en était un ;
- indice ajouté (« 11 » → « 11 bis ») : correction, pas « à vérifier » (2 verdicts sur 2) ;
- code postal différent : toujours « à vérifier » ; la confirmation par la commune attend la BAN (C5) ;
- aucun seuil de distance.

Mesure (`plans/mesure-mouvements.md`) :

| | Paires justes (verdicts humains) | Erreurs affirmées, lignes | Erreurs affirmées, paires |
| --- | --- | --- | --- |
| départ (14/12) | 4 sur 15 | 12 | 5 |
| après C2 | 8 sur 15 | 0 | 0 |

**Attention : les règles ont été réglées sur ces mêmes paires.** Ce résultat n'est pas une mesure indépendante ; il faut des verdicts sur d'autres paires (départs, reprises, et les lignes 22 à 72) pour la juger. France : 9 lignes de déménagement retirées (5 « probables », 4 « à vérifier »), 19 passent de « probable » à « à vérifier » ; 14 textes de départ disent désormais « reste salarié ». Les 7 paires « même rue, autre numéro » jugées sans changement restent dans « À faire » : seul un second avis (Ameli, C3) peut les trancher.

### C3 — Ameli comme second avis (2 à 3 jours)

1. `recoupement.py` : pour chaque mouvement, présence du praticien à l'ancienne et à la nouvelle adresse, dans le premier fichier Ameli et dans le dernier. Réutilise `enrich/ameli.py` ; homonymes au même code postal : aucun avis.
2. Effets :

   | Constat Ameli | Effet |
   | --- | --- |
   | Nouvelle adresse seule, absente du premier fichier | « confirmé par une seconde source » |
   | Déjà à la nouvelle adresse dans le premier fichier | mention « en place avant le [date] », priorité abaissée |
   | Ancienne adresse seule | pas de confirmation ; « à vérifier » si cela dure plus de 2 fichiers (hypothèse) |
   | Départ, mais toujours à l'adresse | « à vérifier » |
   | Arrivée absente puis présente | sort du masquage, « probable » |

3. **À établir d'abord : Ameli est-il indépendant du RPPS ?** Plusieurs adresses ont changé dans les deux pendant la même période. Si l'un alimente l'autre, leur accord confirme une déclaration, pas un fait : la colonne dirait « aussi dans Ameli », pas « confirmé ».
4. Interrupteur unique, comme `COMMUNE_AMELI`, tant que l'avocat n'a pas répondu.
5. Relire à la main 15 des 41 arrivées confirmées avant de les afficher.

Cette étape remplace le recalcul K0.3 prévu après le 19/12/2026.

**Indépendance mesurée le 15/12/2026** (script d'exploration, pas encore dans le code ; praticiens au nom unique dans le RPPS, adresses comparées par `adresses.comparer` ; RPPS du 19/11 au 14/12, Ameli les 09/11, 30/11, 07/12 et 14/12) :

- **Source officielle** : « Les données proviennent du système d'information de la CNAM, lui-même alimenté par des informations en provenance du répertoire RPPS, du répertoire FINESS et des ARS » ([descriptif du fichier PS](https://static.data.gouv.fr/resources/annuaire-sante-ameli/20251222-112026/annuaire-sante-ameli-descriptif-du-fichier-professionnels-de-sante-ps-.pdf)). Ameli n'est donc **pas** indépendant du RPPS en principe.
- **Mais Ameli devance souvent le RPPS public** : sur 570 adresses apparues dans le RPPS pendant la période, 137 étaient déjà dans Ameli le 09/11, dont 33 publiées par le RPPS le 04/12 et 15 seulement les 11 et 12/12 (plus d'un mois d'avance) ; 193 sont arrivées dans Ameli ensuite ; 240 n'y sont pas au 14/12. Dans l'autre sens, sur 644 adresses apparues dans Ameli, 399 étaient déjà dans le RPPS le 19/11, 196 y sont arrivées ensuite et 49 n'y sont pas au 14/12.
- **Écriture** : même lieu le 14/12 pour 37 464 couples praticien-adresse, écrits pareil dans 80 % des cas ; les autres sont réécrits (indice collé « 11B » : 3 035, ponctuation ou accents : 1 800, abréviations, articles retirés ou noms tronqués : 2 510). Ameli normalise les adresses. Cela ne dit pas s'il a une autre source.
- **Ce qu'on ne peut pas trancher** : Ameli reçoit-il aussi les déclarations faites à la CPAM, ou le RPPS interne avant sa publication ? **Hypothèse** : un autre canal existe, sinon Ameli ne pourrait pas avoir un mois d'avance.

Conséquences pour C3 :

1. Un accord Ameli–RPPS **après** le changement du RPPS peut être une copie : la colonne dira « aussi dans Ameli », jamais « confirmé ».
2. Ameli **déjà** à la nouvelle adresse avant le changement du RPPS reste un signal utile, que les sources soient indépendantes ou non : le changement est ancien. Les 2 paires de la référence dans ce cas sont jugées « aucun changement ».
3. Les arrivées « confirmées » par Ameli ne le sont que si Ameli les a eues **avant** le RPPS. Sur 160 arrivées masquées : **8** dans Ameli avant leur date RPPS, 34 après (ou la même semaine), 9 déjà là le 09/11, 109 absentes le 14/12. Celles qu'Ameli a eues après ne prouvent rien et restent masquées. Le gain attendu passe de 41 lignes à 8 : relire ces 8, puis les 34 autres pour voir si elles valent quand même quelque chose.

**Fait le 15/12/2026 (sauf la relecture)** : `recoupement.py`, commande `mesure-ameli [--arrivees]` (note `plans/mesure-ameli.md`, comptages seulement), avis en version interne seulement (D1). Écarts avec le texte ci-dessus :

- pas de « confirmé par une seconde source » : Ameli n'est pas indépendant. Colonne `ameli` (interne) au lieu de « confirmé par » (D2 à revoir avec ce constat) ;
- aucun avis pour une reprise ou un passage au statut de titulaire : le praticien exerçait souvent déjà à l'adresse ;
- effets : « avant le registre » → priorité 3, fiabilité inchangée ; « encore à cette adresse » (départ) → « à vérifier » ; « ancienne adresse seule » → « à vérifier » au-delà de 2 fichiers (hypothèse) ; jamais de fiabilité relevée.

Avis donnés (France, 15/12/2026) : déménagements 13 avant le registre, 23 aussi dans Ameli, 17 ancienne adresse seule, 18 sans avis ; départs 18 encore à l'adresse sur 34 ; arrivées masquées 17 avant le registre (dont 9 dès le premier fichier), 33 après. Les verdicts humains n'ont encore aucun départ : la mesure de justesse ne change pas. Relecture des arrivées : `data/eval/arrivees-ameli.xlsx`, 15 lignes (les 8 vues dans Ameli avant le registre, 7 tirées parmi les 33 autres) ; aucune arrivée n'est affichée avant.

**Relecture des 15 arrivées (15/12/2026, par l'auteur, au téléphone et par recherche en ligne)** :

| Groupe | Arrivée réelle | Déjà là avant | Pas à cette adresse | Incertain | Vide |
| --- | --- | --- | --- | --- | --- |
| Ameli avant le registre (8) | 1 | 1 | 0 | 4 | 2 |
| Ameli après le registre (7) | 5 | 1 | 0 | 1 | 0 |

Sur les 8 cas tranchés : 6 arrivées réelles, 2 déjà là avant, aucune adresse fausse. L'hypothèse du point 3 (seules les arrivées vues dans Ameli **avant** le registre valent quelque chose) n'est **pas** confirmée : c'est le groupe « après » qui se tranche le mieux et se confirme le plus. Le groupe « avant » est surtout incertain (changements plus anciens ou en cours, praticiens réticents au téléphone). Échantillon trop petit pour un taux.

**Décision de l'auteur (15/12/2026)** : continuer sans attendre l'avocat, pour tester le format avec des labos ; les colonnes livrées seront choisies ensuite. D1 est donc levé : l'avis d'Ameli et la colonne `ameli` sont dans les deux versions (`recoupement.SECOND_AVIS`). D4 : une arrivée qu'Ameli montre à la même adresse, avant ou après le registre, sort du masquage en sous-type `arrivee_ameli` de « Équipe qui s'agrandit » (« Arrivée vue aussi dans Ameli »), toujours « à vérifier ». France : **50** arrivées affichées, 117 restent masquées.

### C4 — Téléphones Ameli dans l'export (0,5 à 1 jour, **avocat avant tout envoi**)

Le code existe pour le fichier client. Le brancher sur les mouvements, avec une colonne `telephone_source`. Version interne tout de suite ; version client seulement après l'avis de l'avocat. C'est l'étape qui rapporte le plus à la prospection.

**Fait le 15/12/2026, sans attendre l'avocat (décision de l'auteur : tester le format, choisir les colonnes ensuite)** : `telephones.py` reprend les numéros de la correction gratuite (même site, FINESS, annuaire santé Ameli, vérification manuelle ; sans réseau, sans l'étape SIRET ; ≈ 16 s, gardé dans `data/cache/telephones-mouvements/` tant que les entrées ne changent pas) pour les structures sans téléphone au RPPS ; colonne `telephone_source` (« RPPS » ou source et date) dans « À faire » (après `telephone`, **colonne visible ajoutée**) et « Détail » ; ligne « Téléphones complétés » dans « Lisez-moi » ; les deux versions. Ajouté le 15/12/2026 : le téléphone de l'ancien cabinet est complété de la même façon quand il est encore au périmètre (jamais pour un déménagement sur place, même identifiant : le numéro complété y est celui de la nouvelle adresse), colonne `telephone_ancien_cabinet_source`. France, lignes de « À faire » avec un ancien cabinet : numéro **42 → 86 sur 166** ; lignes joignables par le cabinet ou par l'ancien cabinet **126 → 150 sur 235** (54 % → 64 %). Même jour : toutes les colonnes sont exportables dans les deux versions (numéro RPPS et opposition compris, jamais par défaut en client ; les lignes opposées restent retirées de la version client).

Mesure (France, 440 lignes, 15/12/2026) : lignes avec un numéro **131 → 286** (30 % → 65 %) ; ajoutés : 149 annuaire santé Ameli, 6 vérification manuelle ; 154 restent sans numéro. Par événement, RPPS → avec les numéros complétés : nouveau lieu 3 → 24 sur 90, installation 5 → 9 sur 26, reprise 3 → 15 sur 18, équipe 12 → 48 sur 68, départ 10 → 11 sur 34, arrivée masquée 16 → 95 sur 117.

### C5 — BAN, réduite au nécessaire (1 à 1,5 jour)

- Seulement pour : code postal changé, type de voie changé, commune inconnue (12 lignes à faire).
- Service vérifié dans la documentation le 14/12/2026 : `https://data.geopf.fr/geocodage`, `POST /search/csv` (champ `data`, 50 Mo au plus), 50 requêtes par seconde et par adresse IP. [Documentation IGN](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/geocodage/), [openapi](https://data.geopf.fr/geocodage/openapi.yaml). Le service lui-même **n'a pas été appelé** : à tester en début d'étape.
- Adresses seules envoyées, résultats en cache dans `data/cache/ban/`. Sans réseau : [fichiers par département](https://adresse.data.gouv.fr/data/ban/adresses/latest/csv), testés ici.
- Distance en mètres donnée comme information, jamais comme critère, comme le demande la spec.

**Fait le 15/12/2026** : `ban.py`, commande `prospection ban` (service de l'IGN appelé ce jour-là : il répond ; code postal respecté ; une adresse au type de voie faux est rattachée à celle qui existe, avec un score plus bas). Adresses seules envoyées, 10 requêtes par seconde, cache `data/cache/ban/geocodage.json` ; **les mouvements ne lisent que le cache**, jamais le réseau. Règles :

- code postal ou type de voie changé (`code_postal_seul`, `type_de_voie_different`, `type_et_numero_differents`) : les deux adresses rattachées au **même point adresse** de la BAN, l'une trouvée telle quelle (score ≥ 0,8, ou même adresse au sens d'`adresses.comparer`), l'autre à un score ≥ 0,3 (hypothèses) → correction, règle `meme_adresse_ban`, pour tous les lecteurs (`historique._corrections` lit désormais tous les déménagements, pas seulement ceux au même code postal) ; deux points différents → rien ne change ;
- commune inconnue : celle du point trouvé (score ≥ 0,6, même code postal), `commune_source` « adresse géocodée (BAN) » ;
- `distance_adresses_m` (fin de « Détail », API) : distance entre les deux adresses trouvées au numéro près ; information seulement.

Mesure (France, 15/12/2026) : 31 adresses envoyées (30 trouvées). Sur les 7 déménagements concernés, **1** devient une correction (type de voie), 6 restent « à vérifier » (4 codes postaux dont une adresse est introuvable ou trouvée à la rue seulement, 2 numéros et types différents à 100 et 132 m). Lignes visibles sans commune : **14 → 2** ; « à vérifier » 224 → 215, « sûr » 126 → 131. Verdicts humains : **9 paires justes sur 15** (8 avant), toujours aucune erreur affirmée. Le worker lance la tâche `ban` après chaque tâche `historique` (`taches.SUITES`) : les nouveaux mouvements sont géocodés sans y penser.

### C6 — Mesure finale (0,5 jour)

Avant / après par type, nombre de lignes joignables, reste ambigu. Puis README (les deux langues), `CLAUDE.md`, `projet.md` (nouvelle version).

**Fait le 15/12/2026** : `prospection evaluer-mouvements --bilan` écrit `plans/bilan-classement-v2.md` (comptages seulement : classes et fiabilité, départ figé face au code actuel sur les mêmes extractions ; lignes joignables ; ce qui reste ambigu ; verdicts de l'auteur) ; classement actuel figé sous `data/eval/predictions/v2.json`. Principaux chiffres : déménagements 80 → 65 ; « à vérifier » parmi les changements 23 → 48 ; 50 arrivées affichées ; lignes de « À faire » joignables 14 % → 45 % ; verdicts 4 → 9 paires justes sur 15, erreurs affirmées 5 → 0 ; 23 lignes de déménagement douteuses (16 du 01 au 14/12). `projet.md` passe en v4.15. Correctif : une arrivée sortie du masquage (`arrivee_ameli`) compte comme arrivée dans l'évaluation, pas comme « nouveau praticien ».

### Après C6 — Sirene comme confirmation (15/12/2026)

**Décision de l'auteur (option A, 15/12/2026)** : Sirene (Insee) ne copie pas le RPPS ; un mouvement « probable » qu'il confirme passe en « sûr ». D2 change donc : « sûr » = lu tel quel dans le registre, **ou confirmé par Sirene**.

`sirene.py` : SIRET du cabinet (RPPS, sinon celui retrouvé par la correction gratuite, `telephones.sirets`, en cache) ; établissement Sirene par l'API Recherche d'entreprises (**SIRET seul envoyé**, 7 requêtes par seconde, cache `data/cache/sirene-mouvements/`, lecture du cache seulement ; commande `prospection sirene`, tâche `sirene` du worker après chaque reconstruction). Avis : établissement **créé** dans l'année avant le registre (ou au plus 31 jours après, **hypothèses**) à la même adresse → confirme une installation, une reprise, un passage au statut de titulaire, un deuxième site ou un déménagement ; **fermé** → confirme un départ ; départ encore **actif** → « à vérifier » ; plus **ancien** → information. Jamais de confirmation à partir de « à vérifier ». Colonnes `sirene` (fin de « Détail ») et `siret` (sur demande).

Mesure (France, 235 lignes de « À faire ») : 126 ont un SIRET (les SIRET retrouvés n'en ajoutent qu'un) ; 790 établissements cherchés, tous trouvés. « Sûr » **44 → 72**, « probable » 93 → 64, « à vérifier » 98 → 99 (un départ encore actif). Confirmés : 16 déménagements, 7 installations à une adresse déjà occupée, 3 à une nouvelle adresse, 2 reprises, 1 passage au statut de titulaire. 9 départs sans successeur sont encore actifs dans Sirene, 3 fermés. Verdicts de l'auteur : inchangés (9 paires justes sur 15, aucune erreur affirmée). À vérifier : 18 déménagements dont l'établissement est ancien (SIRET pas mis à jour, correction d'adresse ou déménagement ancien).

**Second jeu de référence (15/12/2026)** : `evaluer-mouvements --departs` écrit `data/eval/reference-departs-reprises.xlsx` et son guide : les **33** départs et reprises absents du premier jeu (23 départs : 17 sans successeur, 6 « ferme ce cabinet, exerce ailleurs » ; 10 reprises : 8 passages au statut de titulaire, 2 reprises), avec ce que dit le fichier, l'avis de Sirene (21 sans SIRET, 8 encore actifs, 3 créés, 1 fermé), l'avis d'Ameli et un lien vers la fiche entreprise. Hypothèse tirée de Sirene seulement (4 lignes). Les verdicts des deux jeux comptent ensemble (105 paires). En attente des verdicts de l'auteur.

**Verdicts du second jeu (16/12/2026)** : 33 lignes remplies, toutes sourcées, dont 18 « incertain » (7 passages au statut de titulaire invérifiables en ligne, 10 départs sans trace datée). Les 7 vrais départs étaient classés départ. 3 départs « à vérifier » sont faux (praticien toujours là ou ailleurs dans la ville). Sur 8 départs encore actifs dans Sirene : 2 vrais départs, 1 sans changement, 5 incertains (l'avis « actif » ne prouve pas grand-chose). Reprises confirmées par Sirene : 2 confirmées, 1 incertaine, aucune fausse.

**Décisions de l'auteur (16/12/2026)** : (1) un départ lu dans le RPPS seul est au plus « probable », « sûr » seulement si Sirene montre l'établissement fermé (un départ « sûr » était faux : cabinet toujours ouvert) ; (2) pour la mesure, un verdict « déménagement » est juste pour « ferme ce cabinet, exerce ailleurs » (même fait, dit autrement ; décidé avant d'autres vérifications). Mesure sur les deux jeux (29 paires jugées) : code actuel **20 justes (69 %)**, **1 erreur affirmée** (le départ ci-dessus, désormais « probable », qui reste une erreur affirmée), contre 15 et 7 au départ. France, 235 lignes de « À faire » : « sûr » 72 → 67, « probable » 64 → 69 ; un seul départ reste « sûr ».

**Adresses Sirene des déménagements à établissement ancien (16/12/2026)** : sur 18 lignes (7 groupes), Sirene a déjà la nouvelle adresse pour 17, l'ancienne pour 1. Verdicts de l'auteur sur 4 groupes : établissement à la nouvelle adresse depuis 2014 ou 2017 → aucun changement ou correction (9 lignes sur 9) ; créé 13 à 14 mois avant le registre → vrai déménagement (2 sur 2). **Décision de l'auteur** : pour un déménagement douteux (même rue autre numéro, autre type de voie), établissement actif à la nouvelle adresse créé plus de 2 ans avant → correction d'adresse (administratif) ; moins de 18 mois → déménagement « probable » (exception à « jamais à partir de « à vérifier » »). Seuils : **hypothèses**. Effet France : « À faire » 235 → 226 (9 corrections retirées), 2 lignes « à vérifier » → « probable ». Mesure : 22 paires justes sur 29 (76 %), 1 erreur affirmée — **circulaire** : la règle a été tirée de ces verdicts ; à juger sur d'autres cas.

**Troisième jeu, cas neufs (16/12/2026)** : `evaluer-mouvements --neufs` écrit `data/eval/reference-cas-neufs.xlsx` : 23 paires (34 lignes) jamais vues, sur les 64 restantes — les 12 déménagements, 4 installations, 4 nouveaux praticiens, 3 deuxièmes sites (aucun départ neuf) ; ordre tiré au hasard, **sans hypothèse**. Il juge les règles tirées des deux premiers jeux (âge Sirene, « exerce ailleurs », départs « probable »). En attente des verdicts de l'auteur.

**Verdicts du troisième jeu, cas neufs (16/12/2026)** : 23 remplis, tous sourcés, 2 incertains. **Première mesure non circulaire : 13 justes sur 21 (62 %), 8 erreurs affirmées** (contre 22 sur 29 et 1 sur les deux premiers jeux). Par fiabilité affichée : « sûr » confirmé par Sirene 6 sur 7, « sûr » du registre seul 3 sur 5, « probable » 4 sur 9. Erreurs : 2 déménagements qui sont des corrections (même téléphone ; deux numéros d'une même clinique, établissement Sirene de 18 mois, entre les deux seuils), 1 mouvement à l'envers, 2 installations qui sont des deuxièmes sites (ancien cabinet gardé, absent du registre), 1 installation qui est un nouveau praticien, 1 « nouveau praticien » déjà titulaire, 1 deuxième site qui est une correction. Les règles récentes tiennent : groupe « autre rue, établissement de 2021 » laissé tel quel = vrai déménagement ; Sirene à l'ancienne adresse = vrai déménagement. Trois jeux réunis : 35 sur 50, 9 erreurs affirmées (départ : 28, 15). Pistes non décidées : deuxièmes sites manqués (Ameli montre-t-il encore l'ancienne adresse ?), libellé ou guide de « probable ». Aucun départ neuf : la règle des départs « probable » reste à juger.

**Ameli et les deuxièmes sites manqués (16/12/2026)** : signal mesuré = praticien à la nouvelle adresse **et** à une autre dans le dernier fichier Ameli. Sur les verdicts : 1 des 2 deuxièmes sites manqués, 1 des 4 corrections, **aucun des 20 vrais déménagements**, aucune des 2 vraies installations. Il ne distingue pas deuxième site et correction, mais ne touche jamais un vrai déménagement. **Décision de l'auteur** : avis Ameli `aussi_ailleurs` → « à vérifier » (déménagement, installation à une nouvelle adresse ou à une adresse occupée). 7 lignes touchées (4 déménagements, 3 installations) ; « À faire » : « sûr » 67 → 66, « probable » 71 → 65, « à vérifier » 88 → 95. Erreurs affirmées sur les trois jeux : 9 → 7 (paires justes inchangées, 35 sur 50) — en partie circulaire (2 des cas jugés ont servi à décider). **Hypothèse** fragile, à rejuger.

**Justesse mesurée dans l'export (16/12/2026, demande de l'auteur)** : `categories.JUSTESSE_MESUREE` (« sûr » confirmé par Sirene 6 sur 7, « sûr » du registre seul 3 sur 5, « probable » environ une fois sur deux, petit échantillon) figure dans le « Guide » et le « Lisez-moi » de l'export de l'historique ; à mettre à jour après chaque mesure sur des cas neufs.

**LLM : non retenu.** Le critère de la spec est de 5 % de lignes ambiguës. Après C2 et C5, il en reste 11 sur 179 (6 %), mais cela ne fait que **4 paires**, et Ameli renseigne ces 11 lignes : les dates de changement y sont lisibles, ce qu'un LLM ne saurait pas. À rouvrir seulement si C6 montre plus de 20 paires ambiguës par mois (hypothèse).

| Étape | Effet pour le labo | Dépend de |
| --- | --- | --- |
| C1 | aucun, mais rend la suite vérifiable | votre relecture |
| C2 | moins de fausses pistes | C1 |
| C3 | lignes confirmées, plus récentes, plus nombreuses | C1, D1 |
| C4 | deux fois plus de lignes joignables (fait : 30 % → 65 %) | avocat pour la version client (passé outre le 15/12/2026 pour tester le format) |
| C5 | quelques cas de plus, communes manquantes (fait : 1 correction, 12 communes retrouvées) | C2 |
| C6 | bilan (fait : `plans/bilan-classement-v2.md`) | toutes |

## 6. Décisions (prises le 14/12/2026, comme proposé)

| N° | Question | Proposition |
| --- | --- | --- |
| **D1** | Se servir d'Ameli comme second avis avant l'accord de l'avocat ? | Oui en interne ; en version client, désactivé jusqu'à sa réponse. **Levé le 15/12/2026** pour tester le format (les deux versions) |
| **D2** | Sens de « sûr » | Garder les trois valeurs et leur sens ; ajouter une colonne « confirmé par » (Ameli). Cette colonne visible est à valider |
| **D3** | Appliquer les corrections d'adresse à toutes les pages (fichier client, zone active de Recrutement) ? | Oui, comme décidé le 14/12 pour les adresses réécrites |
| **D4** | Afficher les arrivées confirmées par Ameli ? | Oui, après relecture de 15 cas |
| **D5** | Abandonner l'étape LLM ? | Oui |

## 7. Limites

- 25 jours d'historique et 4 fichiers Ameli : les proportions bougeront.
- Aucun verdict « correction » n'a été vérifié sur le terrain. C'est le rôle de C1.
- Un meilleur classement ne crée pas de volume : 9 lignes autour de Toulouse, 5 autour d'Argentan en 25 jours. Seule l'ouverture des arrivées (C3) en ajoute.
- La spec vient d'une relecture et d'une simulation. **Montrer le fichier à de vrais labos reste prioritaire** ; C1, C2 et C4 suffisent pour cela.
