# Plan v5 — backend complet et interface Nuxt, en local, avant le GO

Rédigé le 22/11/2026. Remplace les phases B et C de `plans/plan-v4.md` pour la construction ; la Phase A de ce plan reste valable et terminée. Décision consignée dans `projet.md` v4.4.

## Décision et garde-fous

**Décision de l'auteur (22/11/2026) :** construire dès maintenant le **backend complet** (ex-Phase B) et une **interface web Nuxt 4 + Nuxt UI 4** (ex-Phase C) qui remplace le formulaire Tally, le tout **en local**, pour voir le parcours entier et piloter le test de demande depuis une seule interface.

Ce qui ne change pas :

1. **Le GO reste fondé sur les préventes réelles** : au moins 3 sur 30 conversations (devis signé ou payé). L'application locale ne le remplace pas ; elle sert à le piloter (tableau de bord, suivi, décision). Les conversations commencent **en parallèle** de la construction.
2. **Rien n'est exposé aux clients avant le GO et l'avis de l'avocat** : pas de déploiement public, pas de paiement Stripe en mode réel, pas de comptes clients en ligne. Stripe en **mode test** seulement.
3. **Règles du dossier inchangées** : aucune donnée de patient, aucune adresse MSSanté, aucun pixel de suivi, aucun envoi automatique de message, archive brute immuable, colonnes `*_rpps` jamais réécrites, BODACC jamais livré, opposition appliquée à chaque livraison.

Risque assumé (à noter dans le dossier) : temps de construction engagé avant de savoir si quelqu'un paie. Estimation **hypothétique** : 3 à 5 semaines pour l'ensemble, découpées en étapes utilisables une par une.

## Architecture locale

```text
 Navigateur ── http://localhost:3000 ──►  frontend   Nuxt 4 + Nuxt UI 4 (Vue, TypeScript), français
                                             │  client typé généré depuis /openapi.json
                                             ▼
                               http://localhost:8000/v1
                                          api        FastAPI (lecture + commandes + tâches)
                                             │
                     data/ : raw/ (archive immuable) · snapshots Parquet · app.sqlite (métier) · out/
                                             ▲
                                          worker     archivage, différentiel quotidien, alertes, tâches longues
```

- **Un seul écrivain des données RPPS** : le `worker` produit chaque jour un snapshot daté (Parquet) et met à jour un pointeur « courant » de façon atomique ; l'`api` lit le snapshot courant.
- **Données métier dans SQLite** (`data/app.sqlite`) : prospects, conversations, clients, commandes, livraisons, abonnements, oppositions, tâches. Migrations versionnées.
- **Tâches longues** (recherche SIRET ≈ 5 min, fichier, mesure) : file de tâches dans SQLite, exécutées par le `worker` ; l'interface suit l'état (en attente, en cours, terminé, échec) et propose le téléchargement.
- **Mêmes fonctions Python pour la CLI et l'API** ; aucune logique métier dans les routes ni dans le frontend.
- **Contrat OpenAPI** versionné `/v1`, exporté dans `api/openapi.json` ; le frontend génère ses types avec `openapi-typescript`.
- **docker compose** : `api`, `worker`, `frontend` (mode développement) ; `uv run` et `pnpm dev` restent possibles hors Docker. `CORS_ORIGINS=http://localhost:3000`. Aucun secret dans git (`.env.example`).

## Étapes

Chaque étape se termine par des tests verts et un commit ; l'application est utilisable à la fin de chacune.

### L0 — Dossier et plan (½ jour)
- `projet.md` v4.4 : la décision, le risque assumé, les garde-fous ; §3.6, §3.12, §6 et le résumé mis à jour ; contradiction avec la porte A → B consignée.
- `CLAUDE.md` : nouvelle phase courante (construction locale, plan v5) ; `plans/plan-v4.md` renvoie à ce plan pour B et C.

