# Fichier de cabinets dentaires configurable — production

*English version: [README.md](README.md).*

Ces outils produisent ce que vend l'activité décrite dans le dossier **v4.7** (`projet.md`, 23/11/2026 ; produit défini en v4.1) : un **fichier de cabinets dentaires** pour une zone choisie (départements, région ou rayon autour d'un code postal ; national seulement sous licence), livré sur **tout le périmètre** avec des colonnes indicatrices, des contacts accompagnés de leur **source**, un **tableau de remplissage**, et des contenus d'accompagnement (3 courriers modèles, un tableau de suivi, un kit d'information et d'opposition). Les données viennent de sources publiques : RPPS (Annuaire Santé), FINESS, base Sirene (API Recherche d'entreprises), annuaire santé Ameli de la CNAM (téléphones) et BODACC.

**Où en est le projet.** La phase A (test de demande) est construite et mesurée (`plans/phaseA-mesures.md`). Selon `plans/plan-v5-local.md`, le backend complet (API, worker, base SQLite) et une interface web (Nuxt 4 + Nuxt UI 4) tournent désormais **en local uniquement** (étapes L1 à L4 faites ; reste L5). Le dossier v4.13 (03/12/2026) prévoit des catégories d'événements plus fines dans le fichier client (`plans/plan-classification-prospection.md`). Le dossier v4.12 (29/11/2026) a ajouté une page **Recrutement** pour trouver, à partir de la base Sirene, les labos dentaires à contacter autour d'un cabinet ([La page Recrutement](#la-page-recrutement-labos-dentaires)). Le GO dépend toujours de vraies préventes : au moins 3 sur 30 conversations. Avant le GO et l'avis de l'avocat : pas de déploiement public, Stripe en mode test seulement, pas de comptes clients en ligne.

## Démarrage rapide

```bash
cp templates/vendeur.example.toml data/vendeur.toml   # une fois : renseigner vos coordonnées et vos prix
docker compose up -d --build                          # worker + API + interface
```

- Interface : **http://localhost:3000**
- API et sa documentation : http://localhost:8000/docs

Tout écoute sur 127.0.0.1 seulement. Le premier téléchargement de l'archive prend environ 10 minutes (data.gouv.fr est lent) ; le worker le lance de lui-même.

## Installation sans Docker

```bash
uv sync                                      # Python 3.12 + dépendances
uv run prospection archive                   # premier téléchargement des données (~10 min)
cp templates/vendeur.example.toml data/vendeur.toml
```

Prérequis : [uv](https://docs.astral.sh/uv/) ; pour l'interface, Node 24 et pnpm via corepack. Les PDF demandent Pango (préinstallé sur la plupart des bureaux Linux). Les courriers `.docx` modifiables demandent LibreOffice ; sans lui, seuls les PDF sont produits. La recherche de SIRET et la vérification MX des courriels demandent un accès réseau ; leurs réponses sont mises en cache dans `data/cache/`.

Puis, dans trois terminaux :

```bash
uv run prospection api                # http://127.0.0.1:8000/docs
uv run prospection worker             # file de tâches + archivage toutes les 8 h (--sans-archive, --une-fois)
cd frontend && corepack pnpm install && corepack pnpm dev      # http://127.0.0.1:3000
```

Un seul worker à la fois : le `worker` Docker ou `uv run prospection worker`, pas les deux (ni les timers systemd en plus).

**Faire tourner l'archive tous les jours.** Le RPPS n'a pas de date d'installation : un cabinet n'est « nouveau » que par comparaison avec les extractions précédentes, et data.gouv.fr ne garde que la dernière. La colonne `apparu_le`, le filtre de période et l'historique dépendent de cette archive (dossier §3.5). Au choix :

- le worker Docker (`docker compose up -d worker`), qui vérifie toutes les `WORKER_INTERVAL_HOURS` heures (2 par défaut) et ne télécharge qu'une nouvelle publication ; il refait aussi l'import des labos Sirene de toute la France une fois par semaine (7 jours après le dernier import France réussi, tout de suite s'il n'y en a jamais eu, nouvel essai au plus tôt 6 h après un échec ; pas avec `--sans-archive`) ;
- les timers systemd de `deploy/` (voir `deploy/README.md`) : RPPS vérifié à 8 h et 16 h, lignes des dentistes seulement sauf la première extraction de chaque mois, gardée en entier.

**Machine éteinte ou arrêtée en plein téléchargement.** Docker relance le worker au démarrage ; il archive aussitôt la publication du moment et l'historique continue à partir de la dernière extraction valide, quel que soit l'écart (les événements s'affichent alors « entre le X et le Y »). Les publications parues pendant l'arrêt sont perdues (data.gouv.fr ne garde que la dernière) : on ne perd que la précision des dates et les événements brefs, aucun cabinet ni praticien. Un téléchargement partiel n'est repris que s'il vient de la même publication ; chaque fichier est contrôlé contre la taille et le sha1 publiés par data.gouv.fr (un écart bloque l'archivage, sauf si deux téléchargements complets donnent le même fichier : il est alors archivé avec `controle_amont = "discordant"`). Après un échec, nouvel essai après 15, 30 puis 60 min. `GET /v1/etat` → `couverture` (publications archivées / publiées, jours manqués) est affiché sur le tableau de bord.

**Données personnelles.** Tout ce qui est produit va dans `data/` (archive, `app.sqlite`, fichiers). Ce dossier est ignoré par git car il contient des noms et adresses de praticiens. Ne pas le committer ni le partager en dehors d'une livraison client.

## Le travail au quotidien dans l'interface

| Page | À quoi elle sert |
|---|---|
| **Tableau de bord** | Décision GO / AJUSTER / STOP, préventes et conversations par rapport aux objectifs, tableau par segment, objections, état de l'archive et du worker, apparitions récentes |
| **Recrutement** | Les labos dentaires de Sirene autour d'un cabinet, d'un code postal ou d'une commune : filtres de profil avec compteurs, rayon, score et ses raisons, zone active (cabinets nouveaux à proximité), fiche latérale, signaux saisis à la main, ajout aux prospects, « Export Excel » de tous les labos filtrés ; voir [La page Recrutement](#la-page-recrutement-labos-dentaires) |
| **Prospects** | La liste des prospects. Pour chacun : les messages LinkedIn avec boutons de copie ; un **aperçu de l'extrait** pour en vérifier le contenu à tout moment (avant tout message ou réponse ; dossier à part `data/out/apercu-extrait/`, fichiers préfixés `APERCU-`, marqués « NE PAS ENVOYER ») ; l'extrait de 20 lignes à envoyer, seulement après avoir coché que le prospect a répondu « extrait » ; une nouvelle conversation ; le refus d'être recontacté ; la suppression (ses conversations restent, détachées ; refusée pour un prospect qui a refusé d'être recontacté, pour que le refus reste connu) |
| **Conversations** | La fiche de notes de `docs/script-conversations.md`, groupée par partie (B à E), valeurs autorisées en listes ; export XLSX |
| **Configurateur** | Remplace le formulaire Tally : zone, période, filtres, colonnes, format, mode, aperçu et prix en direct, engagements du client, création de la commande |
| **Commandes** | Devis PDF, statut (`brouillon → devis_envoye → payee → livree`), production du fichier (commandes payées seulement), journal des livraisons avec téléchargements |
| **Clients** | Coordonnées des clients, reprises sur les devis |
| **Historique** | [Événements pour un labo](#événements-pour-un-labo-de-prothèse) : colonne et filtre « Événement » (l'administratif est masqué par défaut), une carte de chiffres chacun ; le changement RPPS d'origine apparaît en petit sous le badge et se filtre dans « Filtres avancés ». « Labos à proximité » sur les cabinets nouveaux, déménagés ou repris ouvre Recrutement autour d'eux. Événements (apparitions, nouveaux praticiens, déménagements, contacts modifiés, successions, rattachements, détachements, disparitions) avec filtres, tri par date (défaut) ou par lieu (communes qui ont le plus d'événements d'abord, avec leur nombre), badge « En établissement » (l'adresse RPPS nomme une clinique ou un hôpital : souvent des vacations ou un bloc opératoire plutôt qu'un cabinet, et le standard ne connaît pas toujours le praticien : appeler son cabinet principal), jours bloqués, alertes, bouton « Mettre à jour » (vérifie d'abord : tâche déjà en cours, extraction archivée absente de l'historique, reconstruction en échec, nouvelle publication de l'ANS sur data.gouv.fr ; ne lance que ce qui est nécessaire, sinon dit pourquoi), export XLSX ; signification dans [Ce que veut dire un événement](#ce-que-veut-dire-un-événement-de-lhistorique) |
| **Oppositions** | Praticiens, structures ou SIRET qui refusent tout contact |

**La base locale est la seule source** des prospects, conversations, clients et commandes (`data/app.sqlite`). Le tableur de suivi XLSX est un export ; les modifications faites dedans ne sont pas relues.

**Rien n'est envoyé depuis l'interface.** Les messages sont copiés à la main dans LinkedIn ou la messagerie ; les fichiers sont téléchargés puis envoyés par l'opérateur. Ni pixel de suivi ni lien traqué.

Une vente type : Prospects → messages → (réponse « extrait ») → extrait → conversation, saisie dans Conversations → Clients → Configurateur → commande → devis → paiement par lien Stripe → marquer payée → produire et livrer.

## Ligne de commande

La CLI appelle les mêmes fonctions que l'API et reste disponible pour toutes les sorties.

| Quoi | Commande | Sortie |
|---|---|---|
| Mouvements autour d'un labo | `uv run prospection historique-export --commune 61006 --rayon 40` (aussi `--france`, `--du`, `--version interne`, `--colonnes-detail a,b`) | `data/out/historique/` : XLSX (feuilles À faire, Détail, Guide, Lisez-moi) |
| Fichier d'une zone | `uv run prospection fichier --depts 21` ou `--rayon 21000:40` | `data/out/fichiers/<commande ou zone>/<date d'extraction>/` : CSV + XLSX (feuilles Lisez-moi, Cabinets, Remplissage) |
| Aperçus des extraits (vérification, jamais envoyés) | `uv run prospection apercu-extraits [--prospect ID] [--sans-reseau]` | `data/out/apercu-extrait/prospect-<id>-<zone>/<date>/` : `APERCU-extrait-gratuit-….xlsx` + CSV, même contenu que l'extrait à envoyer, marqués « NE PAS ENVOYER » ; les prospects qui ont refusé d'être recontactés sont ignorés |
| Extrait gratuit de 20 lignes | `uv run prospection gratuit --dept 21` (ou `--rayon`) | `data/out/gratuit/<zone>/<date>/` : extrait (18 colonnes, `vente.EXTRAIT_COLONNES` ; lignes choisies pour montrer le produit, tableau de remplissage calculé sur **toute la zone**), courrier C1 « nouvel installé », tableau de suivi vide |
| Contenus C1–C3 | `uv run prospection contenus` | `data/out/contenus/<date>/` : 3 courriers (PDF + DOCX), tableau de suivi, kit |
| Devis | `uv run prospection devis-fichier <client.toml> --numero D2026-001 --depts 21 [--abonnement]` | `<dossier du client>/devis/` |
| Tableur de suivi des conversations (export) | `uv run prospection suivi-conversations` (`--vierge` pour un tableur vide de 30 lignes) | `data/out/conversations/suivi-conversations-<date>.xlsx` |
| Messages LinkedIn | `uv run prospection messages-linkedin data/linkedin/prospects.csv [--rayon 40]` (modèle dans `templates/prospects-linkedin.example.csv` ; `zone` = départements ou `CP:km`) | `data/out/linkedin/<date>/` : CSV + Markdown (invitation ≤ 300 caractères ; message après acceptation = chiffres de la zone du prospect, sans donnée personnelle, puis « répondez « extrait » » ; une relance) |
| Relances par courriel | `uv run prospection relances-courriel` (lit la base ; `--suivi fichier.xlsx` pour lire un tableur) | `data/out/relances/<date>/` : un brouillon `.eml` par courriel + récapitulatif CSV/Markdown |
| Relances téléphoniques | `uv run prospection relances-telephone` | `data/out/relances/<date>/relances-telephone.md` + CSV : phrase d'ouverture, réponses, messagerie, ce qu'il faut noter |
| Relances SMS (après une conversation seulement, mobiles seulement) | `uv run prospection relances-sms` | `data/out/relances/<date>/relances-sms.md` + CSV (longueur, encodage, segments) |
| Fiche d'offre (1 page) | `uv run prospection fiche-offre` | `data/out/fiche-offre.pdf` |
| Sites encore sans téléphone (vérification manuelle) | `uv run prospection a-completer --national \| --depts 21 [--centres]` | `data/out/a-completer/<date>/a-completer-<zone>.xlsx` (+ CSV) |
| Mesure de la phase A | `uv run prospection mesure --depts 21,23,69` | `plans/phaseA-mesures.md` (comptages seulement) + `data/out/mesure/<date>/` (échantillons à vérifier à la main) |
| Mesures de la classification (plan, K0) | `uv run prospection mesure-classification` | `plans/mesure-classification.md` (comptages seulement : reconnaissance d'adresse, événements par labo et par mois, arrivées de praticiens, Ameli d'une semaine à l'autre) + `data/out/mesure/classification/<date>/` (échantillons à vérifier à la main) |
| Labos dentaires (page Recrutement) | `uv run prospection labos import --departements 21` ou `--tout-france` ; `uv run prospection labos stats [--departements 21]` | lignes dans `data/app.sqlite` (tables `labo*`) ; réponses gardées pour la journée dans `data/cache/recherche-entreprises-labos/<date>/` |
| Import des prospects | `uv run prospection import` (`--suivi X.xlsx` : import ponctuel d'un tableur) | lignes dans `data/app.sqlite` |

Options de `fichier` :
- `--periode 2026-11-20:2026-12-31` garde les cabinets **apparus dans notre archive** entre deux dates.
- `--commande ID` nomme le dossier de sortie et imprime l'identifiant sur la feuille de garde.
- `--opposition fichier.csv` ajoute une liste d'opposition propre au client à la liste commune.
- `--sans-reseau` n'utilise que les caches, sans appel d'API ni DNS.
- `--sans-siret` saute la recherche de SIRET.

La commande affiche le nombre de sites distincts et le palier de prix correspondant (§3.8, hypothèse).

Le TOML client de `devis-fichier` a une section `[client]` (ou `[labo]`) avec `nom`, `adresse`, `code_postal`, `commune` et en option `siret` (voir `templates/labo.example.toml`).

Les mêmes commandes tournent dans le conteneur : `docker compose run --rm worker fichier --depts 21`. L'image ne contient aucune donnée : `./data` est monté sur `/data`, et `./plans` sur `/app/plans` pour `mesure`. Ajouter `--build-arg WITH_LIBREOFFICE=1` à `docker compose build` pour les courriers DOCX. Copier `.env.example` vers `.env` pour régler l'intervalle, l'identifiant utilisateur ou `CORS_ORIGINS`.

**Autres documents.** Guide d'entretien des 30 conversations : `docs/script-conversations.md`. Liens de paiement, un par montant : `docs/liens-paiement-stripe.md` et `scripts/stripe-liens.sh` (mode test par défaut). Questions pour l'avocat avant la première vente : `docs/questions-avocat.md`. Le formulaire Tally (`docs/formulaire-commande-tally.md`) est gardé en secours ; le configurateur le remplace.

## L'API locale

FastAPI sous `/v1` ; le contrat est `api/openapi.json` (le réexporter avec `uv run prospection openapi` après tout changement de l'API : un test le compare au code).

- **Erreurs** au format `application/problem+json`. CORS n'autorise que `CORS_ORIGINS` (par défaut `http://localhost:3000,http://127.0.0.1:3000`). Usage local seulement avant le GO.
- **Travaux longs** (l'extrait de 20 lignes : jusqu'à 5 minutes la première fois à cause des recherches de SIRET ; la production d'un fichier) : ce sont des tâches du worker. `POST /v1/taches`, puis `GET /v1/taches/{id}` pour le statut ; les fichiers produits se téléchargent par `GET /v1/sorties/<chemin>` (sous `data/out/` seulement).
- **État et référentiels :** `GET /v1/etat` (dernière extraction, début de l'archive, signal de vie du worker, tâches, alertes : jours bloqués, dernière extraction RPPS archivée vieille de 5 jours ou plus, dernier archivage en échec avec sa cause), `GET /v1/referentiels` (champs des conversations et valeurs autorisées, objectifs, colonnes, prix), utilisé par l'interface.
- **Prospects :** `GET/POST /v1/prospects`, `GET/PATCH/DELETE /v1/prospects/{id}` ; `POST /v1/prospects/{id}/messages` renvoie l'invitation LinkedIn, le message après acceptation (résumé de la zone) et la relance, à copier à la main ; `POST /v1/prospects/{id}/extrait` met en file l'extrait de 20 lignes de la zone du prospect, **seulement quand il a répondu « extrait »** ; avec `?apercu=true`, le même contenu en aperçu de vérification (dossier à part, préfixe `APERCU-`, mention « NE PAS ENVOYER »). Un prospect marqué `opposition` n'a droit ni à l'un ni à l'autre, et le refus est recopié dans ses conversations ; `DELETE` répond 409 pour lui, pour qu'une réimportation ne le rende pas de nouveau contactable.
- **Conversations :** `GET/POST /v1/conversations`, `PATCH /v1/conversations/{id}` (champs de la fiche de notes, valeurs autorisées contrôlées), `GET /v1/conversations/export` (XLSX), `GET /v1/synthese` : les chiffres de synthèse et la décision (GO ≥ 3 préventes, c'est-à-dire devis signé ou payé ; AJUSTER 1–2 ; STOP 0 après 30 conversations).
- **Clients et commandes :** `GET/POST/PATCH /v1/clients` ; `POST /v1/commandes` (client + spécification de segment ; prix tiré de l'aperçu, ou imposé pour une licence nationale ; numéros `C<année>-NNN`), `PATCH` (statut `brouillon → devis_envoye → payee → livree`, ou `annulee`), `POST /v1/commandes/{id}/devis` (PDF `D<année>-NNN`), `POST /v1/commandes/{id}/produire` (tâche du worker ; commandes payées seulement, ou `essai=true` pour un fichier de contrôle non journalisé). Chaque production est inscrite dans `livraison` (date d'extraction, fichier, sha256, structures livrées).
- **Oppositions :** `GET/POST /v1/oppositions`, `DELETE` uniquement pour corriger une faute de saisie. Elles s'appliquent à chaque aperçu et à chaque fichier, en plus de `data/opposition.csv`.
- **Spécification de segment** (`segment.py`, dossier §3.6) : zone (`departements`, `region`, `rayon`, `national` = licence), période « apparus entre » facultative, filtres (types de structure, taille minimale, statut, avec téléphone / courriel / SIRET, spécialités exclues), colonnes (`standard`, `essentielles` ou une liste), format, mode (ponctuel, abonnement, alerte + fréquence). Sa version est écrite dans chaque fichier livré. `POST /v1/segments/valider` normalise une spécification.
- **Aperçu :** `POST /v1/apercu` renvoie les sites distincts, le remplissage par source, le prix (un palier sur le total des sites ; national = licence sur devis) et les lignes retirées par opposition ou par les filtres, sur l'extraction courante, sans appel réseau. La correction des contacts est faite une fois sur tout le périmètre et réutilisée tant que ses entrées ne changent pas (nouvelle extraction, mise à jour Ameli ou FINESS, contacts manuels, caches) : ≈ 20 s pour le premier aperçu, puis ≈ 0,1 s.
- **Historique** (`historique.py`, écrit par le worker après chaque archivage) : chaque extraction RPPS devient un instantané journalier dans `data/historique/snapshots/` (toutes les colonnes du périmètre, plus `sans-structure.parquet` : praticiens qui ont une ligne d'activité sans structure, libérale ou vide, et `activites.parquet` : toutes les lignes d'activité de dentistes, qui servent à dire dans le `detail` d'un `disparu` ce que deviennent ses praticiens ; les instantanés d'un format antérieur sont refaits depuis le brut archivé) après les contrôles de sécurité (un fichier vide ou une baisse de plus de 10 % des structures bloque le jour, qui ne compte alors pas comme une absence ; `historique.debloquer(jour)` après vérification à la main). Les tables `structure`, `praticien_structure`, `evenement`, `ids_vus`, `snapshot` sont ensuite reconstruites à partir de tous les jours acceptés et publiées en basculant `data/historique/COURANT` (3 versions gardées). Événements : `apparu` (cabinet nouveau seulement, dossier v4.11), `rattachee`, `administratif`, `succession`, `praticien_nouveau`, `demenage`, `contact_modifie`, `detachee`, `disparu` (absent de 3 extractions consécutives, sans successeur ni détachement en cours), `reapparu`. Une structure est `détachée` (dossier v4.10) quand elle a quitté le RPPS mais qu'un de ses décideurs a, à chaque extraction depuis, plus de lignes d'activité sans structure (libérales ou vides) qu'à sa dernière présence : l'ANS a retiré la structure, le cabinet exerce probablement toujours. Statut dès la première absence, événement après 3 extractions ; si le décideur est rattaché plus tard à une nouvelle structure, c'est une `succession` quel que soit le délai, et elle ne devient `disparu` que quand la ligne sans structure prend fin sans rattachement. Une `succession` relie une structure qui en reprend une autre (`id_precedent`) quand l'ANS donne un nouvel identifiant à un cabinet, scinde un groupe en une structure par praticien ou rattache un praticien à la structure d'un confrère à la même adresse : les deux partagent un praticien décideur d'un côté ou de l'autre (n'importe lequel si l'ancienne n'a pas de décideur), et la structure qui reprend est nouvelle dans les 3 extractions ou existe déjà à la même adresse. Elle remplace `apparu` + `disparu` ; l'ancienne structure prend le statut `remplacée`, et un `demenage` s'ajoute quand le numéro de voie ou le code postal change. `GET /v1/historique` (jours, jours bloqués, alertes : jours bloqués, absence de nouvelle extraction archivée depuis 5 jours, calculée à chaque lecture ; l'ANS ne publie pas tous les jours, jusqu'à 3 jours de trou observés ; `echec_publication` quand les reconstructions ont échoué depuis la dernière réussite : la page montre alors une version ancienne, avec une alerte rouge) ; `POST /v1/historique/mise-a-jour` fait les mêmes vérifications que le bouton et renvoie `action` (`suivre`, `historique`, `archive`, `aucune`), `raison`, `avertissement` et la `tache_id` à suivre ; et `GET /v1/evenements` (filtres par type, dates, départements ; `tri=date`, par défaut, plus récents d'abord, ou `tri=lieu` : communes qui ont le plus d'événements d'abord, puis les plus récents ; lieu = code INSEE de la commune, sinon code postal ; `nb_evenements_lieu` compte les événements du lieu sous les mêmes filtres, avant la limite ; `etablissement` : l'établissement de santé nommé par le complément d'adresse, ou par une adresse qui commence par lui (« rue de l'Hôpital » et « clinique dentaire » ne comptent pas), signal calculé à la lecture, pas une règle) ; `GET /v1/evenements/export` renvoie les lignes de la vue « Mouvements », sans limite, en classeur XLSX (voir « La vue « Mouvements » et l'export XLSX »).
- **Base métier :** `data/app.sqlite` (prospects, conversations, clients, commandes, livraisons, abonnements, oppositions, tâches). Les changements de schéma passent par des migrations numérotées dans `store.py`. `import` est idempotent : il met les lignes à jour et n'efface jamais une valeur remplie par une cellule vide ; les contacts pas encore trouvés (`[Prénom]`) sont importés avec un prénom vide. L'ancien tableur `data/conversations/suivi-conversations.xlsx` a été importé une fois le 22/11/2026 ; il n'est relu qu'avec `import --suivi`, et un champ rempli dedans remplace alors la valeur de la base.
- **Labos (Recrutement) :** `GET /v1/labos` (filtres, point de référence, rayon, zone active, tri, page ; liste + total + facettes + `exclus_opposition` + `zone_active` + source), `GET /v1/labos/export` (mêmes paramètres : tous les labos filtrés, toutes pages, dans l'ordre du tri, en classeur XLSX avec feuille Lisez-moi ; jamais les entreprises opposées), `GET /v1/labos/etat-import`, `GET /v1/labos/{siren}` (fiche), `POST /v1/labos/{siren}/recruter` et `POST /v1/labos/recruter-lot`, `GET/POST /v1/labos/{siren}/signaux`, `DELETE /v1/labos/signaux/{id}` ; `POST /v1/labos/import` met en file un import de toute la France, tâche du worker `labos_import` (202 ; un import déjà en file ou en cours est renvoyé, jamais doublé). Détails dans [La page Recrutement](#la-page-recrutement-labos-dentaires).
- **Reporté** (décidé le 22/11/2026) : Stripe en mode test (un lien de paiement tout prêt suffit pour une prévente), abonnements et alertes planifiés (à la main tant qu'il n'y a pas d'abonné ; L5), liens de téléchargement signés, brouillons de relance dans l'API (la CLI les produit à partir de la base).

## La page Recrutement (labos dentaires)

La page liste les laboratoires de prothèse dentaire à contacter autour d'un cabinet (`plans/brief-recrutement-labos.md`, dossier v4.12). Elle lit une copie locale de la base Sirene ; la recherche, les facettes et le score sont calculés par l'API sur cette copie, sans appel réseau.

**Import.** `uv run prospection labos import --departements 21` (ou `--tout-france`, ou la tâche du worker `labos_import`, ou le bouton « Mettre à jour » de la page) interroge l'[API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/) et garde l'union, par SIREN, de deux requêtes :

- **IDCC 0993** (convention collective des prothésistes dentaires) : le labo est **certain** ;
- **NAF 32.50A** : **probable** quand le nom dit dentaire (`DENTAIRE`, `DENTAL`, `CERAM`, `SMILE`…), ou dit « prothèse » / « labo » sans autre métier ; sinon **à revoir** (orthopédie, podologie, optique, audioprothèse partagent le code). Une entreprise ni certaine ni dentaire par son nom, qui est une ETI/GE ou a au moins 5 établissements ouverts, est marquée **groupe** et masquée par défaut.

Seules les entreprises qui ont un établissement **ouvert** dans le département demandé sont gardées (le filtre département de l'API trouve aussi les établissements fermés). Les établissements manquants d'une entreprise gardée sont cherchés par une requête sur son nom. Les requêtes sont limitées à 7 par seconde, `Retry-After` est respecté, et les réponses sont gardées pour la journée. Un nouvel import est idempotent : les changements (tranche d'effectif, forme juridique, établissements ouverts, opposition) vont dans `labo_changement`, un instantané des champs suivis dans `labo_historique`, et un labo absent du nouvel import est marqué absent. Mesuré le 29/11/2026 en Côte-d'Or : 66 entreprises en NAF 32.50A, 17 en IDCC 0993 ; 55 gardées (17 certaines, 6 probables, 28 à revoir, 4 groupes), 5 opposées.

**Point de référence et rayon.** Une structure RPPS (`ref_structure`, depuis le bouton « Labos à proximité » de l'historique), un code postal, une commune ou des coordonnées ; rayon de 1 à 100 km, 40 par défaut. **Aucun géocodage d'adresse** : une structure est placée au centre de sa commune, un établissement de labo à ses coordonnées Sirene, sinon au centre de sa commune ou de son code postal (`geocode_niveau`). La distance est la distance à vol d'oiseau (haversine) jusqu'à l'**établissement ouvert le plus proche** du labo ; un labo à plusieurs établissements compte une fois. Les liens de la page reprennent les noms des paramètres de l'API (`/recrutement?ref_structure=…&rayon_km=40`) ; la forme du brief `/recrutement?evenement=<id_structure>&rayon=40` est acceptée aussi (un événement n'a pas d'identifiant propre : son point est sa structure RPPS).

**Filtres et facettes.** Univers, groupes, tranche d'effectif (préréglages solo / 3 à 9 / 10 à 49 / 50 et plus), ancienneté, début d'activité d'un établissement, réseau (indépendant ou multi-sites), holding, forme juridique, entrepreneur individuel, coopérative ou GIE, ESS, comptes publiés, chiffre d'affaires et résultat net, organisme de formation, Qualiopi, département, région, code postal, commune, signaux saisis à la main, statut du recrutement, tendance de l'effectif, zone active. Chaque compteur applique tous les autres filtres mais pas le sien : il est égal au nombre de résultats obtenus en cochant la case (testé). Préréglages : « Cœur de cible » (3 à 9 salariés, société, indépendant), « Labo récent », « Réseau ou groupe », « Solo ou très petit », « Coopérative ou groupement ». Les filtres sont dans l'URL : un lien se partage.

**Score.** Des points par critère, poids dans `src/prospection/labos_score.toml` (**hypothèses**, à calibrer avec les conversations) : labo certain, 3 à 9 salariés, société, indépendant, créé il y a moins de 5 ans, zone active (1 point par événement, plafonné à 4), signal de prospection active saisi à la main (offre d'essai, recrutement commercial ; plafonné), résultat net positif. La fiche et l'infobulle montrent chaque critère et ses points.

**Zone active.** Pour chaque labo, le nombre d'événements Installation, Reprise d'un cabinet et Nouveau lieu ([événements pour un labo](#événements-pour-un-labo-de-prothèse) ; avant le 01/12/2026 : les types techniques `apparu`, `demenage`, `succession`, mais les successions sont presque toutes administratives) de l'historique RPPS publié, à moins du rayon d'un de ses établissements, sur les `periode_jours` derniers jours (365 par défaut). Les cabinets sont placés au centre de leur commune ; les événements sont rangés dans une grille de 0,5° avant le calcul de distance. La fiche ne montre que des nombres par type et des noms de communes. L'historique commence à sa première extraction archivée (19/11/2026) : avant, rien n'est connu, et la page le dit quand la période commence plus tôt. Avec un historique court, presque tous les labos d'un département ont le même nombre : le critère ne les départage pas encore.

**Tendance de l'effectif.** La tranche d'effectif des deux derniers imports : hausse, baisse, stable, ou inconnue après un seul import (`NN`, non employeur, compte comme 0 salarié). Sirene met la tranche à jour une fois par an.

**Recruter.** « Recruter » dans la fiche, ou une sélection puis « Ajouter à Prospects », crée un prospect de segment `labo` avec le nom du labo, l'établissement le plus proche (SIRET, code postal, commune), sa distance, la structure de référence, le motif et la date. Il n'a **pas de nom de contact** : la personne à contacter se trouve à la main. Un prospect par SIREN : un labo déjà relié (par son SIREN, ou par un SIRET saisi à la main qui commence par lui) est renvoyé sans modification. Rien n'est envoyé. Le statut du recrutement (jamais contacté, dans Prospects, conversation, refus d'être recontacté) s'affiche dans la liste et se filtre.

**Signaux saisis à la main.** Site web, CFAO visible, offre d'essai, recrutement commercial, annonce de cession, présent sur Protesia, autre : saisis à la main depuis la fiche, avec une **source obligatoire** (URL ou description) et une date. Ils ne sont jamais moissonnés sur des sites.

**Exemples de requêtes.**

```bash
# labos à moins de 40 km d'un cabinet de l'historique, meilleur score d'abord
curl 'http://127.0.0.1:8000/v1/labos?ref_structure=R10100000785250&rayon_km=40'
# cœur de cible autour d'un code postal : 3 à 9 salariés, sociétés indépendantes, les plus proches d'abord
curl 'http://127.0.0.1:8000/v1/labos?ref_code_postal=21000&tranche=02&tranche=03&reseau=independant&entrepreneur_individuel=false&tri=distance'
# labos avec au moins 3 événements de cabinets à moins de 30 km sur 6 mois
curl 'http://127.0.0.1:8000/v1/labos?rayon_km=30&periode_jours=180&zone_active_min=3&tri=zone_active'
# les mêmes labos en classeur Excel (toutes pages ; page et taille ignorés)
curl -o labos.xlsx 'http://127.0.0.1:8000/v1/labos/export?ref_code_postal=21000&rayon_km=40&tri=distance'
# fiche avec les distances depuis une commune (code INSEE)
curl 'http://127.0.0.1:8000/v1/labos/123456789?ref_commune=21231'
# ajouter un labo aux prospects (201 créé, 200 déjà présent)
curl -X POST 'http://127.0.0.1:8000/v1/labos/123456789/recruter' -H 'Content-Type: application/json' \
     -d '{"motif": "nouveau cabinet à 12 km", "distance_km": 12.4}'
# enregistrer un signal vu à la main
curl -X POST 'http://127.0.0.1:8000/v1/labos/123456789/signaux' -H 'Content-Type: application/json' \
     -d '{"type": "offre_essai", "source": "https://exemple.fr/offre", "constate_le": "2026-11-20"}'
```

**Limites.**
- Sirene ne dit rien de l'activité du labo ni de ses clients : les univers « probable » et « à revoir » demandent une vérification, et l'IDCC 0993 n'est déclaré que par les employeurs (un labo sans salarié n'en a pas).
- La tranche d'effectif est une estimation annuelle de l'Insee ; les finances n'existent que pour les entreprises qui publient leurs comptes.
- Les distances partent de centres de communes, pas d'adresses : quelques kilomètres d'erreur possibles dans les communes rurales.
- La zone active dépend de l'archivage quotidien du RPPS (voir [Installation sans Docker](#installation-sans-docker)).
- L'API ne donne que l'état courant : les tendances commencent au deuxième import.

**Conformité.**
- Les entreprises **opposées à la diffusion commerciale** de leurs données Sirene (RGPD art. 21 §2) ne sont importées que comme un indicateur : jamais listées, jamais en fiche (404), jamais recrutées ; la page ne montre que le nombre d'exclues.
- **Aucun nom de dirigeant** n'est stocké ni affiché : `dirigeants` est retiré de la réponse stockée, seule l'existence d'une holding est gardée. Pour un entrepreneur individuel, la raison sociale affichée est le nom de la personne (c'est ainsi que Sirene le nomme).
- Aucun moissonnage : Sirene par son API publique, signaux saisis à la main avec leur source.
- Rien n'est envoyé automatiquement ; la page et l'API tournent en local uniquement.
- Prospecter des labos à partir de Sirene (B2B, intérêt légitime, information au premier contact) est un point à faire valider par un avocat (`docs/questions-avocat.md`, question 23).

## Événements pour un labo de prothèse

Un gérant de labo se pose une question : « ce dentiste choisit-il, ou revoit-il, ses fournisseurs ? ». Plus de la moitié des événements de l'historique n'ont aucune réalité sur le terrain (identifiant changé par l'ANS, société créée par le même dentiste à la même adresse…) : les événements sont donc regroupés en 6 catégories, plus « Administratif » (`categories.py`, une seule source pour l'historique, l'API et le fichier client). Chacune a une définition, ce que le labo peut en faire et un exemple inventé (aucun vrai nom : le fichier circule chez les clients), dans la feuille « Guide », première feuille des deux classeurs. Les priorités sont une **hypothèse** de jugement, pas une mesure.

| Catégorie | Priorité | Définition | Événements RPPS regroupés | Nombre (19/11–01/12/2026) |
|---|---|---|---|---|
| Installation | 1 | Un dentiste ouvre son propre cabinet à une nouvelle adresse : première installation, ou collaborateur ou salarié qui s'installe à son compte | Nouveau cabinet : première installation, collaborateur ou salarié devenu titulaire à une **autre** adresse | 13 |
| Reprise d'un cabinet | 2 | Un nouveau titulaire dans un cabinet existant : son collaborateur ou salarié en devient titulaire ou associé, à la **même** adresse (même code postal et même numéro de voie, lus à la fin du `detail`) | Nouveau cabinet : collaborateur ou salarié devenu titulaire à la même adresse | 11 |
| Nouveau lieu | 2 | Un dentiste installé déménage ou ouvre un second lieu (second cabinet, vacations en clinique) | Déménagement ; Nouveau cabinet « nouveau site » | 50 |
| Équipe qui s'agrandit | 3 | Un praticien de plus dans un cabinet existant | Nouveau praticien | 9 |
| Départ d'un dentiste | 3 | La structure a quitté le RPPS ; le `detail` dit ce que deviennent ses praticiens | Disparu | 15 |
| Contact mis à jour | 3 | Téléphone ou e-mail changé | Contact modifié | 37 |
| Administratif | — | Écriture sans changement sur le terrain ; masqué par défaut | Rattachée, Détachée, Succession, Changement administratif, Réapparu, déménagement depuis une adresse vide | 169 |

Ces catégories **sont** les événements de l'interface et des fichiers : la page Historique les montre dans une colonne et un filtre « Événement » (toutes sauf Administratif par défaut), en badge coloré, et en une carte de chiffres chacune ; une icône d'aide à côté de chaque badge et sur chaque carte ouvre une fenêtre (à lire, puis fermer) avec la définition, ce que le labo peut en faire, quoi faire, l'exemple inventé, ce que montre le RPPS et ce qu'il faut vérifier (le badge « En établissement » et le bouton « Mettre à jour » en ont une aussi) (`par_categorie` dans `GET /v1/historique`) ; le type technique est le « changement RPPS », en petit sous le badge, filtrable dans « Filtres avancés », et la colonne `changement_rpps` de l'export de l'historique (dont la colonne `evenement` est la catégorie). Dans l'API, les noms restent `categorie` et `type` : `GET /v1/evenements` et `/export` prennent `categorie` (répétable), chaque événement porte `categorie`, `categorie_libelle`, `priorite`, `que_faire` ; `GET /v1/referentiels` → `categories_evenement` les liste avec définitions, exemples, `ce_que_montre_le_rpps`, `causes_possibles` et `a_verifier`. La feuille « Guide » de l'export de l'historique réunit, par sous-type, ce que le labo peut en faire, ce que montre le registre, les causes possibles et ce qu'il faut vérifier (`categories.guide_mouvements`). Dans le fichier client, les premières colonnes `evenement`, `priorite`, `que_faire` donnent à chaque structure sa catégorie la plus prioritaire parmi les événements de la période (par défaut : les 90 jours avant l'extraction, `fichier.RECENT_JOURS`), la plus récente à égalité ; sans historique publié, `statut` `nouveau` donne Installation et `déménagé` Nouveau lieu ; sinon « Établi ». Départ, Contact mis à jour (décision D3, v4.13 : le nouveau numéro est déjà dans `telephone`) et Administratif ne sont jamais dans le fichier.

**Sous-types (v4.13, plan `plans/plan-classification-prospection.md`, étape K1).** La priorité d'un événement est désormais celle de son sous-type (décision D2, échelle de la proposition de l'auteur : 1 forte, 2 moyenne, 3 faible ; toujours une **hypothèse** de jugement) ; celle d'une catégorie (tableau ci-dessus) est la plus forte de ses sous-types. Reprise d'un cabinet se divise en **Reprise** (la structure où le nouveau titulaire était collaborateur a quitté le RPPS : disparue, remplacée ou détachée) et **Passage au statut de titulaire** (elle est toujours inscrite), tous deux 2 ; Nouveau lieu en **Deuxième site** (2 : le premier cabinet du titulaire est toujours inscrit) et **Déménagement** (3 : changement d'adresse, ou le premier cabinet a quitté le RPPS) ; Équipe est **Nouveau praticien** (3). Calculé à la lecture d'après le statut actuel de la structure d'origine, que `historique.construire` garde désormais dans `id_precedent` d'un « Nouveau cabinet » (les versions publiées avant le 04/12/2026 n'en ont pas : Passage au statut de titulaire et Deuxième site par défaut). Le RPPS ne dit jamais si le précédent titulaire part : **hypothèse**. La feuille « Guide » a une ligne par sous-type ; l'export de l'historique a une colonne `sous_type` ; `GET /v1/evenements` et `/export` prennent `sous_type` (répétable), chaque événement porte `sous_type`, `sous_type_libelle`, et `priorite` est celle du sous-type ; `categories_evenement[].sous_types` dans `GET /v1/referentiels`. Sur la page Historique, un filtre « Sous-types » (Reprise d'un cabinet et Nouveau lieu), le sous-type sous le badge et la fenêtre d'aide du sous-type de la ligne.

**Adresse déjà occupée, événements liés, fiabilité (v4.13, étape K2).** Chaque version de l'historique a deux tables de plus : `adresse_avant` (pour chaque nouveau cabinet, les autres structures à la même adresse à l'extraction précédente) et `lien_evenement` (une arrivée et un « Disparu » à la même adresse à moins de `DELAI_DISPARU` extractions ; « Détachée » est écartée, le titulaire exerce toujours). Installation se divise en **Nouvelle adresse** (1 : aucune autre structure à cette adresse dans notre archive, qui commence le 19/11/2026) et **Adresse déjà occupée** (2) ; une installation liée à un départ devient une **Reprise** (un confrère venu d'ailleurs reprend) ; Départ se divise en **Avec successeur** et **Sans successeur** (3). Chaque événement porte `id_evenement` (commun à l'arrivée et au départ liés, stable d'une reconstruction à l'autre), `id_ancien_cabinet`, `nb_structures_adresse_avant` et `fiabilite` : `sur` (lu tel quel dans le RPPS, pas vérifié sur place), `probable` (rapprochement par l'adresse ou par une fenêtre de temps) ou `a_verifier` (indice faible ou information manquante) ; règle dans `categories.fiabilite`. Nombre du 19/11 au 03/12/2026 : Nouvelle adresse 9, Adresse déjà occupée 9, Reprise 4, Passage au statut de titulaire 9, Avec successeur 2, Sans successeur 20.

**Arrivées dans une équipe (v4.13, étape K3, filtre prudent).** Un praticien qui rejoint une structure présente à l'extraction précédente est un événement `arrivee` (table `arrivee` dans chaque version : origine, rôle, mode, centre de santé, second lieu). C'est une catégorie à part, « Arrivée dans une équipe (à confirmer) » (priorité 3, fiabilité `a_verifier`), **masquée par défaut** sur la page Historique et **hors fichier client** tant que son filtre n'est pas validé. Filtre appliqué à la lecture (`historique._ARRIVEE_RETENUE`, une **hypothèse**) : les arrivées d'un praticien inscrit sans structure la veille (rattachement par l'ANS probable), venu d'une autre structure à la même adresse, d'origine inconnue, ou salarié d'un centre de santé vont en Administratif. Un décideur nouveau au RPPS reste « Nouveau praticien ». Nombre du 19/11 au 03/12/2026 : 480 arrivées, 107 retenues. Nombre du 19/11 au 03/12/2026 avant l'étape K2 : Installation 18, Reprise 4, Passage au statut de titulaire 9, Deuxième site 10, Déménagement 48, Nouveau praticien 10.

**Détail du fichier client (v4.13, étape K4).** Après `que_faire`, chaque structure porte son événement retenu : `sous_type`, `id_evenement`, `praticien_concerne` (nom seulement, jamais le numéro RPPS), `ancien_cabinet` et `telephone_ancien_cabinet` (le téléphone livré si l'ancien cabinet est encore au périmètre, sinon son téléphone RPPS à sa dernière présence), `contexte_exercice`, `fiabilite`, `valide_jusqu_au`. Un événement compte tant qu'il est valide (`categories.VALIDITE_JOURS`, une **hypothèse** : 180 jours pour une installation, une reprise ou un passage au statut de titulaire, 120 pour un deuxième site ou un nouveau praticien, 90 pour un déménagement) ; avec une période, tous les événements de la période comptent. Une feuille « Changements » donne une ligne par événement valide de la zone, par priorité puis date, avec les contacts de la structure ; « Cabinets » reste le périmètre complet. La spécification de segment passe en **v2** (filtres `evenements`, `sous_types`, `seulement_changements` ; une spécification v1 est montée à la lecture) ; le configurateur a une case « Seulement les cabinets avec un changement ». L'extrait gratuit montre d'abord les priorités 1 et 2 ; la zone active de la page Recrutement compte une fois une reprise liée à un départ (`id_evenement`).

### La vue « Mouvements » et l'export XLSX (`plans/plan-export-historique-labo.md`, 14/12/2026)

La page Historique a deux vues : **« Mouvements »** (par défaut), lisible par un labo, et **« Événements RPPS »**, les événements bruts, pour vérifier un cas. L'export contient les lignes de « Mouvements » (`mouvements.py` ; `historique.evenements()` ne change pas). Tout est calculé à la lecture :

- **Zone** : la commune du labo (code postal, puis commune) et un rayon ; Argentan et 40 km à la première visite, puis la dernière zone utilisée dans ce navigateur ; « France entière » l'enlève. Les distances sont à vol d'oiseau, entre centres de communes. Une ligne est gardée si l'ancienne **ou** la nouvelle adresse est dans la zone ; `distance_km` et `dans_zone` portent sur l'adresse actuelle. Si la commune et le code postal sont inconnus, la ligne est gardée avec « inconnue ».
- **Commune** laissée vide par le RPPS : le code postal n'a qu'une commune, sinon la même adresse, puis la même rue, ailleurs dans le RPPS, sinon la même adresse dans l'annuaire Ameli (`mouvements.COMMUNE_AMELI = False` coupe cette dernière étape ; sa réutilisation est une question posée à l'avocat). Plusieurs communes possibles : aucune n'est choisie, et la distance va au centre du code postal (« ≈ »). `commune_source` dit quelle règle a servi. Mesuré le 13/12/2026 sur 446 événements utiles : 161 vides, 17 restantes.
- **Noms et téléphones** : « Dr Prénom NOM » et le nom du cabinet remplacent les numéros RPPS et les identifiants de structure, jusque dans `detail` ; `telephone` est au format national ; `telephone_info` dit pourquoi il manque ; `ancien_cabinet`, `telephone_ancien_cabinet`.
- **Un praticien, un déplacement, une ligne** : les événements RPPS qui décrivent le même déplacement sont réunis (même praticien, à 3 extractions près). Un cabinet de deux titulaires qui déménage donne deux lignes ; une structure sans titulaire (centre de santé) en donne une seule. Un cabinet n'est déclaré disparu qu'après 3 extractions : la ligne existante est alors complétée (`complete_le`) et garde son `id_mouvement`. Les cartes par catégorie de la page comptent toujours les événements RPPS, pas les mouvements.
- **Départs** classés d'après la destination du titulaire : nouvelle adresse = **Déménagement** (ou **Hors zone** si elle est au-delà du rayon) ; adresse où il exerçait déjà = **Ferme ce cabinet, exerce ailleurs** ; salarié, plus d'activité ou lieu inconnu = **Sans successeur**, et `detail` dit lequel. Un déménagement de l'extérieur vers la zone est signalé comme un nouveau prospect.
- **Adresses** : la même adresse réécrite par l'ANS (« 4 B » → « 4 BIS ») est administrative, pas un déménagement. Même rue avec un écart de 2 numéros au plus, ou numéro ajouté : « adresse voisine : possible correction », à vérifier. La première règle (adresse réécrite) est appliquée à la lecture de tous les événements (`historique._ADRESSE_REECRITE`) : elle vaut aussi pour le fichier client et la zone active de Recrutement.
- **Administratif** : absent sauf demande (case à cocher, `administratif=true`), dans l'export aussi ; « Lisez-moi » l'indique.
- **Oppositions** (liste commune et base, par numéro RPPS, structure ou SIRET ; ancien et nouveau cabinet) : lignes signalées sur la page et dans la version interne, **retirées** de la version client. Une opposition par SIRET ne peut pas être reconnue quand le RPPS ne donne pas de SIRET : « Lisez-moi » de la version interne les compte.

**Action** : chaque ligne porte une phrase (`categories.ACTIONS`) avec le nom, l'adresse et le numéro, en deux branches quand le cabinet peut être un client du labo (« Si c'est votre client… Sinon… »).

**Le classeur** (`export_mouvements.py` ; bouton « Export XLSX », `GET /v1/evenements/export` ou `historique-export`) :

- **À faire** : la vue courte. Départs d'abord, puis nouveaux lieux, installations et reprises, équipe et arrivées ; sans les contacts mis à jour ni l'administratif. « votre client ? », « contacté le » et « résultat » sont à remplir par le labo.
- **Détail** : toutes les lignes et toutes les colonnes, pour vérifier. **Guide** : une ligne par sous-type, puis les trois fiabilités. **Lisez-moi** : zone, période, filtres, nombre de lignes, source, rappel sur la prospection, colonnes livrées.

Réglages (`ConfigExport`, les mêmes partout) : période (tout par défaut), feuilles « À faire » et « Guide », colonnes de chaque feuille. La page garde les derniers réglages dans le navigateur. Deux versions : **client** (par défaut), sans aucun numéro RPPS (décision D6, en attente de l'avocat) et sans les personnes opposées ; une colonne interne demandée est refusée (422). **Interne**, complète, à ne pas transmettre. `fiabilite` est toujours livrée, comme `id_mouvement`, dans une colonne masquée : chaque export est un nouveau fichier, aux colonnes de suivi vides, et cet identifiant permet de retrouver une ligne d'un fichier à l'autre.

API : `GET /v1/mouvements` et `GET /v1/evenements/export` prennent les mêmes filtres : ceux de `/v1/evenements`, plus `code_commune` (code INSEE), `rayon_km`, `administratif` ; `tri` accepte aussi `depart` (départs d'abord) ; l'export prend aussi `version`, `a_faire`, `guide`, `colonnes_a_faire`, `colonnes_detail` (liste dans `GET /v1/referentiels` → `export_mouvements`).

## Ce que veut dire un événement de l'historique

Le RPPS ne dit jamais *pourquoi* quelque chose a changé : un événement constate ce qui a changé entre deux extractions, et sa cause réelle reste à vérifier. Ce tableau documente les types techniques (« changement RPPS », Filtres avancés) ; la feuille « Guide » de l'export XLSX décrit plutôt les événements pour un labo (voir plus haut).

| Événement (libellé de l'export) | Ce que montre le RPPS | Causes possibles | À vérifier |
|---|---|---|---|
| `apparu` (Nouveau cabinet) | Une structure jamais vue dans l'archive (la première extraction archivée est le stock) où un décideur devient décideur libéral à une adresse où il ne l'était pas (v4.11). `detail` : première installation, collaborateur ou salarié devenu décideur, nouveau site d'un décideur déjà installé ailleurs | Ouverture d'un cabinet ou d'un centre de santé ; installation d'un jeune praticien ; collaborateur devenu titulaire ; second site ; déménagement dont l'ancien site reste ouvert ; reprise par un confrère qui n'y exerçait pas (l'ancienne structure est alors `disparu`) | Le RPPS n'a aucune date d'ouverture : la date est celle de notre première extraction qui la contient. Le RPPS enregistre une société 2 semaines à plusieurs mois après sa création à l'Insee (mesuré le 26/11/2026). Annuaire des entreprises : date du SIREN (pour un cabinet en nom propre, c'est la première installation du praticien, pas celle du cabinet) |
| `rattachee` (Rattachée) | Une structure jamais vue dans l'archive dont un décideur (`rpps`) était inscrit en libéral **sans structure** à l'extraction précédente ; cette ligne a disparu | L'ANS rattache à une structure un praticien qui exerçait déjà : structure ancienne (souvent une société créée il y a des années) ou fiche de structure créée pour un cabinet existant. Inverse de `detachee`. Environ 3 890 chirurgiens-dentistes libéraux sont sans structure | Pas un cabinet nouveau : livrée avec `statut` = existant et `apparu_le` = stock |
| `administratif` (Changement administratif) | Une structure jamais vue dans l'archive dont un décideur était déjà décideur d'une autre structure à la même adresse (`id_precedent`), qui peut rester inscrite | Cabinet individuel devenu société d'exercice (SELARL, SELAS), nouvelle société pour le même cabinet, nouvel identifiant RPPS. Rien ne change sur place | Pas un cabinet nouveau : `statut` = existant, `apparu_le` de `id_precedent`. Devient une `succession` si l'ancienne structure disparaît ensuite |
| `praticien_nouveau` (Nouveau praticien) | Un décideur dont le numéro RPPS n'était dans aucune ligne du RPPS auparavant (v4.11 : ni salarié, ni sans structure, ni hors périmètre) | Première inscription au RPPS (jeune diplômé installé directement), arrivée de l'étranger, retour après une radiation. Un salarié ou un collaborateur devenu décideur n'est pas « nouveau » : voir `apparu` | Signal fort mais rare (5 du 19 au 25/11/2026). L'archive ne remonte qu'à sa première extraction : un praticien inscrit avant n'est jamais « nouveau » |
| `demenage` (Déménagement) | Numéro, voie ou code postal modifiés ; ou la structure qui reprend (`succession`) est à une autre adresse (`detail` : adresse précédente) | Déménagement réel ; adresse corrigée ou complétée par le praticien ou l'Ordre ; groupe réorganisé sur un autre site | Comparer avec `detail` : une voie réécrite seule n'est pas un déménagement |
| `contact_modifie` (Contact modifié) | Le téléphone ou l'e-mail RPPS de la structure a changé (ajout, suppression ou nouvelle valeur) | Nouveau numéro ou nouvelle ligne ; secrétariat ou plateforme de rendez-vous ; erreur corrigée ; numéro retiré | Ne dit rien sur l'activité du cabinet |
| `succession` (Succession) | La structure reprend `id_precedent`, retirée peu avant ; elles partagent un praticien | Le plus souvent administratif, rien ne change sur place : nouvel identifiant RPPS, cabinet individuel devenu société d'exercice, groupe scindé en une structure par praticien, praticien rattaché à la structure d'un confrère à la même adresse, fusion. Une vente à un confrère qui n'y exerçait pas n'est **pas** une succession (pas de praticien commun) | `detail` : même adresse, autre adresse ou fusion. L'ancienne structure devient `remplacée` ; la nouvelle garde sa date d'apparition |
| `detachee` (Détachée) | Absente de 3 extractions consécutives, mais un décideur (`rpps`) reste inscrit en libéral avec une activité sans structure, apparue à sa place | L'ANS a retiré la structure alors que le praticien exerce toujours : mise à jour administrative en cours (changement de société, transfert, radiation de l'ancienne société). Cas réels : SELARL MAUD COTRET, SELARL DOCTEUR AMELIE REIBEL DOMERGUE, toujours sur l'annuaire santé Ameli | Ameli ou annuaire.sante.fr (numéro RPPS). Devient une `succession` si le praticien est rattaché plus tard à une nouvelle structure, un `disparu` si l'activité sans structure prend fin sans rattachement. Livrée avec l'adresse de sa dernière présence |
| `disparu` (Disparu) | Absente de 3 extractions consécutives, sans structure qui la reprenne ni décideur resté sans structure (ou à la fin d'un détachement) | Fermeture ; départ à la retraite ; décès ; cessation ou suspension d'activité ; départ à l'étranger ; passage au salariat (centre de santé, hôpital) ; cabinet vendu à un confrère qui n'y exerçait pas (le repreneur apparaît en `apparu`, souvent à la même adresse) ; regroupement dans une structure sans praticien commun ; retard ou erreur de l'ANS | Le RPPS ne dit pas laquelle, mais `detail` dit ce que deviennent ses décideurs à cette extraction : « toujours libéral » ailleurs (un de leurs sites fermé, ou changement de lieu), « désormais salarié seulement » (passage au salariat), « plus aucune activité » (retraite, décès, radiation, départ). Un `apparu` à la même adresse au même moment fait penser à une reprise. Ameli peut garder l'ancienne adresse quelque temps. Non livrée dans les fichiers |
| `reapparu` (Réapparu) | De nouveau présente après avoir été déclarée disparue (`detail` : nombre d'extractions d'absence) | Retrait temporaire ou erreur de publication de l'ANS ; correction après signalement ; reprise après une interruption (congé, maladie, suspension) | Un retour n'est jamais compté comme un nouveau cabinet : un `disparu` récent peut donc encore s'annuler |

## Sauvegarde et restauration

Seul `data/` est sauvegardé (le code est dans Git). `deploy/sauvegarde-simple.sh` met `data/` dans une archive `dentiste-data-AAAA-MM-JJ.tar.gz` et l'envoie sur **Google Drive** par **rclone** (remote `gdrive`, dossier `sauvegardes/dentiste-simple/`) ; rclone vérifie la somme MD5 après l'envoi. Un seul fichier, donc peu de requêtes : le quota par minute de Google ne gêne plus. L'archive laisse de côté `data/cache/` (reconstruit à la demande) et les fichiers vivants `app.sqlite*` : la base est copiée par l'API de sauvegarde de SQLite (cohérente pendant que l'API et le worker écrivent) et rangée sous `data/app.sqlite` dans l'archive. Les 2 dernières archives restent sur Drive (chacune contient tout `data/`) (`GARDER_DRIVE`) et la dernière dans `~/sauvegardes/dentiste-simple/` (`GARDER_LOCAL`). L'archive **n'est pas chiffrée** : elle contient des données de praticiens, de prospects et de clients, le compte Google doit donc rester privé.

```bash
sudo apt install rclone
rclone config                       # nouveau remote « gdrive », type drive, portée drive.file (rclone ne voit que ses fichiers)
deploy/sauvegarde-simple.sh         # une sauvegarde tout de suite
deploy/sauvegarde-simple.sh liste   # archives présentes sur Drive
cp deploy/prospection-sauvegarde.* ~/.config/systemd/user/ && systemctl --user daemon-reload
systemctl --user enable --now prospection-sauvegarde.timer      # chaque jour à 22 h 30, rattrapée si la machine était éteinte
journalctl --user -u prospection-sauvegarde -n 50
```

Restaurer sur une autre machine : `git clone`, puis dans le dossier du projet télécharger l'archive (page Drive, ou `rclone copy gdrive:sauvegardes/dentiste-simple/dentiste-data-AAAA-MM-JJ.tar.gz .`), `tar -xzf dentiste-data-AAAA-MM-JJ.tar.gz` (recrée `data/`, base comprise), `uv sync`, `docker compose up -d --build`.

Jusqu'au 10/12/2026 la sauvegarde passait par restic (`deploy/sauvegarde.sh`, `deploy/restaurer.sh`, dépôts `~/sauvegardes/dentiste-restic` et `gdrive:sauvegardes/dentiste-restic`, mot de passe `~/.config/prospection/restic-password`) ; les scripts restent pour lire ces dépôts.

## Vérifications

```bash
uv run pytest                               # tests du backend
cd frontend && corepack pnpm typecheck      # types de l'interface
cd frontend && corepack pnpm test:e2e       # parcours Playwright (2)
```

Les parcours Playwright (prospect → messages → client → configurateur → commande → devis → payée → production → livraison ; Recrutement : rayon, préréglage, fiche, zone active, recrutement groupé et unitaire, signal, retour depuis Prospects, labo opposé jamais affiché) tournent contre leur propre API sur le port 8001 et une base neuve dans `frontend/.e2e-data` ; la vraie `data/app.sqlite` n'est jamais touchée. Ils utilisent le Google Chrome installé (`PW_CHANNEL` pour en changer). Le parcours Recrutement importe des labos fictifs (`frontend/e2e/labos_essai.py`, sans réseau) et lit l'historique réel par un lien. L'interface ne contient aucune règle métier : après un changement de l'API, lancer `uv run prospection openapi` puis `corepack pnpm types` dans `frontend/`.

## Le fichier

**Unité.** Une ligne = une structure RPPS : cabinet individuel, cabinet de groupe, société d'exercice ou centre de santé. Hôpitaux, universités et autres secteurs sont hors périmètre. `groupe_id` regroupe les structures d'un même **site physique** : même SIRET, ou même adresse normalisée avec un numéro de rue. Les prix et les comptages se font en **sites distincts**.

**Contacts.** Ils sont fournis quand ils existent, chacun avec sa source, et ne sont jamais devinés. Une cellule vide signifie qu'aucune valeur n'a été trouvée dans les sources officielles. Les valeurs sont choisies dans cet ordre :

1. la valeur RPPS de la structure elle-même ;
2. une valeur **propagée** depuis une autre structure du même site, seulement si les deux structures partagent un praticien ou un SIRET et que le site n'a qu'une valeur ;
3. FINESS (centres de santé) : le JSON quotidien **FINESS – Structures** de l'ANS (archivé chaque semaine, établissements ouverts seulement), ou l'extraction géolocalisée s'il n'est pas archivé ;
4. l'API Recherche d'entreprises (SIRET seulement) ;
5. l'**annuaire santé Ameli** de la CNAM (téléphone seulement ; données ouvertes, Licence Ouverte 2.0, hebdomadaire) ;
6. une **vérification manuelle** consignée dans `data/contacts-manuels.csv` (confiance B, voir plus bas).

Les téléphones sont normalisés en E.164. Les téléphones invalides, les courriels mal formés, les adresses MSSanté et les domaines sans enregistrement MX ne sont pas livrés. Les colonnes `*_rpps` gardent intactes les valeurs RPPS d'origine.

**Organisme gestionnaire des centres.** Pour les centres de santé, `gestionnaire` et `telephone_gestionnaire` donnent l'entité juridique qui gère le centre (FINESS – Structures) et son **standard**. Ce n'est pas la ligne du centre : il ne remplit jamais `telephone` et n'est pas compté dans la couverture du téléphone.

**Corrections manuelles (`data/contacts-manuels.csv`).** Un fichier séparé par `;`, tenu à la main, créé vide (en-tête seulement) s'il manque et jamais écrasé. Chaque ligne est un fait vérifié par quelqu'un :
- colonnes : `id_structure` (ou `finess` pour toutes les structures d'un centre), `champ` (`telephone`/`email`), `valeur`, `action` (`ajouter`/`invalider`), `motif`, `source_url`, `reference_autorisation`, `date_verification`, `auteur`, `commentaire` ;
- `motif` parmi : `site de l'organisme gestionnaire` (`source_url` obligatoire), `fichier de l'organisme gestionnaire (autorisation écrite)` (`reference_autorisation` obligatoire), `annuaire santé Ameli (rapprochement vérifié à la main)` (numéro Ameli écarté par le rapprochement automatique, confirmé à la main), `retour client`, `appel du client` ;
- les URL de Google, Pages Jaunes, Doctolib, l'annuaire de l'Ordre, Facebook ou LinkedIn sont refusées, comme les téléphones invalides, les dates futures et les vérifications de plus de 6 mois (hypothèse) ;
- une valeur ajoutée a la confiance B et la priorité la plus basse : une valeur officielle passe toujours avant, et un désaccord est noté (`manuel_conflits`) ; `invalider` arrête de livrer une valeur fausse sans toucher aux colonnes `*_rpps` ; les lignes refusées vont dans `manuel_rejets` avec leur motif.

`uv run prospection a-completer --depts 21 [--centres]` liste les sites encore sans téléphone dans `data/out/a-completer/<date>/`, centres regroupés par gestionnaire, avec les colonnes à recopier dans le fichier après vérification. `--national` produit la liste pour toute la France (environ 18 s, caches seulement). Chaque ligne a une priorité (1 : un numéro Ameli existe mais le rapprochement automatique l'a écarté, voir `ameli_candidats` ; une `proposition` choisie par une règle (`regle_proposition`) est pré-remplie dans `valeur` et n'est importée que si vous mettez `oui` dans `confirme`, une valeur que vous modifiez vous-même est importée telle quelle ; 2 : centre au gestionnaire connu ; 3 : autre centre ; 4 : cabinet sans numéro publié, retour client seulement), un texte `aide_verification` et des liens officiels (Annuaire des entreprises, FINESS). Remplir `valeur`, `motif`, `source_url` ou `reference_autorisation`, `date_verification` et `auteur` dans la liste, puis `uv run prospection a-completer --importer <liste.xlsx>` ajoute les lignes remplies à `data/contacts-manuels.csv` après les mêmes contrôles (les refus sont listés avec leur motif ; rien n'est ajouté deux fois). La lecture des sites des gestionnaires et l'usage de leurs fichiers sont des points pour l'avocat.

**Recherche de téléphone dans Ameli.** Le fichier Ameli n'a pas de numéro RPPS. Pour une structure sans téléphone RPPS, un praticien est retrouvé par nom + prénom + code postal, et la ligne Ameli n'est gardée que si son adresse correspond à celle de la structure (même règle que pour le SIRET). Une structure qui reçoit plusieurs numéros différents n'en reçoit aucun, sauf si un seul est un fixe et les autres des mobiles : le fixe est gardé. Quand l'adresse RPPS est vide, le numéro Ameli unique du praticien au même code postal est gardé, sauf s'il est à l'adresse d'une autre de ses structures RPPS. Les deux règles sont nommées dans la source livrée (v4.7). Les centres de santé sont rapprochés par leur numéro FINESS. Le motif de chaque tentative est dans la table `ameli_essais` et dans `plans/phaseA-mesures.md`. Un numéro accepté est aussi propagé dans le même lien strict quand c'est le seul numéro du site. Mesuré le 23/11/2026 : là où le RPPS a déjà un téléphone, le rapprochement Ameli donne le même numéro dans 88 % des cas. Ameli peut fournir des numéros de mobile ; la réutilisation de ces données est un point pour l'avocat.

**Recherche de SIRET.** Un SIRET n'est accepté que si toutes ces conditions sont réunies :
- un seul établissement actif au code postal RPPS ;
- son adresse correspond (même numéro, nom de voie proche ; le seuil est une hypothèse) ;
- l'entreprise ne s'est **pas** opposée à la réutilisation commerciale de ses données Sirene (RGPD art. 21 §2).

**Statut et dates.**
- `statut` est relatif à l'extraction archivée précédente : `nouveau`, `déménagé` ou `existant`. Depuis le dossier v4.11, `nouveau` désigne un cabinet nouveau seulement : une structure déjà présente dans l'extraction précédente où arrive un décideur reste `existant`, de même qu'une structure que l'historique dit `rattachee` (`apparu_le` = stock) ou `administratif` (`apparu_le` de la structure d'origine) (`perimetre.prepare`, `historique.requalifiees`). Une structure qui en reprend une de l'extraction précédente (même règle de succession que l'historique) est `existant` à la même adresse, `déménagé` ailleurs, jamais `nouveau` ; dans `diff`, l'ancienne est `remplacé`, pas `disparu`. Les disparitions sont suivies dans l'historique (après 3 absences consécutives) ; elles ne sont pas livrées dans le fichier. Les structures détachées sont livrées, telles qu'à leur dernière présence (adresse, valeurs `*_rpps`), avec `statut` = `détachée` et `derniere_presence_rpps` = la date de cette extraction (reprise dans `source_et_date` et dans la source des contacts RPPS) ; elles viennent de la version d'historique publiée pour la même extraction (`perimetre.ajouter_detachees`), aucune sinon (avertissement dans le journal). Une structure qui reprend une structure détachée (vue par l'historique, `diff.compare(hist_succ=…)`) est `existant` à la même adresse.
- `apparu_le` est la première extraction archivée qui contient la structure, ou la structure qu'elle reprend à la même adresse (de proche en proche ; les successions viennent de l'historique publié et du différentiel courant) ; `stock` signifie qu'elle était présente au début de l'archive. Une reprise à une autre adresse est un déménagement : le nouveau site garde sa propre date.

**Opposition.** Elle s'applique à chaque aperçu et à chaque export. Deux listes sont combinées : les oppositions de la base (page Oppositions, `/v1/oppositions`) et `data/opposition.csv`, séparé par `;`, avec les colonnes `rpps`, `id_structure` et `siret` (une colonne remplie par ligne suffit). Un praticien opposé retire toutes les structures où il exerce.

```
rpps;id_structure;siret
10101234567;;
;R10100000785250;
```

Le **BODACC** est archivé et mesuré dans `mesure` (plan v4, A3 bis) mais **jamais livré** au lancement.

## Ancien code (v2)

`pack`, `phase1` et `devis` (le devis v2) mettent en œuvre l'offre v2 : le pack de lancement par labo P1–P5 avec courriers par cabinet, la notation BODACC (`WEIGHTS` dans `src/prospection/score.py`) et le script d'appel. Le test des données v2 est dans `plans/phase1-results.md`. Avec la v4.1 :

- le pack est remplacé par le fichier configurable ;
- le score est reporté ;
- le BODACC est seulement mesuré ;
- les courriers deviennent les 3 modèles C1 ;
- le script d'appel est reporté.

Ce code est gardé jusqu'à ce que le flux v4.1 ait servi à une vente, puis retiré (plan v5, L5). Ne pas l'étendre.
