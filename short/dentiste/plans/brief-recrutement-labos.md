# Brief pour Claude Code : page « Recrutement des labos » (`/recrutement`)

> Version 1 (29/11/2026), corrigée le 29/11/2026 après les premiers appels réels (§ 13, « Constats »). À lire en entier avant de coder. Les éléments marqués **à vérifier** n'ont pas été confirmés : les confirmer au premier contact avec l'API, puis corriger ce brief si besoin.

---

## 0. Étape zéro obligatoire : lire le dépôt avant de coder

Ce brief a été écrit **sans accès au dépôt**. Avant toute implémentation :

1. Lire `plans/plan-v5-local.md`, le README, et le document de cadrage du projet (v4.11) s'il est dans le dépôt.
2. Repérer et **suivre les conventions existantes** : structure FastAPI, accès à la base, migrations, schémas Pydantic, tests, CLI (`ingest`, `diff`, `preview`, `export`, `run-alerts`), composants Nuxt UI déjà utilisés, noms des tables (`structure`, `evenement`, `geo_commune`, `prospect`…).
3. Ouvrir la page `/prospects` et son modèle : c'est elle qui reçoit les labos recrutés. Réutiliser son vocabulaire de statuts.
4. Écrire un **plan court** (fichiers touchés, migrations, endpoints, composants) et le soumettre avant d'implémenter.

Ne pas inventer de noms de tables ou de colonnes : adapter ce brief à ce qui existe.

---

## 1. Objectif

Ajouter une page **`/recrutement`** qui sert à **identifier les bons laboratoires de prothèse dentaire à contacter** pour mener le test de demande (entretiens de découverte, validation de l'outil, prospection). Elle ne remplace pas `/prospects` (suivi) : elle alimente `/prospects`.

Fonction centrale : **filtrage riche par profil de laboratoire**, dont un **filtre de rayon**. Cas d'usage principal : un nouveau cabinet (ou un déménagement, une succession) est détecté à une adresse précise ; l'utilisateur veut voir les labos situés à proximité de ce cabinet, les filtrer par profil et les ajouter à `/prospects`.

### Hors périmètre (ne pas construire)
- Aucun envoi de message, aucune automatisation LinkedIn, aucun scraping de LinkedIn, Google, Pages Jaunes, Doctolib, annuaires privés.
- Aucune API payante (societe.com, Pappers).
- Aucune donnée client réelle exposée en ligne : tout reste **local**.
- Aucun stockage de noms de dirigeants issus de Sirene (voir section 8).

---

## 2. Source de données : API Recherche d'entreprises (Sirene)

URL : `https://recherche-entreprises.api.gouv.fr` (documentation : `/docs/`). Gratuite, sans clé. Données de l'Insee et du registre national des entreprises. Contenu vérifié le 29/11/2026 par lecture de la documentation et deux requêtes de test.

### Règles d'usage de l'API (documentation)
- **7 requêtes par seconde par adresse IP** ; erreur HTTP **429** avec en-tête `Retry-After` à respecter. Prévoir un limiteur et un back-off.
- **Envoyer un en-tête `User-Agent` explicite** (nom du projet).
- `per_page` limité à **25** ; pagination par `page`.
- Les entreprises **non diffusibles** et celles dont l'immatriculation a été refusée ne sont **pas** dans l'API.
- La mention `[PROTÉGÉ]` indique des dirigeants opposés à la diffusion de leurs informations personnelles.
- L'API ne donne **pas** toutes les données de la base Sirene : elle sert à retrouver des entreprises.

### Endpoints
- `GET /search` : recherche textuelle et filtres. Les filtres `departement`, `region`, `code_postal`, `code_commune`, `epci` s'appliquent aux **établissements** ; `activite_principale` et `nature_juridique` s'appliquent à l'**unité légale**.
- `GET /near_point?lat=&long=&radius=` : établissements autour d'un point, **rayon ≤ 50 km** (défaut 5 km), avec filtres `activite_principale` et `section_activite_principale` seulement. **Ne pas s'en servir comme moteur de rayon** (voir section 5).

### Paramètres de `/search` utiles (liste vérifiée)
`q`, `activite_principale`, `categorie_entreprise` (PME, ETI, GE), `convention_collective_renseignee`, `id_convention_collective`, `code_postal`, `code_commune`, `departement`, `region`, `epci`, `nature_juridique`, `tranche_effectif_salarie`, `etat_administratif` (A, C), `est_ess`, `est_entrepreneur_individuel`, `est_association`, `est_organisme_formation`, `est_qualiopi`, `est_finess`, `date_naissance_personne_min/max` et `type_personne` (voir section 8), `ca_min/max`, `resultat_net_min/max`, `limite_matching_etablissements` (1 à 100), `page_etablissements`, `sort_by_size`, `minimal` et `include`.

**Il n'existe pas de filtre de recherche sur `date_creation`** : filtrer après récupération, en base locale.

### Comment repérer les vrais labos dentaires
- **IDCC 0993** = convention collective nationale des prothésistes dentaires et des personnels des laboratoires de prothèse dentaire (confirmé). Filtre : `id_convention_collective=0993`. Il n'existe que pour les entreprises qui emploient du personnel : les labos tenus par une personne seule en sont absents.
- **NAF 32.50A** (NAF rév. 2) : fabrication de matériel médico-chirurgical et dentaire. Il couvre aussi l'orthopédie et des groupes industriels. Test Côte-d'Or, entreprises actives : **66** résultats en 32.50A, **17** en IDCC 0993.
- **NAF 2025 : 32.50Y.** La réponse contient `activite_principale` (32.50A) **et** `activite_principale_naf25` (32.50Y). Le filtre `activite_principale=32.50Y` est **refusé** (HTTP 400, vérifié le 29/11/2026) : seule la NAF rév. 2 est acceptée. Chaque import refait la vérification et la journalise.
- **Stratégie de sélection** : union par SIREN de (a) IDCC 0993 et (b) NAF 32.50A / 32.50Y, puis **score de plausibilité « labo dentaire »** : IDCC 0993 = très fort ; NAF seul + nom contenant `prothes|dentaire|dental|labo` = fort ; NAF seul sans mot-clé = faible, à revoir à la main. Stocker `est_labo_certain` et `est_labo_probable`. Les grands groupes d'orthopédie (ETI, plusieurs centaines d'établissements) doivent être **écartés par défaut** (voir `categorie_entreprise`, `nombre_etablissements`).