### L1 — Socle backend (≈ 3–4 jours, hypothèse) — fait le 22/11/2026
1. `src/prospection/api/` : FastAPI, `GET /v1/etat` (dernière extraction, début d'archive, état du worker), `GET /v1/zones` (départements, régions, communes par code postal), erreurs `application/problem+json`, CORS, `/docs`.
2. `store.py` : SQLite + migrations ; tables `prospect`, `conversation`, `client`, `commande`, `livraison`, `livraison_ligne`, `abonnement`, `opposition`, `tache`.
3. Import de l'existant : `data/linkedin/prospects*.csv` et `data/conversations/suivi-conversations.xlsx` vers SQLite (idempotent) ; exports CSV/XLSX conservés.
4. File de tâches exécutée par le worker ; `GET /v1/taches/{id}`.
5. Commande `prospection api` (uvicorn) et `prospection openapi` (export du contrat).

### L2 — Noyau de données (ex-Phase B 1–4, ≈ 5–7 jours, hypothèse) — fait le 22/11/2026
Choix de réalisation : l'historique est **recalculé en entier** à partir des snapshots quotidiens (quelques secondes) plutôt que mis à jour pas à pas ; seule la lecture du brut est incrémentale. Plus simple et sans état intermédiaire à réparer ; à revoir si le volume l'exige.
1. `segment.py` : spécification de segment versionnée (§3.6 : zone, période, filtres, colonnes, format, mode), validation, lecture des anciennes versions ; `fichier.py` devient son exécuteur.
2. Snapshots Parquet quotidiens et tables `structure`, `praticien`, `praticien_structure` (first_seen, last_seen), `evenement`, `ids_vus`.
3. Différentiel incrémental : apparu, déménagé, contact modifié, **disparu après 3 extractions d'absence** (hypothèse), réinscription non comptée comme nouvelle ; reconstruction depuis l'archive existante (19/11/2026 →).
4. Garde-fous avant publication : chute anormale bloquante, colonnes attendues, fichier amont inchangé N jours, reproductibilité (commande + extraction + version de spec dans chaque fichier).
5. `POST /v1/apercu` : spec → sites distincts, % téléphone / e-mail / SIRET par source, prix par palier (règle la plus favorable au client), lignes masquées par opposition.

### L3 — API métier (≈ 4–5 jours, hypothèse) — réduite et faite le 22/11/2026
**Réduction décidée le 22/11/2026** : seul ce qui sert pendant les 30 conversations et la première prévente est construit (prospects et messages, extrait sur demande, conversations et synthèse, clients, commandes avec devis, production et journal des livraisons, oppositions). **La base locale devient la seule source des conversations** ; le tableur XLSX n'est plus qu'un export. Reportés : Stripe en mode test (un lien de paiement prêt suffit pour une prévente), abonnements et alertes planifiés (à la main tant qu'il n'y a pas d'abonné ; L5), liens de téléchargement signés, relances dans l'API (la CLI les produit depuis la base), mesures en tâche.

Plan initial :
- Commandes : `POST /v1/commandes` (spec + client + mode), `GET /v1/commandes[/{id}]`, production en tâche, `GET /v1/telechargements/{jeton}` (lien signé à durée limitée, servi localement).
- Vente : `POST /v1/devis` (PDF), `POST /v1/extraits` (20 lignes), fiche d'offre.
- Prospection : `GET/POST/PATCH /v1/prospects`, `POST /v1/prospects/{id}/messages` (LinkedIn), `GET/PATCH /v1/conversations`, `GET /v1/synthese` (décision GO / AJUSTER / STOP), `POST /v1/relances` (courriel `.eml`, téléphone, SMS : brouillons, jamais envoyés).
- Opposition : `POST /v1/oppositions`, appliquée à toute livraison.
- Abonnements et alertes : `POST /v1/abonnements`, journal de livraison anti-doublon ; exécution par le worker après le traitement quotidien (alerte envoyée seulement si non vide : en local, déposée dans `data/out/`).
- Stripe **mode test** : session Checkout pour un devis, webhook via `stripe listen`, statut « payé » sur la commande.
- Mesures : `POST /v1/mesures` (rythme des apparitions, remplissage) en tâche.

### L4 — Frontend Nuxt 4 + Nuxt UI 4 (≈ 6–8 jours, hypothèse) — fait le 22/11/2026
Réalisé : les pages 1 à 5, 7 (devis, clients, oppositions) et l'historique ; types générés, client `openapi-fetch`, parcours Playwright sur données isolées (Vitest non retenu : pas de logique dans les composants). Non réalisés, avec la réduction de L3 : page Relances (la CLI produit les brouillons depuis la base) et page Mesures (`prospection mesure`).
Dossier `frontend/` (pnpm), hors de l'image backend, en français. Pages :
1. **Tableau de bord** : état de l'archive, préventes / conversations, décision GO / AJUSTER / STOP, oppositions, apparitions récentes.
2. **Configurateur de commande** (remplace Tally) : zone (départements, région, rayon autour d'un code postal), période « apparu entre », filtres, colonnes, format, mode (ponctuel, abonnement, alerte) ; **aperçu et prix en direct** ; engagements cochés et mention d'information repris de `docs/formulaire-commande-tally.md`.
3. **Commandes** : liste, production, téléchargement, journal des livraisons.
4. **Prospects** : liste, ajout, segment et zone ; messages LinkedIn (portrait de zone) avec bouton copier ; « Envoyer l'extrait » quand le prospect répond.
5. **Conversations** : la fiche de notes du script (questions A à E), prévente, objection, prochaine action ; synthèse par segment.
6. **Relances** : brouillons courriel / téléphone / SMS du jour, marquage « envoyé ».
7. **Devis et clients**, **Oppositions**, **Mesures**.
- Types générés depuis `api/openapi.json` ; appels via `$fetch` typé ; tests : Vitest (composants clés) et un parcours Playwright (prospect → extrait → devis → commande → téléchargement).

### L5 — Modes planifiés et finitions (≈ 2–3 jours, hypothèse)
- Abonnements et alertes planifiés par le worker ; état visible dans l'interface.
- Sauvegarde locale de `data/app.sqlite` ; README d'exploitation (démarrage, ports, données).
- Retrait du code legacy v2 (`pack`, `score`, `phase1`, templates P2/P3) une fois le parcours v4 couvert par l'interface.

### Après le GO (inchangé, hors de ce plan)
Déploiement (`docker-compose.prod.yml`, Caddy, HTTPS, sauvegardes), Stripe réel, comptes clients en ligne, CGV/licence (contenu C4) validées par l'avocat.

## Vérification
- `uv run pytest` (API comprise : tests de routes, contrat OpenAPI comparé au fichier versionné) ; `pnpm test` et le parcours Playwright dans `frontend/`.
- `docker compose up` : `http://localhost:3000` affiche le tableau de bord ; `http://localhost:8000/docs` liste les routes.
- L'aperçu de l'interface donne le même nombre de sites distincts et le même prix que `uv run prospection devis-fichier` sur la même zone.
- Un fichier commandé depuis l'interface est identique à `uv run prospection fichier` sur la même spécification et la même extraction.
- Redémarrer les conteneurs ne réécrit aucun snapshot de `data/raw/`.
