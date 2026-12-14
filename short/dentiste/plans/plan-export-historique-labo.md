# Plan — export « Historique » lisible par un labo (M1 à M7)

Rédigé le 13/12/2026, décisions de l'auteur ajoutées le 14/12/2026 (section 4). Source : `docs/simulation-labo/personas/amelioration-v1.md`, appelée ci-dessous **la spec**. Code de référence : `historique.py` (`construire`, `evenements`, `exporter`), `categories.py`, `geo.py`, `api/app.py`, `frontend/app/pages/historique.vue`. Mesures : version d'historique du 13/12/2026 (22 extractions, du 19/11 au 13/12/2026), France entière. Comptages seulement, aucun nom de praticien.

La spec vient d'une **simulation** (persona de gérant), pas d'un vrai labo : ses points 5 (« à confirmer avec de vrais utilisateurs ») restent ouverts. Le plan reste dans le cadre du plan v5 : local seulement.

## 1. En bref

- **Presque tout se fait en adaptant l'existant.** Distances, normalisation des téléphones, ancien cabinet, filtre « administratif », liste d'opposition et sous-types existent déjà. Ils ne sont simplement pas branchés sur cet export.
- **Une vraie nouveauté : le « mouvement »** (un praticien, un déplacement, une ligne). Il regroupe plusieurs événements RPPS. Il est calculé dans un nouveau module, `mouvements.py`, **sans modifier `evenements()`** : la page Recrutement, le fichier client et les mesures K0 en dépendent.
- **La spec est à corriger sur 6 points** (section 3) : appliquée à la lettre, elle annoncerait de faux départs ou ferait entrer des lignes de toute la France dans la zone.
- **4 décisions prises le 14/12/2026** (section 4) : export configurable, tout envoyé par défaut pendant le test ; une version interne complète et une version client dont on choisit les colonnes ; départs en tête ; une ligne par titulaire. Plus rien ne bloque.
- Estimation : **9 à 14 jours** (hypothèse ; 1 à 1,5 jour de plus pour l'export configurable), livrables en deux temps. H1 + H2 donnent déjà un export lisible et limité à la zone.

## 2. Ce qui existe, ce qui manque

| Spec | Existant | À faire |
| --- | --- | --- |
| M1 zone | `geo.communes()`, `haversine_km`, `GET /v1/zones/communes` (communes d'un code postal), curseur de rayon sur Recrutement | Paramètre zone de l'export ; placement de l'ancienne **et** de la nouvelle adresse |
| M1 commune remplie | Vide sur **161 des 446** événements utiles (hors administratif). `perimetre.py` la reconstitue seulement si le code postal n'a qu'une commune, et pas pour l'historique | Résolution en plusieurs étapes (H1) |
| M2 classement, fusion | `avec_successeur` / `sans_successeur`, `lien_evenement`, devenir des praticiens déjà calculé, mais **sous forme de texte** dans `detail` | Devenir en colonnes, sous-type `hors_zone`, fusion (H3) |
| M2 `ancien_cabinet` | Colonne du fichier client (`fichier._anciens_cabinets`), pas de l'export | La reprendre, avec la commune |
| M3 noms | `praticien_concerne` (« PRÉNOM NOM » en majuscules) | Séparer prénom et nom : possible pour **300 praticiens cités sur 300**, par rapprochement avec `praticiens_liste`, sans relire le brut |
| M4 téléphones | `enrich/phones.normalise` corrige déjà « +33 0… » | L'appeler dans l'export, format national, `telephone_info` |
| M5 « À faire » | Rien ; la feuille « Changements » du fichier client est proche | Nouvel onglet (H5) |
| M6 fiabilité | Deux valeurs, `certaine` / `deduite`, absentes de l'export | Trois valeurs, une seule échelle partout (H4) |
| M7 Lisez-moi | Une feuille de 14 lignes ; affiche l'identifiant technique de version | La réécrire (H5) |
| « Administratif » | Masqué par défaut **sur la page** ; l'API sans filtre renvoie tout, et l'export de la spec avait été fait avec la case cochée | Option explicite, désactivée par défaut côté serveur |
| **Liste d'opposition** | **Jamais appliquée à l'historique** (elle l'est au fichier client) | L'appliquer : oubli de la spec, **obligatoire avant tout envoi à un labo** |

## 3. Où la spec doit être corrigée

1. **« Dr X part s'installer à… » serait souvent faux.** Sur les 41 structures disparues (67 praticiens), 28 praticiens restent libéraux, dont **19 exerçaient déjà à leur autre adresse** : ils ferment un site, ils ne s'installent nulle part. Seuls 9 ont une nouvelle adresse. Ligne à ajouter au tableau M2 : « Dr X ferme ce cabinet, continue à [adresse, commune] ».
2. **Un cas manque dans le tableau M2** : 13 praticiens sur 67 restent inscrits **sans structure**. Ni salariés, ni inactifs. Texte : « Dr X : lieu d'exercice non indiqué par le RPPS », fiabilité « à vérifier ».
3. **Structures sans décideur.** 8 des 41 disparues n'en ont pas, et totalisent 34 praticiens. Une ligne par praticien noierait l'export : on garde **une ligne pour la structure**, sauf pour un praticien qui a un autre mouvement à fusionner (cas de l'arrivée à Argentan).
4. **Commune introuvable.** Garder la ligne avec « inconnue » ferait entrer dans chaque export toutes les lignes sans commune **de France**. Règle retenue : à défaut de commune, placer au centre du code postal et l'indiquer (`distance_km` remplie, fiabilité « à vérifier ») ; « inconnue » seulement si le code postal est lui aussi inconnu.
5. **Cas de test de l'arrivée à Argentan.** Elle n'est pas « titulaire » à La Ferté-Macé : elle y exerce dans la société d'une consœur. Écrire « exerce aussi à La Ferté-Macé », pas « garde son cabinet ». Son classement ne dépend pas non plus de la distance de La Ferté-Macé (30,9 km, dans la zone) : elle a quitté le 30 boulevard du Général-de-Gaulle pour le 21 rue de Champagne, c'est un **déménagement dans la zone**. Le code actuel lui donne une mauvaise origine (il prend le plus petit identifiant, pas la structure quittée) : à corriger, 2 arrivées concernées sur 167.
6. **« En déménagement » pour une installation ou une reprise** serait faux. Proposition : « en déménagement » pour un déménagement, « nouveau cabinet, numéro pas encore connu » pour une installation ou un deuxième site, « non renseigné » sinon.

Précision de lecture : « une ligne par praticien » s'applique aux décideurs. Un « Contact mis à jour » concerne une structure et reste une ligne par structure, dans « Détail » seulement.

## 4. Décisions de l'auteur (14/12/2026)

| N° | Question | Décision | Conséquence |
| --- | --- | --- | --- |
| **D1** | Suivi « contacté le / résultat » : le labo perd ses notes à chaque export | **Export configurable ; par défaut, tout est envoyé** pendant le test | Réglage « Période » : tout (défaut), ou seulement depuis une date. Tant que tout est renvoyé, un nouveau fichier arrive avec des colonnes de suivi **vides** : « Lisez-moi » le dit, et la colonne masquée `id_mouvement`, toujours présente, permet de retrouver ses lignes d'un fichier à l'autre |
| **D2** | Numéro RPPS et colonnes techniques | **Une version interne complète, une version client adaptable** où l'on choisit aussi les colonnes | `version` = `interne` ou `client`. Le numéro RPPS reste **hors de la liste proposée** en version client : la décision D6 de la v4.13 attend toujours l'avocat. Une constante à changer s'il donne son accord |
| **D3** | Départs en tête d'un fichier de labo | **Oui** | Mention « d'après le RPPS » sur ces lignes. Cet export seulement : le fichier client ne change pas. Question à ajouter pour l'avocat : transmettre à un tiers qu'un praticien nommé « n'exerce plus » |
| **D4** | Plusieurs titulaires qui déménagent ensemble | **Une ligne par titulaire** | Lignes voisines dans « À faire ». Cas limité : 9 déménagements sur 79 |

## 5. Conception

```
historique.construire  →  tables existantes + 2 nouvelles (dépendent du RPPS seulement)
        │                    lieu_avant, devenir_praticien
        ▼
historique.evenements()   inchangée (Recrutement, fichier client, mesures K0)
        ▼
mouvements.py (nouveau)   fusion par praticien → zone → classement → fiabilité → textes
        ▼
export XLSX, GET /v1/mouvements, commande « historique-export »
```

- **Tout ce qui dépend du labo** (zone, distance, hors zone, action) est calculé à la lecture : changer de commune ne demande aucune reconstruction. Le volume (≈ 1 300 événements en France) le permet en Python.
- `hors_zone` n'existe que si une zone est donnée. Sans zone, le mouvement reste un « Déménagement ».
- **Configuration de l'export** (D1, D2) : un modèle `ConfigExport` (pydantic, `extra=forbid`), seule source pour l'API, la page et la commande. Même principe que le choix de colonnes du configurateur (`segment.colonnes_livrees`).

  | Réglage | Défaut | Choix |
  | --- | --- | --- |
  | `version` | `client` | `interne` : toutes les colonnes, numéros RPPS compris |
  | `code_commune`, `rayon_km` | Argentan, 40 km (page et commande) | toute commune ; France si la zone est vide |
  | `du`, `au` | vides : tout | nouveautés depuis une date |
  | `evenements`, `sous_types`, `departements` | tous | filtres actuels |
  | `administratif` | non | oui |
  | `onglets` | les quatre | « À faire » et « Guide » facultatifs ; « Détail » et « Lisez-moi » toujours présents |
  | `colonnes_a_faire`, `colonnes_detail` | celles de la spec | liste à cocher, ordre fixe ; `version=client` seulement |

  Toujours présentes, même décochées : `fiabilite` (principe de la spec : une incertitude est toujours signalée) et `id_mouvement`, masquée. « Lisez-moi » et « Guide » ne décrivent que les colonnes livrées. Une colonne interne demandée en version client est **refusée** (422), jamais retirée en silence.
- Les deux tables s'ajoutent à `TABLES` et à `_VIDES`, comme en K2 : les versions déjà publiées se lisent encore. Une reconstruction unique est nécessaire après la mise en place.

### La page Historique et l'export

Même calcul, mêmes lignes, mêmes textes (accord de l'auteur le 14/12/2026). La page avance **avec chaque lot**, pas seulement à la fin. Deux vues : **« Mouvements »**, la vue lisible, et **« Événements RPPS »**, la vue technique actuelle, pour vérifier un cas.

| Fonctionnalité | Page Historique | Export | Lot |
| --- | --- | --- | --- |
| Zone (commune, rayon), distance | oui | oui | 1 |
| Noms, communes, téléphones, ancien cabinet | oui | oui | 1 |
| Administratif masqué par défaut | oui | oui | 1 |
| Liste d'opposition | lignes visibles, avec la mention « opposition » | version `client` : lignes retirées ; version `interne` : mention | 1 |
| Une ligne par praticien et par mouvement, nouveaux classements | oui | oui | 2 |
| Fiabilité à trois valeurs | oui | oui | 2 |
| Action propre à chaque ligne | oui | oui | 3 |
| Départs en tête | tri en option, la date reste le défaut | oui, dans « À faire » | 3 |
| Choix des colonnes et des onglets | non (fenêtre d'export) | oui | 3 |
| « Votre client ? », « contacté le », « résultat » | non : ces notes appartiennent au labo | oui | 3 |

## 6. Étapes

### H1 — Lignes lisibles : commune, noms, téléphones (M3, M4) — 1,5 à 2 jours

1. **Commune** : `geo.resoudre_commune`, dans cet ordre, avec la méthode gardée pour « Détail ». Mesure sur les 161 vides :

   | Étape | Résolues | Restent |
   | --- | --- | --- |
   | Code postal d'une seule commune | 76 | 85 |
   | Même adresse, autre structure du RPPS | 21 | 64 |
   | Même rue et même code postal dans le RPPS | 16 | 48 |
   | Même adresse dans l'annuaire Ameli | 26 | 22 |

   Les 22 dernières : centre du code postal. Les communes d'un même code postal vont jusqu'à 36 km d'écart, d'où la fiabilité « à vérifier ». L'étape Ameli partage la question d'avocat déjà ouverte sur ce fichier : elle doit pouvoir se désactiver seule. Argentan (61200) compte 12 communes : le 21 rue de Champagne est résolu par la rue, le 30 boulevard du Général-de-Gaulle reste « 61200 ».
2. **Noms** : `nom_praticien()` → « Dr Prénom NOM » ; repli sur le nom brut, puis « numéro (nom non trouvé) » en `interne` et « praticien (nom non trouvé) » en version `client`. Aucun identifiant R10… dans `detail` : raison sociale, adresse, commune.
3. **Téléphones** : `telephone` au format national, `telephone_info` (section 3, point 6), `telephone_ancien_cabinet`. Cellules en texte, pour qu'Excel garde le zéro.
4. Colonnes techniques en fin de tableau : `id_structure`, `id_precedent`, `code_changement_rpps`, et `rpps`, en version `interne` ; les trois premières peuvent être cochées en version `client`.

Limite à connaître : 311 des 446 événements utiles n'ont **aucun téléphone dans le RPPS**. Les numéros Ameli du fichier client combleraient une partie du manque, mais leur revente attend l'avocat : hors de ce plan.

### H2 — Zone du labo et opposition (M1) — 1 à 1,5 jour

1. `Zone(code_commune, rayon_km)` ; `distance_km` (entier) et `dans_zone` portent sur l'adresse actuelle. Une ligne est gardée si l'ancienne **ou** la nouvelle adresse est dans la zone.
2. Argentan et 40 km pré-remplis dans l'interface et la commande. L'API sans zone continue de couvrir la France (usage interne). Le département devient un filtre secondaire.
3. `afficher_administratif`, faux par défaut **côté serveur**.
4. **Opposition** : liste commune et liste de la base (`cache.oppositions`), appliquées au praticien, à la structure et au SIRET, de l'ancien comme du nouveau cabinet. Version `client` : lignes retirées, leur nombre figure dans « Lisez-moi ». Version `interne` et page : lignes gardées, avec la mention « opposition ».
5. Page : vue « Mouvements » (`GET /v1/mouvements`), code postal → commune, rayon, « Afficher l'administratif », choix de la version à l'export.

### H3 — Mouvements : classement et fusion (M2) — 2,5 à 4 jours, la partie risquée

1. `construire` : `lieu_avant` (ancienne structure d'un événement : raison sociale, adresse, commune, téléphone à la dernière présence) et `devenir_praticien` (par praticien : situation, structures, et si chacune était **déjà là avant**). Aujourd'hui, 46 déménagements sur 79 n'ont l'ancienne adresse que dans un texte en minuscules.
2. Origine d'une arrivée : la structure **quittée** d'abord.
3. Fusion : même praticien, et fenêtre de `lien_evenement` (3 extractions avant, 4 après la dernière présence). Ordre de priorité du mouvement gardé : déménagement, reprise ou installation, arrivée, départ. Une « Succession » ou un « Administratif » lié complète `detail` sans créer de ligne.
4. Classement des départs :

   | Devenir du décideur | Classement |
   | --- | --- |
   | Un successeur à la même adresse (même `id_evenement`) | Départ – avec successeur |
   | Libéral, adresse **nouvelle**, dans la zone | Nouveau lieu – Déménagement |
   | Libéral, adresse **nouvelle**, hors zone | Départ – hors zone |
   | Libéral, adresse **déjà connue** | Départ – ferme ce site, continue ailleurs |
   | Salarié seulement, plus d'activité, ou sans structure | Départ – sans successeur, texte selon le cas |

   Si le praticien part et a aussi un successeur, sa ligne dit les deux. Un déménagement de l'extérieur vers la zone est un **nouveau prospect** : action prospect, pas « suivre votre client ».
5. Adresse voisine (même rue, même code postal, écart de 2 numéros au plus) : 5 déménagements sur 79. `mention` et fiabilité « à vérifier », comme dans la spec.
6. `id_mouvement` = empreinte du praticien, de la structure quittée et de la dernière présence (à défaut : structure d'arrivée et jour). Un départ n'est confirmé qu'après 3 extractions : un mouvement déjà envoyé peut donc être **complété** ensuite, en gardant son identifiant.
7. `nb_evenements_lieu` compte les mouvements.

### H4 — Fiabilité à trois valeurs (M6) — 0,5 à 1 jour

Remplacer `certaine` / `deduite` partout (catégories, API, page, fichier client, tests) plutôt que de faire vivre deux échelles.

| Valeur | Cas |
| --- | --- |
| **sûr** | Nouvelle adresse d'un nouveau titulaire, deuxième site, nouveau praticien, départ vers un exercice libéral ou salarié connu, contact |
| **probable** | Déménagement nettement différent, reprise, passage titulaire, adresse déjà occupée, collaborateur qui s'installe, départ avec successeur, « n'exerce plus » |
| **à vérifier** | Arrivée dans une équipe, adresse voisine, commune non résolue, sans structure |

Deux écarts à la spec : « n'exerce plus » est « probable », car la v4.13 demande une seconde source pour une cessation ; et le Guide précise que « sûr » veut dire **lu tel quel dans le RPPS**, pas vérifié sur place.

### H5 — Configuration et onglets « À faire », « Détail », « Guide », « Lisez-moi » (M5, M7, 2 bis) — 2,5 à 3 jours

`ConfigExport` d'abord (section 5), puis les onglets :

1. **À faire** : les 10 colonnes de la spec, plus `id_mouvement` masquée. Tri : départs, déménagements, installations et reprises, puis équipe et arrivées ; dans chaque groupe, le plus récent d'abord. Listes déroulantes pour `votre client ?` et `résultat`. Sans les contacts mis à jour ni l'administratif.
2. **Action** : une phrase par sous-type dans `categories.py` (une seule source de textes), avec nom, adresse et commune. Deux branches pour les départs et les déménagements. Sans téléphone : « Passer au… ». Sans nom : raison sociale.
3. **Détail** : ex-« Événements ».
4. **Guide** : fusion avec « Signification », une ligne par sous-type, les trois fiabilités. Retirer « v4.13, K3 », « K0.3 partielle », « décideur » et « ANS » des textes visibles. Attention : `guide()` sert aussi au fichier client.
5. **Lisez-moi** : zone, période, filtres réels, nombre de lignes, date d'export en clair ; puis la phrase sur le RPPS et sa dernière extraction, le rappel sur la prospection (**à faire valider par un avocat**) ; les colonnes en bas. La version `client` n'affiche plus « usage interne ».

### H6 — Interface, API, commande, documentation — 1,5 à 2,5 jours

1. API : `GET /v1/evenements/export` prend tous les réglages de `ConfigExport` ; colonnes proposées par version dans `GET /v1/referentiels`. Puis `prospection openapi` et `pnpm types`.
2. Page Historique : la zone et la vue « Mouvements » existent depuis le lot 1 ; s'ajoutent l'action et le tri « départs d'abord ». Le bouton « Export XLSX » ouvre une fenêtre : version, période, onglets, colonnes à cocher, « Rétablir les réglages par défaut ». Derniers réglages gardés dans le navigateur ; des réglages enregistrés par client attendront un vrai besoin.
3. Commande `prospection historique-export --commune 61006 --rayon 40 [--du …] [--version interne] [--colonnes-detail a,b,c]`.
4. `README.md` et `README.fr.md` (et leurs HTML), `CLAUDE.md`, `projet.md` → v4.14, question ajoutée pour l'avocat.

## 7. Tests

Tests automatiques sur des praticiens **fictifs**, dans un nouveau `tests/test_mouvements.py` : deux cabinets regroupés à une adresse (la forme du cas d'Argentan), départ vers un site déjà connu, sans structure, hors zone, arrivée dans la zone depuis l'extérieur, structure sans décideur, commune ambiguë, opposition sur l'ancien cabinet, version publiée sans les nouvelles tables, identifiant stable quand le départ est confirmé plus tard. Export par défaut : toute la période. Colonnes choisies : seules livrées, dans l'ordre, `fiabilite` et `id_mouvement` conservées ; colonne interne refusée en version `client`. Aucun numéro RPPS dans aucune cellule de la version `client`, quelles que soient les colonnes choisies.

Recette sur données réelles, Argentan, 40 km, sans administratif :

- **5 lignes au lieu de 9**, toutes « Déménagement » : les deux titulaires du 30 boulevard, les deux praticiens du 23 rue de Champagne, et l'arrivée fusionnée avec la disparition de son ancien cabinet ;
- `telephone_ancien_cabinet` = « 02 33 67 00 02 » pour les titulaires du 30 boulevard ;
- « adresse voisine » et « à vérifier » pour les deux lignes du 23 au 21 ;
- aucune ligne « Départ » pour l'ancien cabinet du 30 boulevard ;
- les autres cas de la section 4 de la spec, corrigés par la section 3 de ce plan.

Avant l'envoi à un vrai labo : relire à la main les départs et les mouvements fusionnés de toute la France (41 départs, 8 praticiens ayant plusieurs lignes utiles). Le volume rend un contrôle complet possible.

## 8. Ordre et points ouverts

**État au 14/12/2026 : lot 1 fait** (`mouvements.py`, `GET /v1/mouvements`, vue « Mouvements », exports client et interne). Écarts avec le texte ci-dessus : 17 communes restent inconnues (22 prévues) ; l'ancienne adresse d'un déménagement sur place est lue dans l'extraction de la veille, sans nouvelle table ; quand le code postal et la commune du RPPS sont de départements différents, le code postal l'emporte. Reste pour le lot 2 : l'arrivée à Argentan garde La Ferté-Macé comme origine, et Argentan compte encore 6 lignes (5 attendues).

**Lot 2 fait le 14/12/2026** (H3, H4). Résultat sur 22 extractions : 430 mouvements utiles en France ; Argentan à 40 km donne les 5 déménagements attendus. Écarts avec le texte ci-dessus :

- pas de tables `lieu_avant` ni `devenir_praticien` : le devenir est lu dans les extractions archivées, à la lecture ;
- `id_mouvement` part du praticien et du **premier événement publié** du mouvement, pas de la structure quittée : c'est ce qui le garde stable quand le départ est confirmé ensuite ;
- une adresse réécrite (« 118 B » → « 118 BIS », espace en double) passe en administratif : 27 lignes de moins. Décision de l'auteur (14/12/2026) : même règle pour le fichier client et la zone active de Recrutement ; elle est donc appliquée à la lecture des événements (« Nouveau lieu » : 94 → 70 événements en France) ;
- un numéro ajouté à la même rue compte aussi comme « adresse voisine » ;
- les cartes de la page comptent toujours les événements RPPS ;
- l'origine corrigée d'une arrivée n'apparaît qu'après une reconstruction de l'historique.

**Lot 3 fait le 14/12/2026** (H5, H6) : `export_mouvements.py`, fenêtre « Export XLSX », commande `historique-export`, dossier v4.14, question 27 bis pour l'avocat. Écarts avec le texte ci-dessus :

- les réglages portent les noms des paramètres de l'API (`categorie`, `sous_type`…) ; les feuilles facultatives sont deux cases, `a_faire` et `guide` ;
- « À faire » sépare la commune de la distance et le téléphone de `telephone_info`, pour que chaque colonne reste filtrable ; trois colonnes de plus sont proposées, décochées ;
- le choix des colonnes est refusé en version interne, qui les contient toutes ;
- les lignes opposées de la version interne restent dans « Détail », jamais dans « À faire » ;
- `que_faire` (texte général) laisse la place à `action` (propre à la ligne) dans « Détail ».

Reste à faire avant un envoi : relire à la main les départs et mouvements fusionnés de toute la France, puis l'avis de l'avocat.

| Lot | Étapes | Dépend de |
| --- | --- | --- |
| 1 — lisible, limité à la zone, opposition appliquée | H1, H2 | rien |
| 2 — un praticien, une ligne | H3, H4 | lot 1 |
| 3 — fichier configurable pour un labo | H5, H6 | lot 2 |

- **Le volume est peut-être le vrai sujet.** Autour d'Argentan, 25 jours d'archive donnent **un seul épisode** : le regroupement au 21 rue de Champagne. Cela rejoint la mesure K0.2 (moins d'une installation par mois dans 40 km pour la moitié des labos). Un meilleur fichier ne change pas ce nombre : à tester avec de vrais labos avant d'investir dans le lot 3.
- À demander à ces labos : la règle « déménagement dans la zone = pas un départ », la place du suivi, la réaction si un concurrent reçoit le même fichier.
- Hors de ce plan : relire un ancien fichier pour reprendre les notes, réglages enregistrés par client, téléphones Ameli dans l'export, alerte sur « mes clients » (Phase C).
