# Fichier de prospection configurable + contenus pour laboratoires de prothèse dentaire — Version v4.16 (17/12/2026)

> **Décision : ADAPTER, pas rejeter. GO sous conditions** (test de la demande d'abord ; GO commercial seulement après ≥ 3 préventes sur 30 conversations. Depuis la v4.4, le backend complet et l'interface sont construits **en local** avant le GO ; mise en ligne, paiement réel et accès clients restent après le GO).
> **Entrée :** ROME J1410 – Prothèses dentaires · RNCP42629 – Prothésiste dentaire numérique (niveau 6).
> **Cette version v4.16** remplace la v4.15 (15/12/2026) : l'export de l'historique devient **lisible sur le terrain** pour un prospecteur de labo, à partir d'un test utilisateur **simulé** (pas d'un labo réel) : **profils d'export** (« Terrain » par défaut en version client, « Complet », profils enregistrés), feuille « À faire » **regroupée par visite et triée par priorité** (Cagnes-sur-Mer, 40 km : 17 → 13 lignes), vocabulaire sans sigles, et **numéros douteux signalés** sans être retirés. La détection et le classement des mouvements ne changent pas (section 0, « Ce qui change par rapport à la v4.15 » ; `plans/plan-export-terrain.md`).
> La v4.15 remplaçait la v4.14 (14/12/2026) : le classement des mouvements est **mesuré et corrigé** (comparaison des adresses, annuaire Ameli comme second avis, Base adresse nationale), et l'export reçoit les **téléphones complétés** : lignes de « À faire » joignables **14 % → 45 %**, aucune erreur affirmée sur les premiers verdicts de l'auteur, mais **62 % de justes et 8 erreurs affirmées sur 21 cas neufs** (point 9) ; **Sirene**, première source indépendante du RPPS, confirme 29 mouvements (« sûr » 44 → 72). Pour tester le format, l'auteur a levé deux réserves en attendant l'avocat (section 0, « Ce qui change par rapport à la v4.14 » ; `plans/plan-amelioration-classement-v2.md`, `plans/bilan-classement-v2.md`). La v4.14 rendait l'historique lisible par un labo (une ligne par praticien et par déplacement, une action par ligne).
> La v4.13 remplaçait la v4.12 (03/12/2026) : les **changements vus dans le RPPS sont classés pour un labo** (6 catégories depuis le 01/12/2026 : installation, reprise, nouveau lieu, équipe, départ, contact) et une **proposition de classification** (décembre 2026) est intégrée par étapes : sous-types, priorités par sous-type, identifiant d'événement, fiabilité, durée de validité, feuille « Changements » ; le fichier livré reste le **périmètre complet**. Premières mesures (13 jours d'archive) : autour d'un labo, **moins d'une installation par mois** dans 40 km pour la moitié des labos ; à confirmer sur un mois (section 0, « Ce qui change par rapport à la v4.12 » ; `plans/plan-classification-prospection.md`).
> La v4.12 remplaçait la v4.11 (29/11/2026) : la **liste des laboratoires à contacter** pour le test de la demande devient un outil local (page « Recrutement ») : labos tirés de Sirene par la convention collective des prothésistes dentaires (**IDCC 0993**) en plus du code 32.50A, importés dans la base locale, filtrés par profil et par rayon autour d'un cabinet nouveau. Côte-d'Or, 29/11/2026 : **17** labos certains (IDCC 0993), dont **6** de 3 à 9 salariés diffusibles (section 0, « Ce qui change par rapport à la v4.11 »).
> La v4.11 remplaçait la v4.10 (26/11/2026) : un **« nouveau cabinet » n'est plus toute structure nouvelle du RPPS**, mais seulement celle où un praticien devient décideur libéral à une adresse où il ne l'était pas. Les rattachements par l'ANS d'une activité existante et les changements administratifs (société créée au même cabinet) sont comptés à part et livrés « existant ». Sur les extractions du 19 au 25/11/2026 : « nouveau cabinet » 45 → **13**, « nouveau praticien » 84 → **5** (section 0, « Ce qui change par rapport à la v4.10 »).
> La v4.10 remplaçait la v4.9 (25/11/2026) : l'ANS **retire parfois la structure d'un cabinet en gardant le praticien inscrit en libéral, sans structure** ; ces structures ne sont plus comptées « disparues » mais « détachées », et restent livrées avec leur adresse de dernière présence. Sur les extractions du 19 au 25/11/2026 : « disparu » 20 → 5 (section 0, « Ce qui change par rapport à la v4.9 »).
> La v4.9 remplaçait la v4.8 (24/11/2026) : l'ANS **change parfois l'identifiant d'un cabinet** sans que rien ne change sur place ; l'historique rattache désormais la nouvelle structure à l'ancienne (« succession ») au lieu de compter une disparition et une apparition. Sur les extractions du 19 au 24/11/2026 : « disparu » 26 → 15, « apparu » 55 → 39 (section 0, « Ce qui change par rapport à la v4.8 »).
> La v4.8 remplaçait la v4.7 (23/11/2026) : la **cadence réelle des extractions RPPS** est mesurée sur data.gouv.fr : 66 jours de publication sur 80 (04/09 → 22/11/2026), jusqu'à 3 jours sans publication, et les fichiers antérieurs ne sont pas conservés (section 0, « Ce qui change par rapport à la v4.7 »).
> La v4.7 remplaçait la v4.6 (23/11/2026) : deux **règles de rapprochement Ameli** en plus (un seul fixe parmi plusieurs numéros ; adresse RPPS vide), téléphone France **77,4 → 78,4 %** des sites ; **liste nationale à compléter** avec propositions pré-remplies, confirmées à la main (section 0, « Ce qui change par rapport à la v4.6 »).
> La v4.6 remplaçait la v4.5 (23/11/2026) : FINESS lu dans le flux quotidien de l'ANS, **standard de l'organisme gestionnaire** des centres de santé livré dans une colonne séparée, **vérification manuelle sourcée** (confiance B) pour les contacts restants et les retours des clients ; ROR vérifié et écarté (section 0, « Ce qui change par rapport à la v4.5 »).
> La v4.5 remplaçait la v4.4 (22/11/2026) : une **nouvelle source de téléphones**, l'annuaire santé Ameli de la CNAM (données ouvertes, Licence Ouverte 2.0), mesurée le 23/11/2026 : en **sites distincts**, le téléphone passe de 13,4 % à 66,5 % en Côte-d'Or, de 17,9 % à 85,7 % dans la Creuse, de 42,3 % à 88,4 % dans le Rhône (section 0, « Ce qui change par rapport à la v4.4 »). Sa réutilisation est **à faire valider par un avocat**.
> La v4.4 remplaçait la v4.3 (22/11/2026) : décision de construire **dès maintenant, en local**, le backend complet et une interface web (Nuxt 4 + Nuxt UI 4) qui remplace le formulaire Tally, sans attendre le GO (section 0, « Ce qui change par rapport à la v4.3 » ; `plans/plan-v5-local.md`).
> La v4.3 remplaçait la v4.2 (22/11/2026) : le **premier contact donne de la valeur avant de demander** (portrait chiffré de la zone du prospect, sans donnée personnelle ; extrait de 20 lignes sur réponse seulement ; conversation ensuite) et la liste des laboratoires à contacter est tirée du répertoire Sirene (section 0, « Ce qui change par rapport à la v4.2 »).
> La v4.2 remplaçait la v4.1 (22/11/2026) : elle intégrait les **mesures de la Phase A** (correction gratuite des contacts mesurée étape par étape en **sites distincts** sur la Côte-d'Or, la Creuse et le Rhône, nombre réel de sites, premier différentiel) et le **recadrage** qu'elles déclenchaient (section 0, « Ce qui change par rapport à la v4.1 »).
> La v4.1 remplaçait la v4 (22/11/2026) : elle intégrait la **mesure réelle des contacts du RPPS**, un **plan de correction de la qualité des données avec des sources gratuites** et les constats sur easyfichiers (section 0, « Ce qui change par rapport à la v4 »). Le reste vient de la v4, qui remplaçait la v3 (21/11/2026) et ajoutait : le **configurateur** (zone, période, filtres, modes), la **livraison du périmètre complet** avec colonnes indicatrices, la **cadence quotidienne** du traitement, les **garde-fous de robustesse**, l'**architecture backend** (noyau complet, fonctions exposées selon la formule, documentation générée) et une **réduction du périmètre du premier lancement**.
> Les éléments marqués **hypothèse** n'ont pas de source. Les points non vérifiés sont listés en section 7.

---

## 0. Résumé exécutif

| Élément | Décision v4.2 |
|---|---|
| Verdict | **ADAPTER** ; **GO sous conditions** : préventes d'abord |
| Rôle de l'auteur | **Curation de données et de contenus.** Ni qualification de leads, ni appels, ni envois au nom du labo |
| Ce qui est vendu | Un **fichier de cabinets dentaires configurable** : le client choisit sa **zone** (département(s), région, rayon autour de son labo ; national sur licence) et sa **période** (« apparu dans nos données entre deux dates »), et le mode : **achat ponctuel**, **abonnement** ou **alerte**. Livraison par défaut : **tout le périmètre**, avec colonnes indicatrices (nouveau, groupe, a un téléphone…). **Contacts fournis quand ils existent**, avec leur source et un tableau de remplissage par zone. Contenus d'accompagnement en plus |
| Fraîcheur | Traitement **quotidien** (l'ANS publie les extractions environ 5 jours sur 6, mesuré en v4.8), alertes le jour du traitement, promesse prudente : **jusqu'à 24–48 h après la publication de l'ANS** (hypothèse) |
| Qualité des contacts (**mesurée les 22 et 23/11/2026**) | En **sites distincts**, après correction gratuite (RPPS, propagation, Sirene, FINESS) : téléphone **13,4 %** (Côte-d'Or), **17,9 %** (Creuse), **42,3 %** (Rhône) ; e-mail 3,5–7,1 % ; SIRET **89 % / 68 % / 92 %**. **Avec l'annuaire santé Ameli (v4.5)** : téléphone **66,5 % / 85,7 % / 88,4 %**, France 78,4 % des sites depuis la v4.7 (77,4 % en v4.5 ; réutilisation **à faire valider par un avocat**). France, RPPS seul : téléphone 19,8 %, e-mail 4,9 % des sites (section 3.4). En lignes d'activité : téléphone 31 %, e-mail 4,4 %, SIRET 62 % |
| Clients visés | 6 segments (section 3.2) ; gérants de labos et indépendants d'abord |
| Prix à tester (**hypothèses**) | Fichier par département : **39 / 59 / 79 € HT** selon le nombre de **sites distincts** (à revoir après le recadrage, **non tranché**, section 3.8) · option rayon : 59–89 € · abonnement ou alerte par zone : **19–29 €/mois** · licence multi-clients : sur devis (100–200 €/mois) · extrait gratuit de 20 lignes |
| Principe de prix | Le prix dépend de la **taille du périmètre** et du mode, **pas des filtres** (hypothèse) |
| Backend | **Noyau complet, fonctions limitées** : moteur de segments, archivage, différentiel, géographie, prix, journal de livraison, opposition. Les droits de chaque formule décident de ce qui est exposé |
| Objectif de revenu | **500 €/mois** : ≈ 11 ventes ponctuelles de 49 €, ou 5–6 ventes par mois avec abonnés cumulés après 12 mois. **Non atteint dans le scénario prudent** (section 5) |
| Conditions d'arrêt | < 1 nouvel installé indépendant par mois et par département hors métropoles (au sens « nouveau cabinet » de la v4.11) · 0 prévente sur 30 conversations. Téléphone < 40 % des sites après correction (seuil **hypothétique**) = **recadrage**, pas arrêt (section 6) : **déclenché** en Côte-d'Or et en Creuse sans Ameli ; avec Ameli, les 3 départements mesurés sont au-dessus du seuil. Maintien ou levée du recadrage : **non tranché** (v4.5) |

### Ce qui change par rapport à la v4.15

Source : une proposition d'amélioration issue d'un **test utilisateur simulé** (personas de prospecteurs de labo, `docs/simulation-labo/personas/amelioration-v3.md`), pas d'un retour de labo réel ; son utilité reste à confirmer avec de vrais labos (section 7). Aucun changement de la détection ni du classement des mouvements.

1. **Profils d'export** (décisions D1 à D6 de l'auteur, 17/12/2026) : un profil choisit les colonnes, leur ordre et leur libellé dans « À faire » et « Détail ». « **Terrain** » (version client par défaut) garde 14 colonnes visibles dans « À faire » (commune, distance, événement court, praticien, colonnes de suivi, téléphones et source du numéro, que faire, fiabilité, date), plus l'identifiant du mouvement masqué ; « **Complet** » (version interne par défaut) garde toutes les colonnes, sous leur nom technique. Les profils de l'auteur sont enregistrés dans la base locale. Les colonnes de suivi, la fiabilité et l'identifiant du mouvement ne peuvent pas être retirés ; le Lisez-moi reste toujours livré. Les textes du Guide et du Lisez-moi ne citent que les colonnes livrées, sous leur libellé affiché. Mêmes profils dans le Configurateur pour le fichier client (D1) : « Terrain » par défaut, avec les colonnes de suivi « Votre client ? », « Contacté le », « Résultat » (décision D8 de l'auteur, 17/12/2026), « Complet » = l'ancien fichier standard ; « Essentielles » disparaît de l'interface. La spécification de segment (v4) garde la liste résolue des colonnes et des options, pour qu'une commande livrée reste reproductible. Le contrôle des numéros (point 4) s'applique aussi au fichier client (colonne « Info téléphone » ; Dijon, 30 km : 169 lignes, 98 avec un numéro, 3 signalés). Dans « Terrain », les lignes sont triées par priorité et les téléphones écrits au format national (« 03 80 53 19 49 ») ; « Complet » et les spécifications antérieures gardent le format international E.164 de la section 3.4.
2. **« À faire » lisible sur le terrain** (profil Terrain) : une ligne par visite quand plusieurs praticiens d'un même événement vont à la même adresse (praticiens listés, action au pluriel, identifiants gardés ; « Détail » garde une ligne par praticien) ; tri par **priorité, puis distance, puis date** ; événement résumé en une phrase sans nom de 150 caractères au plus ; vocabulaire sans sigles (registre public des professionnels de santé, répertoire officiel des entreprises, annuaire santé de l'Assurance maladie). Export réel Cagnes-sur-Mer, 40 km (17/12/2026) : **17 → 13 lignes**, la priorité 1 en tête. Le départ d'un cabinet de plusieurs praticiens (18/12/2026) groupe leurs devenirs (exercent ailleurs, restent salariés, lieu d'exercice non indiqué…, la ville et la distance seulement) au lieu de les écrire à la suite ; « Détail » donne une ligne par praticien, avec l'adresse, sous le même identifiant (centre Vauban, Nice : 12 praticiens).
3. **Numéro de l'ancien cabinet utile seulement** (tous profils) : dans « À faire », il n'apparaît que si le cabinet n'a pas de numéro et que l'ancien cabinet est toujours inscrit au registre, et l'action dit à quoi il sert (« appeler son ancien cabinet … pour avoir ses nouvelles coordonnées », ou « son cabinet principal » pour un deuxième site). Le numéro d'un centre sorti du registre n'est plus proposé. Hors du rayon, l'action ne propose plus de « suivre » le praticien : « il part exercer hors de votre zone ».
4. **Contrôle des numéros** : un numéro douteux est **signalé, jamais retiré ni corrigé**, et la fiabilité du mouvement ne change pas : format invalide ; indicatif fixe d'une autre région (comparé aux départements où ce préfixe est utilisé par les cabinets dentaires du registre et de l'annuaire Ameli ; seuils de 30 numéros, 10 % et départements voisins à 100 km : **hypothèses** ; la table officielle de l'ARCEP n'a pas été vérifiée) ; numéro partagé avec des cabinets d'autres adresses ; portable ; autre numéro donné par Ameli. France, 241 lignes de « À faire » dont 112 avec un numéro (17/12/2026) : **6 portables, 5 numéros partagés, 2 indicatifs d'une autre région** (dont le centre de santé Vauban, à Nice, joint par un 04 42 des Bouches-du-Rhône) ; aucun désaccord avec Ameli. Aucun contrôle automatique ne dit si le numéro répond.
5. **Numéro RPPS dans « Complet » en version client** (décision D7 de l'auteur, 17/12/2026, pour tester le format) : « Complet » a désormais les mêmes colonnes dans les deux versions, numéro RPPS et colonne d'opposition compris ; le profil Terrain n'a jamais le numéro RPPS, et la version client retire toujours les personnes opposées. Comme la levée du 15/12/2026 (v4.15, point 7), cela **contredit** la décision D6 de la v4.13 : **non résolu**, à trancher avec l'avocat **avant tout envoi à un labo** (section 3.14).

Le reste de la v4.15 est conservé.

### Ce qui change par rapport à la v4.14

1. **Un jeu de référence vérifié à la main** (`data/eval/reference-mouvements.xlsx`, rempli par l'auteur seul) et un classement de départ figé le 14/12/2026 mesurent chaque changement. Sur 15 paires tranchées : **4 justes et 5 erreurs affirmées au départ, 9 justes et aucune erreur affirmée** après les étapes C2 à C5. Les règles d'adresse ont été réglées sur une partie de ces paires : ce n'est **pas une mesure indépendante** ; il faut des verdicts sur d'autres paires (départs, reprises).
2. **Comparaison des adresses** (numéro, indice, type de voie, nom de voie) : un numéro ou un indice ajouté est une correction d'écriture, pas un déménagement ; même rue et autre numéro, autre code postal ou autre type de voie restent « à vérifier ». Déménagements en France (mêmes extractions) : **80 → 65**. Un titulaire déjà salarié ailleurs « ferme son cabinet ; reste salarié », il ne « devient » plus salarié.
3. **Annuaire santé Ameli : pas une source indépendante.** Le descriptif de la CNAM dit que son système est « alimenté par des informations en provenance du répertoire RPPS » ; Ameli a pourtant souvent une adresse **avant** le RPPS public (176 des 568 adresses apparues au RPPS du 19/11 au 14/12/2026). Il ne « confirme » donc jamais : il abaisse une priorité (changement peut-être ancien) ou met « à vérifier » (départ encore listé, ancienne adresse seule). Relecture de 15 arrivées masquées : 6 réelles, 2 déjà là, aucune adresse fausse sur 8 cas tranchés ; **50 arrivées** qu'Ameli montre à la même adresse sortent du masquage, toujours « à vérifier », 110 restent masquées.
4. **Téléphones complétés dans l'export** : les numéros de la correction gratuite (surtout Ameli) pour les cabinets sans téléphone au RPPS, avec une colonne `telephone_source`. Lignes de « À faire » joignables : **33 → 106 sur 235** (14 % → 45 %) ; reprises 83 %, arrivées affichées 72 %, déménagements 32 %, deuxièmes sites 0 %.
5. **Base adresse nationale, réduite** : seules des adresses sont envoyées au service de géocodage de l'IGN. Même point adresse pour les deux adresses d'un déménagement → correction (1 cas en France) ; commune retrouvée pour 12 des 14 lignes qui n'en avaient pas ; distance entre les deux adresses donnée comme information, jamais comme critère.
6. **Fiabilité plus prudente** : parmi les changements (hors arrivées), « à vérifier » passe de **23 à 48**, « sûr » de 50 à 43. Il reste 98 lignes « à vérifier » sur 235 dans « À faire » (50 arrivées, 23 adresses douteuses, 20 avis Ameli, 5 départs sans lieu connu). **LLM non retenu** : moins de 20 déménagements douteux par mois (16 lignes du 01 au 14/12/2026 ; **hypothèse** de seuil du plan).
7. **Décisions de l'auteur du 15/12/2026, pour tester le format en attendant l'avocat** : l'avis d'Ameli et ses téléphones vont aussi dans la version client ; **toutes les colonnes peuvent être choisies dans les deux versions**, numéro RPPS compris (jamais par défaut en version client). Cela **contredit** la décision D6 de la v4.13 (« numéro RPPS non livré avant avis ») et la réserve de la v4.5 sur la revente des téléphones Ameli : **non résolu**, à trancher avec l'avocat **avant tout envoi à un labo** (section 3.14). Les personnes opposées restent retirées de la version client.

8. **Sirene comme confirmation (décision de l'auteur, 15/12/2026, option A).** Le répertoire Sirene de l'Insee ne copie pas le RPPS : c'est la première source indépendante. Un établissement créé dans l'année avant le registre, à la même adresse, confirme une installation, une reprise, un deuxième site ou un déménagement ; un établissement fermé confirme un départ ; un mouvement « probable » ainsi confirmé passe en **« sûr »**, qui veut désormais dire « lu dans le registre, ou confirmé par Sirene » (cela **remplace** la définition de la v4.14). Un départ dont l'établissement est encore actif passe en « à vérifier ». Seul le SIRET est envoyé à l'API Recherche d'entreprises. France, 235 lignes de « À faire » : 126 ont un SIRET ; « sûr » **44 → 72**, « probable » 93 → 64 ; 9 départs encore actifs dans Sirene, 3 fermés ; verdicts de l'auteur inchangés. Les dates de création de Sirene précèdent souvent le RPPS de plusieurs mois (**hypothèse** à mesurer sur plus de cas). **Précision du 16/12/2026 (décision de l'auteur, après vérification de 33 départs et reprises)** : un départ lu dans le registre seul n'est plus « sûr » mais au plus « probable » (un départ « sûr » vérifié était faux : cabinet toujours ouvert) ; il ne devient « sûr » que si Sirene montre l'établissement fermé. Mesure sur 29 cas jugés : 20 justes, 1 erreur affirmée ; « sûr » 72 → 67 sur 235 lignes de « À faire ». **Même jour (décision de l'auteur)** : un déménagement douteux (même rue, autre numéro ; autre type de voie) dont l'établissement Sirene est à la nouvelle adresse depuis plus de 2 ans devient une correction d'adresse, retirée de « À faire » ; créé moins de 18 mois avant le registre, il redevient un déménagement « probable » (seuils : **hypothèses** tirées de 4 groupes vérifiés). « À faire » 235 → 226 lignes ; 22 cas justes sur 29, mesure circulaire car la règle vient de ces verdicts.
9. **Première mesure indépendante (16/12/2026).** Les mesures précédentes étaient flatteuses : les règles avaient été réglées sur les verdicts qui servaient à les juger. Un troisième jeu de 23 cas jamais vus (12 déménagements, 4 installations, 4 nouveaux praticiens, 3 deuxièmes sites ; ordre tiré au hasard, sans hypothèse de l'outil), vérifié par l'auteur, donne **13 justes sur 21 tranchés (62 %) et 8 erreurs affirmées**. Selon la fiabilité affichée : « sûr » confirmé par Sirene **6 sur 7**, « sûr » lu dans le registre seul 3 sur 5, « probable » **4 sur 9**. Erreurs : 3 déménagements qui n'en sont pas (2 corrections d'adresse, 1 mouvement à l'envers), 2 installations qui sont des deuxièmes sites (le praticien garde son ancien cabinet, le registre ne le montre pas), 1 installation qui est un nouveau praticien rejoignant un cabinet, 1 « nouveau praticien » déjà titulaire, 1 deuxième site qui est une correction. Les trois jeux réunis : 35 justes sur 50, 9 erreurs affirmées (classement de départ : 28 et 15). Cela **contredit** l'« aucune erreur affirmée » du point 1, qui ne valait que pour les paires ayant servi à régler les règles. Conséquence pour un labo : seul le « sûr » confirmé par Sirene est fiable ; un « probable » est faux environ une fois sur deux (échantillon de 21 cas : taux **indicatifs**). Aucun départ neuf n'existait : la règle des départs « probable » reste à juger. **Même jour (décision de l'auteur)** : un déménagement ou une installation dont le praticien figure, dans le dernier fichier Ameli, à la nouvelle adresse **et** à une autre passe en « à vérifier » (« peut-être un deuxième site ou une correction d'adresse ») : aucun des 20 vrais déménagements vérifiés n'a ce signal, les 2 cas qui l'ont n'étaient pas des déménagements (**hypothèse** sur 2 cas). 7 lignes touchées ; erreurs affirmées 9 → 7 sur les trois jeux. Ameli ne fait toujours que baisser la fiabilité.

Le reste de la v4.14 est conservé.

### Ce qui change par rapport à la v4.13

1. **Un mouvement = un praticien, un déplacement, une ligne.** Les événements du RPPS qui décrivent le même déplacement sont réunis (même praticien, à 3 extractions près : **hypothèse**). Les départs sont classés selon la destination : déménagement, hors zone, exerce ailleurs, salarié, n'exerce plus, lieu inconnu. Sur 22 extractions (19/11 → 13/12/2026) : **430** mouvements utiles en France.
2. **Zone du labo** : une commune et un rayon à vol d'oiseau ; une ligne est gardée si l'ancienne **ou** la nouvelle adresse est dans la zone.
3. **Fiabilité à trois valeurs** : sûr (lu tel quel dans le RPPS, pas vérifié sur place), probable, à vérifier. Remplace « certaine / déduite » (v4.13), y compris dans le fichier client.
4. **Adresses réécrites** : « 118 B » → « 118 BIS » n'est plus un déménagement. « Nouveau lieu » passe de **94 à 70** événements en France ; la règle vaut aussi pour le fichier client et la page Recrutement.
5. **Export pour un labo** : feuilles « À faire » (une action par ligne, colonnes de suivi à remplir), « Détail », « Guide », « Lisez-moi ». **Décisions de l'auteur (14/12/2026)** : toute la période envoyée par défaut pendant le test ; une version interne complète et une version client aux colonnes au choix ; les départs en tête ; une ligne par titulaire. Le numéro RPPS reste hors de la version client (décision D6, v4.13).
6. **Volume** : autour d'Argentan (40 km), 5 mouvements en 25 jours, tous liés au même regroupement de cabinets. Cela va dans le sens de la mesure de la v4.13 (moins d'une installation par mois pour la moitié des labos) : un fichier plus lisible ne change pas ce nombre. À montrer à de vrais labos avant d'aller plus loin. Condition d'arrêt : toujours **non tranchée**.

Le reste de la v4.13 est conservé.

### Ce qui change par rapport à la v4.12

1. **Catégories pour un labo (construit le 01/12/2026, consigné ici).** L'historique détecte des changements techniques du RPPS (apparition, succession, rattachement…), dont plus de la moitié n'ont aucune réalité sur le terrain. Ils sont regroupés en 6 catégories qui répondent à la question du labo « ce dentiste choisit-il ou revoit-il ses fournisseurs ? » : **Installation**, **Reprise d'un cabinet** (collaborateur ou salarié devenu titulaire à la même adresse), **Nouveau lieu** (déménagement ou nouveau site), **Équipe qui s'agrandit** (praticien inconnu du RPPS auparavant), **Départ d'un dentiste**, **Contact mis à jour** ; plus « Administratif » (masqué) et, dans le fichier client, « Établi ». Le fichier client commence par les colonnes `evenement`, `priorite`, `que_faire` et une feuille « Guide » (définitions, exemples inventés). Les priorités sont une **hypothèse** de jugement. Un site dont l'adresse désigne une clinique ou un hôpital est signalé « en établissement » (souvent des vacations).
2. **Proposition de classification** (document de l'auteur, version 3, décembre 2026 : `plans/Proposition Classification des structures de chirurgiens-dentistes pour la prospection.md`) et plan d'intégration (`plans/plan-classification-prospection.md`, étapes K0 à K6). Elle ne remplace pas la méthode ; elle la précise. **Décisions de l'auteur (03/12/2026)** :
   1. Le fichier livré reste le **périmètre complet** (section 3.3) ; une feuille **« Changements »** (une ligne par événement des catégories 1 à 4) s'y ajoute, et « seulement les changements » devient une option du segment, pas le défaut. La proposition limitait le fichier aux catégories 1 à 4.
   2. **Priorités par sous-type** sur l'échelle de la proposition (forte, moyenne, faible) : nouveau cabinet à une adresse sans dentiste = forte ; reprise, passage au statut de titulaire, deuxième site = moyenne ; déménagement, arrivée dans une équipe = faible. Remplace l'échelle du 01/12/2026 (reprise et installation au même rang). Toujours une **hypothèse**.
   3. « Contact mis à jour » **sort du fichier client** (le nouveau numéro est déjà dans `telephone`) ; il reste sur la page Historique.
   4. Un praticien qui rejoint une structure déjà occupée est en « Équipe », pas en « Installation » ; construit seulement après la vérification à la main des arrivées (point 4 ci-dessous).
   5. Un départ reste **« à confirmer »** tant qu'une seconde source ne le corrobore pas : annuaire santé Ameli (absence au fichier suivant), « devenir » RPPS, établissement fermé ou lien de succession Sirene. BODACC reste un signal interne, jamais livré.
   6. Le **nom** du praticien concerné par un événement est livré ; son **numéro RPPS** ne l'est pas avant l'avis de l'avocat (section 3.14).
3. **Ce que la proposition ajoute au calcul** (à construire) : sous-types (reprise / passage au statut de titulaire ; deuxième site / déménagement ; avec / sans successeur), **identifiant d'événement** qui réunit un départ et une arrivée à la même adresse (un repreneur extérieur est aujourd'hui compté « Installation » + « Départ »), adresse déjà occupée ou non, **fiabilité** (certaine : lue dans le RPPS ; déduite : rapprochement par l'adresse ou par le temps), ancien cabinet et son téléphone, **date de fin de validité** par sous-type (**hypothèse**). Le rôle du praticien (titulaire, associé, collaborateur) est bien lu dans le RPPS (`Code rôle`) : la distinction reprise / équipe est lue quand le praticien reste dans la même structure, déduite sinon.
4. **Mesures du 03/12/2026** (`plans/mesure-classification.md` ; historique de 11 extractions, 19/11 → 02/12/2026, soit 13 jours ; ordres de grandeur seulement) :
   1. **Autour d'un labo** (1 789 labos certains IDCC 0993, hors groupes et opposition ; événement placé au centroïde de sa commune ; ramené à 30 jours) : dans un rayon de **40 km**, **61,7 %** des labos n'ont eu aucune installation, **73,2 %** aucune reprise ; médiane **0** installation par mois, 3e quartile ≈ 2. À 50 km : 55,4 % sans installation. En France : 17 installations, 12 reprises, 53 nouveaux lieux, 10 « équipe », 16 départs en 13 jours.
   2. **Condition d'arrêt (section 0)** : 29 installations et reprises en 13 jours font environ 67 par mois, soit **moins d'un par département et par mois en moyenne**, sous le seuil d'arrêt « < 1 nouvel installé indépendant par mois et par département hors métropoles ». L'archive a moins d'un mois et les reprises par un confrère extérieur ne sont pas encore comptées (étape K2) : **non tranché**, à refaire après le 19/12/2026 (un mois d'archive).
   3. **Arrivées d'un praticien dans une structure déjà présente** : 456 en 13 jours (contre 10 « équipe »). À l'extraction précédente, 47,8 % étaient inscrits en libéral **sans structure** (rattachement par l'ANS probable), 33,1 % dans une structure **à une autre adresse** (dont 71 sur 151 arrivent dans un centre de santé), 12,3 % absents du RPPS, 5,0 % à la même adresse ; 138 gardent leur structure précédente (second lieu). Un échantillon de 30 est à vérifier à la main avant de construire la catégorie « Équipe » élargie. Vérification d'un échantillon de 30 (04/12/2026, partielle) : l'annuaire santé Ameli archivé (09/11 et 30/11) en tranche 14 (6 vraies arrivées, 3 réorganisations ANS, 5 salariés de centre) ; les 16 autres, surtout des collaborateurs, ne se vérifient pas par des sources publiques. Une « Équipe » élargie serait donc livrée « à confirmer » ; à recalculer sur les fichiers Ameli suivants.
   4. **Reconnaissance d'adresse** : 60 successions avec adresses ; la règle actuelle (même code postal, même numéro) en juge 38 à la même adresse et 15 différentes au même code postal. Vérification à la main du 03/12/2026 (45 paires, **provisoire** : source unique, des résumés IA de Google, à recouper sur la Base Adresse Nationale ou l'annuaire santé Ameli) : 0 faux positif sur 30 paires jugées même adresse ; 2 ou 3 faux négatifs sur 15 jugées différentes (un cabinet scindé au numéro voisin, un lieu-dit réécrit en rue). La règle ne change pas avant l'étape K2.
   5. **Annuaire santé Ameli d'un fichier à l'autre** (09/11 → 30/11/2026, dentistes) : 446 entrées nouvelles et 329 disparues (clé nom, prénom, code postal, voie) ; 15 à 20 % sont le même praticien au même code postal avec une autre voie ; 10 à 13 % se rapprochent d'un praticien entré ou sorti d'une structure dans l'historique RPPS. Les périodes ne se recouvrent qu'en partie : indice, pas mesure.
5. **Autres jeux de données repérés** (03/12/2026 ; détail dans le plan, section 7) : **FINESS**, déjà archivé, connaît les **maisons de santé** (catégorie 603 : **3 107** établissements dans l'extraction du 12/05/2026) et la date d'ouverture des centres ; l'**annuaire santé Ameli** donne la nature d'exercice (libéral intégral, activité salariée, temps partiel hospitalier : 214 dentistes) ; **Sirene** publie chaque mois les **liens de succession** entre établissements (SIRET prédécesseur, successeur, date ; liens déclarés seulement) et les fermetures, pour confirmer une reprise ou un départ des structures qui ont un SIRET ; l'**API FHIR Annuaire Santé** pourrait dater les changements (non vérifié, clé requise). Écartés pour l'instant : zonage ARS des dentistes (aucun jeu national ouvert trouvé, arrêtés régionaux), RNE de l'INPI (recoupe BODACC, contient les dirigeants : pas avant l'avocat), démographie agrégée CNAM et DREES (contexte seulement).
6. **Hypothèses** : priorités et durées de validité par sous-type ; « le laboratoire habituel du cabinet est souvent conservé » et « un déménagement change rarement les habitudes » (proposition) n'ont pas de source.
7. **Sous-types construits (04/12/2026, étape K1)** : la priorité d'un événement est celle de son sous-type (reprise et passage au statut de titulaire = moyenne, deuxième site = moyenne, déménagement = faible, nouveau praticien = faible, installation = forte) ; le sous-type se lit sur le statut actuel de la structure d'origine du titulaire (retirée du RPPS : reprise, déménagement). **Hypothèse** : le RPPS ne dit pas si le précédent titulaire part. « Contact mis à jour » est sorti du fichier client. Sur l'historique du 19/11 au 03/12/2026 : installation 18, reprise 4, passage au statut de titulaire 9, deuxième site 10, déménagement 48, nouveau praticien 10.
8. **Adresse déjà occupée et événements liés (04/12/2026, étape K2)** : une installation à une adresse où d'autres structures étaient inscrites à l'extraction précédente est « adresse déjà occupée » (priorité moyenne ; « aucun dentiste » ne vaut que pour notre archive, qui commence le 19/11/2026) ; une arrivée et un départ à la même adresse au même moment forment **un seul événement** (`id_evenement`) : l'arrivée devient une reprise (y compris par un confrère venu d'ailleurs), le départ « avec successeur ». Chaque événement dit sa **fiabilité** : certaine (lue dans le RPPS sur une structure) ou déduite (rapprochement par l'adresse ou le temps). Sur l'historique du 19/11 au 03/12/2026 : 9 nouvelles adresses, 9 adresses déjà occupées, 4 reprises, dont 2 liées à un départ à la même adresse (toutes deux par un ancien collaborateur : aucun repreneur venu d'ailleurs sur ces 13 jours), 2 départs avec successeur sur 22. **Pas fait** : corroboration par les liens de succession Sirene (fichier à archiver d'abord).
9. **Arrivées dans une équipe (04/12/2026, étape K3, filtre prudent)** : un praticien qui rejoint un cabinet existant devient un événement « Arrivée dans une équipe (à confirmer) », masqué par défaut et **hors fichier client** tant que le filtre n'est pas validé (décision D4 : construit sans attendre la vérification complète des arrivées, à la demande de l'auteur). Le filtre écarte les praticiens inscrits sans structure la veille, ceux venus d'un autre cabinet à la même adresse et les salariés de centre de santé : **hypothèse** non mesurée, à recalibrer avec les fichiers Ameli d'après le 19/12/2026. Du 19/11 au 03/12/2026 : 480 arrivées, 107 retenues.
10. **Fichier client détaillé (04/12/2026, étape K4)** : chaque structure porte, après `que_faire`, le **sous-type** de son événement retenu, l'**identifiant d'événement**, le **nom du praticien concerné** (jamais son numéro RPPS, décision D6), l'**ancien cabinet** et son téléphone (celui livré s'il est encore au périmètre, sinon celui du RPPS à sa dernière présence), le **contexte d'exercice** (seul ou nombre de praticiens ; adresse déjà occupée), la **fiabilité** et la **date de fin de validité**. Durées de validité par sous-type (**hypothèse**) : 180 jours pour une installation, une reprise ou un passage au statut de titulaire, 120 pour un deuxième site ou un nouveau praticien, 90 pour un déménagement ; au-delà, la structure redevient « Établi ». Une feuille **« Changements »** donne une ligne par événement valide de la zone (priorité puis date, contacts de la structure). La spécification de segment passe en **v2** (filtres `evenements`, `sous_types`, `seulement_changements` ; une spécification v1 reste lisible). L'extrait gratuit montre d'abord les événements de priorité forte et moyenne ; la page Recrutement compte une reprise liée à un départ comme un seul événement. Le prix reste calculé sur les sites distincts livrés.

Le reste de la v4.12 est conservé.

### Ce qui change par rapport à la v4.11

1. **Décision de l'auteur (29/11/2026).** Construire, dans l'application locale, une page « Recrutement » qui sert à choisir les laboratoires à contacter pendant le test de la demande (entretiens, validation de l'outil) et les ajoute aux prospects. Brief : `plans/brief-recrutement-labos.md`. Elle **alimente** la liste des prospects ; elle ne change ni l'offre, ni les prix, ni la condition de GO (≥ 3 préventes sur 30 conversations). Aucun message n'est envoyé par l'outil.
2. **Source et sélection** ([API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/), Licence Ouverte 2.0). Union par SIREN de la convention collective **IDCC 0993** ([prothésistes dentaires et personnels des laboratoires de prothèse dentaire](https://www.legifrance.gouv.fr/affichIDCC.do?idConvention=KALICONT000005635414)) : labo **certain** ; et du code d'activité **32.50A**, qui couvre aussi l'orthopédie et la podologie : labo **probable** si le nom est dentaire, sinon **à revoir** à la main. La v4.3 n'utilisait que le code 32.50A et le nom. L'IDCC n'existe que pour les entreprises qui emploient du personnel : les labos tenus par une personne seule n'y sont pas (part non mesurée, section 7). Les groupes industriels (orthopédie, plusieurs dizaines d'établissements) sont écartés par défaut.
3. **Mesuré en Côte-d'Or le 29/11/2026** (entreprises actives avec au moins un établissement actif dans le département) : **55** entreprises, dont **17** labos certains (IDCC 0993), **6** probables par le nom, **28** à revoir, **4** groupes. Parmi les 17 labos certains : **6** de 3 à 9 salariés (tranche Insee 2024), **5** opposés à la diffusion commerciale (aucun des 6), **3** créés depuis 2022. 11 autres entreprises ressortaient du filtre départemental par un établissement **fermé** du département ; elles ne sont pas gardées.
4. **Constats sur l'API** (29/11/2026) : le filtre par code NAF 2025 (32.50Y) est **refusé** (seule la NAF rév. 2 est acceptée) ; interrogée par département, l'API ne renvoie que les établissements de ce département (les autres établissements d'un labo sont retrouvés par une requête sur son nom) ; il n'existe pas de filtre sur la date de création.
5. **Règles de conformité** : entreprises opposées à la diffusion commerciale exclues de la liste et jamais ajoutées aux prospects (seul leur nombre est affiché) ; **aucun nom de dirigeant** stocké ni affiché (la personne à contacter reste trouvée à la main) ; le filtre « gérant proche de la retraite » (date de naissance des dirigeants) n'est **pas construit** et ne le sera qu'après avis de l'avocat ; source et date Sirene affichées. La raison sociale d'un entrepreneur individuel est son nom : elle est affichée comme nom d'entreprise. Question n° 23 pour l'avocat complétée (section 3.14).
6. **Hypothèses** : le score de priorité des labos (3 à 9 salariés, société, indépendant, récent, cabinets nouveaux à proximité, signaux saisis à la main) et ses poids sont à ajuster après les 10 premiers entretiens ; le seuil de 5 établissements pour un groupe aussi.

Le reste de la v4.11 est conservé.

### Ce qui change par rapport à la v4.10

1. **Constat (26/11/2026).** L'auteur a cherché à l'Insee (Annuaire des entreprises) les 45 « nouveau cabinet » de l'historique (extractions du 19 au 25/11/2026) pour mesurer le délai entre l'inscription et l'apparition dans l'archive. Les dates vont du 10/11/2026 (SELARL PLACE ANATOLE FRANCE, 69600) à 1990 (Cabinet du Dr VENDEVILLE, 59300) ; 10 structures sont introuvables.
2. **Ce que mesure la date Insee.** C'est la création de l'unité légale (SIREN). Pour une société d'exercice, c'est bien sa création : le RPPS enregistre une société nouvelle **2 semaines à 5 mois** après l'Insee (PLACE ANATOLE FRANCE 10/11 → 24/11 ; LES ARCADES DENTAIRES 09/11 → 24/11 ; SELARL DOCTEUR VICTOR RIGHEZZA 16/09 → 20/11 ; SELARL DRS ZEHLER ET PETIOT 26/06 → 20/11/2026 ; 7 cas, pas une mesure). Pour un cabinet en nom propre (« Cabinet du Dr … »), le RPPS ne donne pas de SIRET ; le SIREN retrouvé est celui du praticien, créé à sa première installation. Pour VENDEVILLE, le cabinet est celui d'une collaboratrice devenue titulaire le 22/11/2026 à la même adresse : le SIREN de 1990 n'est probablement pas le sien (non vérifié).
3. **Ce qu'étaient les 45, lu dans les extractions archivées** (toutes les lignes RPPS des praticiens à l'extraction précédente) : aucun praticien n'était absent du RPPS. **29** avaient un décideur inscrit en libéral **sans structure** la veille, ligne qui disparaît : rattachement d'une activité existante, l'inverse du détachement de la v4.10 (ex. SELAS DRS COMPAGNONE ET DURET, société créée en 2009). **3** avaient un décideur déjà décideur d'une autre structure **à la même adresse** : changement administratif (SELARL DU DOCTEUR MIKE MARANGONE, LES ARCADES DENTAIRES, SELAS CABINET SANTE DENTAIRE VERNEUIL). **13** sont des cabinets nouveaux : 9 collaborateurs ou salariés devenus décideurs (dont 2 venus d'un centre de santé, SENEL et GESTIN), 3 nouveaux sites de praticiens déjà décideurs ailleurs, 1 première structure libérale. De même, sur 82 « nouveaux praticiens », 76 étaient déjà au RPPS la veille avec une ligne sans structure : la règle ne regardait que les structures du périmètre.
4. **Nouvelle définition** (décision de l'auteur, 26/11/2026 ; section 3.6, garde-fou 2) : un **« nouveau cabinet »** est une structure jamais vue où un praticien devient **décideur libéral à une adresse où il ne l'était pas** (première installation, collaborateur ou salarié devenu titulaire, nouveau site). Ordre de classement : « rattachée » si un décideur était libéral sans structure la veille, sinon « changement administratif » s'il était décideur à la même adresse, sinon nouveau cabinet. Un **« nouveau praticien »** n'apparaît dans aucune ligne du RPPS auparavant. Dans les fichiers livrés, `statut` = nouveau seulement pour un cabinet nouveau : une structure rattachée ou changée administrativement est « existant », avec la date d'apparition « stock » (rattachée) ou celle de la structure d'origine ; une structure déjà présente où arrive un décideur reste « existant ». Résultat : **13** « nouveau cabinet » (au lieu de 45), 29 « rattachée », 3 « changement administratif », **5** « nouveau praticien » (au lieu de 84) ; sur l'extraction du 24/11/2026, 4 structures « nouveau » au lieu de 20.
5. **Conséquences pour l'offre.** Les nouveaux installés sont beaucoup moins nombreux que les structures nouvelles du RPPS : 13 cabinets nouveaux en France en 6 jours. Extrapolé (**hypothèse**, une semaine seulement), cela ferait environ 65 par mois, soit **moins d'un par département et par mois** en moyenne, sous la condition d'arrêt de la section 0. À mesurer sur au moins un mois avec la nouvelle définition avant de conclure (section 6). Le RPPS arrive après l'Insee pour les sociétés : un concurrent qui suit les créations Sirene (NAF 86.23Z) verrait les sociétés nouvelles plus tôt (**hypothèse**, section 7).
6. **Non tranché.** Le classement par priorité laisse une zone grise : SELARL DOCTEUR VICTOR RIGHEZZA (société créée le 16/09/2026, praticien déjà décideur d'une autre société à Marseille 8e, nouvelle adresse dans le 13790) et SELARL DRS ZEHLER ET PETIOT (société créée le 26/06/2026) sont classées « rattachée » parce qu'un décideur était sans structure la veille ; ce pourraient être de vrais cabinets nouveaux. L'archive ne dit pas depuis quand un praticien est sans structure avant le 19/11/2026. À vérifier à la main ou par appel.

Le reste de la v4.10 est conservé.

### Ce qui change par rapport à la v4.9

1. **Faux « disparus » constatés (25/11/2026).** En relisant l'export des disparus, l'auteur a trouvé sur l'[annuaire santé Ameli](https://annuairesante.ameli.fr/) des cabinets signalés « disparus » : SELARL MAUD COTRET (1 place Paul Jamot, 51100 Reims) et SELARL DOCTEUR AMELIE REIBEL DOMERGUE (147 rue de la Pompe, 75116 Paris). Un troisième cas figurait à la fois dans les disparus et les nouveaux, sous une raison sociale différente : « Cabinet du Dr CHABBERT » puis « SELAS DR CHABBERT » (884 avenue du Chemin Neuf, 34190).
2. **Cause, lue dans les extractions RPPS archivées.** À partir du 20/11/2026, ces praticiens gardent leur ligne d'activité **libérale** (mode L, rôle « associé » ou « titulaire »), mais **sans structure** : identifiant, raison sociale, adresse et SIRET vides. Parfois la ligne est d'abord entièrement vide, mode d'exercice compris, puis redevient libérale sans structure (CABINET DU DR MANO, Rennes ; SELARL CABINET BENODENTAIRE). Le périmètre ne garde que les lignes avec une structure : la structure sortait du périmètre et devenait « disparue » après 3 extractions. Pour CHABBERT, la ligne est restée sans structure les 20, 22 et 24/11, puis a été rattachée le 25/11 à la nouvelle SELAS. C'était hors de la fenêtre de 3 extractions de la règle « succession » (v4.9), d'où une disparition suivie d'une apparition. Cet état n'est pas rare : environ **3 890 chirurgiens-dentistes libéraux** ont une ligne libérale sans structure dans chaque extraction du 19 au 25/11/2026, un nombre stable.
3. **Ampleur** (20 « disparu », extractions du 19 au 25/11/2026, France) : **14** structures dont un décideur est resté sans structure (faux disparus) ; **1** rattachée ensuite à une nouvelle structure à la même adresse (CHABBERT) ; **3** fermetures d'un site par un praticien qui garde un autre site ; **1** fin d'activité libérale (il ne reste qu'un poste hospitalier) ; **1** praticien absent du RPPS. Dans la copie Ameli du 09/11/2026 (antérieure au retrait), tous les praticiens des 14 étaient présents à la même adresse, sauf un. Aucune copie Ameli postérieure n'est archivée : leur présence actuelle n'est vérifiée à la main que pour COTRET et REIBEL DOMERGUE.
4. **Nouveau statut « détachée »** (section 3.6, garde-fou 2) : la structure n'est plus dans le RPPS, mais un de ses décideurs y a, à chaque extraction depuis, plus de lignes sans structure (libérales ou vides) qu'à la dernière présence de la structure. Elle n'est pas « disparue ». L'événement « détachée » est émis après 3 extractions, comme une disparition. Le statut vaut dès la première absence. Si le décideur est rattaché à une nouvelle structure, c'est une **succession, quelle que soit la durée du détachement**. Si sa ligne sans structure disparaît sans rattachement, la structure devient « disparue » à cette date. Résultat sur les mêmes extractions : **5 « disparu »** (au lieu de 20), 15 « détachée » (dont CHABBERT, rattachée ensuite), 24 successions (au lieu de 23), 45 « apparu » (au lieu de 46). Au 25/11/2026, **31 structures** ont le statut « détachée », dont 17 détachées depuis moins de 3 extractions.
5. **Fichiers livrés.** Décision de l'auteur (25/11/2026) : les structures détachées **restent livrées**, avec l'adresse et les valeurs RPPS de leur dernière présence, `statut` = « détachée » et une nouvelle colonne `derniere_presence_rpps` (section 3.4). `source_et_date` et la source des contacts RPPS portent la date de cette extraction, pas celle de l'extraction courante. Les sources plus récentes s'appliquent comme aux autres structures, par exemple le téléphone Ameli (rapprochement par nom, prénom, code postal et adresse). Une structure qui reprend une structure détachée (CHABBERT) est « existant » et garde la date `apparu_le` de l'ancienne.
6. **Non tranché.** Les ~3 890 praticiens libéraux sans structure qui n'ont jamais eu de structure dans l'archive ne sont dans aucun fichier : ce trou de couverture n'est pas mesuré, et Ameli pourrait donner leur adresse (section 7). Le sens exact de l'état « sans structure » côté ANS n'est pas documenté (**hypothèse** : structure en cours de mise à jour ou non déclarée).
7. **Devenir des praticiens d'un « disparu » (26/11/2026).** L'auteur a retrouvé sur l'annuaire santé Ameli deux des 5 disparus : CABINET DU DR BITTON (4 rue des Réservoirs, 94410) et CABINET DU DR TRUJILLO (2 rue Ferdinand Lesseps, 04000). Dans le RPPS, leur ligne libérale a été supprimée le 20/11/2026 sans ligne sans structure à la place : Maxime Bitton garde son autre cabinet libéral (24 avenue des Canadiens, Saint-Maurice), Tom Trujillo ne reste inscrit que comme salarié d'un centre de santé à Toulon. La copie Ameli du 09/11/2026, antérieure au changement, a les deux adresses ; on ne sait pas lequel des deux annuaires est à jour (Ameli en retard sur le RPPS ou erreur du RPPS : non vérifié, un appel trancherait). La règle ne change pas ; le détail de chaque « disparu » dit maintenant ce que deviennent ses décideurs à cette extraction, d'après toutes leurs lignes de chirurgien-dentiste : toujours libéral ailleurs (structure et adresse), désormais salarié seulement, ou plus aucune activité au RPPS (section 3.6, garde-fou 2).

Le reste de la v4.9 est conservé.

### Ce qui change par rapport à la v4.8

1. **Faux « disparus » constatés (25/11/2026).** Le CABINET DU DR MAGNAN (Chamonix, 74400) était signalé « disparu, dernière présence le 19/11/2026 » ; l'auteur a appelé le cabinet le 25/11/2026, qui a confirmé son adresse (225 rue du Docteur Paccard). Dans les extractions RPPS archivées, la structure du 19/11 (deux praticiens) est remplacée le 20/11 par **deux nouvelles structures, une par praticien**, à la même adresse réécrite. L'historique, qui ne suivait que l'identifiant de structure, comptait donc une disparition et deux apparitions.
2. **Ampleur** (extractions du 19, 20, 22 et 24/11/2026, France) : sur 26 « disparu », 11 avaient leurs praticiens à la même adresse sous un autre identifiant, 5 sous une nouvelle structure à une autre adresse (vrais déménagements) et 10 n'étaient retrouvés nulle part. Les « apparu » étaient gonflés du même effet. Ces changements d'identifiant touchaient aussi la date « apparu dans nos données » des fichiers livrés et le statut « nouveau » (section 3.4) : corrigé, voir le point 5.
3. **Nouvelle règle « succession »** (section 3.6, garde-fou 2) : une structure en reprend une autre absente depuis peu quand elles partagent un praticien décideur d'un côté ou de l'autre (n'importe quel praticien si l'ancienne n'a pas de décideur), et que la structure qui reprend est **nouvelle** dans les 3 extractions suivantes ou **existe déjà à la même adresse** (fusion). Un déménagement s'ajoute si le numéro de voie ou le code postal change. Résultat sur les mêmes extractions : **15 « disparu »** (au lieu de 26), **39 « apparu »** (au lieu de 55), 19 successions. Le critère « décideur » vise à ne pas prendre pour une reprise le départ d'un salarié vers une autre structure (**hypothèse** ; faux rattachements à surveiller).
4. **Conséquence pour l'offre** : un « disparu » n'est plus vendu comme une fermeture certaine ; c'est une structure absente de 3 extractions sans successeur trouvée dans le RPPS. Vérification par appel sur un échantillon à faire (**hypothèse** : la plupart des 15 restants sont de vraies cessations).
5. **Fichiers livrés (même jour).** La même règle s'applique au statut et à la date d'apparition (section 3.4). Une structure qui en reprend une autre est « existant » à la même adresse, « déménagé » ailleurs, jamais « nouveau ». Sa date `apparu_le` est celle de la structure reprise **à la même adresse**, de proche en proche ; une reprise à une autre adresse reste un site nouveau à cette adresse, avec sa propre date. Sur l'archive du 19 au 25/11/2026 (France) : **54** structures apparues depuis le début de l'archive au lieu de **66** ; les deux structures du cabinet Magnan sont « existant » et « stock ».

Le reste de la v4.8 est conservé.

### Ce qui change par rapport à la v4.7

1. **Cadence réelle des extractions RPPS (mesurée le 24/11/2026).** D'après l'[historique d'activité du jeu sur data.gouv.fr](https://www.data.gouv.fr/api/1/activity/?related_to=69025e6c73d1f9b79ca3c365), l'ANS a publié **66 jours sur 80** entre le 04/09 et le 22/11/2026 (≈ 82 %), et non tous les jours. Jours sans publication : 21/09 ; 07, 13, 16, 20, 21, 23, 24, 25/10 ; 10, 11, 12, 16, 21, 23/11. Écart le plus long : **3 jours** (23–25/10 et 10–12/11). Ces jours ne suivent pas le calendrier (des jours ouvrés manquent, des dimanches sont publiés). Heure de publication : le plus souvent entre 11 h 30 et 13 h 50 UTC, parfois le soir (13/11 vers 20 h, 17/11 vers 22 h 45, 02/11 vers 23 h 25 UTC). L'affirmation « mise à jour quotidienne » de l'ANS (v4) reste vraie pour l'Annuaire Santé en ligne, mais pas pour les extractions publiées.
2. **Pas de versions antérieures sur data.gouv.fr.** Chaque publication remplace la ressource ; l'adresse du fichier du 19/11/2026 renvoie une erreur 404 le 24/11/2026. Une publication que l'on n'a pas archivée est **perdue** : seule notre archive permet le différentiel (point déjà supposé en section 6, J1 ; il est maintenant vérifié).
3. **Conséquences.** Le traitement reste lancé plusieurs fois par jour et ne fait rien quand il n'y a pas de nouvelle publication. Le délai avant « disparu » compte des **extractions**, pas des jours : 3 extractions représentent 3 à 6 jours calendaires environ (section 3.6). La surveillance « fichier inchangé » n'alerte que lorsque la dernière extraction archivée a **5 jours ou plus**, soit plus de 3 jours sans publication (seuil **hypothèse**) ; elle est calculée à chaque lecture de l'état, pour qu'un worker arrêté soit vu. La promesse « jusqu'à 24 à 48 h après la publication de l'ANS » ne change pas, mais les dates d'apparition ont une précision de 1 à 4 jours selon les trous.
4. **Code** : quand l'archivage d'une source échoue, la tâche du worker garde désormais la fin du message d'erreur (avant, la cause était perdue ; échec constaté le 23/11/2026 à 02 h 12 UTC, cause inconnue, rattrapé au passage suivant). Le tableau de bord affiche les alertes de silence et d'échec d'archivage.
5. **Reprise automatique sur une machine locale (décision de l'auteur, 24/11/2026).** L'archivage reste sur la machine de l'auteur, qui peut être éteinte des heures ou des jours, ou s'arrêter au milieu d'un téléchargement. Au démarrage, le worker archive aussitôt la publication du moment et l'historique **continue à partir de la dernière extraction valide**, quel que soit l'écart : les événements sont calculés entre deux extractions acceptées consécutives et affichés « entre le X et le Y ». Ce qui est perdu pendant un arrêt : la date exacte et les événements brefs (un contact changé puis rétabli, un cabinet apparu puis disparu dans l'intervalle) ; aucun cabinet, praticien ni déménagement n'est perdu. Vérification toutes les **2 h** (téléchargement seulement si nouvelle publication), nouvel essai après 15, 30 puis 60 min en cas d'échec. Chaque fichier est **contrôlé contre la taille et la somme sha1 publiées par data.gouv.fr** ; un téléchargement partiel n'est repris que s'il vient de la même publication. La **couverture** (publications archivées sur publications réelles) est mesurée et affichée ; si elle reste basse, l'archivage passera sur une machine toujours allumée (seuil ≈ 90 %, **hypothèse**).

Le reste de la v4.7 est conservé.

### Ce qui change par rapport à la v4.6

1. **Mesure des cas Ameli écartés** (23/11/2026, données du 22/11) : en France, 945 structures sans téléphone avaient un numéro Ameli écarté par le rapprochement (« adresse discordante » ou « plusieurs numéros »). Répartition : un seul fixe parmi des mobiles 165 ; numéro partagé par plus de praticiens 99 ; autres numéros déjà livrés à un autre site 96 ; adresse RPPS vide 75 ; cabinet de groupe, une ligne par praticien 183 ; numéro d'un autre site du praticien 79 + 38 ; déménagement possible 201 ; autres 9.
2. **Deux règles automatiques en plus** (confiance A, règle indiquée dans la source) : plusieurs numéros à la bonne adresse dont **un seul fixe**, les autres mobiles → le fixe ; **adresse RPPS vide** → le numéro Ameli unique du praticien au même code postal, sauf s'il est à l'adresse d'une autre structure RPPS du même praticien. La règle de la v4.5 « plusieurs numéros différents = aucun » reste vraie pour les autres cas. Gain mesuré : **+296 structures** ; téléphone en sites distincts **66,5 % / 85,7 % / 88,4 %** (inchangé en 21, 23, 69) et **77,4 → 78,4 %** en France.
3. **Liste nationale à compléter** (`a-completer --national`) : 5 022 sites sans téléphone, par priorité. Les 531 lignes de priorité 1 portent une **proposition** pré-remplie par une règle (déménagement possible 192, cabinet de groupe 160, numéro majoritaire 89, seul numéro restant 81) ; elle n'entre dans `data/contacts-manuels.csv` (confiance B) qu'après confirmation à la main. Les numéros d'un autre site du praticien ne sont plus proposés. Un LLM a été envisagé et écarté : les cas faciles se règlent par des règles explicables, les cas difficiles demandent l'adresse actuelle du cabinet, donc le web et les sources exclues (**hypothèse** de jugement, non mesurée).
4. **Correction** : un numéro de voie écrit avec un zéro initial (« 08 RUE ») ne correspondait pas au même numéro sans zéro (11 structures ; rapprochements Ameli et SIRET).

Le reste de la v4.6 est conservé.

### Ce qui change par rapport à la v4.5

1. **ROR vérifié, écarté.** Les données publiques du Répertoire national de l'offre et des ressources en santé ([data.gouv.fr, ANS](https://www.data.gouv.fr/datasets/6177b42dcc97a215ddd09ca5), Licence Ouverte 2.0, XML par région) ne contiennent presque pas de centres dentaires (3 sur 145 en Provence-Alpes-Côte d'Azur, 0 en Bourgogne-Franche-Comté) et aucun cabinet libéral (mesuré le 23/11/2026). L'annuaire de l'accessibilité des cabinets (Santé.fr) est aussi écarté : 533 chirurgiens-dentistes seulement.
2. **FINESS lu dans le flux quotidien de l'ANS** (« [FINESS – Structures](https://www.data.gouv.fr/datasets/69fb10fd3d405934d1077e01) », JSON, Licence Ouverte 2.0, quotidien ; une copie archivée par semaine). Il remplace l'extraction géolocalisée du 04/05/2026 pour les centres de santé. Gain mesuré : **1 téléphone de centre** en France ; la couverture en sites distincts ne change pas.
3. **Standard de l'organisme gestionnaire, colonne séparée.** Le même flux donne l'entité juridique qui gère chaque centre et son téléphone. Livré dans `gestionnaire` et `telephone_gestionnaire` pour 1 101 centres (France), dont 67 des 310 centres encore sans téléphone. Ce n'est **pas** la ligne du centre : ce standard ne remplit jamais `telephone` et n'est pas compté dans la couverture. Exemple : le centre de Sombernon (21) n'a de numéro dans aucune source officielle ; son gestionnaire, VYV3 Bourgogne, a un standard à Dijon.
4. **Vérification manuelle sourcée** (`data/contacts-manuels.csv`, confiance B, priorité la plus basse). Chaque ligne est un fait vérifié par une personne, avec son motif (site de l'organisme gestionnaire, fichier transmis par le gestionnaire avec autorisation écrite, retour ou appel d'un client), sa source et sa date. Google, Pages Jaunes, Doctolib, l'annuaire de l'Ordre, Facebook et LinkedIn sont refusés comme sources. Une valeur officielle passe toujours avant ; un numéro signalé faux peut être retiré ; une vérification expire après 6 mois (**hypothèse**). C'est aussi le support des **retours des clients** prévus en section 3.4. La commande `a-completer` liste les sites encore sans téléphone, centres regroupés par gestionnaire.
5. **Points juridiques ajoutés** (section 3.14) : lecture des sites des organismes gestionnaires (personnes morales) ; fichiers transmis par les gestionnaires avec autorisation écrite. **À faire valider par un avocat.** Les cabinets libéraux sans numéro publié ne sont pas recherchés ailleurs (risque signalé en section 3.14, sanction KASPR).

Le reste de la v4.5 est conservé.

### Ce qui change par rapport à la v4.4

1. **Nouvelle source de téléphones : l'annuaire santé Ameli** ([data.gouv.fr, CNAM](https://www.data.gouv.fr/datasets/68e51e04c4258097a201a3cc)). Jeu de données ouvert, Licence Ouverte 2.0, publication hebdomadaire, publié en application de l'article L1461-2 du code de la santé publique ; il « contient des informations à caractère personnel relatives aux professionnels de santé » et sa réutilisation « est soumise au respect de la réglementation relative à la protection de la vie privée » (page du jeu de données). Fichier des professionnels : 45 454 lignes « Dentistes » en France, dont 31 243 avec un téléphone (69 %) et environ 1 000 mobiles (06/07) ; fichier séparé des centres de santé, avec numéro FINESS (mesuré le 23/11/2026, publication du 09/11/2026). La v4.1 classait le téléphone parmi les champs que seules des sources payantes ou la lecture des sites pouvaient compléter : ce n'est plus le cas.
2. **Pas de numéro RPPS dans le fichier Ameli.** Le rapprochement se fait par nom, premier prénom et code postal, puis l'adresse doit concorder avec celle du RPPS (même numéro de voie, nom de voie proche : règle déjà utilisée pour le SIRET, seuil **hypothèse**). Une structure qui reçoit plusieurs numéros différents n'en reçoit aucun. Priorité la plus basse : la valeur RPPS, la propagation et FINESS passent avant. Confiance A (source officielle).
3. **Mesures du 23/11/2026, en sites distincts** (`plans/phaseA-mesures.md`) : téléphone **13,4 → 66,5 %** (21), **17,9 → 85,7 %** (23), **42,3 → 88,4 %** (69), **19,8 → 77,4 %** (France). Justesse : sur 3 016 structures qui ont déjà un téléphone RPPS et un rapprochement Ameli accepté, le numéro est le même dans **88,4 %** des cas ; les écarts relevés sont surtout une autre ligne du même cabinet ou un mobile au lieu du fixe. Aucun appel de vérification n'a été fait.
4. **Effet sur le recadrage, non tranché.** La v4.2 déclenchait un recadrage en Côte-d'Or et en Creuse (téléphone < 40 % des sites). Avec Ameli, les 3 départements mesurés dépassent le seuil. La levée du recadrage et le prix restent **à décider par l'auteur**, et dépendent de l'avis de l'avocat sur la réutilisation d'Ameli (section 3.14). En attendant, le taux de téléphone n'est toujours pas annoncé aux prospects.
5. **Point juridique ajouté** (section 3.14, section 7) : revente à des tiers, pour la prospection, de numéros issus de l'annuaire Ameli (dont des mobiles de praticiens en nom propre) ; mention de la source ; information de l'article 14. **À faire valider par un avocat.**

Le reste de la v4.4 est conservé.

### Ce qui change par rapport à la v4.3

1. **Construction avant le GO, en local (décision de l'auteur, 22/11/2026).** Les v4.1 à v4.3 réservaient le noyau backend (phase B) à l'après-GO et l'interface (phase C) à l'après-ventes. La v4.4 décide de construire les deux **maintenant**, en local seulement (`plans/plan-v5-local.md`) : API FastAPI, base métier, différentiel quotidien complet, et une interface **Nuxt 4 + Nuxt UI 4** (tableau de bord, configurateur de commande avec aperçu et prix, commandes, prospects, conversations, relances, devis, oppositions, mesures). Motif : voir le parcours entier et piloter le test de demande depuis une seule interface.
2. **Ce qui ne change pas.** Le **GO reste fondé sur les préventes réelles** (≥ 3 sur 30). Les conversations commencent en parallèle de la construction. Rien n'est exposé aux clients avant le GO et l'avis de l'avocat : pas de mise en ligne, Stripe en mode test seulement, pas de comptes clients. Le formulaire Tally n'est plus nécessaire pour le test : les commandes sont saisies dans l'interface locale à partir de l'échange avec le client.
3. **Risque assumé, non résolu :** du temps de construction (estimé à 3 à 5 semaines, **hypothèse**) est engagé avant de savoir si quelqu'un paie, ce que la règle « on ne construit pas au-delà de la porte courante » des versions précédentes cherchait à éviter. La contradiction est consignée ici et tranchée par l'auteur ; si le test donne STOP, ce temps est perdu.

Le reste de la v4.3 est conservé.

### Ce qui change par rapport à la v4.2

1. **Premier contact : la valeur d'abord.** La v4.2 proposait 20 minutes d'échange dès le premier message, avec l'extrait en contrepartie. Désormais, le message envoyé après l'acceptation LinkedIn donne d'abord un **portrait chiffré de la zone** du prospect, calculé sur l'extraction RPPS du jour : cabinets distincts et chirurgiens-dentistes, répartition par département quand un rayon déborde, cabinets à 2 praticiens ou plus et centres de santé, cabinets apparus depuis le début de l'archive, communes les plus denses. Le prospect juge la valeur avant d'accorder du temps. Exemple (rayon de 40 km autour de Charnay-lès-Mâcon, extraction du 20/11/2026) : 142 cabinets distincts et 330 chirurgiens-dentistes ; 61 dans l'Ain, 42 dans le Rhône, 38 en Saône-et-Loire ; 86 cabinets à 2 praticiens ou plus, dont 7 centres de santé. Effet sur le taux de réponse : **hypothèse**, à mesurer dans le tableur de suivi.
2. **Extrait de 20 lignes sur réponse seulement.** Le prospect répond « extrait » pour le recevoir ; les 20 minutes d'échange sont proposées ensuite. Le portrait ne contient que des comptes et des noms de communes ; l'extrait, qui contient des noms de praticiens, n'est **jamais envoyé à froid** ni joint au premier message (prudence ; question ajoutée pour l'avocat, **à faire valider par un avocat**). Le taux de téléphone n'est pas annoncé (recadrage de la v4.2).
3. **Liste des laboratoires à contacter tirée du répertoire Sirene** (API Recherche d'entreprises, code d'activité 32.50A, établissements actifs, 22/11/2026) : 169 laboratoires retenus par leur nom dans les départements 21, 69, 71, 75, 89 et 92. Le code 32.50A couvre aussi l'orthopédie et la podologie : le tri par nom est imparfait, chaque laboratoire est vérifié avant contact. Entreprises opposées à la diffusion commerciale exclues ; noms de dirigeants **non utilisés** ; la personne à contacter est trouvée à la main sur LinkedIn. Ce n'était pas une source prévue par la section 3.13 (annuaires de labos, LinkedIn) : question n° 19 pour l'avocat mise à jour.
4. **Section 3.13 et section 6** mises à jour (accroche et ordre du premier contact). Le nombre de nouveaux installés n'est cité que lorsque l'archive en montre : au 22/11/2026, 0 à 2 par zone de prospect, l'archive ne remontant qu'au 19/11/2026.
5. **Point non résolu, ajouté en section 7 :** le **rythme des apparitions** (cabinets apparus par mois et par zone) n'est pas mesuré. Il fonde la promesse de fraîcheur, l'abonnement et l'alerte. Mesure prévue après 4 semaines d'archive (vers le 20/12/2026).

Le reste de la v4.2 est conservé.

### Ce qui change par rapport à la v4.1

Mesures de la Phase A du 22/11/2026 (`plans/phaseA-mesures.md`) : extraction RPPS du 20/11/2026 comparée à celle du 19/11/2026, FINESS du 12/05/2026, API Recherche d'entreprises. Périmètre : cabinets individuels, cabinets de groupe, sociétés d'exercice, centres de santé. **Site distinct** = même SIRET, ou même adresse normalisée avec numéro de voie.

1. **Correction gratuite mesurée, en sites distincts** (remplace les hypothèses de la v4.1, section 3.4) :

   | Après correction | Côte-d'Or (21) | Creuse (23) | Rhône (69) | France (RPPS seul) |
   |---|---|---|---|---|
   | Structures / sites distincts | 216 / 164 | 30 / 28 | 928 / 660 | 30 266 / 23 257 |
   | Téléphone (sites) | 13,4 % | 17,9 % | 42,3 % | 19,8 % |
   | E-mail (sites) | 5,5 % | 7,1 % | 3,5 % | 4,9 % |
   | SIRET (sites) : avant → après | 54,3 % → 89,0 % | 28,6 % → 67,9 % | 67,6 % → 92,0 % | 48,7 % (sans API) |

   Le dédoublonnage et la propagation ajoutent 123 téléphones et 41 e-mails au niveau des structures (France), **aucun** au niveau des sites. Le contrôle E.164 et MX retire très peu de valeurs. **FINESS n'ajoute rien** : les centres de santé sans téléphone RPPS n'en ont pas non plus dans FINESS. Seul le SIRET progresse nettement.
2. **Recadrage déclenché.** Le critère de la section 6 (téléphone < 40 % après correction, seuil **hypothétique**) est atteint en Côte-d'Or et en Creuse, pas dans le Rhône. Le discours devient « **adresses + fraîcheur + SIRET** », contacts en bonus quand ils existent. Le **prix** doit être revu selon la même règle : **non tranché** dans cette version ; les paliers 39/59/79 € restent l'hypothèse testée pendant les conversations (section 3.8). Le téléphone semble mieux renseigné en métropole (une seule métropole mesurée : **hypothèse**).
3. **SIRET retrouvé.** L'hypothèse de 85–90 % est atteinte en Côte-d'Or (89 %) et dans le Rhône (92 %), pas en Creuse (68 %). Contrôle manuel de 8 SIRET retrouvés : 8 corrects (échantillon trop petit pour conclure). **Constat nouveau :** 55 structures (10 + 5 + 40) n'ont pas reçu de SIRET parce que l'unité légale s'oppose à la diffusion commerciale de ses données Sirene. Faut-il aussi exclure ces cabinets du fichier ? **Avocat** (section 3.14).
4. **Nombre réel de sites distincts : 23 257** en France (30 266 structures du périmètre), contre 30 000–38 000 estimés d'après les fichiers concurrents (hypothèse infirmée). Les 47 000 « dentistes » d'easyfichiers comptent une autre unité (praticiens ou adresses, **non vérifié**).
5. **Paliers de prix comptés en sites distincts** (incohérence de la v4.1 corrigée : la section 0 parlait de sites, la section 3.8 de structures). Côte-d'Or (164) et Creuse (28) : palier petit ; Rhône (660) : palier moyen.
6. **Mode d'exercice renseigné** sur 100 % des lignes avec structure de l'extraction téléchargée. Le « mode d'exercice vide » de la v4.1 venait de l'API tabulaire de data.gouv.fr (section 3.4 corrigée).
7. **Premier différentiel** (19/11 → 20/11/2026, un jour, délai avant « disparu » non appliqué) : France 36 nouveaux, 13 déménagés, 26 disparus ; Côte-d'Or et Creuse 0, Rhône 1 / 1 / 1. Trop court pour tester « ≥ 1 nouvel installé par mois et par département » (hypothèse inchangée).
8. **BODACC (repère de test, toujours non livré)** : sur 12 mois, 3 créations classées « cabinet » sans SIREN dans le RPPS en Côte-d'Or, 0 en Creuse, 21 dans le Rhône (à vérifier à la main) ; concordance avec le différentiel et délais encore vides (un jour d'archive).
9. **Pipeline** : il lit bien les 3 fichiers TXT non zippés publiés depuis le 02/11/2026 (point « à vérifier » de la section 3.5 levé). Archive quotidienne du sous-ensemble dentistes, copie complète une fois par mois.
10. **Incohérence corrigée** : la v4.1 listait encore le téléphone comme condition d'arrêt (section 0) alors que sa section 6 et son changement n° 1 en faisaient un critère de recadrage. La v4.2 retient le **recadrage**.
11. **Prix d'une commande de plusieurs départements** (non tranché en v4.1) : calcul le plus favorable au client, soit en pratique un palier unique sur le total des sites, plafonné à 79 € HT (section 3.8).

Le reste de la v4.1 est conservé.

### Ce qui change par rapport à la v4 (conservé de la v4.1)

1. **Mesure réelle des contacts (22/11/2026).** Sur le RPPS ouvert, pour les chirurgiens-dentistes avec une structure : téléphone **31 %**, e-mail **4,4 %**, SIRET **62 %**, « Téléphone 2 » **0 %** (section 3.4). Le seuil de 50 % de téléphones posé comme hypothèse est donc dépassé dans le mauvais sens avant correction. Il n'est plus un arrêt à lui seul : il devient un critère à mesurer **après** correction.
2. **Plan de correction avec des sources gratuites seulement** : dédoublonnage par site avec propagation des contacts, SIRET via l'API Recherche d'entreprises, FINESS pour les centres, validation MX et de la numérotation ; lecture des sites de cabinets seulement après avis juridique. Les degrés attendus sont des **hypothèses** à mesurer sur un département pilote.
3. **Contacts « quand ils existent ».** La promesse de livrer téléphone et e-mail à tous les clients est maintenue, mais l'absence de valeur est affichée, jamais comblée par une valeur devinée. Chaque fichier porte un **tableau de remplissage**, une **source et une date par valeur** et une colonne de confiance.
4. **Argument de vente recentré** sur la fraîcheur, la zone et le rayon, les nouveaux installés et la transparence, pas sur le volume de contacts. Le prix est compté en **sites distincts**. **Risque nouveau** : des fichiers nationaux se vendent 79–99 € (d'après le rapport de recherche), ce qui peut rendre des paliers départementaux moins attractifs pour un client multi-départements (sections 3.8 et 3.11).
5. **Constats sur easyfichiers** (pages consultées le 22/11/2026) : fichier dentistes mis à jour le 20/11/2026 avec 47 188 adresses postales, 23 804 téléphones fixes, 1 111 mobiles, 44 300 dirigeants et 330 fax, **sans nombre d'e-mails affiché** ; aucun fichier dédié aux laboratoires de prothèses dans la catégorie Santé (section 3.10).
6. **Cohérence du périmètre** (incohérence de la v4 corrigée) : la jointure Sirene du lancement ne sert qu'à retrouver le SIRET. La date de création Sirene et BODACC ne sont pas livrées au lancement ; ils servent seulement de repères de test en J1 (sections 3.12 et 6).
7. **Juridique complété** : coordonnées de praticiens en nom propre, information individuelle (article 14), lecture des sites de cabinets, droit des bases de données, conditions de revente des API payantes (section 3.14). Recommandations CNIL du 12/06/2024 lues via le rapport de recherche (texte à relire).
8. **Hors périmètre confirmé** : Google Places (hors identifiant), Pages Jaunes, Doctolib, annuaire de l'Ordre, e-mails nominatifs devinés, API payantes avant avis juridique.

Le reste de la v4 (configurateur, modes, architecture, cadence, prix de base, contenus) est conservé.

### Ce qui change par rapport à la v3 (conservé de la v4)

1. **Configurateur.** Zone, période, filtres, colonnes, format et mode sont enregistrés dans une **spécification de segment** unique, exécutée par un seul moteur. Les trois modes (ponctuel, abonnement, alerte) en découlent (section 3.3 et 3.6).
2. **Livraison du périmètre complet.** Par défaut, le client reçoit toutes les structures de sa zone avec des colonnes indicatrices et filtre lui-même. Le prix suit la taille du périmètre, pas les filtres : plus simple, et le client ne rate aucun résultat.
3. **Période honnête.** Le RPPS ne contient aucune date d'installation. La période porte sur **« apparu dans nos données »**, depuis le début de votre archive. Avant cette date, les lignes sont du « stock ».
4. **Cadence.** Traitement **quotidien** : l'ANS indique que l'Annuaire Santé est mis à jour quotidiennement, mais la fréquence dépend de la source des données (section 3.5).
5. **Robustesse.** Contrôles avant publication, délai avant « disparu », table des identifiants déjà vus, journal de livraison, surveillance (section 3.6).
6. **Architecture backend.** Noyau complet et documenté (documentation d'API générée + README), droits par formule, commande en ligne d'abord, tests sur jeu réel, schéma de spécification versionné.
7. **Périmètre réduit au lancement.** Reportés ou retirés du premier lancement : score de priorité élaboré, date de création Sirene, signaux BODACC, jointure FINESS avancée, script d'appel, licences agences et groupements, espace client en libre-service, export national en libre-service (section 3.12).
8. **Produits simplifiés.** Trois modes seulement ; la fréquence (quotidienne, hebdomadaire, mensuelle) est un paramètre, pas un produit.
9. Les corrections de la v3 sont conservées (445 fermetures = déclaration parlementaire ; 11 400 €/an = un seul cas ; marge de 35 % non sourcée).

### Statut des points à vérifier

| # | Point | Statut |
|---|---|---|
| 1 | easyfichiers et autres loueurs | **Confirmé** (pages consultées le 22/11/2026) : « + de 47 000 dentistes », critère « Période de Création », cible explicite des laboratoires, dès 0,05 €/contact, minimum 79 € ; compteurs : 47 188 adresses postales, 23 804 téléphones fixes, 1 111 mobiles, 44 300 dirigeants, 330 fax, **aucun nombre d'e-mails affiché** ; pas de fichier dédié aux laboratoires de prothèses dans la catégorie Santé. **Non vérifié** : CGV, droits d'usage, grille dégressive, option e-mail |
| 2 | Champs RPPS | **Confirmé** (DSFT v3.1) : téléphone 1 et 2, fax, email de la structure ; aucune date ; « Code département » non rempli ; SIRET seulement pour certaines structures. **Mesuré le 22/11/2026** : téléphone 31 %, e-mail 4,4 %, SIRET 62 % des lignes avec structure ; « Téléphone 2 » vide ; mode d'exercice renseigné sur 100 % des lignes de l'extraction ; en sites distincts (France) : téléphone 19,8 %, e-mail 4,9 %, SIRET 48,7 % (section 3.4) |
| 3 | Fréquence de mise à jour | **Confirmé** : l'ANS indique une mise à jour quotidienne de l'Annuaire Santé ; la fréquence dépend de la source des données. Extractions « stock » (pas de fichier de différences). **Mesuré le 24/11/2026** ([historique data.gouv.fr](https://www.data.gouv.fr/api/1/activity/?related_to=69025e6c73d1f9b79ca3c365)) : extractions publiées 66 jours sur 80, jusqu'à 3 jours sans publication, le plus souvent entre 11 h 30 et 13 h 50 UTC ; pas de versions antérieures conservées (v4.8) |
| 4 | BODACC, FINESS, Sirene | **Partiellement confirmé** (BODACC : API gratuite, Licence Ouverte 2.0). **Confirmé le 03/12/2026** : Sirene publie chaque mois le fichier des liens de succession entre établissements, en CSV jusqu'au 01/01/2027 puis en parquet ([Insee](https://www.insee.fr/fr/information/3591226)) ; FINESS : 3 107 maisons de santé (catégorie 603) dans l'extraction du 12/05/2026, extraction TXT plus mise à jour sur data.gouv.fr. Conditions d'usage des API **non vérifiées** |
| 5 | Anti-cadeaux | **Seuils confirmés**. L'UNPPD questionne le scanner « mis à disposition ». Cas du prestataire et de la remise : **avocat** |
| 6 | CNIL / RGPD | **Confirmé** : B2B possible sur l'intérêt légitime si l'objet est en rapport avec la profession, avec information et opposition ; le consentement préalable au démarchage téléphonique (11/08/2026) vise les consommateurs. **Lu via le rapport de recherche** : recommandations CNIL du 12/06/2024 (intérêt légitime dans la quasi-totalité des cas ; information de l'article 14 requise) ; texte intégral à relire |
| 7 | Charte RPPS | **Non lue** ; les CGU de l'Annuaire Santé (Licence Ouverte 2.0, mention « RPPS » et date obligatoires) sont connues par le rapport de recherche |
| 8 | Marché | **Partiellement confirmé** : enquête de branche UNPPD/Xerfi/AG2R. **Non trouvé** : budgets commerciaux des labos, nombre de labos par dentiste récent |
| 9 | Consentement à payer | **Non vérifiable** sur sources ; indices : mission freelance à moins de 500 €, listes à quelques dizaines d'euros |
| 10 | Sources gratuites de correction (API Recherche d'entreprises, Sirene, FINESS) | **Confirmé par le rapport de recherche** : Sirene ne fournit ni téléphone ni e-mail ; FINESS fournit téléphone et SIRET pour les établissements ; API gratuite limitée à 7 requêtes/s par IP. **Mesuré le 22/11/2026** (21, 23, 69) : 313 SIRET retrouvés ; FINESS n'ajoute ni téléphone ni SIRET aux centres déjà dans le RPPS ; 55 structures écartées pour opposition à la diffusion commerciale (section 3.4). **Ajouté le 23/11/2026** : annuaire santé Ameli (CNAM, Licence Ouverte 2.0), téléphone de 69 % des lignes « Dentistes » ; FINESS – Structures (ANS, quotidien) : +1 téléphone de centre, standard du gestionnaire pour 1 101 centres. ROR : 3 centres dentaires sur 145 en PACA, écarté |
| 11 | Taux de couverture après correction | **Mesuré le 22/11/2026** en sites distincts : SIRET 89 % / 68 % / 92 % (21 / 23 / 69 ; hypothèse 85–90 %) ; téléphone 13,4 % / 17,9 % / 42,3 % sans Ameli ; e-mail 3,5–7,1 %. **Mesuré le 23/11/2026** avec l'annuaire santé Ameli : téléphone **66,5 % / 85,7 % / 88,4 %**, France 77,4 % des sites, 78,4 % avec les règles de la v4.7 ; numéro identique au RPPS dans 88,4 % des cas comparables. **Reste une hypothèse** : e-mail 15–25 % avec la lecture des sites de cabinets (après avis juridique) |
| 12 | Revente de données d'API payantes ; lecture des sites de cabinets ; revente des téléphones de l'annuaire Ameli (v4.5) ; lecture des sites des organismes gestionnaires et fichiers transmis par eux (v4.6) | **Non vérifié** : avocat |

---

## 1. Confirmation de l'occupation et de la certification

| Élément | Constat | Source |
|---|---|---|
| RNCP42629 | Niveau 6. Certificateurs : UNPPD, Association O.R.T., Académie d'Art Dentaire. Enregistrement jusqu'au 17/07/2029 | [France compétences](https://www.francecompetences.fr/recherche/rncp/42629) |
| ROME J1410 | Définition fournie par l'utilisateur ; fiche France Travail non relue directement | [France Travail](https://candidat.francetravail.fr/metierscope/fiche-metier/J1410) |
| Cohérence | **Correspondance plausible** | — |

Le rôle retenu (curation de données et de contenus pour la prospection) applique directement les compétences de développement commercial et de communication d'un laboratoire, sans qualification de leads.

---

## 2. Idées candidates et choix

| Idée | Total /35 | Sort |
|---|---|---|
| C1 Nouveaux prescripteurs (prospection) | 32 | **Retenue, adaptée en v3 et v4** : fichier configurable + contenus |
| C2 Registre certificats CE / FDS (MDR) | 27 | Tuée : ROI non chiffrable |
| C3 Comparateur zircone / consommables CFAO | 27 | Non retenu |
| C4 Finder de bibliothèques implantaires | 26 | Probablement fatal (exocad Library Finder gratuit) |
| C5 Kit conformité cobalt CMR | 26 | Probablement fatal (usage ponctuel) |

---

## 3. Les sections du format GO (v4.1)

### 3.1 Problème

- **Tâche.** Un acteur de la prospection pour un labo (gérant, agent, freelance, commercial) doit trouver des cabinets dentaires dans une zone, savoir lesquels sont nouveaux ou plus gros, disposer de coordonnées exploitables et suivre ses contacts.
- **Information manquante.** Le RPPS ouvert est gratuit mais brut : fichiers nationaux volumineux, plusieurs lignes par praticien, SIRET absent pour les cabinets individuels ou de groupe, aucune date d'installation. Les fichiers du commerce (Sirene) ne disent pas libéral/salarié, remplaçant ou centre de santé.
- **Comment les labos prospectent aujourd'hui** (rapport de recherche) : la relation, la compétence, la proximité et la durée comptent plus que le prix (décision 03-D-52 du Conseil de la concurrence, source ancienne) ; l'essai est le levier visible (« trois premiers cas » chez Dentaixel, « premier cas offert » chez Labora Dental, scanner intra-oral mis à disposition chez LABO ONE et Jasper), pratique que l'UNPPD questionne ; puis le téléphone et le terrain par un commercial (annonce EVI LAB ; mission freelance de prise de rendez-vous à moins de 500 €) ; dans les petits labos, c'est le gérant qui prospecte. Aucun budget commercial chiffré de labo n'a été trouvé.
- **Coût aujourd'hui.** Fichier easyfichiers : 79 € HT minimum, dès 0,05 €/contact. Lettre verte : 1,52 € en 2026, 1,67 € au 01/01/2027. Temps du gérant : **hypothèse** de 3 h/mois à ≈ 31,5 €/h chargées.
- **Contexte de marché.** Enquête de branche UNPPD/Xerfi/AG2R (données 2024, publiée le 08/01/2026) : 2 695 entreprises (−14 %), 88 % de TPE, CA de 1,515 Md€ hors importateurs (−6,2 %), 86 % équipées en CAO, **63 % des dirigeants envisagent de transmettre** (73 % entre 6 et 9 salariés). « 445 laboratoires fermés entre 2023 et 2024 » est une déclaration parlementaire (JO du 27/01/2026) ; l'UNPPD parle de 800 entreprises perdues en deux ans (Sénat, 27/11/2025) puis de « près de 1 000 » (octobre 2026) : chiffres non indépendants. Cible (**mon calcul, approximatif**) : environ 1 300 entreprises de 3 à 9 salariés, dont une partie seulement en croissance.

### 3.2 Clients et modèle par segment

Le moteur est le même ; le **format, la fréquence et le prix** changent.

| Segment | Besoin | Livrable et modèle | Statut |
|---|---|---|---|
| **Gérant d'un petit labo (3–9 salariés)** | Cabinets près de chez lui, sans traiter de données brutes | Fichier par département ou rayon, contacts inclus, achat ponctuel puis abonnement ou alerte à petit prix | Cible principale ; décide seul (**hypothèse**) |
| **Labo avec commerciaux** | Multi-départements importable dans un CRM, à jour | Abonnement par zone ou région, tarif plus élevé | Hypothèse |
| **Agent, VRP multicarte, freelance** | Liste pour son territoire | Achat ponctuel par zone ou lot régional, prix bas | Hypothèse |
| **Prestataire de prise de rendez-vous** | Listes fraîches et régulières, téléphones normalisés, liste d'opposition à jour | Abonnement ou alerte avec **licence multi-clients** (100–200 €/mois, hypothèse) ; source de retours d'erreurs | Hypothèse |
| **Agence de communication dentaire** | Données à intégrer à leurs offres | Licence ou marque blanche, sur devis | Hors premier lancement |
| **Groupements et syndicats** | Un service pour leurs adhérents | **Canal de diffusion**, remise pour les membres | Hors premier lancement |

**Priorité :** (1) gérants et indépendants ; (2) prestataires de prise de rendez-vous pour le récurrent ; (3) labos avec commerciaux ; (4) agences et groupements après les premières ventes.

### 3.3 Offre et configurateur

**Un fichier de données configurable et des contenus, pas un service d'exécution.**

**Paramètres du configurateur (v1, volontairement limités) :**

| Paramètre | Options |
|---|---|
| **Zone** | Un ou plusieurs départements ; une région ; **rayon** autour d'un code postal ; **national sur licence uniquement** (pas en libre-service) |
| **Période** | « Apparu dans nos données entre deux dates » (depuis le début de l'archive) ; ou tout le stock. Le client voit « archive disponible depuis le … » |
| **Filtres** (≈ 6 maximum) | Type de structure (individuel, groupe, société, centre) ; taille (nb de praticiens) ; statut (nouveau, déménagé, disparu) ; avec téléphone ; avec email ; spécialités à exclure |
| **Colonnes et format** | Jeu standard ou prêt pour un CRM ; CSV, Excel ou Google Sheets |
| **Mode** | **Achat ponctuel** · **Abonnement** · **Alerte**, avec la fréquence (quotidienne, hebdomadaire, mensuelle) comme paramètre |
| **Autre besoin** | Champ libre. Il sert d'étude de marché, pas de commande sur mesure |

**Livraison par défaut : tout le périmètre**, avec des colonnes indicatrices. Le client filtre lui-même dans son tableur. Les filtres servent surtout aux abonnements et aux alertes (liste des seuls changements).

**Préréglages par type de client** (modifiables) : petit labo (rayon de 40 km, nouveaux et groupes), prestataire (département avec téléphone), labo avec commerciaux (région, tous les statuts).

**Aperçu avant paiement :** nombre de **sites distincts**, part avec téléphone et avec email (avec la source de chaque donnée), prix, quelques lignes masquées, date des données. Aucune donnée complète n'est livrée avant le paiement.

**Offres :**
1. **Extrait gratuit** : 20 lignes de la zone du labo, mention « Source : RPPS – date », 1 courrier modèle, tableau de suivi vide.
2. **Fichier ponctuel** : périmètre choisi, prix selon la taille (paliers comptés en **sites distincts**), avec un **tableau de remplissage** par champ (téléphone, e-mail, SIRET) et par source.
3. **Abonnement ou alerte** : changements du périmètre selon la fréquence choisie, liste d'opposition à jour.
4. **Licence multi-clients** (prestataires, agences) : sur devis.
5. **Contenus** (section 3.7).

**Droits par formule :** le backend sait gérer beaucoup de zones et de filtres, mais la formule du client autorise un sous-ensemble (par exemple, national et exports de très grande taille seulement sur licence). Le refus est la règle par défaut.

**Exclus :** appels et qualification de leads, envois au nom du labo, garantie de clients, tout avantage au dentiste, adresses MSSanté, données patients, scraping contraire aux conditions d'utilisation, offres d'essai rédigées par défaut.

### 3.4 Données : état du fichier exemple et compléments

#### Fichier exemple `sites_21.csv` (extraction du 19/11/2026, Côte-d'Or)

| Mesure | Valeur |
|---|---|
| Structures | 216 (dont ≈ 98 à Dijon, code postal 21000) |
| Praticiens / décideurs nommés | 328 / 251 |
| Types | 103 sociétés d'exercice, 56 cabinets individuels, 52 cabinets de groupe, 5 centres de santé |
| Structures de ≥ 3 praticiens | 17 |
| Statut | « non comparé » sur toutes les lignes |
| Communes vides | 30 (14 %) |
| Lignes sans SIRET | 108 (50 %) : normal, le SIRET n'est présent que pour certaines structures |
| Adresses partagées par plusieurs structures | 38 |
| Praticiens présents dans plusieurs structures | 9 |
| Spécialité renseignée | 8 lignes |
| Téléphone, email | Absents du CSV ; colonnes à ajouter depuis l'extraction (taux national mesuré ci-dessous) |

**Piste à tester (hypothèse) :** les lignes sans commune ont presque toutes des identifiants de structure élevés, donc probablement récents. Seul le différentiel le confirmera.

#### Taux de remplissage du RPPS (mesuré le 22/11/2026)

**Méthode.** API tabulaire de data.gouv.fr sur la ressource « ps-libreacces-personne-activite » (dernière mise à jour affichée : 20/11/2026 ; 2 318 377 lignes au total), profession « Chirurgien-Dentiste » (code 40). Les comptages portent sur des **lignes d'activité**.

| Mesure (France entière) | Lignes | Taux |
|---|---|---|
| Lignes chirurgien-dentiste | 75 999 | — |
| … avec structure rattachée | 60 018 | 79 % des lignes |
| … avec téléphone de la structure | 18 742 | **31 %** des lignes avec structure |
| … avec e-mail de la structure | 2 635 | **4,4 %** des lignes avec structure |
| … avec « Téléphone 2 » | 0 | 0 % |
| … avec SIRET du site | 37 063 | **62 %** des lignes avec structure |

**Côte-d'Or (estimation).** 401 lignes pour les codes postaux 21000 à 21999 (filtre par plage) : 81 avec téléphone (20 %), 24 avec e-mail (6 %). Chiffre non comparable aux 216 structures de `sites_21.csv`, qui sont regroupées par structure.

**Limites.** Lignes d'activité, pas praticiens ni structures : un praticien dans deux structures compte deux fois. Le mode d'exercice paraissait vide via l'API tabulaire ; il est renseigné sur 100 % des lignes avec structure de l'extraction téléchargée (mesuré le 22/11/2026, Phase A) : libéraux et salariés peuvent être séparés. La validité des numéros n'est pas vérifiée. Les taux sont bas parce que l'ANS ne publie pas les coordonnées de correspondance des praticiens en libre accès.

#### Remplissage par structure et par site (mesuré le 22/11/2026, Phase A)

**Méthode.** Extraction téléchargée du 20/11/2026 ; périmètre : cabinets individuels, cabinets de groupe, sociétés d'exercice, centres de santé (secteurs SA05, SA07, SA08, SA09). Un **site distinct** regroupe les structures de même SIRET ou de même adresse normalisée avec numéro de voie ; un site « a » un champ si l'une de ses structures l'a. Détail : `plans/phaseA-mesures.md`.

| RPPS seul | Côte-d'Or (21) | Creuse (23) | Rhône (69) | France |
|---|---|---|---|---|
| Structures / sites distincts | 216 / 164 | 30 / 28 | 928 / 660 | 30 266 / 23 257 |
| Téléphone (sites) | 13,4 % | 17,9 % | 42,3 % | 19,9 % |
| E-mail (sites) | 5,5 % | 7,1 % | 3,5 % | 4,9 % |
| SIRET (sites) | 54,3 % | 28,6 % | 67,6 % | 48,7 % |

Les taux par site sont nettement plus bas que les taux par ligne d'activité (téléphone 31 %). Explication probable (**hypothèse**) : les lignes avec téléphone sont surreprésentées dans les grandes structures et hors du périmètre (hôpitaux, établissements).

**Nombre de sites distincts : 23 257** (France, mesuré), contre 30 000–38 000 estimés d'après les fichiers concurrents dans la v4.1.

#### Colonnes du fichier livré (périmètre complet)

Identité et lieu : `id_structure`, `type_structure`, `raison_sociale`, `enseigne`, `adresse`, `code_postal`, `commune`, `siret`, `source_siret`, `finess_site`, `groupe_id` (dédoublonnage).
Personnes : `praticiens`, `nb_praticiens`, `nb_decideurs`, `specialites`.
Contacts : `telephone`, `email`, `site_web`, `source_telephone`, `source_email`, `date_verification_contact`, `confiance_contact` (A : source officielle ; B : site du cabinet ou vérification manuelle sourcée, v4.6 ; C : autre), `gestionnaire` et `telephone_gestionnaire` (centres de santé, v4.6), `email_mx_ok`. `telephone_2` est retiré du jeu standard (vide dans le RPPS).
Statut et dates : `statut` (nouveau, existant, déménagé, détachée depuis la v4.10 ; depuis la v4.11, « nouveau » = cabinet nouveau seulement, voir section 0), `apparu_le`, `derniere_presence_rpps` (v4.10), `derniere_verification`, `source_et_date`. Depuis la v4.9, un changement d'identifiant RPPS (même praticien, même adresse) ne rend pas une structure « nouvelle » et ne change pas sa date `apparu_le`. Depuis la v4.10, une structure retirée du RPPS dont un décideur reste inscrit en libéral sans structure est livrée avec le statut « détachée », l'adresse de sa dernière présence et la date de cette extraction (`derniere_presence_rpps`). Les structures disparues ne sont pas livrées ; elles sont suivies dans l'historique.
Indicateurs : `est_groupe`, `est_centre`, `a_telephone`, `a_email`, `distance_km` (si rayon), `geocode_ok`.
Événement (v4.13, en tête du fichier) : `evenement`, `priorite`, `que_faire`, `sous_type`, `id_evenement`, `praticien_concerne` (nom seulement), `ancien_cabinet`, `telephone_ancien_cabinet`, `contexte_exercice`, `fiabilite`, `valide_jusqu_au` ; feuille « Changements » (une ligne par événement).

#### Compléments à produire

| Donnée | Comment | Priorité |
|---|---|---|
| Téléphone et email de la structure | Reprendre les colonnes de l'extraction (taux **mesurés**, ci-dessus) ; normaliser (+33, format E.164) ; valider la syntaxe puis l'enregistrement MX des e-mails (l'ANS signale quelques adresses mal formatées) | 1 |
| Statut nouveau / existant / déménagé | Différentiel entre extractions archivées | 1 |
| Date d'apparition et dernière vérification | Issues de l'archive quotidienne | 1 |
| Commune vide | Reconstituer à partir du code commune ou du code postal | 2 |
| Coordonnées GPS, distance | Géocodage en lot avec l'API de géocodage de l'État (**à vérifier**), repli sur le code postal pour les lignes non localisées | 2 |
| Doublons et **propagation des contacts** | Regrouper par site (SIRET, sinon adresse normalisée + identifiant de structure) ; propager à toutes les lignes du site un téléphone ou un e-mail présent sur une seule ; compter les **sites distincts** | 1 |
| Score de priorité simple | Taille, type de structure, statut (version élaborée reportée) | 3 |
| SIRET manquant | API Recherche d'entreprises (gratuite, 7 requêtes/s) : nom de la structure ou du praticien + commune + NAF 86.23Z ; n'accepter qu'un résultat **unique, actif**, dont l'adresse géocodée est proche de celle du RPPS (seuil à calibrer) | 1 |
| Téléphone des centres de santé | Jointure FINESS (téléphone, SIRET) ; ne concerne pas les cabinets libéraux | 2 |
| Standard de l'organisme gestionnaire (v4.6) | FINESS – Structures : entité juridique du centre et son téléphone ; colonne séparée, jamais dans `telephone` | 2 |
| Vérification manuelle (v4.6) | `data/contacts-manuels.csv` : site de l'organisme gestionnaire, fichier transmis avec autorisation écrite, retour client ; confiance B ; expiration 6 mois (**hypothèse**) ; **sites des gestionnaires et fichiers : à faire valider par un avocat** | 2 |
| Téléphone manquant (v4.5) | Annuaire santé Ameli (CNAM, Licence Ouverte 2.0, hebdomadaire) : praticien retrouvé par nom, premier prénom et code postal, adresse concordante avec le RPPS ; plusieurs numéros différents = aucun, sauf un seul fixe parmi des mobiles (v4.7) ; adresse RPPS vide : numéro unique du praticien au même code postal (v4.7) ; centres de santé par numéro FINESS ; **réutilisation à faire valider par un avocat** | 1 |
| E-mail et site web des cabinets | Lecture des pages « contact » et « mentions légales » des sites ; **seulement après avis juridique** ; test sur un échantillon du département pilote ; robots.txt, 1 requête/s par domaine ; aucune adresse nominative ou devinée | 3 |

**À ne pas chercher à compléter :** les SIRET de dentistes en nom propre masqués par la diffusion partielle de Sirene (limite structurelle), spécialité (peu renseignée par nature), adresses MSSanté (exclues), matériel du cabinet (non disponible en données ouvertes).


#### Degré de correction avec des sources gratuites (attendu en v4.1, mesuré en Phase A le 22/11/2026)

| Étape gratuite | Effet attendu (v4.1) | Mesuré (sites distincts, 21 / 23 / 69) |
|---|---|---|
| Dédoublonnage et propagation intra-site | Gain de téléphones et d'e-mails, non chiffré | Aucun gain par site ; au niveau des structures, +123 téléphones et +41 e-mails (France). Propagation seulement entre structures liées (même SIRET, ou même adresse et un praticien commun) |
| SIRET par l'API Recherche d'entreprises | De 62 % à environ 85–90 % ; plafond : dentistes en nom propre masqués | 54 → 89 % / 29 → 68 % / 68 → 92 % ; 313 SIRET acceptés, 55 structures écartées pour opposition à la diffusion commerciale ; seuil de concordance d'adresse : **hypothèse** ; 8 contrôles manuels sur 8 corrects |
| FINESS pour les centres de santé | Téléphone et SIRET des centres seulement (une analyse secondaire du 02/11/2026 relève un téléphone sur 84 % des structures FINESS) | **0 téléphone, 0 SIRET** ajoutés : les centres sans valeur RPPS n'en ont pas dans FINESS |
| Validation MX et numérotation | Retire les valeurs invalides, n'en ajoute pas | Retire très peu (France : téléphone 19,9 → 19,8 % des sites) |
| Lecture des sites de cabinets (après avis juridique) | E-mail de 4,4 % à environ 15–25 % ; les vendeurs de fichiers affichent 16–18 % | Non testé (avis juridique d'abord) ; **hypothèse** |
| Téléphone avec les seules sources gratuites | **Inconnu** ; 55–70 % annoncés avec une API payante, non retenue au lancement | 13,4 % / 17,9 % / 42,3 % : **aucun gain** ; sous le seuil de recadrage en 21 et 23 |
| FINESS – Structures, flux quotidien (v4.6, mesuré le 23/11/2026) | Non prévu | +1 téléphone de centre (France) ; standard du gestionnaire pour 1 101 centres, **non compté** |
| ROR, données publiques (v4.6) | Non prévu | 3 centres dentaires sur 145 en PACA, 0 en Bourgogne-Franche-Comté : écarté |
| Annuaire santé Ameli (v4.5, mesuré le 23/11/2026) | Non prévu en v4.1 | **66,5 % / 85,7 % / 88,4 %** ; France 19,8 → 77,4 % (78,4 % en v4.7) ; numéro identique au RPPS dans 88,4 % des 3 016 cas comparables ; avis juridique avant toute vente |

**Hors périmètre (v4.1) :** API payantes (societe.com, Pappers) avant avis juridique sur la revente des contacts ; Google Places (seul l'identifiant du lieu est stockable) ; Pages Jaunes, Doctolib et annuaire de l'Ordre ; OpenStreetMap (licence ODbL, partage à l'identique) ; adresses nominatives devinées ; boîtes MSSanté.

**Mise à jour des contacts pour tous les clients :** base officielle quotidienne ; **retours des clients** (numéros faux, cabinets fermés, oppositions) réinjectés dans le fichier maître ; contrôles techniques sans contact (syntaxe, format, enregistrement MX) ; pas de mélange avec des fichiers achetés dont la licence interdit la revente ; la lecture des sites de cabinets n'est ajoutée qu'après avis juridique. Email et téléphone sont livrés **à tous les clients quand ils existent**, avec leur source et un rappel de conformité ; l'absence de contact est indiquée.

**Indicateurs de qualité :** % de lignes avec téléphone et email **par source**, % de SIRET retrouvés, % d'e-mails valides (MX), taux de retours d'erreur, ancienneté moyenne des lignes.

### 3.5 Cadence et fraîcheur

**Principe :** le traitement est **quotidien** et **incrémental** ; la **livraison** suit le rythme choisi par le client.

- L'ANS indique que les données de l'Annuaire Santé sont mises à jour quotidiennement, mais précise que la fréquence dépend de la source des données. **Mesuré le 24/11/2026 :** les extractions sont publiées sur data.gouv.fr **66 jours sur 80** (04/09 → 22/11/2026), sans calendrier régulier, avec jusqu'à 3 jours d'écart, le plus souvent entre 11 h 30 et 13 h 50 UTC, parfois le soir ; chaque publication remplace la précédente, sans versions conservées ([historique d'activité](https://www.data.gouv.fr/api/1/activity/?related_to=69025e6c73d1f9b79ca3c365)). Aller plus vite qu'une fois par jour n'apporte rien ; aller plus lentement fait perdre de la fraîcheur et de la précision sur la date d'apparition.
- Les extractions sont des extractions « stock » : elles contiennent toutes les données, sans fichier de différences. Le calcul des changements est à votre charge.
- Depuis le 02/11/2026, les extractions sont accessibles uniquement sur data.gouv.fr ; la version ZIP s'arrête fin 2026. **Vérifié le 22/11/2026 (Phase A) :** le pipeline lit les 3 fichiers TXT non zippés. L'API tabulaire de data.gouv.fr (utilisée pour la mesure du 22/11/2026) permet aussi des comptages sans télécharger le fichier d'environ 833 Mo.

| Tâche | Fréquence |
|---|---|
| Téléchargement et détection de changement (date amont, puis taille et sha1 publiés par data.gouv.fr) | Vérification toutes les 2 h ; téléchargement seulement si nouvelle publication (v4.8) |
| Normalisation, différentiel, événements | Quotidienne, sur les lignes modifiées |
| Géocodage et validation des contacts | Immédiate pour les lignes nouvelles ou modifiées ; contrôle complet mensuel |
| Correction gratuite (SIRET, FINESS, MX) | Sur les lignes nouvelles ou modifiées, dans la limite des débits des API (7 requêtes/s pour l'API Recherche d'entreprises) ; passe complète mensuelle |
| Alertes | Évaluées juste après le traitement quotidien, envoyées le jour même |
| Abonnements | Au rythme choisi, construits à la volée à partir de l'historique |
| Achat ponctuel | Sur l'état du jour, avec la mention « données du [date] » |

**Promesse commerciale (hypothèse à tester) :** « jusqu'à 24 à 48 heures après la publication de l'ANS ». Le délai d'inscription à l'Ordre n'est pas connu. Heure de publication et cadence de BODACC, FINESS et Sirene : non vérifiées.

**Archivage :** conserver chaque jour le sous-ensemble des chirurgiens-dentistes (volume réduit, **hypothèse**) et le fichier brut complet une fois par mois. Archiver **plus souvent que l'on ne livre** permet de dater l'apparition (« apparu entre le 3 et le 10 décembre »). **Machine éteinte ou arrêt en cours de téléchargement (v4.8) :** au redémarrage, la publication du moment est archivée et l'historique reprend à partir de la dernière extraction valide ; les publications parues pendant l'arrêt sont perdues (data.gouv.fr ne les garde pas), ce qui ne coûte que la précision des dates et les événements brefs. La couverture des publications est mesurée à chaque archivage à partir de l'historique d'activité de data.gouv.fr.

### 3.6 Architecture technique et robustesse

#### Couches

```text
Sources : RPPS (data.gouv.fr) · FINESS · BODACC · Sirene, BAN
        │
Ingestion et archivage       snapshots datés, jamais écrasés
        │
Normalisation et enrichissement   doublons, commune, GPS, SIRET, contacts, sources
        │
Base : table courante + historique des changements
        │
Moteur de segments  ◄── Configurateur (aperçu et prix)
        │
Modes : achat ponctuel · abonnement · alerte
        │
Livraison, facturation, conformité   fichier, paiement, liste d'opposition
```

#### Spécification de segment (exemple, schéma versionné)

```json
{
  "version": 1,
  "zone": {"type": "rayon", "code_postal": "21000", "km": 40},
  "periode": {"type": "apparus_entre", "du": "2026-11-01", "au": "2026-11-30"},
  "filtres": {
    "types_structure": ["societe", "groupe", "centre"],
    "taille_min": 2,
    "statuts": ["nouveau", "demenage"],
    "avec_telephone": true,
    "avec_email": false,
    "exclure_specialites": ["ODF"]
  },
  "colonnes": "standard",
  "format": "csv",
  "mode": {"type": "alerte", "frequence": "quotidienne"}
}
```

Les autres types de zone sont `departements` (liste de codes), `region` et `national` (licence). Les trois modes partagent cette spécification : ponctuel = exécution unique ; abonnement = exécution planifiée (fichier complet ou changements) ; alerte = exécution planifiée sur les événements depuis la dernière livraison, envoi seulement si le résultat n'est pas vide.

#### Modèle de données (tables principales)

| Table | Rôle |
|---|---|
| `snapshot` | Extraction datée : source, empreinte, nombre de lignes |
| `structure`, `praticien`, `praticien_structure` | État courant normalisé, avec `first_seen`, `last_seen`, statut |
| `evenement` | Changement détecté : nouveau cabinet, rattachée et changement administratif (v4.11), nouveau praticien, succession (v4.9), déménagé, détachée (v4.10), disparu, contact modifié, avec les deux extractions qui l'encadrent |
| `ids_vus` | Tous les identifiants déjà observés (évite de présenter un retour comme un nouvel installé) |
| `geo_commune` | Commune, département, région, coordonnées (zones et rayon) |
| `enrichissement` | Valeur ajoutée à une structure : champ, valeur, **source**, méthode, date, confiance (A/B/C). Sépare la donnée d'origine RPPS de la donnée enrichie |
| `client`, `commande`, `abonnement` | Clients, spécifications, version du schéma, extraction utilisée, prix, prochain envoi |
| `livraison`, `livraison_ligne` | Journal : fichiers livrés, empreinte, cabinets déjà envoyés (anti-doublon des alertes) |
| `opposition` | Personnes ou structures à ne plus contacter, appliquée à chaque export |
| `droits_formule` | Zones, filtres et volumes autorisés par formule |

#### Garde-fous de robustesse

1. **Contrôles avant publication :** fichier conforme à la taille et à la somme sha1 publiées par data.gouv.fr (v4.8 ; un écart bloque l'archivage, sauf si deux téléchargements complets donnent le même fichier : il est alors archivé avec la mention « discordant »), nombre de lignes cohérent, chute anormale bloquante, schéma de colonnes toléré (l'ANS peut en ajouter).
2. **Délai avant « disparu » :** 3 extractions consécutives d'absence (**hypothèse**). Comme l'ANS ne publie pas tous les jours (v4.8), cela représente 3 à 6 jours calendaires environ. Depuis la v4.9, une structure n'est « disparue » que si **aucune autre ne la reprend** : l'ANS change parfois l'identifiant d'un cabinet ou le scinde en une structure par praticien ; la reprise (même praticien décideur, nouvelle structure dans les 3 extractions ou structure existante à la même adresse) est un événement « succession », pas une disparition suivie d'une apparition. Depuis la v4.10, une structure dont un décideur reste inscrit en libéral **sans structure** (ou avec une ligne vide) est « détachée », pas disparue. Elle reste livrée avec son adresse de dernière présence. Si le décideur est rattaché plus tard à une nouvelle structure, c'est une succession, quel que soit le délai. Elle ne devient « disparue » que lorsque sa ligne sans structure prend fin sans rattachement. Depuis le 26/11/2026, le détail d'un « disparu » dit ce que deviennent ses décideurs (ses praticiens s'il n'en a pas) : toujours libéral ailleurs, salarié seulement, ou plus aucune activité au RPPS ; le RPPS ne donne pas la cause (retraite, vente, changement de lieu). Depuis la v4.11, une structure jamais vue n'est un « nouveau cabinet » que si un praticien y devient décideur libéral à une adresse où il ne l'était pas ; sinon elle est « rattachée » (un décideur était libéral sans structure la veille) ou « changement administratif » (décideur déjà décideur à la même adresse), et livrée « existant ». « Nouveau praticien » : absent de toute ligne du RPPS auparavant.
3. **Table des identifiants vus :** un professionnel qui se réinscrit à son ordre réapparaît dans le RPPS ; il ne doit pas être traité comme nouveau.
4. **Journal de livraison et idempotence :** une alerte ne renvoie jamais le même cabinet ; un traitement relancé après une panne ne crée pas de doublons.
5. **Surveillance :** alerte pour l'auteur si la dernière extraction archivée a 5 jours ou plus (écart le plus long observé : 3 jours sans publication, v4.8 ; seuil **hypothèse**) ou si le dernier archivage a échoué ; état visible (« dernière extraction le … »).
6. **Reproductibilité :** chaque fichier livré porte l'identifiant de commande, la date de l'extraction et la version de la spécification.
7. **Tests sur un jeu réel** (extrait de la Côte-d'Or) pour le différentiel, les zones et le rayon.
8. **Enrichissement prudent :** colonnes d'origine RPPS séparées des colonnes enrichies (le code des relations entre le public et l'administration interdit d'altérer ou de dénaturer les données publiques) ; rapprochement automatique accepté seulement sur résultat unique et adresse concordante ; limites de débit, robots.txt et pause entre requêtes respectés ; valeur douteuse = non livrée.

#### Principes du backend

- **Noyau complet, fonctions limitées :** les capacités (zones, filtres, modes, prix, journal, opposition) sont construites une fois ; les fonctions exposées dépendent de la formule (section 3.3).
- **API d'abord, documentée automatiquement :** documentation d'API générée à partir du code (le frontend la lit directement, un outil sans code aussi), plus un **README** qui décrit les concepts, des exemples complets de spécification, les codes d'erreur, les limites d'usage, la cadence et la conformité. Un README seul se périme.
- **Opérations principales :** aperçu de segment (comptage, prix, échantillon masqué), création de commande, téléchargement par lien signé à durée limitée, création d'abonnement ou d'alerte, état du système, liste des zones, droits de la formule.
- **Commande en ligne d'abord :** les mêmes opérations sont disponibles par scripts (`ingest`, `diff`, `preview`, `export`, `run-alerts`), ce qui permet de vendre avant d'avoir un frontend.
- **Schéma de spécification versionné** : les anciennes commandes restent lisibles.

#### Frontend (par étapes)

| Étape | Contenu |
|---|---|
| 0 | Formulaire simple (Google Forms ou Tally) qui produit la spécification ; l'auteur lance les scripts ; lien de paiement |
| 1 | Formulaire web avec aperçu et prix automatique, paiement en ligne |
| 2 | Abonnements et alertes planifiés |
| 3 | Espace client en libre-service, seulement si les ventes le justifient |

#### Stack (pistes, à valider)

Python (libphonenumber pour les téléphones, Base Adresse Nationale pour les adresses) ; fichiers Parquet avec DuckDB pour les données ; Postgres ou SQLite pour clients, commandes et spécifications ; Stripe (paiement ponctuel et abonnements ; 2,8 % + 0,25 € pour une carte d'entreprise, 1,5 % + 0,25 € pour une carte EEE standard) ; tâches planifiées ; stockage de fichiers avec liens signés ; facturation compatible facture électronique (réception obligatoire depuis le 01/09/2026, émission pour les TPE au 01/09/2027) ; micro-entreprise (plafond 83 600 €, franchise de TVA jusqu'à 37 500 € ; pistes, pas un conseil).

### 3.7 Contenus et documents minimaux

| # | Document | Format | Contenu minimal |
|---|---|---|---|
| C1 | **Courriers par déclencheur** | Texte modifiable + PDF | 3 modèles : nouvel installé, cabinet de groupe, centre de santé. **Aucune offre d'essai, aucun cadeau, aucun avantage.** Mention d'information (source RPPS), moyen d'opposition, **code à citer** (ex. « DIJ-01 ») |
| C2 | **Tableau de suivi** | Google Sheet | Cabinet, praticien, statut, date du dernier contact, canal, prochaine relance, source (« comment nous avez-vous connus ? »), opposition reçue, notes ; onglet de synthèse. Aucun pixel de suivi |
| C3 | **Kit d'information et d'opposition** | Texte/PDF | Mention art. 14 à adapter, règles B2B (email, téléphone, courrier), liste d'opposition (conservation d'au moins 3 ans recommandée par la CNIL), rappel anti-cadeaux |
| C4 | **Conditions de vente et licence d'usage** | PDF | Périmètre d'usage, **finalité déclarée à la commande**, interdiction de revente, clause de retour d'informations, absence de garantie de résultat |
| C5 | **Devis / facture / lien de paiement** | PDF | Compatible facturation électronique |
| C6 | Script d'appel (optionnel, après les premières ventes) | PDF | Contenu pour freelances et commerciaux ; l'auteur ne passe aucun appel |

**À valider avant la première vente :** conditions de vente, rôle de fournisseur de données (RGPD) et périmètre anti-cadeaux, par un avocat.

### 3.8 Prix (hypothèses à tester)

| Composant | Prix | Justification |
|---|---|---|
| Extrait gratuit | 0 € | Démontre la qualité sans livrer le fichier |
| Fichier par département, **petit** (< 300 sites distincts ; Côte-d'Or : 164, Creuse : 28) | **39 € HT** | Hypothèse ; easyfichiers impose un minimum de 79 € |
| **Moyen** (300–800 sites distincts ; Rhône : 660) | **59 € HT** | Hypothèse |
| **Grand** (> 800 sites distincts) | **79 € HT** | Hypothèse ; équivalent du minimum easyfichiers |
| Option rayon autour du labo | 59–89 € HT | Hypothèse |
| Abonnement ou alerte par zone, mensuel | **19 €/mois** (retenu pour les calculs) | Hypothèse ; plus bas que la veille d'ADNMK (frais fixes de 150 € HT) |
| Alerte quotidienne ou hebdomadaire | 29 €/mois | Hypothèse à tester (option payante) |
| Licence multi-clients | 100–200 €/mois | Hypothèse ; à tester avec prestataires et agents |

**Principe :** le prix dépend de la taille du périmètre et du mode, **pas des filtres**. **Commande de plusieurs départements (décision v4.2) :** on retient le calcul **le plus favorable au client** entre la somme des paliers de chaque département et un seul palier appliqué au total des sites distincts de la zone. Comme le palier le plus haut est 79 € et que deux départements font déjà au moins 78 € additionnés, c'est en pratique toujours le palier du total : **toute commande de plusieurs départements coûte au plus 79 € HT**. Le national reste sur licence (section 3.12). **Risque** : une région entière au prix d'un grand département ; la règle et le plafond sont à revoir avec les retours de prix (**hypothèse**). Repères : easyfichiers (0,05 €/contact, minimum 79 €), Ideactif-MD (0,03–0,055 €/adresse, minimum 230 € HT + 80 €, d'après le rapport), ADNMK (frais fixes de 150 € HT pour les nouveaux emails), Bases & Fichiers (mise à jour tous les 6 mois). **Point faible :** aucun prix publié pour des services destinés aux labos ; le consentement à payer reste à prouver.

**Point d'attention (v4.1) :** d'après le rapport de recherche (non vérifié par moi), des fichiers nationaux de dentistes se vendent 79,63 € HT (Génération Prospects : 37 138 entreprises, 6 636 e-mails vérifiés) et 99 € (Fichiers des professionnels : 38 930 dentistes, 6 180 e-mails). Un labo qui veut plusieurs départements peut donc payer moins avec un fichier national qu'avec des paliers départementaux. La valeur à défendre est la **fraîcheur quotidienne, le rayon, les nouveaux installés et la transparence des sources**, pas le volume. À tester dès les premières conversations ; le prix par site distinct et les paliers peuvent être revus.

**Recadrage (v4.2) :** le téléphone reste sous 40 % des sites après correction en Côte-d'Or et en Creuse (section 3.4). Selon la règle de la section 6, le prix est à revoir. **Non tranché :** aucun nouveau prix n'est fixé sans retour client ; les conversations testent les paliers actuels face à un fichier vendu comme « adresses + fraîcheur + SIRET », contacts en bonus.

### 3.9 ROI (pour le client)

Le fichier ne fait gagner du temps que s'il est utilisé ; le ROI vient des **cabinets gagnés**.

| Calcul | Résultat |
|---|---|
| Coût la première année (fichier moyen 59 € + 12 × 19 €) | **287 € HT** |
| Marge d'un cabinet gagné : 11 400 €/an × 35 % (**hypothèses**) | ≈ 3 990 €/an |
| Seuil de rentabilité à 35 % de marge | **0,07 cabinet gagné par an** |
| Seuil à 15 % de marge | **0,17 cabinet par an** |
| Seuil à 7,6 % de marge (marge nette observée dans un labo) | **0,33 cabinet par an** |

**Fragilités :** les 11 400 €/an correspondent à un seul cas de presse (400 000 € de CA pour 35 clients), pas à une moyenne ; la marge de 35 % n'est pas sourcée (7,6 à 10,3 % de marge nette et 10,7 à 14,8 % d'EBE dans un labo aux comptes publiés ; EBE d'environ 20 % pour une cession de 20 personnes). La bonne mesure est la **marge sur coûts variables d'un cabinet additionnel** : à demander au gérant.

### 3.10 Positionnement concurrentiel

| Acteur | Offre vérifiée | Ce qui manque |
|---|---|---|
| easyfichiers | « + de 47 000 dentistes » (mise à jour 20/11/2026) : 47 188 adresses postales, 23 804 téléphones fixes (environ la moitié des adresses), 1 111 mobiles, 44 300 dirigeants ; critère « Période de Création » ; dès 0,05 €/contact, minimum 79 € ; cible explicite : laboratoires | Aucun nombre d'e-mails affiché ; filtrage libéral/salarié, statut mensuel, zone en rayon, contenus |
| ADNMK | 36 000 fiches, ≈ 22 000 emails mis à jour par enquête téléphonique ; veille mensuelle des nouveaux installés ; frais fixes de 150 € HT | Concurrent direct de l'abonnement |
| Bases & Fichiers | Nouveaux installés, mise à jour tous les 6 mois | Fraîcheur limitée |
| Ideactif-MD | Plus de 45 000 dentistes, critère « date de création du cabinet » | Même manque |
| fichierentreprise.fr | 5 610 emails de dentistes à 79 € (d'après le rapport) | Même manque |
| Génération Prospects | 37 138 entreprises, 6 636 e-mails vérifiés, 79,63 € HT France entière (d'après le rapport) | Même manque ; prix national bas |
| Fichiers des professionnels | 38 930 dentistes, 6 180 e-mails, 99 € (d'après le rapport) | Même manque |
| Agences (Chocolat Noir, Metara) | Supports, web, annuaire ; prix sur devis | Pas de fichier ; partenaires potentiels |

**Positionnement v4.1 :** « le fichier de votre zone, à votre rayon et sur la période qui vous intéresse : qui est nouveau, qui est un cabinet de groupe ou un centre, avec les contacts disponibles, mis à jour chaque jour, et des contenus pour démarrer. »

Les contacts sont fournis quand ils existent, avec leur source ; la promesse porte sur la fraîcheur et la zone, pas sur le volume de téléphones ou d'e-mails. **Constat du 22/11/2026 :** easyfichiers n'offre pas de fichier dédié aux laboratoires de prothèses (catégorie Santé : fournisseurs de matériel médical, dentistes, paramédical, laboratoires d'analyses). Piste de produit pour les fournisseurs des labos, non évaluée (section 4).

### 3.11 Revue adversariale

| Critère | Verdict | Éléments |
|---|---|---|
| Solutions existantes | **Affaibli** | easyfichiers et ADNMK couvrent déjà les nouveaux installés ; reste la finesse RPPS, le rayon, la période datée, la fraîcheur quotidienne, les contenus |
| Consentement à payer | **Non vérifiable** | À prouver par les préventes |
| Usage récurrent | **Affaibli** | L'alerte et l'abonnement créent du récurrent, mais le marché recule (CA −6,2 %) et 63 % des dirigeants envisagent de transmettre |
| Faisable soi-même | **Affaibli** | Données gratuites sur data.gouv.fr ; la valeur est dans le traitement, la fraîcheur et la facilité d'usage |
| Complexité de construction | **Risque nouveau** | Un backend complet retarde le test de vente ; atténué par le noyau limité, la commande en ligne d'abord et les préventes avant la construction |
| Conformité des exports | **Risque nouveau** | Plus de souplesse = plus d'usages possibles ; atténué par les droits par formule, la finalité à la commande et l'absence d'export national en libre-service |
| Clarté du ROI | **Survit sous condition** | ROI seulement via les cabinets gagnés |
| Qualité des contacts | **Affaibli (mesuré)** | Après correction gratuite, en sites distincts : téléphone 13–42 % selon le département, e-mail 3,5–7,1 % ; la correction n'améliore que le SIRET ; recadrage déclenché en Côte-d'Or et en Creuse |
| Prix face aux fichiers nationaux | **Risque nouveau** | Des fichiers nationaux à 79–99 € (d'après le rapport) peuvent coûter moins qu'un client multi-départements ne paierait avec les paliers ; valeur à défendre : fraîcheur, rayon, nouveaux installés |
| Dépendance aux conditions de tiers | **Risque nouveau** | API gratuites à débit limité ; conditions de revente des API payantes et de réutilisation des sites de cabinets non vérifiées ; atténué : sources officielles seulement au lancement |
| Juridique | **Affaibli, non fatal** | Fournisseur de données, charte RPPS non lue, CNIL 2024 lue via le rapport (texte à relire), anti-cadeaux, lecture des sites de cabinets, information individuelle : avocat |

**Conclusion :** aucun critère fatal. Le projet tient s'il reste **simple à utiliser** (préréglages, aperçu, périmètre complet), **frais** (quotidien) et **sobre** (prix bas, périmètre de lancement réduit). **ADAPTER ; GO sous conditions.**

### 3.12 Périmètre : lancement, puis plus tard

| Au lancement (noyau) | Reporté après les premières ventes | Retiré |
|---|---|---|
| Archivage quotidien, différentiel, garde-fous | Score de priorité élaboré | Formulaire libre de personnalisation |
| Moteur de segments, zones, rayon, période | Date de création Sirene, signaux BODACC, jointure FINESS avancée | Promesse « immédiat » (remplacée par 24–48 h) |
| Aperçu, prix, export, liens signés | Script d'appel | Export national en libre-service |
| Alertes et abonnements | Licences agences et groupements | Dates d'installation avant le début de l'archive |
| Liste d'opposition, journal de livraison | Espace client en libre-service | |
| Contenus C1 à C5 | QR codes, page dédiée, tournée de visites | |
| **Correction gratuite** : dédoublonnage et propagation, SIRET par API Recherche d'entreprises, FINESS pour les centres, validation MX et numérotation, tableau de remplissage | Lecture des sites de cabinets et API payantes (après avis juridique et mesure du manque) | Google Places, Pages Jaunes, Doctolib, e-mails devinés |

**Précision v4.1 :** la jointure Sirene du lancement ne sert qu'à retrouver le SIRET. La date de création Sirene et BODACC ne sont pas livrées au lancement : ils servent seulement de repères de test en J1 (section 6). FINESS au lancement = téléphone et SIRET des centres ; la jointure avancée reste reportée.

**Feuille de route :**
- **Phase A (test de demande, ≈ 3 jours, hypothèse) :** scripts en ligne de commande, fichier d'un département **avec dédoublonnage et correction gratuite mesurée**, extrait gratuit, formulaire simple, lien de paiement, archivage quotidien démarré. **Partie code faite le 22/11/2026** (mesures en section 3.4) ; formulaire, paiement et activation de l'archivage restent à faire.
- **Phase B (v4.4 : construite en local dès maintenant ; mise en ligne après ≥ 3 préventes) :** noyau backend complet, documentation générée et README, tests sur jeu réel, aperçu et prix automatiques. **Durée à chiffrer avant de commencer** (nettement plus longue que la phase A).
- **Phase C (v4.4 : interface Nuxt 4 + Nuxt UI 4 et modes planifiés construits en local ; espace client en ligne si les ventes le justifient) :** alertes et abonnements planifiés, puis espace client.

### 3.13 Plan de première vente

- **Gérants de labos :** annuaires de labos (lesprothesistesdentairesfrancais.fr, protesia.net), LinkedIn, délégués régionaux UNPPD, réseaux ORT et Académie d'Art Dentaire. Liste des laboratoires : aussi le répertoire Sirene (code 32.50A, entreprises seulement ; v4.3), puis la page locale « Recrutement » (v4.12 : convention collective IDCC 0993 en plus, filtres par profil, rayon autour d'un cabinet nouveau). Accroche (v4.3) : d'abord le **portrait chiffré de leur zone** (aucune donnée personnelle), puis **leur** extrait réel de 20 lignes s'ils répondent « extrait », puis 20 minutes d'échange ; le nombre de nouveaux installés de leur zone dès que l'archive en montre.
- **Agents, freelances et prestataires :** plateformes de freelances, LinkedIn, groupes de commerciaux dentaires. Question clé : « quelle zone, quelle période, à quelle fréquence, et combien paieriez-vous ? ».
- **Agences et groupements :** premier contact pour un partenariat, après les premières ventes.
- **Retiré :** congrès ADF (24–28/11/2026), trop proche et orienté dentistes.
- **Offre d'ouverture :** fichier du premier département à prix réduit pour les 10 premiers clients, en échange d'un retour sur le taux de numéros faux à 60 jours, sans garantie de résultat.

### 3.14 Risques juridiques

| Risque | Règle ou constat | Mesure |
|---|---|---|
| Rôle de fournisseur de données | CGU Annuaire Santé : le réutilisateur devient responsable de traitement ; source « RPPS » et date obligatoires. Vendre des listes expose davantage que la simple prestation (**analyse**, non position de la CNIL) | Registre, analyse d'intérêt légitime, mention d'information, **avocat**, lecture de la charte RPPS |
| Réutilisation de données publiques pour la prospection | Recommandations de la CNIL du 12/06/2024 : l'intérêt légitime sert de base dans la quasi-totalité des cas ; l'Annuaire Santé/RPPS y est cité ; celui qui vend la base et ses clients sont des responsables de traitement distincts (d'après le rapport ; texte à relire) | À relire avant la première vente |
| Souplesse du configurateur | Plus d'options = plus d'usages possibles, dont des usages hors profession | Finalité déclarée à la commande, conditions acceptées, droits par formule, national sur licence, plafonds de volume |
| Email B2B | Possible sur l'intérêt légitime si l'objet est en rapport avec la profession ; information et opposition simple à chaque envoi | Kit C3, liste d'opposition commune appliquée à chaque export |
| Téléphone B2B | Le consentement préalable (11/08/2026) vise les **consommateurs** | Mention dans le kit ; l'auteur ne passe pas d'appels |
| Courrier | Information et droit d'opposition | Kit C3 |
| Anti-cadeaux | Arrêté du 07/08/2020 : échantillon 20 €, 3 par an ; autre produit ou service 20 €/an ; repas 30 €, 2 par an. Les pratiques de marché (premier cas offert, scanner mis à disposition) sont questionnées par l'UNPPD | Aucun courrier avec offre d'essai par défaut ; toute offre est décidée et validée par le labo |
| Remise commerciale | L1453-6 3° : avantages issus de conventions écrites | **Avocat** |
| Sous-traitance (art. 28) | Sans envois ni hébergement des listes du labo, le contrat peut être inutile ; si le tableau de suivi est hébergé, à valider | **Avocat** |
| Données traitées | Fichier de professionnels : conservation limitée des fichiers livrés, liens signés, journal des livraisons | Durée de conservation à fixer avec l'avocat |
| BODACC | Licence Ouverte 2.0 ; avertissement DILA sur les données personnelles | Pas de diffusion brute ; supprimer les avis retirés |
| Traçage | Pixels d'email soumis à consentement (CNIL, 2026) | Aucun pixel |
| Messagerie sécurisée | Extraction MSSanté séparée, destinée à la messagerie de santé | Exclue |
| Coordonnées de praticiens en nom propre | Téléphone et e-mail d'un cabinet exercé en nom propre = données personnelles du praticien, même professionnelles ; la qualification d'adresse générique ne vaut que pour une structure distincte d'une personne | Traiter toutes les coordonnées comme des données personnelles B2B ; ne jamais deviner d'adresse nominative |
| Extrait de 20 lignes avant commande (v4.3) | L'extrait contient des noms de praticiens et part chez un prospect qui n'a accepté aucune condition d'usage | Premier message limité à des comptes ; extrait envoyé seulement sur demande ; conditions éventuelles : **avocat** |
| Information individuelle (art. 14) | La CNIL attend en principe une information par e-mail quand elle est possible, au plus tard au premier contact et sous un mois ; sinon information générale en ligne (d'après le rapport) | Page publique d'information (source par champ, finalité, durée, opposition) + e-mail d'information annuel aux adresses détenues |
| Lecture des sites de cabinets | Données publiées volontairement pour être contactées : risque plus faible si la collecte se limite aux contacts. Sanction CNIL de 240 000 € contre KASPR (délibération SAN-2024-020, 05/12/2024) pour une collecte de coordonnées masquées : le moissonnage hors cadre est sanctionné | **Après avis juridique** ; robots.txt ; 1 requête/s par domaine ; ni annuaires ni plateformes |
| Droit des bases de données | Extraction substantielle d'une base tierce (Pages Jaunes, Doctolib, Google) | Exclus : Google Places (hors identifiant), Pages Jaunes, Doctolib, annuaire de l'Ordre |
| API payantes (societe.com, Pappers) | Droit de revente des champs de contact **non vérifié** | Hors lancement ; avocat avant tout achat |
| OpenStreetMap | Licence ODbL : attribution et partage à l'identique | Non utilisé au lancement |
| Conservation des données | Prospects : 3 ans à compter de la collecte ou du dernier contact venant du prospect (référentiel CNIL de 2021, d'après le rapport) | Durée à fixer avec l'avocat |
| Opposition à la diffusion commerciale (Sirene) | Mesuré le 22/11/2026 : 55 structures des départements 21, 23 et 69 appartiennent à une unité légale opposée à la diffusion commerciale de ses données Sirene (champ renvoyé par l'API Recherche d'entreprises) | Le SIRET n'est pas livré ; exclure aussi le cabinet du fichier ? **Avocat** |
| Sites des organismes gestionnaires de centres (v4.6) | Coordonnées d'une **personne morale** (mutuelle, association, commune), publiées pour être contactées ; le cadre de la lecture des sites (section ci-dessus) s'applique | Saisie manuelle seulement, avec l'URL et la date ; pas de moissonnage automatique ; **à faire valider par un avocat** |
| Fichiers transmis par les gestionnaires (v4.6) | Un gestionnaire peut autoriser par écrit la réutilisation des coordonnées de ses centres | Référence de l'autorisation conservée dans chaque ligne ; périmètre et durée de l'autorisation : **à faire valider par un avocat** |
| Annuaire santé Ameli (v4.5) | Licence Ouverte 2.0 ; publié en application de l'article L1461-2 du code de la santé publique ; la page du jeu de données signale des données personnelles de professionnels de santé et soumet la réutilisation à la réglementation sur la vie privée ; l'annuaire a pour finalité l'information des assurés (art. L162-1-11 CSS, d'après la page). Environ 1 000 numéros de dentistes sont des mobiles | Source et date dans chaque fichier ; colonne `source_telephone` ; revente pour la prospection, mobiles et information article 14 : **à faire valider par un avocat** avant toute vente |
| Liste de recrutement des labos (v4.12) | Données Sirene (Licence Ouverte 2.0) sur des **entreprises** ; pour un entrepreneur individuel, la raison sociale est le nom d'une personne. Score de priorité calculé sur la taille, l'ancienneté, la forme et la proximité de cabinets nouveaux | Opposition à la diffusion commerciale exclue ; aucun nom de dirigeant ni date de naissance stockés ; prospection des labos tenue à la main ; profilage par l'âge du gérant non construit ; cadre : **à faire valider par un avocat** (question n° 23) |
| Réutilisation du RPPS | Licence Ouverte 2.0 ; mention de la source « RPPS » et de la date de mise à jour obligatoire ; données des militaires non réutilisables | Mention dans chaque fichier ; colonnes d'origine et colonnes enrichies séparées |
| Numéro RPPS et événements par praticien (v4.13) | La feuille « Changements » nomme le praticien concerné par une installation, une reprise ou un départ : un fait daté sur une personne, déduit de la comparaison d'extractions | Nom livré, **numéro RPPS non livré** avant avis ; départs « à confirmer » tant qu'une seconde source ne les corrobore pas ; **à faire valider par un avocat** |
| Mouvements nommés de praticiens (v4.14, v4.15) | L'export dit à un labo qu'un praticien nommé s'installe, déménage, devient salarié ou « n'exerce plus » ; la cause est inconnue et le registre peut se tromper. Depuis la v4.15, pour tester le format, le numéro RPPS peut être choisi en version client et les téléphones Ameli y sont livrés avec leur source | Numéro RPPS jamais livré par défaut ; personnes opposées retirées ; source de chaque téléphone ; mention « d'après le RPPS » et fiabilité ; rien envoyé avant avis ; **à faire valider par un avocat** (question n° 27 bis) ; contradiction avec la décision D6 de la v4.13 **non résolue** |

### 3.15 Hypothèses à tester d'abord (par risque décroissant)

1. **Consentement à payer** pour un fichier à 39–79 € et un abonnement ou une alerte à 19–29 €/mois, par segment.
2. **Valeur d'un fichier recadré** (« adresses + fraîcheur + SIRET ») : la correction gratuite est **mesurée** (téléphone 13–42 % des sites selon le département, sans gain ; section 3.4) ; reste à savoir si les clients paient malgré des téléphones rares.
3. **Volume de nouveaux installés** : ≥ 1 par mois et par département hors métropoles.
4. **Paramètres réellement demandés** : zone, période, fréquence, filtres. Lesquels les clients choisissent-ils, lesquels ignorent-ils ?
5. **Avantage perçu face à easyfichiers et ADNMK** (rayon, période datée, fraîcheur quotidienne, contenus).
6. **Intérêt des prestataires et agents** pour une licence multi-clients.
7. **Validation juridique** (avocat, charte RPPS, CNIL 2024).
8. **Rétention** de l'abonnement ou de l'alerte au-delà de 4 mois.
9. **Part masquée par la diffusion partielle** de Sirene (SIRET retrouvés : mesuré, 68–92 % des sites selon le département) et justesse des SIRET retrouvés sur un échantillon plus grand que 8.
10. **Part d'e-mails trouvés** sur les sites de cabinets et part valide au contrôle MX (cible **hypothétique** 15–25 %).
11. **Effet du prix** face aux fichiers nationaux à 79–99 € (d'après le rapport).

---

## 4. Liste des idées visitées (à copier-coller)

```text
Radar Prescripteurs : alerte mensuelle des nouveaux chirurgiens-dentistes via comparaison des extractions RPPS (devenu le statut « nouveau » du fichier configurable)
Registre des certificats CE, déclarations de conformité et FDS des matériaux pour la documentation MDR annexe XIII (tué : ROI non chiffrable)
Comparateur de prix et d'équivalences des disques zircone et consommables CFAO (non retenu)
Finder de bibliothèques implantaires et Ti-base compatibles exocad/3Shape (probablement fatal : exocad Library Finder gratuit)
Kit de conformité cobalt CMR : étiquetage, justification, information du patient (probablement fatal : usage ponctuel)
Pack de prospection locale + suivi mensuel pour laboratoires de prothèse dentaire (v2 : abandonné car exécution hors du rôle de l'auteur)
Fichier de prospection par département ou rayon + contenus pour labos, agents, freelances et prestataires (v3 : retenu)
Fichier configurable (zone, période, filtres, mode ponctuel/abonnement/alerte), livraison du périmètre complet, traitement quotidien, backend à noyau complet documenté (v4 : retenu, ADAPTER, GO sous conditions)
Veille cessions/rachats de laboratoires de prothèse (63 % des dirigeants envisagent de transmettre selon l'enquête de branche ; 31 % envisagent de vendre selon 3D Dental Labs) (repérée, non évaluée)
Correction gratuite de la qualité des données du fichier (dédoublonnage et propagation, SIRET par API, FINESS pour les centres, validation MX) avec tableau de remplissage et source par valeur (v4.1 : retenu)
Fichier des laboratoires de prothèses dentaires pour leurs fournisseurs (aucun fichier dédié trouvé chez easyfichiers le 22/11/2026) (repérée, non évaluée)
```

---

## 5. Revenus : scénarios

**Formules.** Abonnés : Sₘ = Sₘ₋₁ × (1 − churn) + P × a. CA du mois : CAₘ = 49 × P + 19 × Sₘ (+ licences B2B). P = ventes de fichiers par mois (prix moyen 49 €) ; a = part des acheteurs qui prennent l'abonnement ou l'alerte à 19 €. Pas de montée en charge. Frais : Stripe carte d'entreprise (2,8 % + 0,25 €). L'option à 29 € n'est pas incluse (hypothèse favorable).

| Scénario (churn 6 %/mois) | P / a | Abonnés M6 / M12 | CA M6 | CA M12 | CA 12 mois |
|---|---|---|---|---|---|
| Prudent | 4 / 30 % | 6,2 / 10,5 | ≈ 314 € | ≈ 395 € | ≈ 3 790 € |
| Base | 8 / 40 % | 16,5 / 28,0 | ≈ 706 € | ≈ 923 € | ≈ 8 540 € |
| Optimiste | 15 / 50 % | 38,8 / 65,5 | ≈ 1 472 € | ≈ 1 980 € | ≈ 17 820 € |

| Test de résistance (churn 10 %/mois) | Abonnés M6 / M12 | CA M6 | CA M12 | CA 12 mois |
|---|---|---|---|---|
| Prudent | 5,6 / 8,6 | ≈ 303 € | ≈ 360 € | ≈ 3 620 € |
| Base | 15,0 / 23,0 | ≈ 677 € | ≈ 828 € | ≈ 8 070 € |
| Optimiste | 35,1 / 53,8 | ≈ 1 403 € | ≈ 1 758 € | ≈ 16 720 € |

**Net au 12e mois (churn 6 %, avant cotisations sociales, taux non vérifié) :** prudent ≈ 380 € ; base ≈ 888 € ; optimiste ≈ 1 904 €.

**Licences B2B à 150 €/mois (hypothèse) :** dans le scénario base, 2 licences portent le CA du 12e mois à ≈ 1 223 € et 4 licences à ≈ 1 523 €.

**Lecture.**
- Les **500 €/mois** sont atteints au 12e mois à partir de **5 à 6 ventes de fichiers par mois** avec 30–40 % d'abonnés. **Le scénario prudent ne les atteint pas.**
- Sans abonnement, il faudrait ≈ 11 ventes ponctuelles par mois (49 € − 1,62 € de frais = 47,38 € net).
- Le scénario optimiste reste sous la franchise de TVA (37 500 €) et le plafond micro (83 600 €).
- **Attention :** ces scénarios ne comprennent pas le coût en temps de construction du backend complet (phase B), ni l'hébergement et les outils (environ 10–20 €/mois d'hébergement selon le rapport de recherche, **hypothèse**). Les hypothèses P et a **ne tiennent pas compte** de la qualité réelle des contacts : le téléphone est mesuré à 13–42 % des sites après correction et l'e-mail sous 8 % (section 3.4) ; la conversion peut être plus faible (non modélisé). La correction gratuite coûte peu en euros ; son coût est du temps de développement et de contrôle.

---

## 6. Plan de validation sur 14 jours (v4.1)

| Jours | Action | Critère |
|---|---|---|
| J1 | **Démarrer l'archivage quotidien** (extraction du 19/11/2026 déjà disponible pour la Côte-d'Or). data.gouv.fr ne conserve pas les versions antérieures (vérifié le 24/11/2026, v4.8) | Sans archive antérieure, le **premier différentiel exige une 2e extraction** ; utiliser des indices en attendant (identifiants récents, BODACC, date de création Sirene des sociétés : **hypothèses**, **pour le test seulement** ; elles ne sont pas dans le produit du lancement, section 3.12) |
| J1–2 | **Mesure nationale déjà faite** (22/11/2026). Sur 3 départements (petit, moyen, grand) : dédoublonner par site ; propager les contacts ; retrouver le SIRET (API Recherche d'entreprises) ; joindre FINESS pour les centres ; valider MX et numérotation. **Mesurer le gain après chaque étape.** Comparer avec un export easyfichiers « Période de Création » à 79 € | **Recadrage** si téléphone < 40 % après correction (seuil **hypothétique**) : vendre « adresses + fraîcheur », contacts en bonus, prix revu ; **STOP** si Sirene couvre déjà ≥ 90 % de la liste RPPS qualifiée (seuil hypothétique). **Fait le 22/11/2026** (`plans/phaseA-mesures.md`) : téléphone 13,4 % (21), 17,9 % (23), 42,3 % (69) des sites → **recadrage** en 21 et 23. Comparaison easyfichiers et test Sirene ≥ 90 % : non faits |
| J3–5 (option) | Test de lecture des sites sur 100 cabinets, **seulement après avis juridique** | Part d'e-mails trouvés et valides ; abandon si le gain est faible |
| J3–5 | Fichier d'un département complet, extrait gratuit de 20 lignes, contenus C1 à C3, formulaire simple de configuration, lien de paiement | Prêt à montrer. **Fichier, extrait et contenus produits le 22/11/2026** ; formulaire et lien de paiement : à faire |
| J5–12 | **Premier contact (v4.3)** : portrait chiffré de la zone, extrait de 20 lignes sur réponse « extrait », puis proposition d'échange. **30 conversations** : gérants, agents et freelances, prestataires, agences. Questions : « comment avez-vous gagné vos cinq derniers cabinets ? », « quelle zone, quelle période, quelle fréquence ? », « que vaut un cabinet pour vous (CA et marge sur coûts variables) ? », « combien paieriez-vous ? » | Noter les paramètres demandés, les objections et la tolérance au prix |
| J8–14 | **Préventes** (lien de paiement ou devis signé) | **GO** si ≥ 3 préventes sur 30 ; **AJUSTER** si 1–2 ; **STOP** si 0 |
| ≈ 20/12/2026 | **Rythme des apparitions** : relancer `mesure` après 4 semaines d'archive ; cabinets apparus par mois et par zone | Seuil sous lequel l'alerte et l'abonnement sont revus : **hypothèse**, à fixer avec la mesure |
| En parallèle | Consultation d'un avocat ; lecture de la charte RPPS et de la fiche CNIL du 12/06/2024 | Obligatoire avant la première vente |

Le noyau backend complet et l'interface sont construits **en local** en parallèle des conversations (v4.4, `plans/plan-v5-local.md`) ; leur **mise en ligne** et l'accès des clients n'ont lieu **qu'après un GO**.

---

## 7. Ce qui n'a pas pu être vérifié

- **easyfichiers :** CGV, droits d'usage détaillés, option e-mail (le lien « Achat emails entreprises » n'a pas été exploré ; aucun nombre d'e-mails n'est affiché pour les dentistes), grille dégressive, contradiction « mise à jour quotidienne » (texte) / « hebdomadaire » (métadonnées).
- **RPPS :** taux de remplissage **pour les seuls libéraux** (mesuré le 22/11/2026 par structure et par site, sans séparer les modes d'exercice) ; charte de réutilisation (texte intégral) ; position de l'ANS ou de la CNIL sur la prospection à partir du RPPS ; taille des fichiers ; nombre d'installations de dentistes par département ; délai entre l'inscription à l'Ordre et l'apparition dans le RPPS.
- **CNIL :** texte intégral des recommandations du 12/06/2024 (lu via le rapport de recherche) ; Digital Omnibus / ePrivacy 2026.
- **Anti-cadeaux :** texte ou jurisprudence sur un fournisseur de données ou de contenus mandaté par un labo.
- **BODACC, FINESS, Sirene :** cadence de publication, filtrage par NAF 8623Z.
- **Outils :** conditions d'usage et limites de l'API de géocodage de l'État et de l'API Sirene.
- **Correction gratuite :** taux d'e-mails trouvés sur les sites de cabinets ; débit effectif de l'API Recherche d'entreprises ; part de dentistes masqués par la diffusion partielle ; justesse des SIRET retrouvés au-delà de 8 contrôles manuels et calibrage du seuil de concordance d'adresse ; traitement des unités opposées à la diffusion commerciale (avocat) ; attribution réelle des téléphones remplis (le format est contrôlé, pas le titulaire) ; taux de téléphone hors des 3 départements mesurés ; conditions de revente des API payantes ; conformité de la lecture des sites de cabinets. Les chiffres des concurrents venant du rapport de recherche (Génération Prospects, Fichiers des professionnels) n'ont pas été vérifiés par moi.
- **Marché :** nombre moyen de labos par dentiste (thèse de Nice 2018 inaccessible), budgets commerciaux des labos, marge sur coûts variables d'un cabinet additionnel, valeur moyenne d'un cabinet client, fermetures de laboratoires (sources non indépendantes).
- **Fraîcheur et premier contact (v4.3) :** rythme des apparitions par mois et par zone (archive depuis le 19/11/2026) ; taux de réponse au premier message « valeur d'abord » et part des prospects qui demandent l'extrait ; envoi de l'extrait avant commande (avocat).
- **Annuaire santé Ameli (v4.5) :** compatibilité de la revente pour la prospection avec la finalité de l'annuaire (information des assurés) et avec la réglementation sur la vie privée (avocat) ; justesse des numéros au-delà de la comparaison avec le RPPS (aucun appel de vérification) ; seuil de concordance d'adresse (**hypothèse**) ; mise à jour réelle (fichier des professionnels publié le 09/11 puis le 30/11/2026 d'après l'archive, alors que le jeu est annoncé hebdomadaire).
- **Vérification manuelle (v4.6) :** durée de validité d'une vérification (6 mois, **hypothèse**) ; volume réel de centres complétés depuis les sites des gestionnaires ; conditions des fichiers transmis par les gestionnaires (avocat).
- **Structures détachées (v4.10) :** activité réelle des 14 cabinets détachés au-delà des 2 vérifiés à la main sur Ameli (aucune copie Ameli archivée après le 09/11/2026) ; sens de l'état « libéral sans structure » côté ANS et durée habituelle avant rattachement ; nombre de praticiens libéraux qui n'ont jamais de structure (≈ 3 890 lignes libérales sans structure par extraction) et part qu'Ameli permettrait de livrer.
- **Cabinets nouveaux (v4.11) :** nombre réel de cabinets nouveaux par département et par mois avec la nouvelle définition (6 jours d'archive seulement : 13 en France) ; cas de la zone grise (décideur sans structure la veille mais société récente, ex. SELARL DOCTEUR VICTOR RIGHEZZA, SELARL DRS ZEHLER ET PETIOT) ; délai Insee → RPPS mesuré sur 7 sociétés seulement. **Hypothèse** : les créations Sirene (NAF 86.23Z, données ouvertes) donneraient les sociétés nouvelles plus tôt que le RPPS ; non mesuré, réutilisation à vérifier.
- **Liste de recrutement des labos (v4.12) :** part des labos sans salarié, donc sans IDCC 0993, et justesse du classement par le nom (28 entreprises « à revoir » en Côte-d'Or, surtout orthopédie, podologie et entrepreneurs individuels nommés par leur nom) ; poids du score de priorité (**hypothèse**) ; ordres de grandeur hors Côte-d'Or (import national non lancé) ; date de mise à jour réelle des tranches d'effectif (année 2024 dans les réponses).
- **Classification des changements (v4.13) :** taux d'erreur de la reconnaissance d'adresse (45 paires vérifiées le 03/12/2026 à partir de résumés IA, à recouper sur une source primaire) ; nature réelle des 456 arrivées de praticiens dans des structures existantes (échantillon de 30 du 04/12/2026 : 14 tranchées par l'annuaire Ameli archivé, 6 vraies arrivées, 3 réorganisations ANS, 5 salariés de centre ; 16 collaborateurs non vérifiables par des sources publiques) ; volume par labo sur un mois et plus (13 jours d'archive) ; délai entre la première apparition dans le RPPS et l'ouverture réelle du cabinet ; part des reprises déclarées dans les liens de succession Sirene ; dates de mise à jour de l'API FHIR Annuaire Santé ; colonnes du fichier RPPS des diplômes (`dipl-autexerc`, jamais archivé) ; zonage ARS des dentistes en données ouvertes (non trouvé).
- **Mouvements pour un labo (v4.14) :** justesse des mouvements réunis et des départs (relecture à la main de toute la France non faite) ; fenêtre de 3 extractions ; utilité réelle du fichier pour un gérant de labo ; réaction si un concurrent reçoit le même fichier.
- **Classement des mouvements (v4.15) :** justesse sur des paires non utilisées pour régler les règles (départs, reprises, lignes 22 à 72 du jeu de référence) ; canal par lequel Ameli devance le RPPS public (déclarations à la CPAM ou RPPS interne avant publication : **hypothèse**) ; retard normal d'Ameli sur une ancienne adresse (2 fichiers, **hypothèse**) ; seuils de score de la BAN (0,8 / 0,3 / 0,6, **hypothèses**) ; fenêtre de confirmation Sirene (création au plus un an avant le registre, 31 jours après : **hypothèses**) et seuils de l'arbitrage des déménagements douteux par Sirene (2 ans, 18 mois : **hypothèses**, tirées de 4 groupes) ; justesse réelle du classement (21 cas neufs seulement : 62 %, « probable » juste 4 fois sur 9) ; part des lignes sans SIRET (109 sur 235) ; justesse des téléphones Ameli sur les mouvements (aucun appel de vérification) ; 8 arrivées seulement tranchées à la main, réticence des praticiens au téléphone.
- **Export terrain (v4.16) :** utilité réelle des profils, du regroupement par visite et du vocabulaire simple pour un prospecteur (proposition issue d'un test **simulé**, à montrer à de vrais labos) ; seuils du contrôle des indicatifs (30 numéros, 10 %, 100 km) ; part des numéros signalés qui sont réellement faux (aucun appel de vérification fait).
- **Prix et construction :** consentement à payer par segment, prix des agences dentaires, durée réelle de la phase B, coûts d'hébergement.

---

## 8. Sources

- **Concurrents (fichiers)** : [easyfichiers](https://www.easyfichiers.com/fr/achat-fichier-dentistes) · [ADNMK](https://www.adnmk.com/fichier-des-dentistes/) · [Ideactif-MD](https://www.ideactif-md.com/fichiers/fichier-des-dentistes/) · [Bases & Fichiers](https://www.basesetfichiers.com/fichiers-btob/dentistes) · [fichierentreprise.fr](https://www.fichierentreprise.fr/fichier-email-sante-medecine-social/17-fichier-mailing-des-dentistes.html)
- **RPPS / Annuaire Santé** : [ANS – DSFT extractions libre accès v3.1](https://esante.gouv.fr/sites/default/files/media/document/Annuaire_DSFT_Extractions_donnees_libre-acces_v3.1.pdf) · [data.gouv.fr – extractions RPPS](https://www.data.gouv.fr/datasets/annuaire-sante-extractions-des-donnees-en-libre-acces-des-professionnels-intervenant-dans-le-systeme-de-sante-rpps) · [data.gouv.fr – historique d'activité du jeu RPPS (dates des publications)](https://www.data.gouv.fr/api/1/activity/?related_to=69025e6c73d1f9b79ca3c365) · [ANS – Annuaire Santé (mise à jour quotidienne)](https://esante.gouv.fr/annuaire-sante) · [ANS – Annuaire Santé (sécurité)](https://esante.gouv.fr/securite/annuaire-sante) · [ANS – description des extractions « stock »](https://industriels.esante.gouv.fr/sites/default/files/media/document/ANS_Description-des-nouvelles-extractions-en-libre-acces_V1.2.pdf) · [ANS – FAQ (disparition et réapparition dans le RPPS)](https://esante.gouv.fr/index%2Ephp/node/1544) · [ANS – évolution des extractions au 02/11/2026](https://esante.gouv.fr/actualites/les-extractions-publiques-de-l-annuaire-sante-evoluent-partir-du-2-novembre-2026) · [Annuaire Santé – CGU](https://annuaire.esante.gouv.fr/cgu) · [data.gouv.fr – BAL MSSanté](https://www.data.gouv.fr/datasets/6902546dfc27585fa038d104)
- **BODACC** : [DILA – API BODACC](https://www.dila.gouv.fr/services/api/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales-124/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales) · [data.gouv.fr – BODACC](https://www.data.gouv.fr/datasets/bodacc)
- **Anti-cadeaux** : [Arrêté du 07/08/2020](https://www.vigier-avocats.com/wp-content/uploads/2020/08/Arr%C3%AAt%C3%A9-du-7-ao%C3%BBt-2020-fixant-les-montants-des-avantages-de-valeur-n%C3%A9gligeable.pdf) · [Légifrance – L1453-6](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000038888280) · [Ordre des chirurgiens-dentistes](https://www.ordre-chirurgiens-dentistes.fr/actualites/le-nouveau-dispositif-anti-cadeaux-sapplique-des-le-1er-octobre-2020/) · [UNPPD – loi anti-cadeaux](https://www.unppd.org/unppd/actualites/loi-bertrand-prothesistes-dentaires-vous-etes-concernes.html) · [UNPPD – scanner intra-oral mis à disposition](https://www.unppd.org/unppd/actualites/scanner-intra-oral-mis-a-disposition-innovation-ou-infraction.html)
- **CNIL / prospection B2B** : [CNIL – prospection par courrier postal](https://www.cnil.fr/fr/la-prospection-commerciale-par-courrier-postal) · [FirmData – règles de prospection B2B](https://firmdata.fr/blog/prospection-b2b-email-telephone-regles.html)
- **Pratiques de prospection des labos** : [Conseil de la concurrence – décision 03-D-52](https://www.economie.gouv.fr/files/files/directions_services/dgccrf/boccrf/04_01/a0010033.htm) · [Dentaixel](https://www.dentaixel.com/) · [LABO ONE](https://labo-one.fr/) · [Labora Dental](https://laboradental.fr/camera-optique-dentaire) · [Jasper Dental](https://www.jasperdental.fr/blog/scanners-intra-oraux-guide) · [Facto – offre de prospection](https://www.cao-facto.fr/offres-demploi/charge-e-de-prospection-h-f)
- **Marché** : [Question orale n°551, Assemblée nationale (27/01/2026)](https://questions.assemblee-nationale.fr/dyn/17/questions/QANR5L17QOSD551.pdf) · [Question écrite n°17400 (28/07/2026)](https://questions.assemblee-nationale.fr/dyn/17/questions/QANR5L17QE17400) · [Thèse Broudin, Université de Lille (2025)](https://pepite-depot.univ-lille.fr/LIBRE/Th_Chirdent/2025/2025ULILC071.pdf) · [3D Dental Labs – baromètre](https://www.3ddentallabs.fr/blog/initiatives-2/rediffusion-de-webinaire-resultats-du-barometre-de-la-profession-de-prothesiste-dentaire-5)
- **Marge des labos** : [Pappers – exemple de laboratoire](https://www.pappers.fr/entreprise/laboratoire-de-protheses-dentaires-mp-414211003) · [Fusacq – annonce de cession](https://www.fusacq.com/vente-entreprise-laboratoire-de-protheses-dentaires-nord-ouest-de-la-france,89851_fr_)
- **Prix et pratique** : [Tarifs postaux 2027](https://tarifs-postaux.org/tarifs-postaux-2027) · [Margedaily – frais Stripe](https://margedaily.com/blog/frais-stripe/) · [Compta-Online – facturation électronique](https://www.compta-online.com/facturation-electronique-ao5562) · [Portail auto-entrepreneur – plafonds](https://www.portail-autoentrepreneur.fr/academie/statut-auto-entrepreneur/plafond-chiffre-daffaires) · [Congrès ADF – FAQ](https://adfcongres.com/faq/)
- **Classement des mouvements (v4.15)** : `plans/bilan-classement-v2.md` · `plans/mesure-mouvements.md` · `plans/mesure-ameli.md` · [CNAM – descriptif du fichier des professionnels de santé de l'annuaire santé Ameli](https://static.data.gouv.fr/resources/annuaire-sante-ameli/20251222-112026/annuaire-sante-ameli-descriptif-du-fichier-professionnels-de-sante-ps-.pdf) · [IGN – service de géocodage de la Géoplateforme](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/geocodage/) · [Géoplateforme – openapi du géocodage](https://data.geopf.fr/geocodage/openapi.yaml)
- **Mesures internes (Phase A, 22/11/2026)** : `plans/phaseA-mesures.md` (extraction RPPS du 20/11/2026 comparée à celle du 19/11/2026) · [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/) · [data.gouv.fr – FINESS, extraction du fichier des établissements](https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements)
- **Classification et autres jeux de données (v4.13)** : `plans/mesure-classification.md` · [data.gouv.fr – base Sirene (dont liens de succession)](https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret) · [Insee – base Sirene open data](https://www.insee.fr/fr/information/3591226) · [Insee – lettre Sirene open data n° 2 (liens de succession)](https://www.insee.fr/fr/information/3897526) · [data.gouv.fr – API FHIR Annuaire Santé](https://www.data.gouv.fr/dataservices/api-fhir-annuaire-sante) · [data.gouv.fr – discussion FINESS (fin des fichiers TXT)](https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements/discussions) · [ARS Centre-Val de Loire – guide du zonage des chirurgiens-dentistes (2024)](https://www.centre-val-de-loire.ars.sante.fr/system/files/2024-09/2024_08_09_Zonage_Chirurgien_Dentiste_Guide.pdf) · [ARS PACA – zonage des chirurgiens-dentistes](https://www.paca.ars.sante.fr/media/139787/download) · [INPI – accès à l'API formalités du RNE](https://www.inpi.fr/ressources/formalites-dentreprises/acces-lapi-formalite-rne) · [data.gouv.fr – effectifs des libéraux par type d'exercice (CNAM)](https://www.data.gouv.fr/datasets/professionnels-de-sante-liberaux-effectif-par-type-dexercice-liberal-et-par-territoire-departement-region) · [DREES – démographie des chirurgiens-dentistes (2025)](https://drees.solidarites-sante.gouv.fr/jeux-de-donnees/DATA_250728-demographie-pharmaciens-chirurgiens-dentistes-sages-femmes)
- **Certification** : [France compétences – RNCP42629](https://www.francecompetences.fr/recherche/rncp/42629)
- **Qualité des données et enrichissement (v4.1)** : [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/) · [Insee – diffusion partielle Sirene](https://www.insee.fr/fr/information/7722095) · [societe.com – API](https://www.societe.com/solutions/api) · [Pappers – API](https://www.pappers.fr/api) · [Scalon – base FINESS](https://scalon.fr/blog/base-finess) · [CNIL – recommandations aux réutilisateurs de données publiées sur Internet (06/2024)](https://www.cnil.fr/sites/default/files/2024-06/recommandations_reutilisateurs_donnees_publiees_sur_internet.pdf) · [Annuaire Santé – CGU](https://annuaire.esante.gouv.fr/cgu) · [Génération Prospects – dentistes](https://www.generation-prospects.fr/dentistes) · [Fichiers des professionnels – chirurgiens-dentistes](https://www.fichiers-des-professionnels.fr/fichier-des-chirurgiens-dentistes-c102x1126366) · [easyfichiers – fichier des dentistes (consulté le 22/11/2026)](https://www.easyfichiers.com/fr/achat-fichier-dentistes) · [easyfichiers – fichiers santé et médecine](https://www.easyfichiers.com/fr/fichiers-sante-medecine) · mesure du RPPS du 22/11/2026 : API tabulaire de data.gouv.fr (ressource « ps-libreacces-personne-activite ») · [data.gouv.fr – Annuaire santé Ameli (CNAM)](https://www.data.gouv.fr/datasets/68e51e04c4258097a201a3cc) · [data.gouv.fr – FINESS – Structures (ANS)](https://www.data.gouv.fr/datasets/69fb10fd3d405934d1077e01) · [data.gouv.fr – ROR, offres de santé (ANS)](https://www.data.gouv.fr/datasets/6177b42dcc97a215ddd09ca5) · [ANS – ROR national](https://esante.gouv.fr/produits-et-services/repertoire-ror) · [data.gouv.fr – annuaire de l'accessibilité des cabinets (Santé.fr)](https://www.data.gouv.fr/datasets/annuaire-de-laccessibilite-des-cabinets-sante-fr) · [annuairesante.ameli.fr](https://annuairesante.ameli.fr/) · [Légifrance – article L1461-2 du code de la santé publique](https://www.legifrance.gouv.fr/affichCodeArticle.do?cidTexte=LEGITEXT000006072665&idArticle=LEGIARTI000031923894)