### Champs de réponse vérifiés (par entreprise)
`siren`, `nom_complet`, `nom_raison_sociale`, `sigle`, `nombre_etablissements`, `nombre_etablissements_ouverts`, `activite_principale`, `activite_principale_naf25`, `categorie_entreprise`, `annee_categorie_entreprise`, `date_creation`, `date_fermeture`, `etat_administratif`, `nature_juridique`, `tranche_effectif_salarie`, `annee_tranche_effectif_salarie`, `statut_diffusion`, **`opposition_diffusion_commerciale`** (booléen), `date_mise_a_jour`, `date_mise_a_jour_insee`, `date_mise_a_jour_rne`, `finances` (objet par année avec `ca` et `resultat_net`, présent seulement si les comptes sont publiés), `complements` (`convention_collective_renseignee`, `liste_idcc`, `est_ess`, `est_entrepreneur_individuel`, `est_organisme_formation`, `est_qualiopi`…), `dirigeants`, `siege`, `matching_etablissements`, `tva`.

Par établissement (`siege` et `matching_etablissements`) : `siret`, `adresse`, `code_postal`, `commune` (code), `libelle_commune`, `latitude`, `longitude`, `est_siege`, `etat_administratif`, `date_creation`, `date_debut_activite`, `date_fermeture`, `tranche_effectif_salarie`, `annee_tranche_effectif_salarie`, `caractere_employeur` (O/N), `liste_idcc`, `nom_commercial`, `liste_enseignes`, `statut_diffusion_etablissement`, `activite_principale`.

