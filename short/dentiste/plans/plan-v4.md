> **22/11/2026 :** les phases B et C de ce plan sont remplacées par `plans/plan-v5-local.md` (construction locale du backend complet et d'une interface Nuxt 4 + Nuxt UI 4 avant le GO, dossier v4.4). La Phase A ci-dessous est terminée.

# Plan de portage vers la v4.1 — fichier configurable + contenus

Rédigé le 22/11/2026. Source : `projet.md` v4.1 (22/11/2026), anciennement `project-v4.md`.

**Statut :** Phase 0 faite le 22/11/2026. Phase A construite le 22/11/2026 (A1–A6, mesures dans `plans/phaseA-mesures.md`, reportées dans le dossier v4.2 : recadrage déclenché en 21 et 23) ; reste le travail commercial (30 conversations) et les actions hors code (formulaire, lien de paiement, avocat, activation de l'archivage).

`plans/implementation-plan.md` (v2) est conservé et renvoie vers ce plan.

## Contexte

Le code actuel (`src/prospection/`) implémente le dossier **v2** : un *pack de lancement par labo* (P1–P5 : liste notée par score avec BODACC, courriers personnalisés par cabinet, script d'appel, kit RGPD) plus un suivi mensuel. Le dossier **v4.1** (`projet.md`, 22/11/2026) change le produit :

| v2 (code actuel) | v4.1 (cible) |
|---|---|
| Pack par labo, rayon autour du labo | **Fichier configurable** : zone (départements, région, rayon autour d'un CP, national sur licence), période « apparu dans nos données », ≈ 6 filtres, colonnes, format |
| Liste filtrée et notée (score BODACC) | **Tout le périmètre** + colonnes indicatrices ; score simple (taille, type, statut) ; BODACC et date Sirene = repères de test J1 seulement |
| Courriers personnalisés par cabinet, script d'appel | Contenus C1–C5 : 3 courriers **modèles** (nouvel installé, groupe, centre), tableau de suivi, kit, CGV/licence, devis ; script d'appel reporté |
| Archivage hebdomadaire | Traitement **quotidien** incrémental, garde-fous (délai avant « disparu », `ids_vus`, contrôles avant publication) |
| Contacts RPPS bruts | **Correction gratuite** : dédoublonnage + propagation, SIRET via API Recherche d'entreprises, FINESS centres, MX + E.164 ; source/date/confiance par valeur ; **tableau de remplissage** |
| Mode unique | 3 modes : ponctuel · abonnement · alerte (fréquence = paramètre), journal de livraison, opposition |
| Prix pack 250 € + suivi | Paliers 39/59/79 € par **sites distincts**, rayon 59–89 €, abonnement/alerte 19–29 €/mois, extrait gratuit 20 lignes |

Les portes du dossier restent : **Phase A** (test de demande, ≈ 3 jours) → **GO ≥ 3 préventes / 30** → **Phase B** (noyau complet) → **Phase C** (planification, espace client). On ne construit pas au-delà de la porte courante.

Décisions prises : le code v2 (`pack`, `score`, `devis`, templates P2/P3) est **gardé et marqué legacy**, retiré seulement quand le nouveau flux est validé ; `project-v4.md` **remplace** `projet.md` (v2 reste dans l'historique git) ; **backend et frontend séparés**, backend déployé avec Docker (section suivante) ; **BODACC archivé et mesuré, jamais livré au lancement** (A3 bis).

## Architecture cible : backend Docker, frontend au choix

```text
 Frontend au choix                        Backend (image Docker unique)
 ─────────────────                        ─────────────────────────────────────
 Tally / Google Forms (étape 0) ─┐
 SPA React / Vue / Svelte ───────┼─ HTTP ─►  api     FastAPI, /openapi.json  (lecture)
 Outil no-code (Retool…) ────────┤  JSON          │
 Swagger UI / CLI (local) ───────┘                ▼
                                           volume data/ : raw/ (archive immuable), Parquet, SQLite
                                                  ▲
                                           worker  archivage quotidien, enrichissement,
                                                   différentiel, alertes   (seul écrivain)
```

Règles :
1. **Contrat = OpenAPI** généré par FastAPI à partir du code ; versionné (`/v1/…`) et exporté dans `api/openapi.json` à chaque version. Un frontend peut en générer son client (`openapi-typescript`).
2. **Le backend ne contient aucune interface** : ni HTML d'application ni gabarit de page. Il ne produit que des livrables (CSV, XLSX, PDF, DOCX) et du JSON.
3. **Une seule image, configurée par l'environnement** (12-factor) : `PROSPECTION_DATA_DIR` (existe déjà), `CORS_ORIGINS`, `PUBLIC_BASE_URL`, `API_KEYS` / secret JWT, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `SIGNED_URL_SECRET`. Aucun secret dans l'image ni dans git (`.env.example` seulement).
4. **Séparation lecture / écriture** : DuckDB n'admet qu'un processus écrivain. Le `worker` écrit et publie un snapshot daté (fichiers Parquet + pointeur « courant » mis à jour de façon atomique) ; l'`api` lit le snapshot courant. Tables clients/commandes : SQLite au départ, Postgres si la concurrence l'exige (même code via SQLAlchemy ou requêtes simples).
5. **Archive immuable sur volume persistant**, jamais dans l'image ; sauvegardes en production.
6. **Droits par formule appliqués côté backend** (refus par défaut), quel que soit le frontend ; authentification par clé d'API (outils, no-code) ou jeton (SPA).
7. **La CLI reste le premier client** : mêmes fonctions Python appelées par la CLI et par l'API (pas de logique dans les routes).

| | Local | Production |
|---|---|---|
| Fichiers | `docker-compose.yml` + `.env.local` | `docker-compose.prod.yml` + secrets |
| Conteneurs | `api`, `worker` | `api`, `worker`, reverse proxy (Caddy : HTTPS automatique) |
| Données | `./data` monté | volume nommé + sauvegarde quotidienne de `data/` (hors caches) |
| Frontend | au choix, sur un autre port (`CORS_ORIGINS=http://localhost:5173`) ; ou Swagger UI / CLI | hébergé à part (statique, no-code…) ; origine ajoutée à `CORS_ORIGINS` |
| Stripe | clés de test, `stripe listen` pour les webhooks | clés live, webhook sur `PUBLIC_BASE_URL` |

Constat utile : deux extractions RPPS sont archivées (`data/raw/rpps/2026-11-19`, `2026-11-20`) → le premier différentiel réel est possible dès maintenant.

---

## Phase 0 — Dossier et documentation (½ jour, sans code)

1. `git mv project-v4.md projet.md` (écrase le v2 ; historique conservé), supprimer `project-v4.html`, regénérer : `pandoc projet.md -s -o projet.html`.
2. **CLAUDE.md** : décrire la v4.1 (fichier configurable, 3 modes, sections 0–8 avec 3.1–**3.15**, Phase A/B/C au lieu des portes v2), mettre à jour « Architecture » au fil des phases, noter que `pack` est legacy.
3. **README.md** : renvoyer au §3.3 de la v4.1 ; corriger le taux de couverture (« ≈ 15 % / 5 % » → mesure du 22/11/2026 : téléphone 31 %, e-mail 4,4 %, SIRET 62 % des lignes avec structure) ; section « Legacy (v2) » pour `pack`.
4. `plans/implementation-plan.md` : ajouter en tête « Remplacé par `plans/plan-v4.md` pour la v4.1 ».
5. Le mémo des concepts (`Mémo — …md`) décrit la v2 (DFY, sous-traitant art. 28) : le signaler comme obsolète, à refaire plus tard (hors plan).

## Phase A — Test de demande (≈ 3 jours, §3.12 et §6 J1–J5) — **à faire maintenant**

Objectif : un fichier d'un département complet, corrigé et mesuré, l'extrait gratuit, les contenus C1–C3, un formulaire simple et un lien de paiement. Tout en ligne de commande.

### A1. Archivage quotidien (J1)
- `deploy/prospection-archive@rpps.timer` : passer de hebdomadaire à **quotidien** (vérification 1–2 fois par jour ; `archive.py` ne télécharge déjà que si la ressource amont a changé via `already_archived`). Mettre à jour `deploy/README.md` et **activer** les timers (action utilisateur). Le timer BODACC est déjà quotidien : le garder.
- §3.5 recommande d'archiver chaque jour le **sous-ensemble dentistes** et le brut complet une fois par mois (hypothèse de volume) : ajouter une option `archive --subset dentistes` qui écrit un `.parquet`/`.txt.gz` filtré `Code profession = 40` à côté du manifeste ; brut complet conservé le 1er du mois. Ne jamais réécrire un snapshot existant.
- Vérifier (point §3.5 « à vérifier ») que `ingest/rpps.py` lit bien le jeu non zippé — c'est déjà le cas d'après CLAUDE.md ; ajouter un test qui le documente.

### A2. Périmètre complet et dédoublonnage par site (J1–2)
- `qualify.py` : ajouter un mode **périmètre complet** — toutes les structures de dentistes (pas seulement celles avec décideur libéral) avec colonnes indicatrices `est_groupe`, `est_centre`, `nb_praticiens`, `nb_decideurs`. Garder la qualification actuelle comme indicateur (`a_decideur_liberal`).
  - ⚠ À vérifier : la mesure v4.1 note un « mode d'exercice vide » via l'API tabulaire, alors que `qualify.py` filtre sur `code_mode_exercice = 'L'`. Mesurer le remplissage de ce champ sur l'extraction locale avant de s'appuyer dessus.
- Nouveau `dedup.py` : `groupe_id` par site (SIRET, sinon adresse normalisée + commune), **propagation** des téléphones/e-mails présents sur une seule ligne du site, comptage des **sites distincts**. Réutiliser la fusion par adresse existante dans `score.py:cabinets` (à extraire en fonction commune).
- Commune vide → reconstitution depuis code commune / code postal (`geo.py` : `departement`, `communes`).

### A3. Correction gratuite des contacts, mesurée étape par étape (J1–2)
Nouveau paquet `src/prospection/enrich/` ; chaque étape écrit dans une table `enrichissement(id_structure, champ, valeur, source, methode, date, confiance)` — **jamais** dans les colonnes RPPS d'origine (§3.6 garde-fou 8).
1. `phones.py` : normalisation E.164 avec `phonenumbers` (nouvelle dépendance), rejet des numéros invalides.
2. `email.py` : syntaxe + enregistrement MX (`dnspython`, nouvelle dépendance), cache par domaine ; `email_mx_ok`.
3. `siret.py` : API Recherche d'entreprises (`recherche-entreprises.api.gouv.fr`), ≤ 7 req/s, nom + commune + NAF 86.23Z ; accepter seulement un résultat **unique, actif**, adresse proche (seuil à calibrer, hypothèse) ; cache disque dans `data/cache/`.
4. `finess.py` : parser enfin le CSV archivé (`ingest/finess.py`, `;`, sans en-tête — colonnes d'après la notice etalab) et joindre téléphone + SIRET pour les **centres de santé** seulement.
- Commande `uv run prospection mesure --depts 21,23,69` → `plans/phaseA-mesures.md` : taux téléphone / e-mail / SIRET **avant et après chaque étape**, par département, en sites distincts. Remplace `phase1` (gardé legacy). Critère §6 : recadrage si téléphone < 40 % après correction (hypothèse).
- Repères de test J1 seulement (non livrés) : statut du différentiel 19/11 → 20/11 via le `diff.py` existant, identifiants récents, et l'indicateur BODACC (A3 bis).

### A3 bis. Indicateur BODACC (repère de test, **non livré**)
But : décider sur mesure si le BODACC mérite plus tard une option payante, sans l'ajouter au fichier du lancement (§3.12).

Dans `mesure.py`, section « BODACC (repère de test) » de `plans/phaseA-mesures.md`, par département. Réutiliser `ingest/bodacc.load_notices` (annonces archivées, `sirens`, classification cabinet / labo / hors cible par `CABINET_STRICT`, `LABO_PATTERN`, `HORS_CIBLE`), `phase1.BODACC_INSTALLATION` et la jointure par SIREN de `score.py:cabinets` (à extraire en fonction commune, comme la fusion par adresse).
1. **Jointure** : % de sites avec un SIREN, % de sites avec au moins une annonce sur 24 mois — **avant et après** l'étape SIRET (A3.3), pour mesurer ce que la correction apporte à la jointure.
2. **Concordance avec le différentiel** : parmi les sites `nouveau`, part avec une création, immatriculation ou vente ; parmi les `disparu`, part avec une radiation ou une procédure collective.
3. **Délai** : pour chaque paire concordante, écart entre la date de parution BODACC et `apparu_le` (1re extraction qui contient le site). Annonces antérieures au début de l'archive (19/11/2026) comptées à part (« antérieur à l'archive »).
4. **BODACC seul** : annonces de création classées « cabinet » dont le SIREN est absent du RPPS → signal précoce possible ou jointure manquée ; échantillon de 10 à vérifier à la main.
5. **Classement par mots-clés** : échantillon de 20 annonces vérifiées à la main ; taux d'erreur publié (la classification reste une **hypothèse**).

Règles : aucune colonne BODACC dans `fichier`, l'extrait gratuit ou les contenus ; aucune diffusion brute ; vérifier que les annonces rectifiées ou annulées sont exclues (sinon les exclure dans `load_notices`). Avec deux extractions à un jour d'écart, les points 2–3 seront presque vides : relancer `mesure` chaque semaine pendant le test de demande.

Lecture (seuil **hypothétique**) : si le BODACC précède le RPPS de plusieurs jours sur une part notable des créations, ou confirme une part notable des « disparu », l'option « alerte reprises et cessions » est proposée pendant les conversations ; sinon le BODACC reste une archive interne.

### A4. Export du fichier v4.1 (J3)
- Nouveau `fichier.py` (le futur moteur de segments, version minimale) : entrée = département(s) **ou** rayon autour d'un CP (réutiliser `load_communes` / `_distance_sql` de `score.py`) ; sortie CSV + XLSX via `export.py` avec les colonnes §3.4 « Colonnes du fichier livré » : identité et lieu, personnes, contacts (+ `source_*`, `date_verification_contact`, `confiance_contact`, `email_mx_ok`), statut et dates (`apparu_le` = date de la 1re extraction qui contient la structure ; avant la 1re archive → « stock »), indicateurs (`a_telephone`, `a_email`, `distance_km`, `geocode_ok`). **Aucune donnée BODACC** (A3 bis).
- Feuille de garde : « Source : RPPS – <date> » (`export.source_mention`), date d'archive disponible, **tableau de remplissage** par champ et par source, nombre de sites distincts, identifiant de commande.
- Opposition appliquée à chaque export (reprendre `pack.load_opposition`).
- `uv run prospection fichier --depts 21 [--rayon 21000:40] [--commande ID]`.
- `gratuit` : passer à l'**extrait de 20 lignes** (§3.3 offre 1) avec la mention source, 1 courrier modèle, tableau de suivi vide.

### A5. Contenus C1–C3 et vente (J3–5)
- `templates/` : 3 courriers **modèles** C1 (nouvel installé, cabinet de groupe, centre de santé) avec code à citer type « DIJ-01 », mention RPPS, opposition, **aucune offre ni avantage** ; C2 tableau de suivi (reprendre `pack.write_suivi`) ; C3 kit d'information et d'opposition (adapter `kit-rgpd.html.j2` : le labo n'est plus sous-traité, l'auteur est fournisseur de données → **à faire valider par un avocat**).
- `fiche-offre.html.j2` et `vendeur.example.toml` : nouveaux prix (39/59/79 € par paliers de sites distincts, rayon 59–89 €, abonnement/alerte 19–29 €/mois, licence sur devis), positionnement §3.10.
- `devis` : lignes v4.1 (fichier + palier, abonnement) ; garder l'ancien gabarit legacy.
- Hors code : formulaire Tally/Google Forms produisant la spécification, lien de paiement Stripe.

### A6. Conteneurisation minimale (½ jour, sans API)
- `Dockerfile` multi-étapes : `uv sync --frozen`, Python 3.12, Pango (WeasyPrint), LibreOffice en option (argument de build, pour les DOCX) ; utilisateur non root ; `ENTRYPOINT ["prospection"]`.
- `docker-compose.yml` avec le seul service `worker` : boucle planifiée (supercronic ou `while` + `sleep`) qui lance `prospection archive` (RPPS, FINESS, BODACC) 1–2 fois par jour puis l'enrichissement des lignes nouvelles ; `./data` monté. Il remplace les timers systemd, qui restent documentés comme alternative dans `deploy/README.md`.
- Usage ponctuel : `docker compose run --rm worker fichier --depts 21`.
- `.dockerignore` (`data/`, `.venv/`, caches) et `.env.example`.

### Porte A → B (J5–14, travail commercial)
30 conversations, préventes. **GO ≥ 3** → Phase B ; 1–2 → ajuster ; 0 → stop. Avocat + charte RPPS + CNIL 2024 avant la 1re vente. Rien de la Phase B n'est construit avant. Ajouter aux questions : « une alerte sur les reprises et cessions de cabinets vous servirait-elle ? » (nourrit la décision A3 bis).

---

## Phase B — Noyau backend (après GO ; durée à chiffrer avant de commencer)

1. **Spécification de segment versionnée** (`segment.py`) : schéma JSON §3.6 (`version`, `zone`, `periode`, `filtres`, `colonnes`, `format`, `mode`), validation, lecture des anciennes versions. `fichier.py` devient l'exécuteur de cette spec. Zones `departements`, `region`, `rayon`, `national` (licence).
2. **Base persistante** (DuckDB/Parquet pour les données ; SQLite pour clients/commandes) avec les tables §3.6 : `snapshot`, `structure`/`praticien`/`praticien_structure` (first_seen, last_seen), `evenement`, `ids_vus`, `geo_commune`, `enrichissement`, `client`/`commande`/`abonnement`, `livraison`/`livraison_ligne`, `opposition`, `droits_formule`.
3. **Différentiel incrémental quotidien** : étendre `diff.py` en événements (apparu, déménagé, disparu, contact modifié) encadrés par deux snapshots ; **disparu après 2–3 jours d'absence** ; `ids_vus` pour ne pas présenter une réinscription comme nouvelle. Si A3 bis l'a justifié : une radiation BODACC sert de confirmation interne d'un « disparu » (jamais livrée telle quelle).
4. **Garde-fous** : contrôles avant publication (chute anormale bloquante, colonnes tolérées), surveillance (fichier inchangé N jours, étape en échec), reproductibilité (commande + extraction + version de spec dans chaque fichier), idempotence.
5. **Aperçu et prix** : `preview` (sites distincts, % téléphone/e-mail par source, prix par palier, lignes masquées) ; `droits_formule` (refus par défaut).
6. **CLI** alignée sur §3.6 : `ingest`, `diff`, `preview`, `export`, `run-alerts`.
7. **API FastAPI** (`src/prospection/api/`, service `api` du compose) appelant les mêmes fonctions que la CLI. Routes `/v1` d'après §3.6 « Opérations principales » :
   - `GET /v1/etat` (dernière extraction, date de début d'archive), `GET /v1/zones` ;
   - `POST /v1/apercu` (spec → sites distincts, % contacts par source, prix, lignes masquées) ;
   - `POST /v1/commandes`, `GET /v1/commandes/{id}` ; `GET /v1/telechargements/{jeton}` (lien signé à durée limitée) ;
   - `POST /v1/abonnements` (abonnement ou alerte) ; `GET /v1/formule` (droits) ;
   - `POST /v1/oppositions` ; `POST /v1/webhooks/stripe`.
   Erreurs au format `application/problem+json` avec codes documentés ; CORS selon `CORS_ORIGINS` ; limites d'usage par clé.
8. **Documentation générée** : `/docs` (Swagger UI) et `api/openapi.json` exporté par `prospection openapi` ; README des concepts (exemples complets de spec, codes d'erreur, cadence, conformité).
9. **Production** : `docker-compose.prod.yml` (`api`, `worker`, Caddy), volume nommé, sauvegarde de `data/`, healthchecks (`/v1/etat`), journaux en sortie standard. Pas de frontend obligatoire : la vente continue via le formulaire de l'étape 0 et la CLI.
10. Contenus C4 (CGV/licence d'usage, finalité déclarée) et C5 (devis/facture compatibles facturation électronique).
11. Tests sur **jeu réel** Côte-d'Or (différentiel, zones, rayon) en plus des fixtures.
12. Retrait du code legacy (`pack`, `score` BODACC, templates P2/P3, `phase1`) une fois le flux v4.1 utilisé pour une vente. Les fonctions BODACC réutilisées par `mesure` (chargement, classement, jointure SIREN) sont conservées hors de `score.py`.

## Phase C — Modes planifiés et libre-service (si les ventes le justifient)

1. Abonnements et alertes planifiés (`run-alerts` lancé par le `worker` après le traitement quotidien) ; alerte envoyée seulement si non vide ; journal anti-doublon.
2. Paiement Stripe en ligne pour les abonnements (Checkout + webhooks déjà exposés en Phase B).
3. **Frontend au choix, dans un dépôt ou un dossier séparé** (`frontend/`, hors de l'image backend), qui ne parle qu'à l'API `/v1` :
   - étape 1 : formulaire web avec aperçu et prix — par exemple une SPA statique (Svelte/Vue/React + client généré depuis `openapi.json`) ou un outil no-code branché sur l'API ;
   - étape 3 : espace client, seulement si les ventes le justifient.
   Le choix technique du frontend est pris à ce moment-là ; il ne demande aucun changement du backend tant que le contrat OpenAPI est respecté. Un test de contrat (schéma OpenAPI comparé à la version publiée) bloque les changements cassants.
4. **Option « alerte reprises et cessions »** (BODACC), seulement si A3 bis et les conversations la justifient : nouveau type d'événement dans `evenement`, filtre dans la spécification de segment, prix à tester ; avis de l'avocat sur la réutilisation des annonces (avertissement DILA sur les données personnelles) avant toute livraison.
5. Reportés (§3.12) : score élaboré, date Sirene livrée, FINESS avancé, script d'appel, licences agences/groupements, lecture des sites de cabinets et API payantes (**après avis juridique**).
6. Hors de ce plan : la veille des cessions de **laboratoires** (§4, repérée, non évaluée) — autre produit, autres clients ; l'archive BODACC pourra servir à l'évaluer.

---

## Fichiers clés

- Modifiés : `projet.md`, `projet.html`, `CLAUDE.md`, `README.md`, `plans/implementation-plan.md`, `deploy/*.timer`, `deploy/README.md`, `src/prospection/qualify.py`, `ingest/finess.py`, `ingest/bodacc.py` (exclusion des annonces annulées si absente), `score.py` (extraction des fonctions de fusion par adresse et de jointure SIREN), `vente.py`, `cli.py`, `pyproject.toml` (+ `phonenumbers`, `dnspython`), `templates/fiche-offre.html.j2`, `kit-rgpd.html.j2`, `vendeur.example.toml`.
- Nouveaux : `plans/plan-v4.md`, `src/prospection/dedup.py`, `enrich/{phones,email,siret,finess}.py`, `fichier.py`, `mesure.py` (avec la section BODACC), templates C1 (×3), `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `.env.example` (Phase A) ; puis en Phase B `segment.py`, le schéma de base, `src/prospection/api/`, `api/openapi.json`, `docker-compose.prod.yml`, `deploy/Caddyfile` (+ dépendances `fastapi`, `uvicorn`) ; en Phase C `frontend/` (séparé de l'image).
- Réutilisés : `archive.py` (`archive_url`, `already_archived`, `download_resumable`), `datagouv.py`, `ingest/rpps.py:relation`, `ingest/bodacc.py:load_notices` et ses motifs de classement, `phase1.BODACC_INSTALLATION`, `geo.py`, `score.py:load_communes/_distance_sql`, `diff.compare`, `export.py`, `documents.py`, `pack.load_opposition/write_suivi`.

## Vérification

- `uv run pytest` : nouveaux tests — normalisation E.164, MX (résolveur simulé), appariement SIRET (réponse API simulée : unique/actif/adresse), propagation intra-site, `apparu_le`, opposition appliquée, tableau de remplissage, lecture FINESS sans en-tête, **indicateur BODACC** (fixtures : site nouveau avec création concordante, disparu avec radiation, annonce sans SIREN RPPS, annonce annulée exclue, délai calculé).
- `uv run prospection archive --source rpps` deux jours de suite → un seul nouveau dossier daté, aucun snapshot réécrit.
- `uv run prospection mesure --depts 21,23,69` → `plans/phaseA-mesures.md` avec les taux avant/après chaque étape et la section BODACC (jointure avant/après SIRET, concordance, délais, échantillons) ; comparer la ligne « avant » à la mesure nationale du 22/11/2026 et les volumes BODACC à `plans/phase1-results.md`.
- `uv run prospection fichier --depts 21` puis `--rayon 21000:40` → ouvrir le XLSX : colonnes §3.4, **aucune colonne BODACC**, mention source, tableau de remplissage, nombre de sites distincts ≈ 216 avant fusion.
- `uv run prospection gratuit --dept 21` → 20 lignes + courrier modèle ; relire que **aucun avantage** n'est offert et que le pied art. 14 est présent.
- Phase A, Docker : `docker compose build` puis `docker compose run --rm worker fichier --depts 21` → même fichier qu'avec `uv run` ; redémarrer le conteneur ne réécrit aucun snapshot de `data/raw/`.
- Phase B, API : `docker compose up` → `GET /v1/etat` répond ; `/docs` affiche toutes les routes ; `POST /v1/apercu` renvoie le même nombre de sites distincts que la CLI ; appel depuis une origine absente de `CORS_ORIGINS` refusé ; formule sans droit national → refus ; webhook testé avec `stripe listen` ; `docker-compose.prod.yml` validé sur une machine de test avec HTTPS (Caddy).
- Phase C : le frontend choisi fonctionne en local (`CORS_ORIGINS` local) et en production sans modifier le backend ; test de contrat OpenAPI au vert.
- `pandoc projet.md -s -o projet.html` sans erreur ; relecture des renvois de sections dans CLAUDE.md/README.
