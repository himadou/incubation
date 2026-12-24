# Plan : trouver des labos testeurs et leur faire juger les données et le fichier (24/12/2026)

**But.** Savoir si les **données sont justes et utiles**, et si le **format du fichier** convient à un labo. On demande aussi un **avis sur le prix**, mais **on ne vend rien dans cette phase** : ni offre, ni devis.

| Phase | Question | Fin |
|---|---|---|
| **1. Test (ce plan)** | Les données sont-elles bonnes ? Le fichier est-il facile à utiliser ? Le prix paraît-il normal ? | 10 testeurs et les critères de la section 5 atteints |
| **2. Vente (`plans/plan-vente-labos.md`)** | Les labos paient-ils ? | 3 préventes sur 30 conversations (dossier) |

Les testeurs de la phase 1 **ne comptent pas** dans les 30 conversations : on leur demande un avis, pas un achat.

**Principe.** On travaille par **cycles d'une zone** : 1 zone, 10 labos contactés, 3 testeurs au plus, les mêmes 5 changements à juger. On répète le cycle sur une autre zone.

Ce plan remplace le parcours de `docs/evaluation-labos.md` et reprend l'idée des 5 lignes de `plans/plan-evaluation-labos.md` (suspendu en v5.3). Tout est envoyé à la main. Les seuils et les durées sont des **hypothèses**, à corriger après le premier cycle.

## Les 4 étapes dans l'outil

**Historique** → choisir la commune → « Voir les messages » → choisir l'étape. Les messages (courriel et LinkedIn) et le fichier Excel s'adaptent. Le traitement des données ne change pas : seul ce qui sort change.

| Étape | Messages | Excel | Avant d'envoyer |
|---|---|---|---|
| **1. Premier contact** | Résumé de la zone : nombres et communes | Aucun | Rien de plus |
| **2. Autre zone**, si personne ne répond « oui » | Le même résumé, pour une autre commune | Aucun | Rien de plus |
| **3. Test**, après un « oui » | 5 changements **sans nom**, 4 questions | Terrain **sans nom** | Page d'information en ligne |
| **4. Fichier complet**, si le labo est prêt à payer | Les mêmes changements, cabinets **nommés**, sans prix | Terrain complet | Page en ligne, dentistes nommés informés, avis d'un avocat conseillé |

« Sans nom » : tout cabinet devient « Cabinet dentaire » (ou « Centre de santé dentaire »), sociétés comprises, et la colonne « Praticiens du cabinet » disparaît. L'adresse et le téléphone fixe restent : ils peuvent encore mener au dentiste, donc la page reste nécessaire. Non validé juridiquement.

Ce plan couvre les étapes 1 à 3 de l'outil. L'étape 4 appartient à la phase de vente. Les étapes numérotées de la section 3 sont celles du cycle, pas celles de l'outil.

## 1. Ce qui change par rapport à votre idée

| Votre étape | Décision | Pourquoi |
|---|---|---|
| 1-2. Trier l'historique par lieu, prendre le lieu qui a le plus d'événements | **Gardé comme point de départ, avec un contrôle de zone** | Le lieu le plus actif n'est pas toujours une bonne zone. Argentan est 5e au tri par lieu, mais n'a que 3 signaux livrables et 4 labos à 40 km |
| 2. Garder le code postal du lieu pour la suite | **Gardé** : les messages parlent de la zone (« à moins de 5 km de Cagnes-sur-Mer »), et non « de votre labo » | Les mêmes textes servent à tous les labos de la zone, sans ressaisir le code postal de chacun |
| 3. « Labos à proximité » | **Gardé** | |
| 4. Messages proposés | **Chiffres gardés, demande changée** : « oui » fait envoyer les 5 changements, au lieu de lancer un appel de 20 minutes. Puis un appel aux labos qui n'ont pas répondu | Un appel de 20 minutes est beaucoup demander dans un premier message. Voir 5 cabinets de sa zone donne envie et n'engage à rien |
| 5. Envoyer les données à vérifier | **5 lignes dans le message, quatre questions courtes, fichier Excel joint** | Le message se lit sur un téléphone ; le fichier montre le produit |
| (nouveau) | **Le labo utilise le fichier devant vous, pendant l'appel** | Un avis écrit (« c'est clair ») ne montre pas s'il sait s'en servir |
| (nouveau) | **Vous vérifiez les lignes avant l'envoi** | 150 des 190 signaux valables en France sont « à confirmer », une catégorie juste environ **une fois sur deux** dans nos mesures. Sans tri, le labo verrait surtout nos erreurs |