**Points d'attention constatés**
- Le champ `tranche_effectif_salarie` est un **code** et une **année** (`annee_tranche_effectif_salarie`, 2024 dans les tests). Donnée datée : l'afficher avec son année.
- Codes de tranche (**vérifiés** le 29/11/2026 dans la nomenclature de l'API, `app/labels/tranches-effectifs.json`, copiée dans `src/prospection/labels/`) : `NN` non employeur, `00` 0 salarié, `01` 1–2, `02` 3–5, `03` 6–9, `11` 10–19, `12` 20–49, `21` 50–99, `22` 100–199, `31` 200–249, `32` 250–499, `41`, `42`, `51`, `52`, `53` au-delà. **Cœur de cible = `02` et `03` (3 à 9 salariés).**
- Codes de forme juridique rencontrés ou confirmés : `1000` entrepreneur individuel, `5499` SARL (sans autre indication), `5710` SAS, `5453` SARL coopérative artisanale, `6220` GIE. Prévoir une table de libellés extensible.
- Une entreprise peut apparaître parce qu'un **établissement** est dans le département demandé alors que son **siège** est ailleurs : le modèle doit distinguer l'entreprise (SIREN) de ses établissements (SIRET).
- Coordonnées : `latitude` et `longitude` sont des chaînes ; peuvent être absentes. Repli : géocodage de l'adresse (même service que pour les cabinets, **à reprendre du dépôt**), puis centroïde du code postal avec `geocode_ok = false`.
- `date_mise_a_jour_rne` est quasi identique pour tous les labos testés (mises à jour en lot) : **ne pas l'utiliser comme signal**.
- `date_debut_activite` d'un établissement postérieur à sa `date_creation` peut indiquer une reprise ou une réouverture : **hypothèse**, à exposer comme information, pas comme filtre central.

### Valeurs de référence pour les tests (Côte-d'Or, 29/11/2026, susceptibles de varier)
- NAF 32.50A, actifs : 66 résultats (inclut des groupes d'orthopédie).
- IDCC 0993, actifs : **17** labos. Parmi eux : **6** en tranches `02`/`03` (cœur de cible), **5** avec `opposition_diffusion_commerciale = true` (aucun des 6 du cœur de cible), **3** créés depuis 2022.
- Ces chiffres servent de **test de bon sens à l'import**, pas de test unitaire figé : prévoir une tolérance.

---

## 3. Import local (principe : données stockées, pas d'appels en direct à l'affichage)

Raisons : débit limité (7/s, 25 résultats par page), rayon de `/near_point` plafonné à 50 km, besoin de calculer distances et scores côté base, fonctionnement hors ligne, reproductibilité.

**Commande CLI** (dans l'esprit du projet) : `labos import [--departement 21,69] [--tout-france]`, plus `labos stats`.

Algorithme d'import :
1. Pour chaque département (ou code postal) demandé, interroger `/search` avec : (a) `id_convention_collective=0993` ; (b) `activite_principale=32.50A` ; ~~(c) `activite_principale=32.50Y`~~ (refusé par l'API). `etat_administratif=A`. Paginer jusqu'à épuisement. Respecter limiteur et `Retry-After`.
2. Dédupliquer par SIREN. Pour chaque entreprise, récupérer **tous ses établissements actifs** utiles (utiliser `limite_matching_etablissements` jusqu'à 100 et `page_etablissements` ; **vérifier** que les établissements hors département ne sont pas perdus quand on interroge par département ; sinon compléter par une requête SIREN directe, où `q` = 9 chiffres ignore les autres filtres).
3. Stocker le JSON brut (traçabilité) et les colonnes normalisées, avec `source = "sirene"`, `fetched_at`, `source_version`.
4. **Idempotent** : relancer ne crée pas de doublons, met à jour ce qui a changé et journalise les différences (nouveau labo, labo cessé, changement de tranche, changement de forme).
5. **Historique** : conserver un instantané des champs suivis (`tranche_effectif_salarie`, `etat_administratif`, `nombre_etablissements`, `nature_juridique`) à chaque import, pour pouvoir calculer des tendances plus tard (l'API ne donne que l'état courant).
6. **Rafraîchissement** : mensuel par défaut ; un import complet France représente quelques milliers d'entreprises.

---

## 4. Modèle de données proposé (à adapter aux conventions du dépôt)

**`labo`** (une ligne par SIREN)
`siren` (clé), `nom`, `nom_commercial`, `naf`, `naf25`, `nature_juridique`, `categorie_entreprise`, `tranche_effectif`, `annee_tranche_effectif`, `date_creation`, `etat_administratif`, `date_fermeture`, `nb_etablissements`, `nb_etablissements_ouverts`, `idcc` (liste), `est_labo_certain`, `est_labo_probable`, `est_ess`, `est_entrepreneur_individuel`, `est_organisme_formation`, `est_qualiopi`, `ca_dernier`, `ca_annee`, `resultat_net_dernier`, `a_holding` (dirigeant personne morale, booléen), `siren_holding` (nullable), `opposition_diffusion_commerciale`, `statut_diffusion`, `raw_json`, `fetched_at`, `source`.

**`labo_etablissement`** (une ligne par SIRET)
`siret` (clé), `siren`, `est_siege`, `adresse`, `code_postal`, `code_commune`, `commune`, `latitude`, `longitude`, `geocode_ok`, `etat_administratif`, `date_creation`, `date_debut_activite`, `tranche_effectif`, `caractere_employeur`, `nom_commercial`, `statut_diffusion_etablissement`.

**`labo_historique`** (instantanés pour les tendances) : `siren`, `fetched_at`, champs suivis.

**`labo_signal`** (saisie manuelle, aucune donnée Sirene) : `siren`, `type` (site_web, cfao_visible, offre_essai, recrutement_commercial, annonce_cession, presence_protesia, autre), `valeur`, `url_source`, `date`, `note`. Sert aux signaux de « prospection active » qui ne sont pas dans Sirene.

**Lien avec `/prospects`** : table ou colonnes existantes. Ajouter, si besoin, `siren`, `origine` (`sirene`), `motif_recrutement` (texte + éventuel `evenement_id` et `distance_km`), `recrute_le`. **Ne pas** créer de doublon de prospect pour un même SIREN.

---

## 5. Filtre de rayon (exigence centrale)

**Calcul en local**, pas par `/near_point` : distance grand cercle (haversine) entre le point de référence et chaque établissement actif ; un labo est retenu si **au moins un** de ses établissements actifs est dans le rayon. Retourner pour chaque labo l'**établissement le plus proche** et la `distance_km`.

**Points de référence possibles** (tous les trois) :
1. **Un événement de cabinet** : `evenement_id` → coordonnées de la structure concernée (nouveau cabinet, déménagé, succession…). Cas principal. Utiliser les coordonnées déjà géocodées du dépôt ; sinon géocoder et marquer `geocode_ok`.
2. **Une adresse libre** (géocodée avec le service déjà utilisé par le projet).
3. **Un code postal ou une commune** (centroïde).

**Rayon** : valeur par défaut **40 km** (exemple retenu dans le cadrage), modifiable de 1 à 100 km. Pas de limite à 50 km (contrairement à `/near_point`).

**Mode inverse « zone active »** (utile pour le portrait chiffré du premier contact) : pour chaque labo, compter les **événements** (nouveau cabinet, déménagé, succession) dans le rayon R sur la période P, et permettre le tri et le filtre « au moins N événements ». Prévoir une requête efficace (index spatial ou pré-filtrage par boîte englobante avant haversine ; ne pas faire un produit cartésien naïf sur toute la France).

**Mode « depuis un cabinet »** : la page `/recrutement?evenement=<id>&rayon=40` s'ouvre avec le rayon et le point préremplis. Ajouter, sur la fiche d'un événement existant, un bouton « Labos à proximité » qui y mène.

---

## 6. Filtres par profil (catalogue)

Tous combinables ; chaque filtre a un compteur de résultats affiché (facettes). Valeurs par défaut sûres : labos **actifs**, `opposition_diffusion_commerciale = false`, `est_labo_certain` ou `est_labo_probable`, groupes industriels exclus.

| Groupe | Filtre | Source |
|---|---|---|
| Univers | Labo certain (IDCC 0993) / probable (NAF + nom) | `labo.est_labo_*` |
| Taille | Tranche d'effectif (multi), préréglages : solo (`NN`,`00`,`01`), **petit 3–9 (`02`,`03`)**, moyen 10–49 (`11`,`12`), grand ≥ 50 | `tranche_effectif` |
| Ancienneté | Créé depuis moins de N ans ; créé avant ; `date_debut_activite` récente | `date_creation`, établissement |
| Réseau | Indépendant (1 établissement ouvert) / multi-sites ; appartient à une holding | `nb_etablissements_ouverts`, `a_holding` |
| Forme | Forme juridique (multi) ; entrepreneur individuel ; coopérative ou GIE ; ESS | `nature_juridique`, `est_*` |
| Finances | CA min/max ; résultat net min/max ; comptes publiés oui/non | `ca_dernier`, `resultat_net_dernier` |
| Tendance (après 2 imports) | Effectif en hausse ou en baisse | `labo_historique` |
| Localisation | Département, région, code postal, commune ; **rayon** autour d'un point | établissement |
| Zone active | Nombre d'événements de cabinets dans le rayon sur la période | `evenement` |
| Diversification | Organisme de formation ; Qualiopi | `est_organisme_formation`, `est_qualiopi` |
| Signaux manuels | Offre d'essai ; recrutement commercial ; CFAO visible ; annonce de cession | `labo_signal` |
| Statut du recrutement | Déjà dans `/prospects` ; jamais contacté ; à exclure | lien `/prospects` |
| Contactabilité | Opposition à la diffusion commerciale (**exclus par défaut, non affichés**) | `opposition_diffusion_commerciale` |

**Préréglages de profils** (boutons) : « Cœur de cible » (3–9 salariés, société, indépendant), « Labo récent », « Labo en croissance » (nécessite l'historique), « Réseau ou groupe », « Solo ou très petit », « Coopérative ou groupement ». Chaque préréglage est un simple ensemble de filtres, modifiable ensuite.

**Filtre « gérant proche de la retraite »** : **désactivé par défaut**, voir section 8.

---

## 7. Score de priorité (simple, lisible)

Un score entier avec **détail affiché** ; poids dans un fichier de configuration. Pas de modèle opaque. Poids de départ (hypothèses à ajuster après les 10 premiers entretiens) :

| Critère | Points |
|---|---|
| Labo certain (IDCC 0993) | +2 |
| Tranche 3–9 salariés | +3 |
| Société (pas entrepreneur individuel) | +1 |
| Indépendant (1 établissement ouvert) | +1 |
| Créé il y a moins de 5 ans | +1 |
| Au moins N événements de cabinets dans le rayon (par défaut N = 2) | +2 |
| Signal manuel de prospection active (offre d'essai, recrutement commercial) | +2 par signal, plafonné à +4 |
| Comptes publiés avec résultat net positif | +1 |

Le tri par défaut est le score décroissant, puis la distance croissante. Afficher « pourquoi ce score ».

---

## 8. Règles de conformité (impératives)

1. **Opposition à la diffusion commerciale** : les entreprises avec `opposition_diffusion_commerciale = true` sont **exclues** par défaut, **non affichées** dans la liste de recrutement et jamais ajoutées à `/prospects`. Garder la ligne en base (drapeau) pour ne pas la réintroduire, et afficher seulement un **compteur d'exclus**.
2. **Pas de noms de dirigeants** issus de Sirene en base ni à l'écran (règle du cadrage : la personne à contacter est trouvée **à la main**). Les dirigeants de type personne morale (holdings, commissaires aux comptes) ne servent qu'à calculer `a_holding` et `siren_holding`.
3. **Âge du gérant** : les dirigeants personnes physiques ont une date de naissance (mois et année) dans la réponse. Profiler des personnes selon leur âge est sensible. **Fonctionnalité optionnelle, désactivée par défaut** (paramètre de configuration), à n'activer qu'après **avis de l'avocat** ; si activée, ne stocker que l'indicateur dérivé (par exemple tranche d'âge d'au moins un dirigeant), jamais le nom ni la date complète.
4. **Source et date** affichées sur la page : « Source : Sirene (Insee), données du `<fetched_at>` ». Licence Ouverte 2.0.
5. **Colonnes d'origine et colonnes enrichies séparées** (principe du cadrage). Les signaux manuels sont marqués comme tels, avec leur source et leur date.
6. **Fiche de contact minimale** dans `/prospects` (nom, rôle, labo, source, date, statut) : ne rien ajouter de plus, rien de déduit.
7. **Limiter l'accès** : l'application reste locale ; aucune exposition publique avant le GO et l'avis de l'avocat (règle du projet).
8. Pas de scraping ni d'appels à des services non listés.

---

## 9. API backend (FastAPI)

Respecter le style et la documentation générée existants. Endpoints proposés :

- `GET /api/labos` : liste paginée. Paramètres : tous les filtres de la section 6, `ref_evenement_id` ou `ref_lat`/`ref_lon`/`ref_adresse`/`ref_code_postal`, `rayon_km`, `periode_jours` (zone active), `tri` (`score`, `distance`, `nom`, `effectif`, `date_creation`), `page`, `taille`. Réponse : liste + total + facettes (compteurs) + nombre d'exclus.
- `GET /api/labos/{siren}` : fiche détaillée (entreprise, établissements, signaux manuels, historique, détail du score, événements proches).
- `GET /api/evenements/{id}/labos-proches` : raccourci du cas principal (rayon par défaut, filtres par défaut).
- `POST /api/labos/{siren}/recruter` : ajoute le labo à `/prospects` avec `motif`, `evenement_id` (optionnel), `distance_km`. **Idempotent** (renvoie le prospect existant s'il y en a un).
- `POST /api/labos/recruter-lot` : liste de SIREN.
- `GET/POST /api/labos/{siren}/signaux` : signaux manuels.
- `GET /api/labos/facettes` : valeurs disponibles et compteurs.
- Import et statistiques : **CLI d'abord** (principe du projet) ; un endpoint d'état de l'import suffit pour l'interface (`GET /api/labos/etat-import`).

Tous les schémas sont versionnés et documentés (OpenAPI générée).

---

## 10. Interface (Nuxt 4 + Nuxt UI 4)

Page `/recrutement`, dans la navigation avec `/prospects`.

- **Colonne de filtres** (panneau latéral ou barre repliable) : préréglages en haut, filtres groupés comme en section 6, bouton de réinitialisation, **compteurs** à côté de chaque option.
- **Bloc « Point de référence et rayon »** en haut : choix du point (événement, adresse, code postal), curseur de rayon (1–100 km, 40 par défaut), affichage « N labos dans un rayon de X km autour de … ».
- **Tableau des résultats** : nom, commune, **distance**, effectif (avec année), forme, ancienneté, nb d'établissements, score, nb d'événements proches, statut (déjà dans `/prospects` ou non). Tri sur les colonnes, pagination.
- **Fiche latérale** d'un labo (panneau coulissant) : données Sirene avec source et date, établissements sur une mini-carte si une brique de carte existe déjà (sinon liste), détail du score, signaux manuels (ajout rapide), événements proches, bouton **Recruter**.
- **Actions groupées** : sélectionner plusieurs lignes → « Ajouter à /prospects ».
- **Synchronisation des filtres avec l'URL** (liens partageables et bouton retour) ; la fiche d'un événement existant offre « Labos à proximité ».
- États vides explicites (« aucun labo dans ce rayon, élargir ? »), chargement, erreurs.
- Textes en **français**.

---

## 11. Tests et critères d'acceptation

**Tests automatisés**
- Import : jeu de réponses d'API **simulées** (aucun appel réseau en test) ; idempotence ; gestion du 429 ; pagination ; dédoublonnage par SIREN ; établissements hors département.
- Distance : cas connus (deux points à distance calculée à la main) ; un labo avec deux établissements compte une fois et renvoie le plus proche.
- Filtres : chaque filtre isolément et en combinaison ; préréglages ; exclusion par défaut des oppositions.
- Recrutement : idempotent, n'écrase pas un prospect existant, conserve le motif.
- Zone active : comptage correct des événements dans le rayon et la période.

**Critères d'acceptation (à vérifier à la main)**
1. `labos import --departement 21` ramène un ordre de grandeur cohérent avec les valeurs de la section 2 (≈ 17 labos IDCC 0993, ≈ 66 en NAF 32.50A, dont des groupes à écarter).
2. Depuis un événement de cabinet, `/recrutement?evenement=<id>&rayon=40` liste les labos du rayon, triés par score puis distance, avec la distance de l'établissement le plus proche.
3. Le préréglage « Cœur de cible » ne contient que des labos de 3 à 9 salariés, diffusibles.
4. Aucun labo opposé à la diffusion commerciale n'apparaît, seul un compteur d'exclus est visible.
5. Aucun nom de dirigeant issu de Sirene n'est stocké ni affiché.
6. « Recruter » crée un seul prospect par SIREN, avec motif et distance, visible dans `/prospects`.
7. Les compteurs de facettes correspondent aux résultats réels.
8. La page affiche la source et la date des données.

---

## 12. Plan par étapes (une étape = un lot livrable)

1. **Lecture du dépôt et plan** (section 0), questions éventuelles.
2. **Import local** : modèle, migration, CLI `labos import` / `labos stats`, vérification de `32.50Y` et des établissements hors département.
3. **Filtres et rayon côté API** : `GET /api/labos`, distance, score, exclusions.
4. **Page `/recrutement`** : filtres, tableau, fiche latérale.
5. **Recrutement vers `/prospects`**, signaux manuels, bouton « Labos à proximité » sur les événements.
6. **Zone active** (comptage d'événements) et tendances (si deux imports disponibles).
7. Tests complets, documentation (README : concepts, exemples de requêtes, limites, conformité).

---

## 13. Points ouverts (à confirmer ou signaler dans le plan)

**Constats du 29/11/2026 (premiers appels réels, Côte-d'Or) :**
- `32.50Y` : **refusé** (HTTP 400, « au moins un paramètre `activite_principale` est non valide »). Recherche en 32.50A seulement.
- Établissements hors département : **non** retournés. Interrogé par département, `matching_etablissements` ne contient que ceux du département ; une requête par SIREN (ou sans filtre d'établissement) le renvoie **vide**. Le siège est toujours dans `siege`. Repli retenu : requête sur le nom (`q`) avec le même filtre, sans filtre géographique, réponse de même SIREN gardée (Beaune Laboratoire : 2 établissements ouverts, siège dans le 25, retrouvés). Groupes non complétés.
- Le filtre `departement` retient aussi une entreprise dont l'établissement du département est **fermé** (11 des 66 réponses NAF de la Côte-d'Or) : seule une entreprise avec un établissement **actif** dans la zone est gardée.
- Coordonnées : 67 établissements sur 67 placés par Sirene en Côte-d'Or. Repli : centroïde de la commune puis du code postal ; pas de géocodage d'adresse (décision du 29/11/2026 : pas d'adresse libre comme point de référence).
- Valeurs de référence retrouvées : 66 en 32.50A, 17 en IDCC 0993, dont 6 en tranches `02`/`03`, 5 opposés (aucun des 6), 3 créés depuis 2022.
- Codes de tranche : confirmés (nomenclature de l'API).
- IDCC 993 : « Prothésistes dentaires et personnels des laboratoires de prothèses dentaires » (Code du travail numérique, Légifrance KALICONT000005635414).

**Restent ouverts :**

- Le filtre `activite_principale=32.50Y` fonctionne-t-il et ramène-t-il des entreprises absentes de 32.50A ?
- Les établissements hors département d'un labo sont-ils retournés dans `matching_etablissements` ? Sinon, requête SIREN complémentaire.
- Part de labos sans coordonnées (repli géocodage) et service de géocodage déjà utilisé par le projet.
- Part de labos avec IDCC renseigné (les labos sans salarié en sont absents) ; règle de repli par nom.
- Libellés et codes de tranche d'effectif : confirmer avec la nomenclature Insee.
- Seuils de score (N événements dans le rayon, poids) : hypothèses à ajuster après les premiers entretiens.
- Fonction « âge du gérant » : à n'activer qu'après avis de l'avocat.
- Réutilisation de données Sirene pour constituer une liste de prospection : cadre juridique à valider avec l'avocat comme le reste du projet.