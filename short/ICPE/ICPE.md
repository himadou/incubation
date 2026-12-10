# Pack « Pré-inspection ICPE » pour déchèteries – projet et plan de mise en œuvre

Version du Dec 8, 2026. Ce document décrit le projet, la façon de le construire et la façon de le tester sur le terrain.

## 1. L'idée en une phrase

Pour une déchèterie donnée, l'outil rassemble automatiquement ce que l'administration a déjà publié sur ce site et le transforme en **dossier de travail prêt à l'emploi**. Le responsable n'a plus qu'à vérifier sur place et à signer.

La règle de partage est simple : **l'IA prépare, l'humain décide.**

## 2. Le problème à résoudre

Une déchèterie publique est une *installation classée pour la protection de l'environnement* (ICPE), sous la rubrique 2710 de la nomenclature :

- **2710-2** pour les déchets non dangereux (bennes de bois, gravats, encombrants…) ;
- **2710-1** pour les déchets dangereux (peintures, solvants, huiles…).

Elle doit donc respecter des règles précises, fixées par deux arrêtés ministériels :

- l'arrêté du 26 mars 2012 (rubrique 2710-2) ;
- l'arrêté du 27 mars 2012 (rubrique 2710-1).

Ces règles portent par exemple sur les consignes d'exploitation, le stockage des déchets dangereux, la défense contre l'incendie et le dossier administratif à tenir à jour.

Aujourd'hui, pour savoir où il en est, le responsable doit lui-même aller chercher et croiser :

- les textes qui s'appliquent à **son** site, selon son régime (déclaration, enregistrement, autorisation) et ses quantités autorisées ;
- les rapports d'inspection déjà publiés sur son site, et les points restés ouverts ;
- les nouvelles obligations. Exemple : depuis le 1er juillet 2024, les déchèteries sous le régime de l'enregistrement doivent avoir un **plan de défense contre l'incendie**.

C'est long, dispersé et fastidieux. Pourtant, les manques sont fréquents et sanctionnés :

- en Occitanie, une campagne de 70 inspections inopinées en 2025 sur les installations de déchets, déchèteries comprises, a relevé 294 non-conformités. Parmi elles, 44 portaient sur le plan de défense contre l'incendie et 40 sur les consignes d'exploitation et de sécurité ;
- des collectivités ont reçu des mises en demeure pour leurs déchèteries.

## 3. Pour qui ?

- **Acheteur principal** : la collectivité qui gère les déchèteries (communauté de communes, agglomération ou syndicat de déchets). On en compte environ 1 270 en France, pour environ 4 600 déchèteries publiques. L'interlocuteur est le **responsable du service déchets ou du réseau de déchèteries**.
- **Acheteur secondaire** : l'entreprise privée qui exploite des déchèteries pour le compte d'une collectivité. Elle a aussi intérêt à être en règle, car la justice peut la considérer comme exploitant de fait en cas d'infraction.
- **Utilisateur sur le terrain** : l'agent ou le chef de déchèterie (le métier visé par le titre professionnel RNCP35234). Il réalise les vérifications sur place.

## 4. Ce que contient le pack

Le pack est livré par e-mail sous la forme de deux fichiers : un document Word ou PDF, et un fichier Excel de suivi. Il ne demande ni compte ni logiciel à installer.

| Partie | Ce qu'elle apporte | Ce que fait le responsable |
| --- | --- | --- |
| 1. Fiche d'identité du site | Rubriques, régime, volumes et tonnages autorisés, arrêtés préfectoraux publiés | Vérifie que la situation réelle correspond |
| 2. Liste des obligations applicables | Chaque exigence avec son article de référence et une case « conforme / à corriger » | Coche sur place |
| 3. Points ouverts des inspections passées | Constats, demandes de l'inspecteur et délais, repris des rapports publiés | Priorise les actions |
| 4. Contrôle des déchets dangereux | Volume des bacs déclaré par le site, comparé à la quantité maximale autorisée (rubrique 2710-1) | Ajuste le stockage ou la fréquence d'enlèvement |
| 5. Trame du plan de défense contre l'incendie | Structure exigée par l'article 22-1, préremplie avec les données connues | Complète, valide, transmet au SDIS |
| 6. Pièces manquantes du dossier ICPE | Liste des documents exigés par l'article 3 et ce qui semble manquer | Rassemble les pièces |

Chaque ligne du pack **cite sa source** (article de l'arrêté, rapport d'inspection et date). C'est ce qui rend la vérification rapide : on contrôle une liste sourcée au lieu de chercher soi-même.

**Ce que le pack ne fait pas** : il ne déclare pas le site conforme et ne remplace ni la visite sur place ni la signature de l'exploitant. Cet exploitant reste juridiquement responsable.