## 2. Avant le premier cycle (une seule fois)

- [ ] **Décider pour la page d'information.** Le test envoie des changements sans nom, mais avec l'adresse et le téléphone fixe, qui peuvent mener au dentiste. La page publique prévue par D18 n'est pas en ligne (`[bon_usage] url` est vide). Conseil : la publier avant le premier envoi de l'étape 5 (`uv run prospection page-information`). Le résumé de zone (étape 4 du cycle) peut partir avant : il ne contient que des nombres. Non validé juridiquement.
- [ ] **Faire un essai à blanc** du courriel de test (section 4) avec une personne hors projet, sur son téléphone et sans explication. Réussi si elle répond seule, sans demander ce qu'il faut faire.
- [ ] **Vérifier les 6 fiches sans date** de la page Conversations : supprimer celles qui sont des essais.
- [ ] **Attendre la fin des fêtes** : premier envoi à partir du 05/01/2027.

## 3. Le cycle, étape par étape

### Étape 1 : choisir la zone

1. **Historique** → « Mettre à jour ».
2. « France entière », puis « Trier par lieu ». Relever un lieu en tête de liste.
3. Saisir son code postal, choisir la commune, rayon 40 km.
4. **Export XLSX** → version « Client », profil « Terrain ». Compter les lignes de la feuille « Signaux ».
5. Garder la zone si elle passe les deux contrôles, sinon prendre le lieu suivant :

| Contrôle | Seuil | Raison |
|---|---|---|
| Signaux dans l'export | **8 ou plus** | Il en faut 5 bons après vérification |
| Labos à 40 km (étape 2) | **20 ou plus** | Il faut 10 labos à contacter |

**Zones mesurées le 24/12/2026** (rayon 40 km, labos certains ou probables, hors groupes) :

| Ordre | Zone (centre, code INSEE) | Signaux | Labos | Avis |
|---|---|---|---|---|
| 1 | Cagnes-sur-Mer (06027) | 14 | 113 | **Commencer ici** : bon volume, taille facile à gérer |
| 2 | Aix-en-Provence (13001) | 12 | 136 | Bonne zone |
| 3 | Paris 18e (75118) | 34 | 496 | La plus riche. La garder pour après le premier cycle |
| 4 | Nîmes (30189) | 8 | 62 | Juste au seuil, tous « à confirmer » |
| 5 | Rezé, près de Nantes (44143) | 8 | 42 | Juste au seuil, tous « à confirmer » |
| Non | Toulouse, Bordeaux, Montpellier, Argentan | 3 à 5 | 4 à 85 | Trop peu de signaux aujourd'hui |

L'historique n'a que 5 semaines : d'autres zones devraient passer le seuil avec le temps. Refaire le contrôle à chaque cycle.

### Étape 2 : choisir 10 labos

1. Dans l'historique, cliquer sur **« Labos à proximité »** sur une ligne du lieu choisi. Le bouton n'existe pas sur les départs.
2. Garder les labos **à 20 km ou moins** du centre : les 5 mêmes lignes resteront proches de chacun.
3. Préférer les labos « certains », avec des salariés. Écarter ceux déjà contactés (filtre « statut »).
4. Cocher 10 labos → **« Ajouter à Prospects »**, motif : `Cycle 1 Cagnes`.
5. Pour chacun, trouver le prénom du gérant et **un seul** canal : courriel publié par le labo, sinon LinkedIn. Les noter dans Prospects, avec la source de l'adresse. Noter aussi le **téléphone fixe publié par le labo**, pour l'appel de l'étape 4.

