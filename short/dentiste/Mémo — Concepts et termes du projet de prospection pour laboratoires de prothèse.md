# Mémo — Concepts et termes du projet de prospection pour laboratoires de prothèse dentaire

Nov 20, 2026 · @Hima

> **Obsolète (22/11/2026).** Ce mémo décrit la v2 du dossier (pack clé en main DFY, labo responsable de traitement et vous sous-traitant). La v4.1 (`projet.md`) vend un fichier configurable et des contenus ; vous êtes fournisseur de données, sans envoi au nom du labo. Mémo à refaire.

## Vue d'ensemble

Le projet vend à un laboratoire de prothèse dentaire une campagne de prospection locale prête à poster, construite à partir de données publiques, pour l'aider à gagner de nouveaux cabinets dentaires clients. Le verdict du document source est **GO sous conditions** : on vend d'abord (préventes), on construit ensuite.

Tous les termes de ce mémo s'enchaînent selon la même logique en sept maillons :

1. **Le marché** : un laboratoire (le client) cherche des chirurgiens-dentistes (les prescripteurs), surtout ceux qui s'installent ou reprennent un cabinet.
2. **Les données** : le RPPS, complété par le BODACC et le FINESS, permet de repérer et de qualifier ces dentistes.
3. **La méthode** : comparer deux extractions du RPPS, noter chaque cabinet, personnaliser les messages, mesurer les résultats.
4. **L'offre** : un service clé en main (DFY), vendu en pack de lancement puis en suivi mensuel.
5. **Le droit** : la loi anti-cadeaux (rien n'est offert au dentiste) et le RGPD (le labo est responsable de traitement, vous êtes sous-traitant).
6. **La validation** : des préventes avant toute construction, avec un seuil de décision chiffré.
7. **Le modèle économique** : un statut de micro-entreprise, un encaissement par virement ou carte, un objectif de 500 € par mois.

Chaque entrée ci-dessous donne la définition, le rôle dans le projet et les liens avec les autres notions. Les mots en gras renvoient à une autre entrée du mémo. Les affirmations que le document source marque comme **hypothèse** n'ont pas de source : elles sont à tester, pas à tenir pour acquises.

## 1. Le métier et le marché

Ces termes disent qui achète, qui est visé et pourquoi le moment compte.

- **Laboratoire de prothèse dentaire (labo)** : entreprise qui fabrique, sur prescription, des couronnes, bridges et appareils. *Rôle :* c'est le **client** du projet, celui qui paie le pack et le suivi. *Liens :* il cherche des **dentistes** ; il est presque toujours une **TPE** ; son gérant est l'**acheteur**.
- **Prothésiste dentaire** : le professionnel qui travaille dans le labo. Son métier correspond au **ROME J1410** et à la certification **RNCP42629**. *Rôle :* le projet part de ses compétences en stratégie commerciale, en business plan et en fidélisation.
- **Acheteur (gérant du labo)** : le propriétaire d'un labo indépendant de 3 à 8 personnes, supposé signer seul (**hypothèse** à tester). *Rôle :* c'est lui qu'on appelle pendant la **validation**. *Liens :* il compare votre prix à un fichier à 79 € chez les **concurrents** ; une partie d'entre eux prépare plutôt sa sortie (cession).
- **Chirurgien-dentiste / cabinet dentaire (prescripteur)** : il prescrit les prothèses et choisit ses labos. Il travaille en moyenne avec 2,5 labos (étude de 2018, ancienne), ce qui rend réaliste de se faire référencer en plus. *Rôle :* c'est la cible de la prospection. *Liens :* il est listé dans le **RPPS** ; la **loi anti-cadeaux** protège son indépendance ; il est fidèle à ses labos, donc les conversions sont lentes.
- **Installation / reprise** : un dentiste ouvre un cabinet ou rachète une clientèle. *Rôle :* c'est le moment où il choisit ou renouvelle ses labos, donc le bon moment pour le démarcher. *Liens :* se détecte par le **diff d'extractions** du **RPPS** et par les cessions du **BODACC**.
- **CFAO / numérique** : conception et fabrication assistées par ordinateur, dont le scan intra-oral. *Rôle :* c'est le cadre de la certification **RNCP42629** (prothésiste dentaire numérique) ; le projet ne vend pas de CFAO.
- **TPE** : très petite entreprise. 88 % des labos en sont (Xerfi/UNPPD). *Rôle :* explique pourquoi le gérant décide seul et manque de temps pour prospecter. *Liens :* lien direct avec le coût du temps du gérant dans le **ROI**.
- **Contexte du secteur** : 3 140 labos en 2023 contre 3 800 en 2015 ; 31 % des labos envisagent de vendre (baromètre 3D Dental Labs). *Rôle :* le marché se concentre, donc les labos survivants ont besoin de clients ; mais une partie des acheteurs est en sortie.

## 2. Les référentiels et sources de données

Le projet ne crée aucune donnée : il assemble des registres publics. Chaque source a une force et une limite.

- **RPPS (Répertoire Partagé des Professionnels de Santé)** : registre officiel de tous les professionnels de santé, géré par l'**ANS**. Une extraction publique est téléchargeable sur data.gouv.fr. *Rôle :* c'est la source principale, car elle qualifie chaque praticien (mode d'exercice, genre d'activité, spécialité, lieu). *Limite :* aucune date d'installation ni de fin d'activité ; le champ « Code département » est vide (on utilise le code postal ou le code commune). *Liens :* sert au **diff d'extractions** ; crée une obligation de **responsable de traitement** (**RGPD**) ; les fichiers concurrents viennent plutôt de **Sirene**.
- **ANS (Agence du Numérique en Santé)** : l'agence qui gère le **RPPS** et publie ses CGU. **DSFT** : le document technique qui décrit les colonnes de l'extraction (version 3.1). *Rôle :* c'est la référence pour savoir quel champ utiliser ; l'ANS peut ajouter des colonnes, donc le code doit le tolérer.
- **CPS (carte de professionnel de santé)** : carte du praticien, renouvelée automatiquement tous les 3 ans. *Rôle :* sa date de début semblait un indicateur de nouveauté, mais c'est un **mauvais proxy** : on ne l'utilise pas.
- **FINESS** : répertoire des établissements de santé. *Rôle :* sert à distinguer un cabinet d'un centre de santé, via le FINESS du site d'exercice. *Liens :* se joint au **RPPS** par le **SIRET** ou le FINESS du site.
- **Sirene / SIRET / NAF** : Sirene est le répertoire des entreprises de l'INSEE. Le SIRET identifie un établissement. Le code NAF 8623Z désigne l'activité dentaire. *Rôle :* les fichiers vendus par les **concurrents** en dérivent ; ils décrivent l'entreprise, pas le praticien (libéral ou salarié, remplaçant, spécialité). C'est ce que le **RPPS** apporte en plus.
- **BODACC (Bulletin Officiel des Annonces Civiles et Commerciales)** : journal des annonces légales d'entreprises (créations, cessions, radiations), édité par la DILA, avec une API gratuite sous Licence Ouverte 2.0. *Rôle :* donne un signal daté d'ouverture, de reprise ou de fermeture d'un cabinet, qui complète le **RPPS** sans date. *Limites non vérifiées :* le filtrage par NAF 8623Z et son délai par rapport au **RPPS**. *Liens :* alimente le **score de priorité** ; contient des données personnelles (**RGPD**), donc pas de diffusion brute.
- **ROME J1410 / RNCP42629** : la fiche métier France Travail « Prothèses dentaires » et la certification de niveau 6 « Prothésiste dentaire numérique », enregistrée jusqu'au 17/07/2029. *Rôle :* c'est le point de départ du projet : il vérifie que l'idée correspond bien à cette compétence (correspondance jugée plausible). *Liens :* définit le public du **labo** et du **prothésiste**.

## 3. L'offre et la méthode

Le document source l'affirme : on ne vend pas la donnée, on vend l'exécution de la prospection.

- **DFY (Done For You)** : service clé en main, où le client reçoit le résultat et non un outil à manier. *Rôle :* c'est la nature de l'offre ; la donnée n'est qu'un ingrédient. *Liens :* c'est ce qui différencie le projet des **concurrents**, qui vendent des fichiers.
- **Offre gratuite** : un CSV des derniers nouveaux praticiens d'un département, plus un kit d'exemple (1 courrier, 1 email, 1 script). *Rôle :* prouver la qualification **RPPS** au gérant, avec **sa** zone réelle. *Liens :* elle s'adresse au labo, jamais au dentiste, pour respecter la **loi anti-cadeaux**.
- **Pack de lancement** : achat ponctuel à 300 € HT (test entre 250 et 400 €). Il contient la liste qualifiée (P1), les courriers (P2), le script d'appel (P3), le tableau de suivi (P4), le kit RGPD (P5) et le devis ou la facture (P6). *Liens :* c'est ce qu'on prévend ; il nourrit la majeure partie du revenu dans les scénarios.
- **Suivi mensuel** : abonnement de 79 à 99 € HT par mois. Il contient la liste des changements du mois (S1), les brouillons (S2), le tableau mis à jour (S3), le rapport d'une page (S4), la liste d'opposition (S5) et la facture (S6). *Liens :* il dépend du **churn** ; son usage récurrent est jugé faible (2 567 primo-inscriptions en 2025 pour 49 913 praticiens en exercice, dentistes fidèles), donc le pack passe d'abord.
- **Qualification** : tri individuel des prospects (libéral ou salarié, hors remplaçants, spécialité, cabinet ou centre). *Rôle :* c'est l'avantage réel face aux fichiers de **Sirene**. *Liens :* utilise les champs du **RPPS** et du **FINESS**.
- **Diff d'extractions** : comparaison de deux extractions du **RPPS** à deux dates ; un praticien présent dans la seconde et absent de la première est probablement un nouvel installé. *Rôle :* remplace la date d'installation que le **RPPS** ne donne pas. *Précision :* il faut archiver chaque extraction dès maintenant, sans quoi il n'y a pas d'historique à comparer.
- **Score de priorité** : note qui classe les cabinets à démarcher en premier. *Liens :* intègre le signal du **BODACC**, la distance depuis le labo et le statut (nouveau, existant, déménagé).
- **Attribution** : savoir quel courrier a produit quelle demande, par un code à citer, un QR code ou la question « comment nous avez-vous connus ? ». *Rôle :* sans elle le **ROI** ne se démontre pas, donc l'abonnement se résilie. *Liens :* le QR code et la page dédiée viennent après les premières ventes ; leur exemption CNIL n'est pas vérifiée, donc pas de pixel de suivi.
- **Concurrents** : easyfichiers, ADNMK, Ideactif-MD, Bases & Fichiers, fichierentreprise.fr vendent des fichiers ; easyfichiers annonce même un critère « Période de Création » et cible les laboratoires. *Rôle :* la nouveauté de la donnée n'est donc plus un différenciateur ; seule l'exécution l'est. *Point ouvert :* une contradiction non résolue sur la présence de ce critère dans le configurateur.
- **MVP (produit minimum viable)** : la plus petite version qui permet de vendre, ici environ 2 jours de travail (pipeline de données, score, gabarits, devis). *Liens :* il n'est construit qu'après les **préventes**.

## 4. Le cadre juridique

Deux règles façonnent toute l'offre : ne rien donner au dentiste, et traiter correctement les données personnelles. Aucun point n'est jugé fatal, mais plusieurs exigent un avocat avant la première campagne livrée.

- **Loi anti-cadeaux** : elle interdit aux prothésistes de proposer ou procurer des avantages aux chirurgiens-dentistes. L'arrêté du 07/08/2020 fixe les seuils de valeur négligeable : échantillon 20 € (3 par an), fournitures 20 € par an, autre produit ou service 20 € par an, repas 30 € (2 par an). *Rôle :* interdit tout cadeau, tout « premier cas offert » et tout audit gratuit au dentiste. *Liens :* explique que l'**offre gratuite** s'adresse au labo ; une remise via une convention écrite (L1453-6 3°) est une piste, **à faire valider par un avocat**.
- **Risque du prestataire** : aucun texte trouvé ne vise un prestataire qui rédige pour un labo sans avantage. *Rôle :* il faut confirmer que le service n'est pas un avantage « indirect ». *Liens :* c'est un point que l'avocat doit trancher, en même temps que le périmètre de la **loi anti-cadeaux**.
- **RGPD** : règlement européen sur les données personnelles. Un nom de dentiste dans le **RPPS** ou le **BODACC** est une donnée personnelle, même à usage professionnel. *Liens :* il structure les entrées qui suivent.
- **Responsable de traitement** : celui qui décide du but et des moyens d'un traitement. *Rôle :* le labo l'est pour ses campagnes ; selon les CGU de l'Annuaire Santé, le réutilisateur du **RPPS** le devient aussi, d'où l'obligation de citer la source « RPPS » et sa date, de tenir un registre et de conserver 3 ans.
- **Sous-traitant (contrat art. 28)** : celui qui traite des données pour le compte d'un responsable, sous contrat écrit. *Rôle :* c'est votre place par rapport au labo (**hypothèse** à valider). *Liens :* le contrat est à valider par un avocat avant la première campagne.
- **Intérêt légitime** : base légale qui permet la prospection B2B sans consentement préalable, si le message est en rapport avec la profession du destinataire. *Rôle :* c'est ce qui autorise le courrier à un dentiste. *Liens :* suppose l'**information (art. 14)** et l'**opt-out**.
- **Information (art. 14)** : obligation de dire à la personne qu'on détient ses données, d'où elles viennent et comment s'opposer. *Rôle :* c'est le cœur du kit RGPD (P5), avec la source et la date du **RPPS**.
- **Opt-out et liste d'opposition** : droit de s'opposer à la prospection postale B2B ; la liste d'opposition (S5) recense les cabinets qui ne veulent plus être contactés. *Rôle :* sans elle, le suivi mensuel enfreint le **RGPD**.
- **CNIL** : l'autorité qui contrôle le RGPD. *Rôle :* ses règles expliquent l'absence de pixel d'email (consentement requis en 2026) et l'incertitude sur la mesure d'audience par **QR code**.

## 5. La validation et les chiffres

Le projet est une hypothèse qu'on teste avant de la construire. Ces termes disent comment, et avec quels chiffres.

- **Hypothèse** : affirmation sans source, marquée en gras dans le document source. *Rôle :* chaque hypothèse est un risque à tester. Les six principales, par risque décroissant : le consentement à payer ; l'avantage face à easyfichiers ; le volume actionnable (au moins 1 décideur indépendant par mois et par département hors métropoles) ; la conversion des cabinets ; la validation juridique ; la rétention de l'abonnement.
- **Prévente** : vendre avant de construire, par un lien de paiement ou un devis signé. *Rôle :* elle prouve le **consentement à payer** sans risquer le temps de développement. *Liens :* c'est la condition du « GO sous conditions ».
- **Consentement à payer** : le prix qu'un client accepte réellement de payer. *Point faible :* aucune agence spécialisée pour labos ne publie de prix ; les repères viennent de la prospection externalisée (350 à 500 € HT par jour de téléprospection). *Liens :* il fixe le **pack** à 250–400 € et le **suivi** à 79–99 €.
- **GO / AJUSTER / STOP** : la règle de décision sur 14 jours. **GO** si au moins 3 préventes sur 30 conversations ; **AJUSTER** pour 1 ou 2 (changer offre ou prix, puis 15 nouveaux appels) ; **STOP** pour 0. Arrêt aussi si moins de 1 décideur actionnable par mois hors métropoles (jours 1 et 2).
- **ROI (retour sur investissement)** : ce que le labo gagne par rapport à ce qu'il paie. *Rôle :* le temps gagné seul est négatif (−54 € par an) ; le ROI ne vient que des cabinets gagnés. *Liens :* il dépend de l'**attribution** et d'une marge de 35 % non sourcée.
- **Seuil de rentabilité** : nombre de cabinets gagnés qui rembourse le service. Il est de 0,30 cabinet par an pour le suivi seul et de 0,37 pour pack plus suivi, soit un retour en 3,6 à 4,5 mois après un cabinet gagné, pour une marge d'environ 3 990 € par an sur 11 400 € de chiffre d'affaires (exemple unique).
- **Churn** : part des abonnés qui résilient chaque mois. *Rôle :* scénario de base à 6 %, test de résistance à 10 %. *Liens :* il détermine le nombre d'abonnés du **suivi** ; les dentistes fidèles rendent le risque réel.
- **Objectif de revenu et scénarios** : 500 € par mois, atteint avec 2 packs dans le mois ou 1 pack plus 2 à 3 abonnés. Sur 12 mois, le chiffre d'affaires est d'environ 6 100 € (prudent), 20 180 € (base) et 44 110 € (optimiste). *Liens :* le flux de **packs** pilote surtout le résultat ; le scénario optimiste dépasse la franchise de TVA.

## 6. Le statut et le paiement

Ces termes cadrent l'encaissement et la facturation. Le document les présente comme des pistes, pas comme un conseil.

- **Micro-entreprise** : statut simplifié avec plafond de chiffre d'affaires de 83 600 € pour les services en 2026. *Liens :* le scénario optimiste (environ 44 100 €) reste sous ce plafond. Le taux de cotisations sociales n'est pas vérifié, donc les revenus nets sont indiqués avant cotisations.
- **Franchise de TVA** : seuil de 37 500 € en dessous duquel on ne facture pas de TVA. *Liens :* le scénario optimiste le dépasse, ce qui oblige à facturer la TVA.
- **Facturation électronique** : réception obligatoire depuis le 01/09/2026 ; émission obligatoire pour les TPE et micro-entreprises au 01/09/2027. *Rôle :* le devis et la facture (P6, S6) doivent être compatibles.
- **SEPA (virement ou prélèvement)** : mode d'encaissement préféré, sans frais de carte.
- **Stripe** : paiement par carte. 1,5 % + 0,25 € pour une carte EEE standard ; 2,8 % + 0,25 € pour une carte premium ou d'entreprise, taux retenu dans les calculs. *Liens :* sur un pack de 300 € par carte d'entreprise, les frais sont d'environ 8,65 €.
- **Affranchissement** : lettre verte à 1,52 € en 2026 et 1,67 € au 01/01/2027. *Liens :* refacturé au réel au client (**hypothèse**) ; environ 114 € pour 68 lettres en 2027.

## 7. Carte des liens

&#91;embedded content: carte des liens · 4 acteurs, 3 appuis, 1 porte de validation\]

Lecture : le labo paie une offre DFY qui s'exécute par la méthode (diff **RPPS**, score, attribution) et cible les dentistes ; leurs commandes démontrent le ROI. Les données alimentent la méthode, le droit borne l'offre et le paiement encaisse le labo. La validation teste l'ensemble avant toute construction.

### Points fragiles à retenir

- **Différenciation** : easyfichiers annonce un critère « Période de Création » ; seule l'exécution distingue l'offre.
- **Consentement à payer** : non prouvé, aucun prix publié pour des services destinés aux labos.
- **Droit** : périmètre anti-cadeaux et contrat de sous-traitance à faire valider par un avocat avant la première campagne livrée.
- **Données** : délai du **BODACC** par rapport au **RPPS** non vérifié ; archiver chaque extraction dès maintenant.
- **Rétention** : l'abonnement doit tenir au-delà de 4 mois sans cabinet gagné.
