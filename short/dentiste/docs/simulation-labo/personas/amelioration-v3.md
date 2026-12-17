# Évolutions de l'export Excel client : profils d'export, lisibilité terrain, fiabilité des numéros

## Contexte

L'outil produit pour des laboratoires de prothèse dentaire un fichier Excel des « mouvements » de cabinets dentaires dans une zone (installations, reprises, déménagements, départs…), repérés en comparant les publications successives du registre public des professionnels de santé (RPPS), complété par l'annuaire santé Ameli et Sirene. Le fichier a quatre onglets : « À faire », « Détail », « Guide », « Lisez-moi ».

Un test utilisateur (simulé) avec un gérant de labo de 61 ans, qui prospecte lui-même une à deux heures par semaine, a fait ressortir ceci : il ne lit que « À faire », il veut voir en premier si la ligne est près de chez lui, puis qui appeler et avec quel numéro. Le reste, il le saute. Les demandes ci-dessous en découlent. Elles portent sur les fonctionnalités : c'est à toi de choisir l'implémentation, en t'appuyant sur le code existant.

## Règles générales

- Commence par explorer le code (génération de l'export, page Historique, page Configurateur, textes du Guide et du Lisez-moi) avant de modifier quoi que ce soit. S'il y a une vraie ambiguïté fonctionnelle, pose la question au lieu de deviner.
- Ne touche pas à la détection des mouvements (comparaison des publications, classement des événements, calcul de la fiabilité des événements). Ce travail porte sur la présentation, l'export et les contrôles de numéros.
- `id_mouvement` doit rester stable et présent dans tous les exports : c'est ce qui permet au client de retrouver une ligne d'un fichier à l'autre.
- Le profil « Complet » doit produire un fichier équivalent à l'export actuel (mêmes colonnes, mêmes noms techniques), pour ne pas casser les clients qui l'importent dans un CRM.
- Ajoute des tests pour chaque fonctionnalité, en particulier les cas d'acceptation listés à la fin.

---

## 1. Profils d'export (configuration des colonnes)

### Fonctionnement

- Un **profil d'export** définit, pour chaque onglet de données (« À faire », « Détail ») :
  - les colonnes incluses ;
  - leur ordre ;
  - un libellé affiché pour chaque colonne (le nom technique ne sert qu'en interne).
- Pour les onglets de texte (« Guide », « Lisez-moi »), le profil dit seulement s'ils sont inclus ou non.
- Les profils sont nommés, enregistrés, et proposés partout où l'on peut exporter pour un client : au minimum la page Historique et la page Configurateur. On choisit un profil dans une liste au moment de l'export.
- Deux profils sont fournis par défaut : **« Terrain »** et **« Complet »**. Ils sont en lecture seule mais peuvent être dupliqués puis modifiés.
- **Le profil sélectionné par défaut pour un export client est « Terrain »**, pas « Complet ». Le client ne configurera rien lui-même : si le défaut exporte tout, le problème reste entier.
- On peut associer un profil préféré à un client (ou à une configuration de zone) pour ne pas avoir à le choisir à chaque export. Si c'est simple à faire avec le modèle de données existant, fais-le ; sinon, signale-le et passe.

### Règles de cohérence

- **Colonnes obligatoires**, impossibles à retirer d'un profil :
  - `id_mouvement`, toujours présente, masquée dans « Terrain » ;
  - dans « À faire » : les colonnes de suivi `votre client ?`, `contacté le`, `résultat`.
- **Colonnes ajoutées plus tard** à l'outil : un profil enregistré ne les inclut pas automatiquement. « Complet » les inclut toujours.
- **Section « Colonnes » du Lisez-moi** : elle ne décrit que les colonnes présentes dans l'export, avec leur libellé affiché.
- **Renvois à une colonne** dans les textes (actions, Guide, Lisez-moi), par exemple « appeler le cabinet où il exerçait (colonne « ancien_cabinet ») » :
  - si la colonne est exportée, le renvoi utilise son libellé affiché ;
  - si elle ne l'est pas, le texte est reformulé sans le renvoi, ou il intègre directement l'information utile (le nom ou le numéro).
  - Un texte ne doit jamais renvoyer à une colonne absente.

### Profil « Terrain » : onglet « À faire »

Une ligne doit se lire de gauche à droite dans l'ordre où le prospecteur se pose les questions : est-ce chez moi ? → que s'est-il passé ? → qui ? → mes notes → quel numéro ? → que dire ?

| # | Colonne (technique) | Libellé affiché | Remarque |
|---|---|---|---|
| 1 | `commune` | Commune | Si la commune est vide (code postal couvrant plusieurs communes), afficher le code postal suivi de « (plusieurs communes) » |
| 2 | `distance_km` | Distance (km) | |
| 3 | `evenement` | Événement | Version courte, voir § 6 |
| 4 | `praticien` | Praticien | Liste des noms si la ligne est regroupée (§ 5) |
| 5 | `votre client ?` | Votre client ? | Obligatoire |
| 6 | `contacté le` | Contacté le | Obligatoire |
| 7 | `résultat` | Résultat | Obligatoire |
| 8 | `telephone` | Téléphone | |
| 9 | `telephone_info` | Info téléphone | Doit être juste après le numéro : c'est là qu'apparaissent les alertes du § 3 |
| 10 | `telephone_ancien_cabinet` | Tél. ancien cabinet | Nouvelle colonne dans cet onglet, voir § 2 |
| 11 | `action` | Que faire | |
| 12 | `fiabilite` | Fiabilité | |
| 13 | `date` | Vu le | Voir § 4 |
| 14 | `telephone_source` | Source du numéro | Le Lisez-moi demande de citer la source au téléphone |
| — | `id_mouvement` | (masquée) | Obligatoire |

### Profil « Terrain » : onglet « Détail »

| # | Colonne (technique) | Libellé affiché |
|---|---|---|
| 1 | `commune` (même règle de repli sur le code postal) | Commune |
| 2 | `distance_km` | Distance (km) |
| 3 | `evenement` | Événement |
| 4 | `sous_type` | Précision |
| 5 | `praticien` | Praticien |
| 6 | `raison_sociale` | Cabinet |
| 7 | `telephone` | Téléphone |
| 8 | `telephone_info` | Info téléphone |
| 9 | `telephone_ancien_cabinet` | Tél. ancien cabinet |
| 10 | `action` | Que faire |
| 11 | `ancien_cabinet` | Venait de |
| 12 | `type_structure` | Type de cabinet |
| 13 | `adresse` | Adresse |
| 14 | `complement_adresse` | Complément |
| 15 | `fiabilite` | Fiabilité |
| 16 | `et_le` | Vu le |
| 17 | `telephone_source` | Source du numéro |
| 18 | `detail` | Détail complet |
| — | `id_mouvement` | (masquée) |

Ne mets pas les colonnes de suivi dans « Détail » : sinon le client note à deux endroits et les deux onglets ne concordent plus.

Le profil « Terrain » inclut aussi « Guide » et « Lisez-moi ». « Détail » ne contient qu'une ligne par mouvement, même quand « À faire » regroupe les lignes (§ 5).

### Profil « Complet »

Toutes les colonnes, dans l'ordre actuel, avec les noms techniques comme en-têtes (stables pour l'import dans un CRM). Les quatre onglets. Pas de regroupement de lignes dans « À faire ». En revanche, les nouvelles colonnes ou informations des § 2 et § 3 y sont ajoutées.

---

## 2. Numéro de l'ancien cabinet dans « À faire »

- Ajouter une colonne « Tél. ancien cabinet » (`telephone_ancien_cabinet`), séparée de `telephone`.
- La remplir **seulement quand `telephone` est vide** et qu'un numéro d'ancien cabinet existe. Sinon, la laisser vide pour éviter le bruit.
- Adapter le texte de l'action dans ce cas. L'appel à l'ancien cabinet sert à obtenir les nouvelles coordonnées du praticien, pas à lui parler. Exemple : « Pas encore de numéro pour son nouveau cabinet : appeler son ancien cabinet (CDS Médico Dentaire Louis Négrin) au 04 87 83 03 02 pour avoir ses coordonnées, ou passer au 20 avenue Maurice Jeanpierre, Le Cannet. »
- La source de ce numéro (`telephone_ancien_cabinet_source`) doit rester disponible : dans « Complet », et dans la colonne « Source du numéro » de « Terrain » quand c'est ce numéro qui est affiché (par exemple « ancien cabinet, registre public »).
- Les contrôles du § 3 s'appliquent aussi à ce numéro. Si un numéro est signalé comme douteux, l'action ne doit pas le proposer sans mise en garde. C'est le cas aujourd'hui pour le Dr Houri : l'action propose « l'ancien numéro (04 42 45 06 06) », justement le numéro douteux.

## 3. Contrôle des numéros de téléphone

Le but est de **signaler** les numéros douteux, jamais de les supprimer ni de les corriger automatiquement. Le résultat va dans `telephone_info` (ou dans un champ équivalent pour le numéro de l'ancien cabinet), avec un message court et compréhensible.

Contrôles à faire :

1. **Format** : 10 chiffres, préfixe valide. Sinon : « format invalide ».
2. **Cohérence géographique** : comparer la zone de numérotation du numéro avec la localisation du cabinet. Au minimum le premier chiffre (01 à 05 selon la région) ; plus finement si une table fiable des préfixes est disponible (plan de numérotation de l'ARCEP), sans en inventer une. Si ça ne colle pas : « indicatif d'une autre région : peut-être un standard de groupe, à vérifier ». Ce n'est qu'un indice : la portabilité, la VoIP ou les standards centraux de réseaux de centres de santé expliquent beaucoup de cas.
3. **Même numéro sur plusieurs structures sans lien** (adresses ou raisons sociales différentes dans la même publication) : « numéro partagé avec N autres cabinets ».
4. **Portable donné comme numéro de structure** (06/07) : « numéro de portable : peut-être personnel ». Dans les données actuelles, l'ancien cabinet du Dr Gestin, un centre de santé, a un numéro en 06.
5. **Désaccord registre / Ameli** pour la même structure : afficher les deux, en indiquant lequel est utilisé.

Ne modifie pas la fiabilité de l'événement : elle porte sur le mouvement, pas sur le numéro. Ajoute dans le Lisez-moi une phrase rappelant qu'aucun contrôle automatique ne garantit que le numéro répond ni que c'est le bon cabinet.

## 4. Définition de la date

- Dans « Terrain », la colonne de date s'appelle **« Vu le »**.
- Dans le Lisez-moi, la définition devient : « Date à laquelle le changement est apparu dans le registre public des professionnels de santé. Le changement réel a eu lieu avant, souvent plusieurs semaines avant. » N'écris pas « nos registres » : le registre est public, et la formule ferait croire que l'outil a vérifié lui-même.
- Si l'outil a mesuré le retard du registre (le Guide parle de 2 semaines à plusieurs mois pour les sociétés), donne cet ordre de grandeur dans la définition. N'invente pas de chiffre.
- Quand Sirene donne une date de création d'établissement, elle est plus proche du moment réel : vérifie qu'elle apparaît dans « Événement » ou « Que faire » en version courte (« société créée le 25/08/2026 »).

## 5. Regroupement par lieu dans « À faire » (profil « Terrain »)

Constat : quatre lignes pour la même adresse (92 avenue du Docteur Donat, Cagnes-sur-Mer, SELARL Arenas Dentistes : Drs Diss, Amram, Razel, Birault), deux pour Le Cannet (Drs Lopes et Mendes). Pour le prospecteur, c'est une seule visite.

- Dans « À faire », regrouper sur une seule ligne les mouvements qui ont **le même événement, le même sous-type et la même adresse** dans l'export.
- La colonne « Praticien » liste les noms (« Dr Antoine DISS, Dr Fabien AMRAM, Dr Justine RAZEL, Dr Laurine BIRAULT »). L'action est écrite une fois, au pluriel ou au nom du cabinet.
- Traçabilité : la colonne masquée garde tous les `id_mouvement` de la ligne (séparés par un caractère clair). Le Lisez-moi explique que « Détail » contient une ligne par praticien.
- Option à exposer dans le profil (activée dans « Terrain », désactivée dans « Complet »).

## 6. Ordre des lignes et texte des événements dans « À faire »

- **Ordre** : trier par priorité (1, puis 2, puis 3), puis par distance croissante, puis par date la plus récente. Aujourd'hui, les départs sont en tête alors que l'action est souvent « Sinon : rien à faire ». Mettre à jour la mention « les départs d'abord » dans le Lisez-moi.
- **Départs sans action pour un non-client** : ils restent dans « À faire » (le client doit voir qu'un de ses cabinets bouge), mais ils viennent après les opportunités. C'est ce que donne déjà le tri par priorité.
- **Texte court** : dans « À faire », la colonne « Événement » tient en une phrase d'environ 150 caractères au maximum. Les listes longues vont dans « Détail complet ». Exemple pour le CDS Polyvalent Vauban : « Le centre de santé a quitté le registre ; 13 praticiens concernés, la plupart exercent ailleurs (voir Détail). » au lieu de la liste actuelle des 13 praticiens.

## 7. Actions et zone de livraison

- Une action du type « le suivre à [nouvelle adresse] » ne doit être proposée que si la nouvelle adresse est dans le rayon configuré.
- Sinon : « Si c'est votre client : faire le point sur les travaux en cours ; il part exercer hors de votre zone (Mallemort, 158 km). » C'est le cas du Dr Maravel aujourd'hui.

## 8. Vocabulaire et phrase pour citer la source

- Dans « À faire », les actions, les événements et le Lisez-moi : remplacer « RPPS », « Sirene », « CNAM » par des termes simples (« registre public des professionnels de santé », « répertoire officiel des entreprises », « annuaire santé de l'Assurance maladie »). Le sigle peut figurer une fois entre parenthèses dans le Lisez-moi. Le Guide et le profil « Complet » peuvent garder les sigles.
- Dans la section « Avant de contacter » du Lisez-moi, ajouter une phrase type que le prospecteur peut dire au téléphone pour citer la source. Exemple : « J'ai vu dans l'annuaire public des professionnels de santé que vous vous étiez installé au Cannet, et je voulais me présenter. » Signale dans ton compte rendu que la formulation sur la source et le droit d'opposition devra être validée par quelqu'un qui connaît le RGPD.

---

## Hors périmètre (ne pas faire maintenant, mais ne pas fermer la porte)

- Import de la liste de clients du labo pour pré-remplir « Votre client ? ».
- Format d'alerte par e-mail court (une installation ou une reprise dans la zone = un message).
- Toute modification de la détection ou de la classification des mouvements.

## Critères d'acceptation

À vérifier en régénérant l'export du 16/12/2026 (zone de 40 km autour de Cagnes-sur-Mer, 17 lignes) :

1. **« Complet »** donne les mêmes colonnes, en-têtes et lignes que l'export actuel, plus les nouvelles informations des § 2 et § 3.
2. **« Terrain »** est le profil proposé par défaut. « À faire » contient les colonnes du tableau du § 1, dans cet ordre, avec les libellés indiqués. `id_mouvement` est présente et masquée.
3. **Ordre** : « À faire » commence par les installations de priorité 1 (Le Cannet). Le départ du CDS Polyvalent Vauban n'est plus en tête.
4. **Le Cannet** (Drs Lopes et Mendes) : une seule ligne, deux noms. « Tél. ancien cabinet » = 04 87 83 03 02. L'action explique que ce numéro sert à obtenir les nouvelles coordonnées.
5. **Cagnes-sur-Mer, 92 avenue du Docteur Donat** : une seule ligne, quatre noms. « Tél. ancien cabinet » = 04 92 14 51 45.
6. **CDS Polyvalent Vauban** (Nice) : « Info téléphone » signale l'indicatif d'une autre région pour 04 42 45 06 06. L'événement tient en une phrase courte.
7. **Dr Houri** : l'action ne propose plus le 04 42 45 06 06 sans mise en garde.
8. **Dr Maravel** : l'action ne propose plus de « le retrouver » à Mallemort, elle indique qu'il part hors de la zone.
9. **Dr Gestin** : `telephone` est rempli, donc « Tél. ancien cabinet » reste vide dans « À faire ». Dans « Complet », l'ancien numéro (06…) porte la mention « numéro de portable ».
10. **Lisez-moi** : la section « Colonnes » ne liste que les colonnes exportées, sous leur libellé. La définition de « Vu le » est mise à jour. Aucun texte ne renvoie à une colonne absente.
11. **Profils** : on peut dupliquer « Terrain », retirer une colonne non obligatoire, en réordonner une, enregistrer, puis retrouver ce profil depuis la page Historique et depuis la page Configurateur. Il est impossible de retirer `id_mouvement` ou les colonnes de suivi.

## Compte rendu attendu

À la fin, résume :
- ce qui a été fait ;
- ce qui a été adapté par rapport à ce document, et pourquoi ;
- ce qui reste à décider (notamment la phrase sur la source des données et la table des préfixes téléphoniques utilisée) ;
- le résultat de chaque critère d'acceptation.