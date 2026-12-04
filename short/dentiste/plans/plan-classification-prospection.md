# Plan — intégrer la « Classification des structures pour la prospection » à l'existant

Rédigé le 03/12/2026. Source : `plans/Proposition Classification des structures de chirurgiens-dentistes pour la prospection.md` (version 3, décembre 2026), appelée ci-dessous **la proposition**. Code de référence : `categories.py` (6 catégories du 01/12/2026), `historique.py` (`construire`, `_CATEGORIE`), `fichier.py` (`categories_structures`, `COLUMNS`), dossier `projet.md` v4.12.

La proposition **ne remplace pas** la méthode actuelle. Ce plan dit ce qui peut en être repris, à quel coût, dans quel ordre, et ce qui demande une décision de l'auteur avant d'écrire du code. Il reste dans le cadre du plan v5 : local seulement, rien n'est montré aux clients avant le GO (≥ 3 préventes sur 30 conversations).

## 1. Ce qui existe déjà

Une grande partie de la proposition est déjà construite depuis le 01/12/2026, sous d'autres noms.

| Proposition | Existant | Écart |
| --- | --- | --- |
| 1. Nouveau cabinet (forte) | `installation` (priorité 1) : structure jamais vue où un praticien devient décideur libéral à une adresse où il ne l'était pas | La proposition exige en plus une adresse **où aucun dentiste n'exerçait**. Aujourd'hui, une installation à une adresse déjà occupée par un autre cabinet reste « Installation ». |
| 2. Nouveau titulaire dans un cabinet existant (moyenne), sous-types Reprise / Passage au statut de titulaire | `reprise` (priorité 1) : collaborateur ou salarié devenu décideur au même code postal et même numéro de voie | (a) Pas de sous-type : on ne sait pas si le précédent titulaire part. (b) Un repreneur **extérieur** (qui n'exerçait pas au cabinet) est classé « Installation » + « Départ d'un dentiste » à la même adresse : deux lignes au lieu d'une reprise. (c) Priorité 1 au lieu de moyenne. |
| 3. Titulaire qui s'installe ailleurs, sous-types Deuxième site (moyenne) / Déménagement (faible) | `nouveau_lieu` (priorité 2) : regroupe « nouveau site » (`apparu`, détail `nouveau site`) et `demenage` | Les deux sous-types sont déjà séparables dans les données ; ils ne sont pas exposés. Un « nouveau site » dont le cabinet d'origine disparaît ensuite est en fait un déménagement. |
| 4. Nouveau praticien dans une équipe (faible) | `equipe` (priorité 2) = `praticien_nouveau` seulement (praticien absent de **tout** le RPPS auparavant) | La proposition vise **toute arrivée** d'un dentiste dans une structure existante. Ce n'est pas un événement de l'historique aujourd'hui (seulement `praticien_structure.first_seen`). |
| 5. Cessation ou succession (hors fichier, flux d'alerte) | `depart` (`disparu`, `dans_fichier=False`) ; `detachee` et `succession` en Administratif | Pas de sous-type avec / sans successeur, pas de lien avec la reprise à la même adresse, pas de statut « à confirmer ». Le mode **alerte** est en Phase C (non construit, conditionné aux ventes). |
| Identifiant d'événement commun | `id_precedent` relie une succession ou un déménagement à l'ancienne structure | Pas d'identifiant partagé entre un départ et une arrivée à la même adresse. |
| Exclusions (contact, rattachements, détachements, réapparitions, administratif) | Administratif masqué par défaut et hors fichier client | `contact` (« Contact mis à jour », priorité 3) est encore une catégorie du fichier client. |
| Champs : date de première apparition, structure, adresse, type de structure, spécialité, téléphone | `apparu_le`, `id_structure`, `raison_sociale`, `adresse`, `type_structure`, `specialites`, `telephone`, `telephone_gestionnaire` | Manquent : praticien concerné (nom + RPPS), ancien cabinet en colonne, contexte d'exercice, téléphone secondaire (ancien cabinet), fiabilité, date de fin de validité, sous-type, identifiant d'événement. |
| Type « maison de santé » | Non : le périmètre RPPS est SA05/07/08/09 (centre, cabinet individuel, de groupe, société d'exercice) | Une maison de santé pluriprofessionnelle n'est pas une structure RPPS de ce périmètre. FINESS la connaît (catégorie 603, déjà archivée) : rapprochement par l'adresse, étape K4 bis (section 7). |

### Points à vérifier de la proposition : où on en est

1. **Statut titulaire / collaborateur / salarié lisible ?** **Oui.** Le RPPS donne `Code rôle` (FON-01 titulaire, FON-02 associé, FON-17 collaborateur) et le mode d'exercice (L/S/B), déjà lus par `qualify.load_activites` (`decideur`, `collaborateur`). La distinction 2 / 4 est **lue** quand le praticien reste dans la même structure ; elle est **déduite** quand il faut rapprocher deux structures par l'adresse.
2. **Reconnaissance d'adresse.** Une règle existe : `diff.meme_adresse_sql` (même code postal et même numéro de voie ; voie normalisée si un numéro manque). Son **taux d'erreur n'est pas mesuré** : étape K0.
3. **Échantillon de 30 lignes** : étape K5.
4. **Délai entre l'apparition au RPPS et l'ouverture réelle** : inconnu. Seul le délai Insee → RPPS des sociétés est observé (2 semaines à 5 mois, 7 cas, dossier v4.11). Reste en section 7 du dossier.
5. **Lignes par mois dans 40 à 50 km d'un labo.** Mesurable maintenant avec la « zone active » de la page Recrutement (`labos.ZoneActive`, `nb_evenements_proches`) : étape K0. Ordre de grandeur, **France entière**, historique du 19/11 au 02/12/2026 (mesuré le 03/12/2026) : 17 installations, 12 reprises, 10 nouveaux sites, 43 déménagements hors adresse vide, 10 « équipe », 16 départs, 186 lignes administratives. À cette cadence, un rayon de 40 km ne verrait que quelques installations ou reprises par mois : à confirmer, l'archive n'a que 14 jours.

## 2. Décisions de l'auteur (03/12/2026)

Ces points contredisaient l'existant ou le dossier. L'auteur a retenu les recommandations du plan le 03/12/2026 ; la dernière colonne est donc la décision. Elles sont à consigner dans `projet.md` v4.13 (section 4).

| # | Question | Existant | Proposition | Décision |
| --- | --- | --- | --- | --- |
| D1 | Que contient le fichier de prospection ? | Tout le périmètre de la zone, une ligne par structure, avec `evenement` (sinon « Établi ») ; dossier § 3.3 : « périmètre complet livré avec colonnes indicateurs » | Les catégories 1 à 4 seulement, une ligne par événement | **Périmètre complet gardé**, plus une feuille « Changements » (une ligne par événement, catégories 1 à 4) dans le même classeur. Le filtre « seulement les changements » devient une option de la spécification de segment, pas le défaut. |
| D2 | Priorités | Installation 1, Reprise 1, Nouveau lieu 2, Équipe 2, Départ 3, Contact 3 | Forte / moyenne / faible, avec Reprise moyenne, Déménagement faible, Équipe faible | Échelle de la proposition adoptée (1 forte, 2 moyenne, 3 faible), par **sous-type**. Les deux échelles sont des **hypothèses** de jugement ; celle de la proposition est la plus fine. |
| D3 | « Contact mis à jour » dans le fichier client | Catégorie du fichier (priorité 3) | Exclu | Exclu du fichier client (`dans_fichier=False`) : le nouveau numéro est déjà dans `telephone`. Gardé sur la page Historique et dans son export. |
| D4 | Règle 3 de la proposition (s'installer dans une structure déjà occupée, à une nouvelle adresse = catégorie 4) | Pas d'événement : rejoindre une structure existante n'en produit aucun, sauf praticien inconnu du RPPS | « À confirmer » dans la proposition | Règle de la proposition adoptée, construite seulement après la mesure de bruit de K0.3 (444 arrivées de praticiens dans des structures existantes en 14 jours, contre 10 « équipe » aujourd'hui). |
| D5 | Second source pour confirmer une cessation | « Départ » sans confirmation | Statut « à confirmer » tant qu'une seconde source ne corrobore pas | Seconde source = **annuaire santé Ameli** (absence du praticien à cette adresse dans le fichier hebdomadaire suivant), le « devenir » RPPS déjà calculé (« plus aucune activité ») et, pour les structures avec SIRET, l'**établissement fermé ou un lien de succession Sirene** (section 7). BODACC seulement comme **signal interne**, jamais livré (règle v4.1) ; livrer un statut qui en dérive est une question pour l'avocat. |
| D6 | Numéro RPPS du praticien dans le fichier client | Noms des praticiens livrés (`praticiens`), pas leur numéro | Nom et numéro RPPS | Le **nom** du praticien concerné est livré (comme `praticiens` aujourd'hui). Le **numéro RPPS** n'est pas livré tant que l'avocat n'a pas répondu ; il est ajouté à la question RPPS déjà ouverte (charte de réutilisation, § 3.14). |

## 3. Étapes

Ordre : d'abord ce qui coûte peu et se calcule **à la lecture** (aucune reconstruction de l'historique), puis les nouvelles détections dans `historique.construire`, puis le format du fichier client. Chaque étape est utilisable seule.

### K0 — Mesures préalables (sans changer le code livré)

**État au 03/12/2026 :** mesures automatiques faites (`uv run prospection mesure-classification` → `plans/mesure-classification.md`) ; vérifications à la main à faire sur `data/out/mesure/classification/2026-12-03/` (`k0-1-adresses.csv` : 45 paires ; `k0-3-arrivees.xlsx` : 30 arrivées ; échantillons en XLSX depuis le 03/12/2026) ; K0.4 attend une clé de l'API FHIR. À refaire après le 19/12/2026 (un mois d'archive).

**K0.1 vérifié le 03/12/2026 (provisoire)** : 45 paires. Faux positifs de la règle : 0 sur 30 (borne haute à 95 % ≈ 10 %). Faux négatifs : 2 ou 3 sur 15 paires « différentes au même code postal » : un ancien cabinet scindé en deux structures au numéro voisin (23 → 21, même rue, quelques mètres d'après la BAN) et un lieu-dit réécrit en rue (≈ 100 m, incertain). Source : résumés IA de Google, pas une source primaire ; à recouper sur la BAN ou Ameli. **Décision proposée : la règle ne change pas avant K2** ; un faux négatif fait perdre l'héritage de date (le nouveau cabinet passe pour une installation) mais ne crée pas de faux « même lieu ». Le cas « numéro voisin » sera traité par l'adresse occupée de K2 si l'échantillon de janvier en montre d'autres. Voir K0.3 ci-dessous.

**K0.3 vérifié le 04/12/2026 (partiel)** : 30 arrivées. 14 tranchées par l'annuaire santé Ameli archivé (09/11 avant l'historique, 30/11 après ; rapprochement par prénom + nom, un indice) : 6 vraies arrivées (absent de l'adresse le 09/11, présent le 30/11), 3 réorganisations ANS (déjà à l'adresse le 09/11), 5 salariés de centre de santé. 16 **incertaines** : surtout des collaborateurs, dont 6 nouveaux au RPPS, absents d'Ameli aux deux dates ; 8 recherches web sans résultat probant. **Conséquence** : les arrivées de collaborateurs ne se vérifient pas vite par des sources publiques ; K3 (règle 3, D4) attend le recalcul de l'indice Ameli sur les fichiers suivants (après le 19/12/2026), et « Équipe » élargie serait livrée « à confirmer », comme les départs (D5).

1. **Adresse** (point 2) : tirer 30 paires « même adresse » et 30 paires « adresse différente, même code postal » parmi les événements reprise / installation / départ ; vérifier à la main (Annuaire des entreprises, annuaire santé Ameli). Résultat : taux d'erreur de `meme_adresse_sql`, dans `plans/phaseA-mesures.md` ou une note datée.
2. **Volume par labo** (point 5) : pour les labos importés (page Recrutement), distribution de `nb_evenements_proches` à 40 et 50 km par catégorie et par mois d'archive. Script ponctuel ou nouvelle section de `prospection mesure` ; comptages seulement. À refaire quand l'archive aura 60 puis 90 jours.
3. **Arrivées dans des structures existantes** (D4) : 30 cas tirés des 444 arrivées, classés à la main (vraie arrivée, rattachement ANS, remplaçant mal codé, salarié de centre). Décide si K3 est utile et avec quel filtre de rôle.

4. **Dates dans l'API FHIR Annuaire Santé** (section 7, n° 7) : sur 20 structures dont l'archive connaît la date d'apparition, regarder si `meta.lastUpdated` des ressources `PractitionerRole` et `Organization` date le changement. Une heure de test ; si oui, la date « apparu dans nos données » peut être complétée d'une date de mise à jour ANS (point 4 de la proposition).
5. **Diff hebdomadaire Ameli** (section 7, n° 2) : sur les entrées nouvelles et disparues entre deux fichiers, part qui correspond à un événement RPPS de la même semaine, part de simples réécritures d'adresse.

### K1 — Sous-types et priorités, à la lecture (`categories.py`, `historique.py`)

Aucune nouvelle table ; la classification reste calculée à la lecture (`_CATEGORIE`), comme aujourd'hui.

**Fait le 04/12/2026** : points 1, 2, 3 (Guide : une ligne par sous-type ; export de l'historique : colonne `sous_type`), 4 et 6 ; point 5 côté API (`sous_type` filtre et champ, `sous_types` dans les référentiels, contrat OpenAPI et types du frontend). Page Historique : filtre « Sous-types » (catégories qui en ont plusieurs), sous-type sous le badge, aide par sous-type ; les cartes de chiffres restent par catégorie (`par_categorie`). Le sous-type d'installation `adresse_occupee` attend K2.1. L'origine est gardée dans `id_precedent` de l'apparition (structure où le titulaire était collaborateur, ou dont il était déjà décideur) ; le sous-type se lit sur son statut actuel (retirée : reprise, déménagement ; sinon passage au statut de titulaire, deuxième site). Sur l'historique du 19/11 au 03/12/2026 : Installation 18, Reprise 4, Passage au statut de titulaire 9, Deuxième site 10, Déménagement 48, Nouveau praticien 10.

1. `categories.py` : ajouter une dataclass `SousType` (code, libellé, priorité, définition, exemple inventé) et `Categorie.sous_types` ; la priorité d'une ligne devient celle de son sous-type. Échelle 1 / 2 / 3 (D2).
   - `reprise` → `passage_titulaire` (collaborateur devenu titulaire, le précédent reste) et `reprise` (le précédent part), voir K2.
   - `nouveau_lieu` → `deuxieme_site` (`apparu` « nouveau site », cabinet d'origine toujours présent) et `demenage` (événement `demenage`, ou « nouveau site » dont l'origine n'est plus présente). L'origine se lit dans `detail` (« déjà décideur de … ») ; ajouter l'identifiant de la structure d'origine dans `id_precedent` de l'apparition pour ne pas reparser le texte.
   - `installation` → `nouvelle_adresse` et `adresse_occupee` (K2.1).
2. `historique.evenements` : nouvelle colonne `sous_type` (expression SQL voisine de `_CATEGORIE`), `priorite` lue du sous-type ; filtre `sous_types`.
3. Fiche « Guide » et feuille « Signification » : une ligne par sous-type, exemples inventés (aucun vrai nom).
4. `contact` hors fichier client (D3).
5. API : `sous_type` dans le schéma des événements, `sous_types_evenement` dans `GET /v1/referentiels` ; `uv run prospection openapi` ; types du frontend (`pnpm types`) ; filtre et cartes par sous-type sur la page Historique (aide par l'icône et la modale, pas d'infobulle longue).
6. Tests : un cas par sous-type dans l'historique fictif (`historique_fictif`), priorité par sous-type, `contact` absent du fichier client.

### K2 — Détections nouvelles dans `historique.construire`

L'historique est reconstruit en entier à chaque publication (idempotent) : les nouvelles colonnes s'ajoutent sans migration, au prix d'une version d'historique de plus.

**Fait le 04/12/2026** : points 1, 2, 3, 5 et 6. Deux tables de plus dans chaque version de l'historique : `adresse_avant` (autres structures et praticiens à la même adresse à l'extraction précédente, pour chaque nouveau cabinet) et `lien_evenement` (arrivée et départ « Disparu » à la même adresse ; « Détachée » écartée : le décideur exerce toujours). À la lecture : installation → `nouvelle_adresse` (1) ou `adresse_occupee` (2) ; installation liée à un départ → Reprise ; départ → `avec_successeur` ou `sans_successeur` (3) ; `fiabilite` (`categories.FIABILITES`) ; `id_ancien_cabinet`. Les versions publiées avant se lisent encore (tables absentes : rien de lié, nouvelle adresse). **Pas fait** : point 4 (corroboration Sirene : il faut d'abord archiver le fichier des liens de succession) ; le comptage unique d'un événement lié dans les cartes (la reprise et le départ restent deux lignes, avec le même `id_evenement`). Historique du 19/11 au 03/12/2026 : nouvelle adresse 9, adresse déjà occupée 9, reprise 4, passage au statut de titulaire 9, départ avec successeur 2, sans successeur 20.

1. **Adresse déjà occupée** (catégorie 1 stricte) : dans la table `apparition`, compter les structures **présentes à l'extraction précédente** à la même adresse (`meme_adresse_sql`), hors celles du même décideur (déjà classées administratif). Colonnes `nb_structures_adresse_avant`, `nb_praticiens_adresse_avant`. `installation` + 0 → `nouvelle_adresse` (priorité forte) ; > 0 → `adresse_occupee`. Le texte de la proposition « adresse où aucun dentiste n'exerçait » ne peut viser que **notre archive** (pas d'historique avant le 19/11/2026) : à écrire dans la définition.
2. **Identifiant d'événement** (`id_evenement`) : relier, dans une fenêtre de `DELAI_DISPARU` extractions, une arrivée (`apparu`, ou `succession` à la même adresse) et un départ (`disparu`, `detachee`) **à la même adresse**. Identifiant déterministe (hash des identifiants de structure et du premier jour), stable d'une reconstruction à l'autre. Effets :
   - `installation` liée à un départ → sous-type `reprise` de la catégorie 2 (repreneur extérieur), une seule ligne ;
   - `reprise` (collaborateur) liée à un départ → `reprise` ; sans départ → `passage_titulaire` ;
   - `depart` lié → sous-type `avec_successeur` ; sinon `sans_successeur`.
   Un même événement n'est compté qu'une fois dans les cartes de la page Historique, le comptage `nb_evenements_lieu` et la zone active.
3. **Fiabilité** (`fiabilite` = `certaine` ou `deduite`) par règle écrite dans `categories.py` : certaine quand tout est lu dans le RPPS sur une même structure (rôle, identifiant, praticien) ; déduite dès qu'un rapprochement passe par l'adresse (`meme_adresse_sql`, parsing de `detail`) ou par une fenêtre de temps. Ne pas confondre avec `confiance_contact` (A/B/C, contacts).
4. **Corroboration Sirene** (section 7, n° 4) : quand l'ancienne et la nouvelle structure ont un SIRET (`siret_rpps` ou retrouvé), un lien de succession Sirene entre les deux établissements fait passer une reprise en `certaine` ; un établissement fermé à l'Insee confirme un départ (D5).
5. **Ancien cabinet** : `id_ancien_cabinet` explicite (aujourd'hui dans `detail` ou `id_precedent`), pour joindre son téléphone en K4.
6. Tests : un cas fictif par lien (reprise extérieure, passage au statut de titulaire, départ avec et sans successeur, deuxième site, déménagement, adresse occupée), identifiant stable après deux reconstructions, garde-fou « jamais de vrai historique dans les tests ».

### K3 — Arrivée d'un praticien dans une équipe (catégorie 4 élargie), si K0.3 le justifie

**Fait le 04/12/2026, avec un filtre prudent (décision de l'auteur : construire sans attendre la vérification K0.3 complète)** : table `arrivee` dans chaque version (praticien entré dans une structure déjà présente, hors successions du jour et hors décideur absent du RPPS, déjà « Nouveau praticien » ; origine, rôle, mode, centre, second lieu) et type d'événement `arrivee`. Écart avec le point 2 : l'arrivée est une **catégorie à part**, « Arrivée dans une équipe (à confirmer) » (priorité 3, fiabilité déduite), **masquée par défaut** sur la page Historique et **hors fichier client**, à fondre dans « Équipe » quand le filtre sera validé. Filtre (`historique._ARRIVEE_RETENUE`, appliqué à la lecture : recalibrable sans reconstruction) : écartées en Administratif les origines « sans structure », « même adresse » et inconnue, et les salariés de centre de santé. **Hypothèse**, non mesurée. Historique du 19/11 au 03/12/2026 : 480 arrivées, 107 retenues, 373 en Administratif (sans structure 236, autre adresse 167, nouveau au RPPS 53, même adresse 15, autre activité 9 ; filtre avant centres).

1. Nouvel événement `arrivee` dans `construire` : un RPPS présent dans `rpps_praticiens` d'une structure **déjà présente** à l'extraction précédente, absent de cette structure avant, hors remplaçants (déjà exclus) et hors successions et rattachements du même jour. `detail` : rôle lu (titulaire, associé, collaborateur, salarié) et structure d'origine du praticien s'il en avait une.
2. Classement : `equipe`, sous-types `nouveau_praticien` (absent du RPPS, l'actuel `praticien_nouveau`) et `arrivee` ; un titulaire qui arrive dans une structure où le titulaire précédent part relève de la catégorie 2 (règle de chevauchement 1, via `id_evenement`).
3. Filtre de bruit décidé en K0.3 (rôle, centre de santé ou non, taille de la structure).
4. `TYPES_EVENEMENT`, `LIBELLES`, export, référentiels, README.

### K4 — Fichier client (`fichier.py`, `segment.py`)

1. `categories_structures` renvoie l'événement retenu entier (catégorie, sous-type, identifiant, praticien, ancien cabinet, fiabilité), plus seulement un code.
2. Colonnes ajoutées après `que_faire` (§ 3.4 du dossier à mettre à jour) : `sous_type`, `id_evenement`, `praticien_concerne` (nom seulement, D6), `ancien_cabinet`, `telephone_ancien_cabinet` (contact corrigé de l'ancien cabinet, avec sa source), `contexte_exercice` (seul / structure déjà présente), `fiabilite`, `valide_jusqu_au`. Une définition par colonne dans `DEFINITIONS`.
3. **Date de fin de validité** : durée par sous-type dans `categories.py` (**hypothèse**, par exemple 6 mois pour une installation, 3 mois pour un déménagement), remplaçant le seul `RECENT_JOURS` = 90. Au-delà, la ligne redevient « Établi » dans le fichier.
4. Feuille **« Changements »** (D1) : une ligne par événement des catégories 1 à 4 de la zone et de la période, triée par priorité puis date ; mêmes colonnes de contact que « Cabinets ». La feuille « Cabinets » reste complète.
5. `segment.py` : `SpecV2` avec `categories` et `sous_types` à garder et `seulement_changements`, montée dans `MONTEES` ; la v1 reste lisible. Le prix reste calculé sur les sites distincts livrés.
6. `vente.py` (extrait gratuit de 20 lignes, résumé de zone) : montrer d'abord les lignes des catégories 1 et 2 de la zone, puis compléter avec le stock ; le résumé de zone (`linkedin.py`) donne les comptages par catégorie, sans donnée personnelle.
7. Recrutement : `labos.TYPES_ZONE_ACTIVE` compte les **événements** (`id_evenement`), pas les lignes, et peut se limiter aux sous-types de priorité forte et moyenne.
8. Tests : `test_v4` (colonnes, feuilles), `test_api`, `test_contrat_openapi_a_jour`, parcours Playwright du configurateur si une option de segment y apparaît.

**Fait (04/12/2026).** `categories.VALIDITE_JOURS` (hypothèse : 180 jours installation, reprise, passage au statut de titulaire ; 120 deuxième site, nouveau praticien ; 90 déménagement, arrivée, départ ; 30 contact) remplace `RECENT_JOURS` sans période (qui devient la plus longue validité, pour la requête). `fichier.evenements_fichier` (événements valides des catégories du fichier), `categories_structures` renvoie l'événement entier ; colonnes `sous_type` … `valide_jusqu_au` ; `historique.evenements` donne `praticien_concerne` (nom lu dans les activités archivées, d'après le RPPS de l'événement ou le premier cité dans le `detail` d'un nouveau cabinet) ; `historique.structures` pour l'ancien cabinet. Feuille « Changements » (`COLONNES_CHANGEMENTS`), écrite quand la colonne `evenement` est livrée. `segment.SpecV2` (`FiltresV2` : `evenements` dont `etabli`, `sous_types`, `seulement_changements`), montée 1 → 2 ; `/v1/apercu` accepte toute version ; case « Seulement les cabinets avec un changement » dans le configurateur. Extrait gratuit : priorités 1 et 2 d'abord, colonne `sous_type`. Recrutement : `labos.uniques` (une ligne par `id_evenement`). Non fait : résumé de zone par catégorie (`linkedin.py`), limitation de la zone active aux priorités forte et moyenne.

### K4 bis — Contexte venu de FINESS et d'Ameli (colonnes indicateurs)

1. `en_maison_de_sante` : site à la même adresse (`meme_adresse_sql`) qu'un établissement FINESS de catégorie 603 ouvert. Garder la catégorie et la date d'ouverture dans la table réduite de FINESS – Structures (`CHAMPS_EGE`, noms de champs à vérifier dans le JSON) : l'extraction CSV géolocalisée n'est plus mise à jour sur data.gouv.fr.
2. `date_ouverture_finess` pour les centres de santé : vraie date d'ouverture (`dateouv`), à côté de `apparu_le`.
3. `nature_exercice_ameli` (libéral intégral, activité salariée, temps partiel hospitalier) et `secteur_conventionnel` lus sur la ligne Ameli déjà rapprochée pour le téléphone (`enrich/ameli.py`) : un praticien « temps partiel hospitalier » sur un nouveau site confirme des vacations (sous-type `deuxieme_site`, priorité faible).
4. Chaque valeur est une ligne d'`enrichissement` (source, méthode, date, confiance) ; jamais de réécriture des colonnes `*_rpps`.

### K5 — Validation sur 30 lignes (point 3 de la proposition)

Tirer 30 lignes de la feuille « Changements » sur 2 ou 3 départements (21, 69 et un grand département), vérifier chacune à la main (appel du cabinet hors prospection, annuaire santé Ameli, Annuaire des entreprises). Mesurer par sous-type : part « certaine » / « déduite », part juste, part injoignable. Résultat dans une note datée ; un sous-type dont plus d'un tiers des lignes est faux (seuil **hypothétique**) reste masqué du fichier client. Ces 30 lignes peuvent servir d'extraits pour les conversations du test de demande.

### K6 — Flux « cessation ou succession » (catégorie 5) : conception seulement

Le mode **alerte** est en Phase C, construit seulement si les ventes le justifient (dossier § 0). Avant cela :

1. Sur la page Historique et dans son export : catégorie `depart` avec sous-types `avec_successeur` / `sans_successeur` (K2.2) et `statut_confirmation` = « à confirmer » / « confirmé » (D5 : Ameli hebdomadaire, devenir RPPS).
2. Pour un labo : « un de mes clients ferme ou change de titulaire » suppose de connaître ses clients. Aujourd'hui, seule la liste de prospects existe en base. Le rapprochement « mes cabinets clients » attend la Phase C.

## 4. Documentation et dossier

1. `projet.md` → **v4.13** : section « Ce qui change par rapport à la v4.12 » (sous-types, priorités par sous-type, identifiant d'événement, fiabilité, durée de validité, feuille « Changements », contact hors fichier) ; § 3.4 (colonnes), § 3.6 (garde-fou 2, définitions des événements), § 7 (délai apparition RPPS → ouverture, taux d'erreur d'adresse tant que K0.1 n'est pas fait, volume par labo), § 3.14 (D6). Les jugements de la proposition (« le laboratoire habituel est souvent conservé », « un déménagement change rarement les habitudes ») sont des **hypothèses** : aucune source.
2. `README.md` et `README.fr.md` (catégories, colonnes, page Historique), puis `pandoc` pour les deux HTML et `projet.html`.
3. `CLAUDE.md` : ligne « Categories for a lab » mise à jour.

## 5. Estimation (hypothèse)

| Étape | Charge | Dépend de |
| --- | --- | --- |
| K0 | 2 à 3 jours (surtout de la vérification à la main) | — |
| K1 | 1 à 2 jours | D2, D3 |
| K2 | 2 à 3 jours | K0.1 |
| K3 | 1 à 2 jours | K0.3, D4 |
| K4 | 2 à 3 jours | K1, K2, D1, D6 |
| K4 bis | 1 à 2 jours | K0.5 |
| K5 | 1 jour de vérification | K4 |
| K6 | conception : 0,5 jour ; construction : Phase C | ventes |

K0, K1 et D1 à D3 suffisent pour une première version utile au test de demande (sous-types visibles, contact exclu, priorités revues). K2 apporte le gain principal de la proposition (repreneur extérieur, identifiant d'événement, fiabilité).

## 6. Ce qui n'est pas repris

- **Le fichier limité aux catégories 1 à 4** comme seul livrable : contredit le dossier (périmètre complet) ; repris comme feuille et comme option de segment (D1).
- **Maison de santé** comme type de structure RPPS : absente du périmètre ; reprise comme indicateur `en_maison_de_sante` venu de FINESS (section 7, K4 bis).
- **Date d'installation avant l'archive** : impossible (le RPPS n'a aucune date d'activité) ; « première apparition » reste « apparu dans nos données ».
- **Alerte automatique** au labo : Phase C.

## 7. Autres jeux de données utiles (repérage du 03/12/2026)

Classés par rapport coût / gain pour la classification. Rien n'est encore intégré ; chaque source suit les règles du dossier (archive immuable datée, URL résolues par l'API de data.gouv.fr, colonnes choisies par nom d'en-tête, ligne d'`enrichissement` par valeur ajoutée).

### Déjà archivés, champs non utilisés

| # | Source | Ce qui est inutilisé | Usage pour la classification | Constat |
| --- | --- | --- | --- | --- |
| 1 | **FINESS** (extraction géolocalisée archivée le 12/05/2026 ; FINESS – Structures, ANS, hebdomadaire dans l'archive) | Catégorie 603 « Maison de santé (L.6323-3) » ; date d'ouverture (`dateouv`) | Type « maison de santé » de la proposition ; vraie date d'ouverture des centres (point 4 de la proposition, pour les centres seulement) | **3 107** établissements de catégorie 603 dans l'extraction du 12/05/2026 (compté le 03/12/2026). Les fichiers TXT ne sont plus mis à jour sur data.gouv.fr ; l'ANS publie deux flux JSON dont le libellé de catégorie est absent ([discussion data.gouv.fr](https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements/discussions)). |
| 2 | **Annuaire santé Ameli** (CNAM, hebdomadaire) | `nature_exercice` (libéral intégral 42 724 entrées dentistes, activité salariée 2 591, temps partiel hospitalier 214, temps plein hospitalier 37, interdiction d'exercer 9 ; fichier du 30/11/2026) ; `secteur_conventionnel` ; différence d'une semaine à l'autre | Seconde source des départs (D5) ; corroboration des installations ; repérage des vacations | Entre les fichiers du 09/11 et du 30/11/2026 : **446** entrées nouvelles et **329** disparues (clé nom + prénom + code postal + voie, non vérifiées : une adresse réécrite compte pour une de chaque). Ameli garde parfois l'ancienne adresse : une présence ne réfute pas un départ, une absence le corrobore. Archive incomplète (fichier PS du 23/11 absent) : à vérifier. |
| 3 | **RPPS, troisième fichier** `dipl-autexerc` (listé dans `ingest/rpps.py`, jamais archivé) | Diplômes et autorisations d'exercice | Repérer un diplôme étranger ou une autorisation récente (arrivée de l'étranger, catégorie « Équipe ») | **Colonnes non vérifiées** ; une date de diplôme n'est pas confirmée ([documentation ANS des extractions](https://industriels.esante.gouv.fr/sites/default/files/media/document/Annuaire_DSFT_Extractions_donnees_libre-acces_v3.pdf)). Lire l'en-tête avant de décider. Priorité basse. |

### Nouvelles sources

| # | Source | Apport | Limites | Priorité |
| --- | --- | --- | --- | --- |
| 4 | **Sirene : liens de succession** (`StockEtablissementLiensSuccession`, mensuel, parquet ; [base Sirene sur data.gouv.fr](https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret), [Insee](https://www.insee.fr/fr/information/3591226)) et **stock des établissements** (NAF 86.23Z : date de création, état fermé et date) | SIRET prédécesseur, SIRET successeur et date du lien : une reprise ou une cession devient **lue** (fiabilité certaine) au lieu d'être déduite de l'adresse ; une fermeture Insee confirme un départ (D5) ; une création d'établissement 86.23Z est une seconde source pour les installations | Liens connus seulement s'ils sont déclarés ([lettre Sirene n° 2](https://www.insee.fr/fr/information/3897526)) ; ne vaut que pour les structures avec SIRET (89 % / 68 % / 92 % des sites en 21 / 23 / 69 après correction) ; le RPPS enregistre une société 2 semaines à 5 mois après l'Insee ; le format CSV s'arrête au 01/01/2027 (prendre le parquet) ; unités opposées à la diffusion commerciale exclues comme aujourd'hui | **Haute** (K2.4, D5) |
| 5 | **API FHIR Annuaire Santé** (ANS, gratuite avec clé ; [data.gouv.fr](https://www.data.gouv.fr/dataservices/api-fhir-annuaire-sante)) | Mêmes données que l'extraction RPPS ; `meta.lastUpdated` pourrait dater un changement à la ressource près | Utilité des dates **non vérifiée** (seul un exemple de 2019 dans le guide d'implémentation) ; ne remplace pas l'archive | **Moyenne** : un test d'une heure (K0.4) |
| 6 | **Zonage des chirurgiens-dentistes** (ARS, méthode 2024 : zones très sous-dotées, sous-dotées, intermédiaires, non prioritaires ; régulation du conventionnement en zone non prioritaire depuis le 01/01/2025, [ARS PACA](https://www.paca.ars.sante.fr/media/139787/download), [guide ARS Centre-Val de Loire](https://www.centre-val-de-loire.ars.sante.fr/system/files/2024-09/2024_08_09_Zonage_Chirurgien_Dentiste_Guide.pdf)) | Colonne de contexte `zonage_ars` : une installation en zone très sous-dotée (aides) ou une zone où l'installation est régulée explique les flux ; argument pour le résumé de zone | **Aucun jeu national ouvert trouvé** : arrêtés régionaux en PDF, liste par commune ; 13 régions à saisir et à tenir à jour | Basse (après les ventes) |
| 7 | **RNE de l'INPI** (API gratuite avec compte, quotidienne ; [INPI](https://www.inpi.fr/ressources/formalites-dentreprises/acces-lapi-formalite-rne)) | Formalités des sociétés d'exercice : création, cession, cessation, transfert | Recoupe BODACC ; contient les dirigeants (données personnelles, jamais stockées d'après les règles actuelles) ; mêmes réserves que BODACC (jamais livré) | **Pas avant l'avocat** |
| 8 | **Démographie agrégée** (CNAM, [effectifs des libéraux par type d'exercice et département](https://www.data.gouv.fr/datasets/professionnels-de-sante-liberaux-effectif-par-type-dexercice-liberal-et-par-territoire-departement-region) ; DREES, [démographie des chirurgiens-dentistes](https://drees.solidarites-sante.gouv.fr/jeux-de-donnees/DATA_250728-demographie-pharmaciens-chirurgiens-dentistes-sages-femmes)) | Dénominateurs pour le résumé de zone (part de la zone qui change en un an) et contrôle de vraisemblance des volumes de K0.2 | Agrégé, annuel, pas de ligne par cabinet | Basse |

Déjà écartés par le dossier, non repris : ROR, accessibilité Santé.fr (23/11/2026), Doctolib, Pages Jaunes, Google Places, e-mails devinés, adresses MSSanté.

Ordre proposé : n° 1 et n° 2 dans K4 bis (déjà archivés, aucun nouveau téléchargement), n° 4 dans K2 (gain principal sur la fiabilité des reprises et des départs), n° 5 en test dans K0. Les n° 6 à 8 attendent les ventes ou l'avocat.