## 5. D'où viennent les données

Le pack n'utilise que des données publiques, avec un seul petit formulaire facultatif.

| Source | Ce qu'on y prend | Accès |
| --- | --- | --- |
| Géorisques, fiche de chaque installation | Rubriques, régime, volumes autorisés, dates et liens des rapports d'inspection, arrêtés publiés | Page publique, export Excel, archive ZIP des documents |
| API Géorisques | Liste des installations par commune (code INSEE) | Ouverte, sans clé, jusqu'à 1 000 requêtes par minute |
| Rapports d'inspection (PDF) | Constats numérotés, références réglementaires, suites et délais | Téléchargement public |
| Légifrance et AIDA (INERIS) | Textes des arrêtés du 26 et du 27 mars 2012 | Public |
| Annuaire des déchèteries SINOE (data.gouv.fr) | Liste des sites et des collectivités, pour la prospection | Open data |
| Formulaire facultatif (5 minutes) | Volume des bacs de déchets dangereux, plan sommaire du site | Rempli par le client |

Limite connue : certains sites n'ont aucun rapport publié. Pour eux, le pack ne s'appuie que sur les arrêtés ministériels.

## 6. Qui fait quoi : l'IA et l'humain

| Étape | L'IA | L'humain |
| --- | --- | --- |
| Trouver les textes et les rapports du site | Collecte et classe | – |
| Extraire les constats des rapports | Lit, extrait, date | Contrôle en cas de doute |
| Construire la liste des obligations | Associe chaque exigence à son article | Vérifie sur place |
| Calculer la capacité en déchets dangereux | Calcule à partir du formulaire | Valide les volumes |
| Préparer le plan incendie | Prérempli la structure | Complète, décide, transmet |
| Conclure sur la conformité | **Ne le fait pas** | Décide et signe |

Pendant les premiers mois, le fondateur relit chaque pack (1 à 2 heures) avant envoi.

## 7. Comment le construire

### Chaîne de traitement (version 1, faisable en 72 heures)

1. **Lister les sites** : appeler l'API Géorisques par code INSEE et garder les installations de rubrique 2710.
2. **Récupérer la fiche du site** : situation administrative, liste des inspections, arrêtés, puis téléchargement des rapports PDF.
3. **Extraire les constats** de chaque rapport : numéro, point de contrôle, référence réglementaire, constat, suite proposée et délai. Les rapports suivent un format assez régulier, mais qui varie selon les DREAL. Prévoir des tests sur plusieurs régions.
4. **Base de règles** : découper les arrêtés du 26 et du 27 mars 2012 en exigences unitaires (une ligne par exigence, avec son article) et indiquer à quel régime chacune s'applique.
5. **Croiser** le régime du site, les exigences applicables et les constats ouverts.
6. **Calcul déchets dangereux** : somme des volumes des bacs déclarés, comparée à la quantité autorisée.
7. **Générer** le document Word ou PDF et le fichier Excel, en citant la source de chaque ligne.
8. **Relecture humaine**, puis envoi par e-mail.

### Veille automatique (version 2)

- Chaque semaine, enregistrer une copie de la fiche Géorisques de chaque site suivi.
- Comparer avec la semaine précédente. Si un **nouveau rapport** apparaît, extraire les constats et envoyer une alerte avec les délais.
- Au fil du temps, cet historique devient un **observatoire des constats en déchèterie** : points les plus contrôlés et tendances par région.

### Choix techniques simples

- Le traitement tourne en local : script Python, extraction PDF, génération des fichiers Word et Excel.
- Le modèle de langage sert à lire les rapports et à rapprocher les constats des articles. Les calculs et la liste des exigences restent en règles fixes, donc vérifiables.
- Pas d'interface web au départ : le client reçoit seulement des fichiers.

## 8. L'offre

- **Gratuit, pour toujours** : un pack par site, construit uniquement à partir des données publiques, et un bulletin trimestriel des constats d'inspection en déchèterie.
- **Pack payant** : environ 190 à 250 € par site, ou environ 900 € pour un réseau de 6 sites au plus. Il comprend le formulaire, le contrôle des déchets dangereux, la trame du plan incendie et la relecture.
- **Abonnement annuel** (dans un second temps) : alertes à chaque nouveau rapport publié et mise à jour du pack.
- **Version en marque blanche** pour les bureaux d'études, qui l'utilisent dans leurs propres audits.
- **Garantie** : si le pack ne fait pas gagner le temps promis, il est remboursé et le client le garde.

**Repères de prix** : le pack coûte moins qu'une journée de consultant (un indépendant en environnement facture autour de 280 € par jour). Les études et audits de déchèteries achetés par les collectivités se chiffrent, eux, en dizaines de milliers d'euros. Le pack ne remplace pas un audit complet : il en prépare la partie documentaire.

