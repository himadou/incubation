# Plan : profils d'export, lisibilité terrain, contrôle des numéros (17/12/2026)

Source : `docs/simulation-labo/personas/amelioration-v3.md` (proposition issue d'un test utilisateur **simulé** avec
un gérant de labo de 61 ans). Ce plan dit ce qui est faisable dans le code actuel, ce qui doit être adapté, et ce qui
reste à décider par l'auteur. Rien n'est encore implémenté.

Périmètre respecté : aucune modification de la détection ni du classement des mouvements (`historique.py`, `_rassembler`,
`_fiabilite`, `sirene.effet`, `recoupement.effet`). Tout se passe dans la **présentation** (`mouvements.lister` : textes,
champs en plus), l'**export** (`export_mouvements.py`), les **contrôles de numéros** (nouveau module) et l'interface.

## 0. Constats sur le code et les données (export Cagnes-sur-Mer du 16/12/2026, 17 lignes)

| Constat | Conséquence sur la proposition |
|---|---|
| La page **Configurateur** produit le **fichier client** (`segment.py` / `fichier.py` : une ligne par cabinet, colonnes `fichier.COLUMNS`), pas l'export des mouvements. Elle a déjà son propre choix de colonnes (standard / essentielles / liste). | Un profil « Terrain / Complet » des mouvements n'a pas de sens tel quel dans le Configurateur. **À décider** (D1). |
| L'export des mouvements est appelé depuis : page Historique (`historique/Export.vue` → `GET /v1/evenements/export`), CLI `historique-export`, `presentation.py` (dossier labo), `completer.ecrire_mouvements`. | Le profil doit être un argument de `ConfigExport`, donc disponible partout d'un coup. |
| Les réglages d'export vivent dans le `localStorage` du navigateur ; `version` (client / interne) gère les lignes opposées. | Le profil est **orthogonal** à la version : la version dit quelles lignes, le profil quelles colonnes et quelle mise en forme. |
| Aujourd'hui l'export « client » par défaut ne livre **pas toutes** les colonnes (`defaut=False` : `raison_sociale`, `adresse`, téléphones de l'ancien cabinet dans « À faire » ; `opposition`, `siret`, `rpps` dans « Détail »). | « Complet = export actuel » (critère 1) et « Complet = toutes les colonnes » (§ 1) se contredisent. Proposition : Complet = **exactement l'export actuel de la version choisie** (défauts en client, tout en interne), plus les colonnes nouvelles des § 2–3. **À confirmer** (D2). |
| `telephone_ancien_cabinet` est déjà calculé (registre, sinon correction gratuite) et sa source aussi. Il n'est simplement pas coché par défaut dans « À faire ». | § 2 : peu de travail de données ; surtout la règle « seulement si `telephone` est vide » et le texte de l'action. |
| Le numéro de l'ancien cabinet des Drs Diss, Amram, Razel, Birault (04 92 14 51 45) est celui de la SELARL **où ils exercent toujours** (deuxième site). | Ce n'est pas un « ancien » cabinet : l'action doit dire « appeler son cabinet principal », pas « pour avoir ses nouvelles coordonnées ». Le libellé « Tél. ancien cabinet » est trompeur pour ce sous-type (proposé : « Tél. autre cabinet », D3). |
| Le 04 42 45 06 06 proposé pour le Dr Houri est celui du CDS Polyvalent Vauban, **qui a lui-même quitté le registre** (ligne « sans successeur » du même fichier). | Au-delà de l'indicatif douteux, ce numéro est celui d'un centre fermé. Règle de présentation proposée : ne jamais proposer le numéro d'un ancien cabinet disparu du registre (statut `disparue` / `absente`), ou le proposer avec « ce centre a quitté le registre ». |
| `enrich.phones.national()` renvoie `None` pour un numéro invalide : un numéro mal formé disparaît aujourd'hui sans trace. | Contrôle 3.1 : garder la valeur brute pour pouvoir dire « format invalide » dans `telephone_info`. |
| Indicatifs dans les structures du registre courant (mesuré le 17/12/2026) : `0442` → 50 en 13, **1 en 06** (le CDS Vauban) ; `0493` → 36 en 06 ; `0494` → 43 en 83 ; `0487` → 1 cabinet dans chacun de 69, 06, 66, 42 (préfixe non géographique en pratique). | Le premier chiffre seul (04) ne repère **pas** le cas Vauban (critère 6). Une table **mesurée sur nos propres données** (registre + Ameli) suffit et n'invente rien ; voir § 3. |
| Le retard du registre sur l'Insee est documenté dans le dossier (§ 3.4, point 2) : **2 semaines à 5 mois, 7 cas, pas une mesure**. | § 4 : l'ordre de grandeur peut être cité avec cette réserve. |
| Les actions (`categories.ACTIONS`) ne renvoient à aucune colonne ; les **aides** des colonnes (Lisez-moi) et `JUSTESSE_MESUREE` (« colonne « sirene » ») si. | La règle « jamais de renvoi à une colonne absente » porte surtout sur le Lisez-moi et le Guide. |
| Le modèle `client` (SQLite) existe, mais la page Historique n'exporte **pour aucun client** (pas de sélection de client). | Profil préféré par client : faisable en base (une migration), inutile tant que l'export n'est pas rattaché à un client. **Reporté**, voir lot 4. |

## 1. Découpage proposé

### Lot 1 — Profils d'export (§ 1, § 4 en partie)

**Fait le 17/12/2026.** Écarts avec le texte ci-dessous : pas de champs `regrouper` / `vocabulaire` / `tri` encore (lot
2) ; la version interne ajoute toujours `opposition` à « Détail » (une personne opposée ne doit jamais y être livrée sans
son signal) ; « Complet » en version client sans `rpps` ni `opposition` en attendant D7 (D7 tranchée le 17/12/2026 : ajoutées) ; commune inconnue : « 06800
(plusieurs communes) » quand le code postal couvre plusieurs communes, « (commune inconnue) » sinon ; le Lisez-moi
décrit les colonnes en deux parties (« À faire », puis ce que « Détail » ajoute) et chaque colonne visible de Terrain a
une aide ; le Guide du fichier client rend aussi ses renvois pour ses colonnes livrées (il citait « detail », absente
de ce fichier). Pas de route « dupliquer » : l'interface copie le profil puis l'enregistre (`POST`). Vérifié : 280 tests,
parcours Playwright Historique (dupliquer Terrain, retirer, monter, enregistrer, retrouver après rechargement), export
réel Cagnes-sur-Mer du 17/12/2026 (critères 2 et 10 ; les autres dépendent des lots 2 et 3).

- `export_mouvements.Profil` (pydantic) : `nom`, `colonnes_a_faire: list[ColonneProfil]`, `colonnes_detail`,
  `libelles` (code → libellé), `guide: bool`, `lisez_moi: bool` (toujours vrai : il porte la source et l'opposition ;
  **proposition** : ne pas permettre de le retirer, D4), `regrouper: bool`, `vocabulaire: "simple" | "technique"`,
  `tri: "priorite" | "actuel"`, `lecture_seule`.
- Profils intégrés dans le code : `TERRAIN` (tableaux du § 1 de la proposition) et `COMPLET` (ordre et noms actuels).
  Profils enregistrés : table SQLite `profil_export` (migration n), JSON validé par `Profil` à l'écriture **et** à la
  lecture (une colonne retirée de l'outil est signalée, jamais ajoutée en silence).
- Règles de cohérence dans le validateur : `id_mouvement` toujours présente ; « À faire » garde toujours
  `votre_client`, `contacte_le`, `resultat` ; `fiabilite` reste obligatoire (règle existante : une incertitude est
  toujours signalée — la proposition ne la cite pas mais ne demande pas de la retirer). Une colonne de suivi est refusée
  dans « Détail ».
- Colonnes ajoutées plus tard : un profil enregistré liste ses colonnes explicitement, donc ne les prend pas ; `COMPLET`
  est calculé depuis `A_FAIRE` / `DETAIL`, donc les prend.
- `ConfigExport.profil: str = "terrain"` ; `colonnes_a_faire` / `colonnes_detail` restent acceptées (API, CLI) et
  priment, pour ne casser aucun appel existant.
- API : `GET/POST/PUT/DELETE /v1/profils-export` (les intégrés : lecture seule ; `POST …/{nom}/dupliquer`), profils
  listés dans `GET /v1/referentiels`. `uv run prospection openapi`.
- Interface : dans `historique/Export.vue`, une liste « Profil » (Terrain par défaut) remplace les cases par version ;
  un bouton « Dupliquer et modifier » ouvre un éditeur (cocher, réordonner par glisser ou flèches, renommer le libellé ;
  colonnes obligatoires grisées). Les réglages du `localStorage` actuels sont abandonnés (une seule ligne de migration :
  on les ignore).
- Commune vide → « 06800 (plusieurs communes) » dans les deux onglets du profil Terrain.
- Date : libellé « Vu le » ; définition du Lisez-moi reformulée (« … apparu dans le registre public des professionnels
  de santé. Le changement réel a eu lieu avant : pour une société, de 2 semaines à 5 mois avant d'après 7 cas observés »).
- Lisez-moi « Colonnes » : seulement les colonnes exportées, sous leur libellé. Les aides qui citent une autre colonne
  sont écrites avec un renvoi symbolique (`{col:telephone_source}`) résolu au rendu : libellé si exportée, sinon variante
  sans renvoi (chaque aide concernée a ses deux formes). Test : aucun texte du classeur ne cite un en-tête absent.

### Lot 1 bis — Profils du Configurateur (D1)

**Fait le 17/12/2026.** `profil_fichier.py` (Terrain du § 2 bis avec les colonnes de suivi après « Praticien concerné »,
D8 ; Complet = l'ancien fichier standard), profils enregistrés par export (`fichier` / `mouvements`), `SpecV3` qui garde
la liste résolue. Écarts : « Essentielles » disparaît de l'interface mais reste acceptée par la spécification ; « Choisir »
devient « Dupliquer et modifier » ; les libellés renomment aussi les en-têtes de « Changements », les définitions du
Lisez-moi et les renvois du Guide ; `id_structure` est obligatoire dans tout profil (masquée dans Terrain).

**Suite faite le 17/12/2026** (demande de l'auteur) : contrôle des numéros dans le fichier client (colonnes
`telephone_info` et `telephone_ancien_cabinet_info` de `fichier.COLUMNS`, même `controle_tel` que le lot 3, construit une
fois par périmètre, ≈ 2 s ; nom du praticien comparé à Ameli seulement pour un cabinet à un praticien) ; deux options du
profil, actives dans Terrain : `telephone_lisible` (« 03 80 53 19 49 » au lieu de « +33380531949 » dans « Cabinets » et
« Changements ») et `tri_priorite` (priorité, puis distance, puis apparition la plus récente ; Établi à la fin) ;
`SpecV4` les garde (une spécification v3 se lit sans elles : E.164, ordre du fichier standard). Dijon, 30 km (données
réelles) : 169 lignes, 98 avec un numéro, 2 portables et 1 numéro partagé signalés.

Même mécanisme que le lot 1 pour le fichier client, voir § 2 bis (D8 tranchée le 17/12/2026 : colonnes de suivi ajoutées à Terrain).

### Lot 2 — Lisibilité de « À faire » (§ 5, § 6, § 7, § 8, § 2 texte)

**Fait le 17/12/2026.** Écarts : l'événement court est une nouvelle colonne `evenement_court` (Terrain l'affiche sous
« Événement », Complet garde aussi `evenement`) et ne contient aucun nom (les noms sont dans « Praticien », ce qui permet
de regrouper) ; la règle « numéro de l'ancien cabinet seulement sans numéro » et le refus du numéro d'un cabinet sorti
du registre valent pour « À faire » dans **tous** les profils (« Détail » garde tout) ; l'action « appeler son ancien
cabinet » vaut aussi pour les installations et arrivées venues d'un autre cabinet, « cabinet principal » pour un
deuxième site ; le regroupement exige aussi la même action hors noms (même numéro, même destination), sinon deux lignes.
Vocabulaire simple : remplacements sur les modèles d'action, les aides et les sources de numéro, jamais sur une phrase
remplie (noms de cabinets). Export réel Cagnes-sur-Mer du 17/12/2026 : 17 → 13 lignes ; critères 3, 4, 5, 7, 8, 9 tenus
(Vauban : 12 praticiens dans les données, pas 13) ; critère 6 : événement court oui, indicatif au lot 3.

**Suite faite le 18/12/2026** (demande de l'auteur, après lecture du départ du centre Vauban dans Complet : 12 devenirs
écrits à la suite, illisibles) : le départ d'un cabinet de plusieurs praticiens groupe les devenirs (`mouvements.
GROUPES_DEPART` : s'installe ailleurs, exerce ailleurs, devient salarié, reste salarié, exerce autrement, lieu non
indiqué, n'exerce plus ; les plus proches d'abord ; la ville et la distance seulement), par exemple « Le cabinet a quitté
le RPPS (12 praticiens). Exercent ailleurs (4) : Dr … à Nice (9 km), … Restent salariés (2) : … Lieu d'exercice non
indiqué (6) : … » ; « Détail » donne une ligne par praticien (nom, devenir avec l'adresse complète, même
`id_mouvement`, champ `_praticiens` de la ligne), dans le même ordre ; « À faire » garde une ligne pour le cabinet ; le
Lisez-moi compte les mouvements et les lignes de « Détail ». Un départ d'un seul praticien garde sa phrase.

Clé de la réalisation : **refactoriser `mouvements.action`** en une fonction de module qui prend des champs structurés
(cas, nom(s), cabinet, téléphone, adresse, ancien numéro et son contrôle, destination et sa distance, successeur), et
faire porter par chaque ligne de `lister` ces champs (clé masquée `_action`). L'export peut alors réécrire l'action
d'une ligne regroupée ou d'un profil sans retoucher une phrase déjà écrite.

- **Tri** (§ 6) : priorité, puis distance croissante (inconnue en dernier), puis date la plus récente. Option du profil ;
  `COMPLET` garde « les départs d'abord » (comportement actuel). Lisez-moi mis à jour selon le tri choisi.
- **Événement court** (§ 6) : nouveau champ `evenement_court` calculé dans `lister` à partir des champs (sous-type,
  nom, communes, nombre de praticiens pour un centre, date Sirene « société créée le 25/08/2026 »), ≤ 150 caractères,
  vérifié par un test sur toutes les lignes réelles et fictives. Le champ `phrase` actuel reste celui de `COMPLET`.
  Pour un centre qui disparaît : compter `devenirs` (exercent ailleurs / plus d'exercice connu), aujourd'hui non exposés.
- **Regroupement** (§ 5) : dans l'export seulement, quand `profil.regrouper` : clé = (catégorie, sous-type, adresse
  normalisée + code postal, version de l'action hors noms). Praticiens listés ; action réécrite au pluriel (« demander
  le Dr A ou le Dr B ») ; `id_mouvement` = identifiants joints par « ; » (colonne masquée) ; « Détail » inchangé (une
  ligne par mouvement). Cas Cagnes : 4 → 1 (Donat), 2 → 1 (Le Cannet) ; 17 → 13 lignes.
- **Ancien cabinet** (§ 2) : colonne `telephone_ancien_cabinet` remplie dans « À faire » seulement si `telephone` est
  vide ; action « Pas encore de numéro pour son nouveau cabinet : appeler son ancien cabinet (CDS …) au … pour avoir ses
  coordonnées, ou passer au … ». Variante deuxième site : « appeler son cabinet principal (SELARL …) au … ». Ancien
  cabinet disparu du registre : pas proposé (constat Houri). « Source du numéro » = « ancien cabinet, » + source quand
  c'est ce numéro qui est affiché.
- **Zone** (§ 7) : `suivi` (« le retrouver à … ») seulement si la destination est dans le rayon ; sinon « il part
  exercer hors de votre zone (Mallemort, 158 km) ». Distance de la destination déjà calculée (`km()`).
- **Vocabulaire** (§ 8) : en mode `simple`, les textes de « À faire » sont produits avec des libellés simples
  (« registre public des professionnels de santé », « répertoire officiel des entreprises », « annuaire santé de
  l'Assurance maladie ») au lieu de « RPPS / Sirene / Ameli (CNAM) / extraction du ». À faire **à la source des
  phrases** (dictionnaire de libellés dans `mouvements`), pas par remplacement de chaînes dans l'export, qui casserait
  des noms propres. Guide et `COMPLET` gardent les sigles.
- **Phrase pour citer la source** dans « Avant de contacter » : mise de côté (D6), non faite dans ce chantier.

### Lot 3 — Contrôle des numéros (§ 3)

**Fait le 17/12/2026.** Table des indicatifs mesurée sur nos propres numéros (registre + dernier fichier Ameli, un
numéro compté une fois par département) ; seuils 30 numéros / 10 % / voisins à moins de 100 km (hypothèses). Mise en
garde courte écrite dans l'action à côté du numéro. France, 241 lignes de « À faire » (112 avec numéro) : 6 portables,
5 numéros partagés, 2 indicatifs d'une autre région (CDS Vauban 04 42 dans le 06, un cabinet 04 42 dans le 74) ;
anciens cabinets : 7 partagés, 6 portables, 1 indicatif. Critère 6 tenu (Vauban : « indicatif d'une autre région : peut-
être un standard de groupe, à vérifier »), critère 9 : le portable de l'ancien cabinet du Dr Gestin est signalé dans
`telephone_ancien_cabinet_info` (« Détail ») et n'est de toute façon pas montré dans « À faire ». Désaccord registre /
Ameli : 0 cas sur les lignes actuelles (règle testée sur cas fictifs).

Nouveau module `controle_tel.py`, lu dans `mouvements.lister` pour `telephone` et `telephone_ancien_cabinet` ; résultat
dans `telephone_info` et un nouveau champ `telephone_ancien_cabinet_info`. Signale seulement ; ne modifie ni le numéro
ni la fiabilité.

1. **Format** : `phonenumbers` (déjà utilisé). Garder la valeur brute du registre pour dire « format invalide ».
2. **Indicatif** : table **mesurée** préfixe à 4 chiffres (`04 42`) → départements, construite depuis le registre
   (structures, toutes professions de l'archive mensuelle complète si possible, sinon dentistes) et l'annuaire Ameli
   (≈ 31 000 dentistes avec téléphone), écrite dans `data/cache/` avec sa date. Alerte seulement si le préfixe est
   **concentré** ailleurs (seuils : **hypothèses**, par exemple ≥ 30 numéros et ≥ 90 % hors du département du cabinet
   et de ses voisins) ; préfixe dispersé (`04 87`, VoIP) : aucun avis. La table officielle ARCEP (zones de numérotation)
   n'a pas été vérifiée : à chercher avant de l'utiliser, jamais reconstruite de mémoire. Message : « indicatif d'une
   autre région : peut-être un standard de groupe, à vérifier ».
3. **Numéro partagé** : même numéro sur des structures de l'extraction courante sans lien (`dedup.lien_id` différent,
   ou adresse et raison sociale différentes) → « numéro partagé avec N autres cabinets ».
4. **Portable** : type `MOBILE` de `phonenumbers` → « numéro de portable : peut-être personnel » (Dr Gestin, ancien
   centre en 06).
5. **Registre / Ameli** : demande de comparer le numéro Ameli de la même structure même quand le registre en a un ;
   aujourd'hui l'étape Ameli ne tourne que pour les structures sans numéro. Il faut lancer la correspondance Ameli
   (`enrich.ameli`, mêmes règles) aussi sur les structures des mouvements qui ont un numéro au registre, en cache comme
   `telephones.livres()`. Message : « Ameli donne 04 … ; numéro utilisé : registre ». Le plus coûteux du lot :
   **optionnel**, à faire en dernier.
- Lisez-moi : « Aucun contrôle automatique ne garantit que le numéro répond ni que c'est le bon cabinet. »
- Action : un numéro signalé n'est jamais proposé sans la mise en garde (« appeler le … (indicatif d'une autre région,
  à vérifier) »).

### Lot 4 — Reporté ou à décider

- **Profil préféré par client** : colonne `profil_export` sur `client` (migration) ; utile quand l'export sera lancé
  depuis une commande ou une fiche client (aujourd'hui : Historique sans client). Signalé, non fait.
- Hors périmètre de la proposition, porte laissée ouverte : import de la liste de clients du labo (`votre client ?`),
  alerte par e-mail (le profil `TERRAIN` + regroupement donne déjà le contenu d'un message).

## 2. Décisions de l'auteur (17/12/2026)

- **D1 Configurateur : profils aussi dans le Configurateur (fichier client), en plus de l'Historique.** Conséquence : deux
  catalogues de colonnes distincts (mouvements : `export_mouvements.A_FAIRE` / `DETAIL` ; fichier client :
  `fichier.COLUMNS`), donc des profils **par type d'export** (`mouvements` / `fichier`), même mécanisme (intégrés en
  lecture seule, duplication, table `profil_export` avec une colonne `export`). Voir § 2 bis.
- **D2 Complet = toutes les colonnes**, pas l'export actuel. Le critère 1 devient : mêmes noms techniques, ordre des
  tableaux actuels, lignes identiques ; les colonnes `defaut=False` d'aujourd'hui s'y ajoutent (« À faire » :
  `raison_sociale`, `adresse`, `telephone_ancien_cabinet(_source)` ; « Détail » : `opposition`, `siret`, `rpps`).
  Un import CRM fondé sur les noms d'en-tête ne casse pas ; un import fondé sur la position des colonnes, si. **Question
  ouverte (D7)** : `rpps` dans « Complet » en version client (contredit la D6 de la v4.13, levée le 15/12/2026 pour
  tester le format) et `opposition` (toujours « non » en version client).
- **D3** Libellé « Tél. ancien cabinet » pour toutes les lignes, deuxième site compris ; seule l'action change de texte
  (« appeler son cabinet principal »).
- **D4** Le Lisez-moi ne peut pas être retiré d'un profil.
- **D5** Seuils de la table des indicatifs : hypothèses de ce plan (≥ 30 numéros, ≥ 90 % ailleurs), table ARCEP à
  chercher et vérifier avant tout usage.
- **D6** Phrase pour citer la source et droit d'opposition : **mise de côté** ; rien n'est ajouté à « Avant de
  contacter » dans ce chantier. Le § 8 se limite au vocabulaire simple.

- D7 : la version client de « Complet » doit-elle vraiment contenir le numéro RPPS ? La décision de la v4.13 l'interdisait ; tu l'as levée le 15/12 pour tester le format. Et la colonne opposition, qui vaut toujours « non » dans cette version ?
Reponse: oui
  → **D7 : oui** (17/12/2026). « Complet » a les mêmes colonnes dans les deux versions, `rpps` et `opposition` compris ; la version client retire toujours les lignes opposées. Fait le 17/12/2026 (`export_mouvements.complet`). Comme la levée du 15/12/2026, cela contredit la D6 de la v4.13 : **non résolu**, à trancher avec l'avocat avant tout envoi à un labo.
- D8 : le fichier client n'a pas de colonnes de suivi (« votre client ? », « contacté le », « résultat »). Faut-il les ajouter dans Terrain ? La liste des colonnes de Terrain pour le fichier client est dans la section 2 bis, à valider.
Reponse: oui
  → **D8 : oui** (17/12/2026). Terrain du fichier client reçoit « Votre client ? », « Contacté le » et « Résultat » (listes déroulantes, comme « À faire »), à faire au lot 1 bis.

## 2 bis. Configurateur (fichier client) : proposition à valider

Aujourd'hui, section « 3. Colonnes, format et mode » : **Toutes (standard)** = les 56 colonnes de `fichier.COLUMNS` ;
**Essentielles** = 23 colonnes fixes (`segment.COLONNES_ESSENTIELLES`) : événement, priorité, que faire, identifiants
(`id_structure`, `groupe_id`), cabinet, adresse, SIRET, praticiens, téléphone, e-mail, statut, dates, source,
distance. Elle retire les colonnes techniques (sources détaillées, valeurs brutes du registre, indicateurs
`a_telephone`…) **mais aussi** `sous_type`, `fiabilite`, `praticien_concerne`, `ancien_cabinet`,
`telephone_ancien_cabinet`, `valide_jusqu_au` et `source_telephone` : un choix antérieur au classement par sous-type
(K1–K4), jamais revu. **Choisir** = une liste libre, dans l'ordre du fichier standard, sans libellés.

Proposition :

- Les trois boutons deviennent une liste de profils : **Terrain** (défaut), **Complet** (= « Toutes (standard) »,
  inchangé) et les profils enregistrés. « Essentielles » disparaît (remplacée par Terrain) ; `colonnes: "essentielles"`
  reste accepté par `SpecV2` pour les commandes déjà enregistrées. « Choisir » = dupliquer un profil.
- La spécification de segment garde la liste des colonnes **résolue** (pas seulement le nom du profil), pour qu'une
  commande livrée reste reproductible si le profil change ensuite : `SpecV3` (`profil`, `colonnes`, `libelles`).
- **Terrain du fichier client** (une ligne par cabinet ; mêmes questions que pour les mouvements) :

| # | Colonne | Libellé |
|---|---|---|
| 1 | `commune` (repli « 06800 (plusieurs communes) ») | Commune |
| 2 | `distance_km` (zone en rayon seulement) | Distance (km) |
| 3 | `evenement` | Événement |
| 4 | `praticiens` | Praticiens |
| 5 | `praticien_concerne` | Praticien concerné |
| 6 | `telephone` | Téléphone |
| 7 | `telephone_ancien_cabinet` | Tél. ancien cabinet |
| 8 | `que_faire` | Que faire |
| 9 | `fiabilite` | Fiabilité |
| 10 | `raison_sociale` | Cabinet |
| 11 | `adresse` | Adresse |
| 12 | `type_structure` | Type de cabinet |
| 13 | `apparu_le` | Vu le |
| 14 | `source_telephone` | Source du numéro |
| — | `id_structure` | (masquée) |

  Feuilles : Lisez-moi, Cabinets, Changements, Remplissage, Guide. Le fichier client n'a **pas** de colonnes de suivi
  (« votre client ? »…) aujourd'hui : D8 (oui) les ajoute dans Terrain, juste après « Praticien concerné ». Les contrôles de numéros du lot 3
  s'appliquent aussi à `telephone` du fichier client (`telephone_info` à ajouter à `fichier.COLUMNS`).

## 3. Critères d'acceptation : faisabilité

| # | Critère | Faisable ? | Remarque |
|---|---|---|---|
| 1 | Complet = toutes les colonnes, noms techniques, mêmes lignes | oui | D2 : colonnes non cochées aujourd'hui ajoutées |
| 2 | Terrain par défaut, colonnes et libellés, `id_mouvement` masquée | oui | |
| 3 | Installations P1 (Le Cannet) en tête, Vauban plus en tête | oui | priorités réelles : Le Cannet 1, Vauban 3 |
| 4 | Le Cannet : 1 ligne, 2 noms, 04 87 83 03 02, action « coordonnées » | oui | 04 87 : aucun avis d'indicatif (préfixe dispersé) |
| 5 | Donat : 1 ligne, 4 noms, 04 92 14 51 45 | oui | action « cabinet principal » plutôt que « coordonnées » (D3) |
| 6 | Vauban : indicatif d'une autre région, événement court | oui avec la table mesurée | le premier chiffre seul ne suffit pas |
| 7 | Houri : pas de 04 42 45 06 06 sans mise en garde | oui | et centre fermé : proposé de ne plus le proposer du tout |
| 8 | Maravel : hors zone, plus de « le retrouver » | oui | |
| 9 | Gestin : pas d'ancien numéro dans À faire ; « portable » dans Complet | oui | |
| 10 | Lisez-moi : colonnes exportées, « Vu le », aucun renvoi absent | oui | test sur tous les textes du classeur |
| 11 | Dupliquer, modifier, retrouver depuis Historique **et Configurateur** | oui | un profil par type d'export (D1) : un profil des mouvements ne se retrouve pas dans le Configurateur |

## 4. Ordre et tests

Lot 1 → lot 2 → lot 3 (1–4, puis 5). Chaque lot : tests dans `tests/test_mouvements.py` (export compris, comme aujourd'hui) ;
praticiens fictifs, un test par critère d'acceptation sur des données fictives reproduisant
les cas de Cagnes (jamais l'historique réel dans les tests), parcours Playwright pour l'éditeur de profil, puis
régénération réelle de l'export Cagnes du 16/12/2026 pour vérifier les 11 critères à la main. README / README.fr
(section export), `projet.md` (v4.16, « Ce qui change »), CLAUDE.md.