### Étape 3 : préparer les 5 lignes

À faire **avant** les premiers messages, pour répondre le jour même à un « oui ». Une seule préparation sert aux 3 testeurs de la zone.

1. L'outil a déjà choisi 5 lignes, les plus sûres d'abord : **Historique** → « Voir les messages » → « 3. Test ». Leur nom et leur fiabilité sont affichés au-dessus, pour vous seul. Ajouter **3 remplaçantes** prises dans l'export de l'étape 1, dans le même ordre.
2. Vérifier chacun en 2 à 3 minutes : [annuaire Ameli](https://annuairesante.ameli.fr/), [Annuaire des entreprises](https://annuaire-entreprises.data.gouv.fr/). Pas de site de cabinet ni de page de rendez-vous : la page d'information promet de ne pas croiser les données avec des sites web. Ameli seul ne suffit pas pour écrire « confirmé » : il est alimenté par le RPPS. Ne pas appeler le cabinet.
3. Noter **confirmé**, **douteux** ou **faux** pour les 8. Ce résultat mesure la qualité réelle de l'outil : ne pas l'oublier.
4. Garder **5 lignes** : jamais une « faux », 2 « douteux » au plus, 3 du même type au plus. Pour remplacer une ligne, modifier le texte copié.
5. Moins de 5 lignes possibles : ne pas lancer cette zone.

### Étape 4 : envoyer le premier message

1. **Historique** → zone du cycle → **« Voir les messages »** → « 1. Premier contact ». Si « Accroche faible » s'affiche, changer de zone.
2. Copier et envoyer : le texte est prêt, **il ne manque que le destinataire**.
   - **Courriel** : l'objet, puis le courriel (bouton de copie sur chaque texte).
   - **LinkedIn** : la note d'invitation, puis le « message après acceptation ».
3. **Prospects** → « Nouvelle conversation » pour chaque labo. Remplir le canal, `prochaine_action` = relancer, `date_relance` = 3 jours ouvrés après un courriel, 7 jours après un message LinkedIn. **Laisser `date` vide pendant toute la phase 1** : une date compte dans les 30 conversations de vente.

Le message donne les chiffres de la zone, propose de voir 5 changements (« oui ») et annonce que vous cherchez 3 labos. Un compte de 1 ou 2 n'y figure pas. Les 50 % de réduction n'y sont plus : ils viennent dans le remerciement après le test, pour ne pas fausser la réponse sur le prix.

**Rythme** : 5 labos, puis les 5 autres deux jours après. **Arrêter à 3 « oui »** : le courriel annonce 3 labos par zone.

| Réponse | Que faire |
|---|---|
| « oui » | Étape 5, le jour même |
| Une question | Y répondre, puis proposer le test |
| Rien après 3 jours ouvrés | **Appeler le labo** (ci-dessous). C'est la seule relance |
| « STOP » ou refus | Prospects → « Refuse d'être recontacté », le jour même |

**L'appel de relance (2 minutes)**

Le courriel part d'abord : le labo a déjà vu les chiffres de sa zone, et l'appel a une raison. On n'appelle à froid que les labos sans courriel ni LinkedIn.

```text
Bonjour, Ibrahim Soumana. Je vous ai écrit mardi au sujet des changements
dans les cabinets dentaires autour de votre labo. Je vous dérange ?

Je prépare un service pour les labos et je cherche 3 testeurs dans votre zone.
Je ne vous vends rien aujourd'hui : je vous envoie 5 changements, vous me dites
lesquels vous intéressent et lesquels vous connaissiez déjà. Je vous les envoie ?
```

| Réponse | Que faire |
|---|---|
| « Oui » | Confirmer l'adresse courriel, passer à l'étape 5 |
| « Allez-y maintenant » | Lire les 5 lignes et noter ses réponses |
| « Pas le temps » | Demander quand rappeler, une seule fois |
| « Comment avez-vous eu mon numéro ? » | Dire où il est publié, et proposer de ne plus appeler |
| « Non » | Remercier, noter la raison. S'il ne veut plus être contacté : « Refuse d'être recontacté » |
| Répondeur | Un seul message court, puis arrêt |

Appeler soi-même, sur le fixe du labo, aux heures de bureau. Ne pas utiliser `relances-telephone` ni `relances-courriel` : leurs textes décrivent l'ancienne offre.

**Sans numéro de téléphone** : une seule relance écrite, 7 jours après, avec la « relance unique » de l'outil, par courriel ou LinkedIn.

### Étape 5 : envoyer le test

1. Inscrire l'envoi au journal des livraisons, pour pouvoir prévenir ce labo si un cabinet s'oppose. `06027` est le code INSEE de la commune (tableau de l'étape 1), pas le code postal :

   ```bash
   uv run prospection signaux --commune 06027 --rayon 40 --sans-nom --client "NOM DU LABO" --commande "test cycle 1"
   ```

2. Vérifier que les 5 lignes du message sont toujours dans ce fichier : une opposition ou une date dépassée les en retire.
3. **Historique** → « Voir les messages » → « 3. Test » : copier l'objet et le courriel, ou le message LinkedIn. **Joindre le fichier produit au point 1**, au profil Terrain. Le bouton « Fichier Excel sans nom » donne le même contenu, mais n'inscrit rien au journal.

### Étape 6 : appeler et tester le fichier

20 minutes au plus. Le labo a déjà reçu le fichier : lui demander de l'ouvrir, sans explication.

**A. Les données (7 minutes).** S'il a répondu par écrit, ne pas reposer les mêmes questions : confirmer seulement les lignes NON ou « ? » (« Et C, ça ne vous intéresse pas, ou c'est faux ? »). Sinon, lire les 5 lignes et poser les questions 1 et 2 du mail. Ensuite :

1. « Pour les cabinets que vous connaissiez : comment et quand l'avez-vous appris ? »
2. « Pour ceux que vous voulez contacter : que feriez-vous, et quand ? »
3. « Et la ligne fausse : que savez-vous de ce cabinet ? »

**B. Le fichier (9 minutes).** Le labo l'ouvre et dit tout haut ce qu'il voit. Ne pas l'aider : ses hésitations sont le résultat.

1. « Quel cabinet appelleriez-vous en premier ? » Noter le temps et ce qu'il regarde.
2. « Que feriez-vous exactement pour ce cabinet ? »
3. « Quelles colonnes ne vous servent pas, ou ne sont pas claires ? »
4. « Que manque-t-il pour vous en servir lundi matin ? » S'il demande les noms, noter s'il s'en servirait vraiment ou s'il appellerait de toute façon le cabinet.
5. « Vous préférez ce fichier, ou une courte liste dans un courriel comme les 5 lignes ? »

S'il ne peut pas ouvrir le fichier pendant l'appel : poser les questions 3 à 5 par courriel, et compter le test de format comme non fait.

**C. Le prix (4 minutes), toujours à la fin**, quand il a vu les données et le fichier.

1. S'il a donné un prix par écrit : « Vous m'aviez dit … €. Après avoir vu le fichier, vous diriez pareil ? » Sinon, poser la question 3 du mail et le laisser répondre **avant** de donner un chiffre.
2. « Je pense à 29 € HT par mois. Qu'en pensez-vous ? » Noter sa réaction mot pour mot, sans défendre le prix.
3. « Puis-je vous recontacter quand le service sera prêt ? »

S'il veut s'abonner tout de suite, le noter et le rappeler en premier en phase 2.

**10 jours plus tard**, une seule question : « Avez-vous contacté un de ces cabinets ? Que s'est-il passé ? »

## 4. Le test : 5 lignes, quatre réponses courtes

**Principe.** Le message demande le minimum :

| Question | Ce qu'elle mesure |
|---|---|
| 1. Lesquels contacter ? | L'intérêt |
| 2. Lesquels déjà connus ? | La nouveauté, et l'exactitude des lignes connues |
| 3. Quel prix par mois ? | La valeur qu'il y voit |
| 4. Le fichier est-il clair, que manque-t-il ? | Le format du fichier Excel |

L'outil écrit ce message (`src/prospection/message_test.py`). Exemple inventé :

```text
Objet : Nouveau cabinet à Antibes, nouveau titulaire à Cannes… le saviez-vous ?

Bonjour,

Comme convenu, voici 5 changements dans les cabinets dentaires de votre zone. Depuis le 19/11, le registre
public montre notamment 8 nouveaux cabinets ouverts et 8 déménagements ou nouveaux lieux d'exercice à moins
de 40 km de Cagnes-sur-Mer (06800).

NOUVEAU CABINET : un cabinet vient d'apparaître à cette adresse
A. Cabinet dentaire, 10 rue des Oliviers à Antibes (6 km)
B. Cabinet dentaire, 3 place du Marché à Grasse (17 km)

NOUVEAU TITULAIRE : un dentiste reprend le cabinet ou en devient titulaire
C. Cabinet dentaire, 8 rue du Port à Cannes (12 km)

DÉMÉNAGEMENT : le cabinet s'est installé à une nouvelle adresse
D. Cabinet dentaire, 45 avenue des Pins à Nice (9 km)
E. Cabinet dentaire, 20 rue de la Gare à Nice (9 km)

Les distances partent de Cagnes-sur-Mer (06800). Pendant ce test, je ne transmets pas le nom des cabinets
ni des dentistes.

Quatre réponses courtes me suffisent :

1) Lesquels auriez-vous envie de contacter ?
2) Lesquels connaissiez-vous déjà ?
3) Recevoir ces changements chaque mois pour votre zone : quel prix vous semblerait normal ?
4) Le fichier Excel joint reprend tous les changements de la zone : est-il clair, et que lui manque-t-il ?

Par exemple :
1) A et C
2) B
3) ... € par mois
4) Clair, ou pas clair : il manque ...

« Aucun » ou « je ne sais pas » me vont aussi. Si un changement vous semble faux, dites-le-moi.
```

**Dès sa réponse**, répondre par une seule question : « Merci ! Je peux regarder le fichier de votre zone avec vous. Quel moment vous arrangerait pour un appel de 20 minutes au plus ? » Un refus est acceptable. Ajouter que les labos testeurs auront 50 % de réduction au lancement.

**Comment le message est construit**

- **Le signal d'abord** : son nom, sa définition en quelques mots, puis les cabinets concernés. Un signal qui revient n'est expliqué qu'une fois.
- **Les plus sûrs en tête** : confirmé par Sirene, lu au registre, puis à confirmer ; à égalité, le plus proche. Un groupe prend la place de sa ligne la plus sûre. 3 lignes du même type au plus.
- La fiabilité n'est pas écrite dans le message : elle influencerait la réponse. Elle est dans le fichier joint.
- Pas de prix donné en exemple : il serait recopié.
- Si le labo a dit « oui » par courriel, répondre dans le même fil et garder l'objet existant.
- Accepter toute réponse claire, même incomplète. Sans réponse après 4 jours, proposer le test par téléphone. Ne pas relancer deux fois.
- Moins de 3 changements à juger : l'outil n'écrit pas de message. Avec 3 ou 4, il l'écrit, mais le plan demande 5 lignes.

**La grille (pour vous, jamais envoyée au labo)**

| Code | Réponse au mail |
|---|---|
| APPEL | Citée en 1, pas en 2 |
| CONNU | Citée en 2 (ajouter « + » si elle est aussi en 1 : il veut quand même contacter le cabinet) |
| NON | Citée ni en 1 ni en 2, s'il a répondu aux deux questions |
| FAUX | Signalée comme fausse |
| ? | Il n'a pas répondu à l'une des deux questions, ou ne sait pas |

CONNU et FAUX renseignent sur **l'exactitude**, APPEL et NON sur **l'intérêt**. Un labo ne peut pas confirmer un changement qu'il ignorait : votre vérification de l'étape 3 couvre ces lignes.

Un labo qui répond au mail mais refuse l'appel compte donc dans la valeur, la nouveauté et le prix. Il ne manque que l'usage réel du fichier.

## 5. Évaluer les résultats

### Pour une ligne

| Réponse | Exactitude | Valeur | Suite |
|---|---|---|---|
| APPEL | Selon votre vérification | **Forte** | Demander à J+10 s'il a contacté le cabinet |
| CONNU | Juste | Faible : il est déjà informé | Demander comment et quand il l'a su |
| NON | Selon votre vérification | Nulle | Demander pourquoi (type, distance, taille) |
| FAUX | À revérifier : un signalement n'est pas une preuve | Nulle | Si confirmé, noter la cause |
| ? ou rien | Inconnue | Inconnue | Compter « sans avis », jamais « inutile » |

### Pour un labo

| Résultat | Lecture | Suite |
|---|---|---|
| 2 APPEL ou plus, et 1 FAUX confirmé au plus | **Données utiles** | Demander s'il accepte d'être recontacté en phase 2 |
| 3 CONNU ou plus | Bien informé sur les nouveaux cabinets | Parler plutôt du suivi de ses clients |
| 1 APPEL | Mitigé | Demander ce qui rendrait les autres lignes utiles |
| 0 APPEL | Défavorable | Demander pourquoi, remercier, ne pas insister |
| 2 FAUX confirmés ou plus | Problème de données | Trouver la cause et corriger avant le cycle suivant |

Si plusieurs cas s'appliquent, les FAUX confirmés passent en premier.

### Pour le fichier

| Critère | Réussi si | Sinon |
|---|---|---|
| **Trouver par qui commencer** | Il choisit un cabinet seul en moins d'une minute | Revoir l'ordre des lignes et les premières colonnes |
| **Savoir quoi faire** | Il décrit une action juste sans aide | Revoir « Événement » et « Que faire » |
| **Comprendre** | 2 colonnes au plus jugées inutiles ou peu claires | Les retirer ou les renommer |
| **Se servir du fichier** | Rien de bloquant ne manque | Noter le manque, mot pour mot |

Modifier le format quand **2 testeurs sur 3** signalent le même problème, pas sur un seul avis.

### Pour le prix

| Réaction à 29 € HT par mois | Noter |
|---|---|
| Son propre prix est de 29 € ou plus, ou il demande quand commencer | **Accepté** |
| « Oui, si… » | **Sous condition**, avec la condition exacte |
| Trop cher, ou son prix est plus bas | **Refusé**, avec son prix |
| « Je ne sais pas » | **Sans avis** |

C'est une opinion, pas un achat : elle aide à fixer le prix à tester en phase 2, elle ne prouve pas que le labo paierait.

### Pour l'ensemble, après 10 testeurs

| Mesure | Calcul | Objectif | Sinon |
|---|---|---|---|
| **Valeur** (principale) | APPEL / lignes classées (sans les « ? ») | 1 sur 3 ou plus | Revoir les types de changements proposés |
| **Exactitude de l'outil** | Confirmés / candidats vérifiés à l'étape 3 | 7 sur 10 ou plus | Revoir les règles, ou écarter les « à confirmer » |
| **Exactitude vue par le labo** | CONNU / (CONNU + FAUX confirmés) | 8 sur 10 ou plus | Chercher la règle en cause |
| **Nouveauté** | (APPEL + NON) / lignes classées (sans les « ? ») | Plus de la moitié | Miser sur le suivi des clients |
| **Facilité** | Tests répondus / tests envoyés | Plus de la moitié | Passer à 3 lignes |
| **Prix proposé par le labo** | Prix du milieu parmi les réponses au mail | À observer | Comparer à 29 € avant la phase 2 |
| **Prix à 29 €** | Accepté ou sous condition / testeurs interrogés pendant l'appel | La moitié ou plus | Revoir le prix ou le contenu avant la phase 2 |
| **Accroche** | « oui » / labos contactés, **par écrit et par téléphone séparément** | À observer | Changer un seul élément du message par cycle |
| **Usage réel** | Cabinets contactés à J+10 / APPEL | À observer | Un APPEL sans suite n'est qu'une intention |
| **Format** | Testeurs qui réussissent les 2 premiers critères du fichier / testeurs qui l'ont ouvert | 7 sur 10 ou plus | Corriger le fichier, puis retester |

10 testeurs donnent 50 lignes au plus, et 3 testeurs d'une même zone jugent les mêmes : ce sont des ordres de grandeur. Un « c'est intéressant » ne compte dans aucune mesure.

## 6. Répéter le cycle

### Liste à cocher (à copier pour chaque cycle)

```text
CYCLE n° __   Zone : ____________  CP ______  INSEE ______   Début : __/__

J0   [ ] Historique mis à jour, zone contrôlée : __ signaux (8+), __ labos (20+)
     [ ] 10 labos ajoutés à Prospects, motif « Cycle __ »
     [ ] 8 candidats vérifiés : __ confirmés, __ douteux, __ faux ; 5 lignes retenues
J1   [ ] 5 premiers messages envoyés (étape « 1. Premier contact »)
J3   [ ] 5 messages suivants
     [ ] À chaque « oui » : test envoyé le jour même, inscrit au journal
J4   [ ] Appels aux 5 premiers sans réponse
J8   [ ] Appels aux 5 suivants ; relances écrites des labos sans téléphone (J8, J10)
     [ ] Appels de test faits, fiches Conversations remplies
J20  [ ] Question « avez-vous contacté un cabinet ? »
     [ ] Bilan ajouté au tableau de suivi, UNE chose à changer au prochain cycle
```

Un cycle dure environ 3 semaines. Le suivant peut démarrer dès les relances envoyées.

### Où noter

Page **Conversations**, une fiche par labo contacté :

| Champ | Contenu |
|---|---|
| `date` | **Toujours vide en phase 1** ; écrire le jour de l'appel dans `notes` |
| `notes` | Toujours sous cette forme : `C1 \| oui par téléphone \| A appel, B connu, C non, D appel, E faux \| prix 20 € \| appel 12/01 \| fichier : 40 s, action juste \| J+10 : 1 contacté` |
| `utile`, `manque` | Ses mots |
| `reaction_prix` | Son prix par écrit, puis après le fichier, puis sa réaction à 29 €, mot pour mot |
| `prevente`, `montant` | Vides : phase 2 |

Garder dans `data/conversations/` le texte des 5 lignes de chaque cycle, avec votre vérification : sans lui, les lettres ne veulent plus rien dire. Ne pas le mettre dans git.

### Tableau de suivi (comptes seulement, sans nom de labo)

| Cycle | Zone | Labos contactés | Oui par écrit | Oui par téléphone | Tests répondus | APPEL | CONNU | NON | FAUX confirmés | Vérifiés justes (sur 8) | Fichier réussi | Prix accepté | Changement pour la suite |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | | | | | | |
| 2 | | | | | | | | | | | | | |
| 3 | | | | | | | | | | | | | |

### Quand décider

- **Après le cycle 1** : corriger le déroulé et les problèmes évidents du fichier.
- **Après 10 testeurs** (environ 4 zones ; 5 passent le seuil aujourd'hui) : lire la section 5.
  - Valeur, exactitude (les deux) et format atteints : lancer le **plan de vente** (`plans/plan-vente-labos.md`), en commençant par les testeurs qui ont accepté d'être recontactés.
  - Un objectif manqué : corriger, puis refaire un cycle sur une nouvelle zone.
  - Valeur manquée malgré des données justes : les changements de cabinets n'intéressent pas assez. Revoir l'offre avant de vendre.

## 7. Premier cycle proposé

| Date | Action |
|---|---|
| 28/12 au 04/01 | Section 2, puis zone de Cagnes-sur-Mer : 10 labos et 5 lignes prêts |
| 05/01/2027 | Recontrôler les 5 lignes, envoyer les 5 premiers messages |
| 07/01 | 5 messages suivants |
| 08/01 et 12/01 | Appels aux labos qui n'ont pas répondu |
| 25/01 | Bilan du cycle 1. Lancer Aix-en-Provence dès le 14/01 si le déroulé fonctionne |