## 9. Pourquoi l'achat est simple

- **Pas d'appel d'offres** : depuis le 1er avril 2026, une collectivité peut acheter un service de moins de 60 000 € HT sans publicité ni mise en concurrence. Le Conseil d'État a confirmé ce seuil le 19 octobre 2026.
- **Pas de vote du conseil** : la plupart des intercommunalités et des syndicats délèguent à leur président la signature des marchés de petit montant (article L5211-10 du CGCT). Cela se vérifie pour chaque prospect dans sa délibération de délégations, publiée en ligne.
- **Paiement rapide** : une collectivité doit payer sous 30 jours.

## 10. Quand vendre : les moments déclencheurs

Un site sous le régime de l'enregistrement n'est inspecté qu'environ tous les 7 ans. Il ne faut donc pas tout miser sur « préparez votre inspection ». Les vrais déclencheurs :

1. **Un rapport vient d'être publié** avec des constats et des délais de 1 à 6 mois. C'est le moment le plus fort, et la veille automatique le détecte.
2. **Un changement de régime**, par exemple le passage de la déclaration à l'enregistrement.
3. **Une nouvelle obligation**, comme le plan de défense contre l'incendie.
4. **Une campagne régionale d'inspection**, comme celle sur le risque incendie en Occitanie, qui se poursuit en 2026, ou l'action nationale 2026 sur les installations de déchets.
5. **Un réseau de nombreux sites** : avec 7 à 15 déchèteries, l'une d'elles est inspectée à peu près chaque année.
6. **La préparation d'un audit** ou le renouvellement d'un contrat d'exploitation.

## 11. Comment trouver les clients

- **Liste des prospects** : croiser l'annuaire SINOE des déchèteries et les sites de rubrique 2710 qui ont un rapport publié.
- **Premier contact utile** : chaque e-mail contient le pack gratuit du site du prospect, déjà construit. Le message est factuel et reste privé.
- **Règles de prospection** : un e-mail envoyé à une adresse professionnelle est autorisé s'il concerne le métier du destinataire, s'il indique l'origine des données et s'il offre un moyen simple et gratuit de ne plus recevoir de message. Vérifier les pages de la CNIL avant le lancement.
- **Relais** : AMORCE (763 collectivités adhérentes), FNADE (entreprises privées du déchet) et les bureaux d'études, en partenaires.
- **Bouche-à-oreille** : le responsable transmet le pack à sa direction et à l'élu, souvent en charge de plusieurs sites.

## 12. Les concurrents et les alternatives

| Alternative | Ce qu'elle fait | Ce qui manque |
| --- | --- | --- |
| Faire soi-même | Gratuit | Long ; dépend de l'expérience de la personne |
| Bureau d'études | Audit complet avec visite | Cher ; acheté rarement, souvent avec un programme de travaux |
| AIDA (INERIS), gratuit | Liste des textes par rubrique | Rien de propre au site : ni constats, ni quantités |
| Logiciels de veille réglementaire (QHSE.ai, CEBIOS, KAiSA, Nimonik…) | Veille générale, audits | Pas de pack par site tiré des rapports Géorisques |
| Logiciels de déchèterie (Symetri, Tradim, Okapia…) | Accès, pesée, facturation, registres | Pas d'analyse des inspections |
| Outil CNPP + Batifire | Plans de défense incendie | Générique ; accompagné de formations payantes |
| Assistant IA généraliste | Rédige vite | Ne va pas chercher ni citer les rapports du site |

**Ce qui distingue le pack** : il est propre à chaque site, il cite chacune de ses sources et il relie les constats publiés aux articles des arrêtés.

## 13. Les risques et les réponses

| Risque | Réponse |
| --- | --- |
| Beaucoup de constats demandent des travaux, pas des documents | Présenter le pack comme un outil de tri et de priorisation, pas comme une mise en conformité complète |
| Les collectivités achètent plutôt des audits complets | Vendre le pack comme préparation d'audit, et le proposer aux bureaux d'études en marque blanche |
| Inspections rares par site | Vendre au moment des déclencheurs (section 10), et en priorité aux réseaux de plusieurs sites |
| Méfiance envers l'IA ou crainte pour la responsabilité | Chaque ligne est sourcée ; le pack n'affirme jamais la conformité ; l'exploitant signe |
| Réutilisation des rapports publiés | Vérifier la licence de réutilisation de Géorisques ; retirer les noms de personnes ; contact privé et factuel |
| Sites sans rapport publié | Pack fondé sur les arrêtés seuls, plus le formulaire |

## 14. Ce qui reste à vérifier

- **Le temps réellement gagné** par un responsable. C'est la donnée la plus importante, car elle prouve le retour sur investissement.
- **Le prix d'un audit de déchèterie** par site. Les montants de Haute-Corrèze et de DECOSET n'ont pas été trouvés.
- **Le nombre de sites de rubrique 2710** ayant un rapport publié en 2024-2026, avec des constats ouverts.
- **Le délai réel** pour obtenir un bon de commande de quelques centaines d'euros.

## 15. Plan de mise en œuvre

### Semaine 1 : mesurer le marché

1. Extraire de Géorisques tous les sites de rubrique 2710 de deux départements, puis compter ceux qui ont un rapport en 2024-2026.
2. Lire 50 rapports et noter les constats, les mises en demeure et les délais.
3. Télécharger le dossier de consultation de DECOSET (date limite le 10/12/2026) pour connaître le périmètre et les prix d'un audit ICPE.
4. Demander les montants attribués à Haute-Corrèze (données DECP sur data.gouv.fr, ou demande d'accès aux documents).

### Semaines 2 et 3 : construire la version 1 et faire les pilotes

1. Construire la chaîne décrite en section 7.
2. Produire le pack, d'abord à la main, pour 3 sites qui ont des constats ouverts. Commencer par l'Occitanie.
3. Demander à chaque responsable combien de temps il aurait passé sans le pack, et combien avec.

### Semaine 4 : prévendre

1. Proposer un pack réseau payant, avec garantie de remboursement, à l'un des trois responsables.
2. Valider la commande par bon de commande. Un simple entretien ne compte pas comme validation.
3. Appeler 5 responsables de service déchets et 5 responsables de sites privés : qui signe une commande de 250 €, et en combien de temps ?

### Mois 2 et 3 : lancer

1. Envoyer 100 packs gratuits ciblés sur les sites qui ont un rapport récent.
2. Mettre en route la veille hebdomadaire et le premier bulletin trimestriel.
3. Rencontrer deux bureaux d'études pour la marque blanche.

### Indicateurs à suivre

- Taux de réponse aux e-mails avec pack gratuit.
- Taux de conversion en commande payante.
- Temps gagné déclaré par les responsables.
- Délai entre le premier contact et le bon de commande.
- Temps de relecture du fondateur par pack.

## 16. Petit lexique

- **ICPE** : installation classée pour la protection de l'environnement. Activité encadrée par la loi parce qu'elle peut présenter des risques.
- **Rubrique 2710** : catégorie de la nomenclature ICPE qui concerne les déchèteries.
- **Déclaration, enregistrement, autorisation** : les trois régimes ICPE, du plus léger au plus exigeant.
- **DREAL** : service de l'État qui inspecte les ICPE.
- **Mise en demeure** : ordre du préfet de se mettre en conformité dans un délai donné.
- **Plan de défense contre l'incendie** : document qui décrit l'organisation et les moyens en cas d'incendie, transmis aux pompiers (SDIS).
- **Dossier installation classée** : ensemble des documents que l'exploitant doit tenir à jour et présenter à l'inspecteur.
- **Exploitant** : personne ou organisme juridiquement responsable du site.

## 17. Sources principales

- Fiche RNCP35234 : https://www.francecompetences.fr/recherche/rncp/35234/
- Arrêté du 26/03/2012 (2710-2) : https://aida.ineris.fr/node/27345 ; article 22-1 (plan incendie) : https://aida.ineris.fr/node/41951
- Arrêté du 27/03/2012 (2710-1) : https://www.legifrance.gouv.fr/loda/id/LEGITEXT000025691614
- Exemple de fiche Géorisques : https://www.georisques.gouv.fr/risques/installations/donnees/details/0006301138
- Bilan de la campagne incendie, DREAL Occitanie : https://www.occitanie.developpement-durable.gouv.fr/IMG/pdf/bilan\_ar\_incendie\_ttrd.pdf
- Bilan 2025 de l'inspection des installations classées : https://www.ecologie.gouv.fr/sites/default/files/documents/06072026\_BilanInspectionsClassees\_2026.pdf
- Seuil de 60 000 €, décision du Conseil d'État : https://www.conseil-etat.fr/fr/arianeweb/CE/decision/2026-10-19/513188
- Délégations au président d'EPCI (exemple ValOrizon) : https://www.valorizon.com/wp-content/uploads/DL2026\_09\_02-Delegations-du-CS-au-President.pdf
- Annuaire des déchèteries SINOE : https://www.data.gouv.fr/datasets/sinoe-r-annuaire-des-decheteries-dma
- Prospection B2B, CNIL : https://cnil.fr/fr/cnil-direct/question/2002
