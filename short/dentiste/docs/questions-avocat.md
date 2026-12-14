# Questions pour l'avocat — fichier de cabinets dentaires

Préparé le 22/11/2026, mis à jour le 14/12/2026 (dossier v4.14, §3.14 « Risques juridiques », §7 « Ce qui n'a pas pu être vérifié »). Aucune vente n'a eu lieu : la consultation doit précéder la première vente (§6). Les questions sont classées par priorité ; chacune rappelle les faits utiles et ce qui est fait aujourd'hui par prudence.

**Question la plus importante : la réutilisation des téléphones de l'annuaire santé Ameli (A3 bis).** C'est désormais la source de la plupart des téléphones livrés : sans elle, le fichier n'aurait un téléphone que pour 19,8 % des sites en France, contre 79,8 % avec.

## Contexte en une page

- **Activité.** Micro-entrepreneur (entreprise individuelle, franchise de TVA). Je vends un **fichier des cabinets dentaires** d'une zone choisie par le client (départements ou rayon autour d'un code postal ; national seulement sur licence) : cabinets individuels, cabinets de groupe, sociétés d'exercice et centres de santé, avec adresse, type, praticiens (prénom, nom), date d'apparition dans mes données, SIRET, et le téléphone ou l'e-mail de la structure quand ils existent, chacun avec sa source. Trois formules : achat ponctuel (39 à 89 € HT), abonnement ou alerte (19 à 29 €/mois), licence multi-clients sur devis.
- **Clients.** Laboratoires de prothèse dentaire, agents et commerciaux du dentaire, freelances et prestataires de prise de rendez-vous, agences. Ils prospectent eux-mêmes les cabinets. **Je n'appelle ni n'écris à aucun dentiste**, ni en leur nom ni au mien.
- **Sources (données publiques).** RPPS – Annuaire Santé (ANS, Licence Ouverte 2.0), téléchargé et **archivé chaque jour** pour dater les apparitions ; **annuaire santé Ameli** (CNAM, Licence Ouverte 2.0) pour les téléphones absents du RPPS ; FINESS (flux quotidien de l'ANS) pour les centres de santé et leur organisme gestionnaire ; API Recherche d'entreprises (Sirene) pour retrouver des SIRET ; BODACC archivé et mesuré en interne, **jamais livré**. Exclus : adresses MSSanté, Google, Pages Jaunes, Doctolib, annuaire de l'Ordre, Facebook, LinkedIn, adresses devinées, lecture des sites de cabinets.
- **Vérification à la main.** Quand une règle automatique refuse un rapprochement, une personne peut le confirmer ; la valeur est alors livrée avec une confiance plus faible (B), sa source et sa date. Aujourd'hui : 331 téléphones, tous issus d'Ameli.
- **Couverture en téléphone** (sites distincts, France, mesurée le 23/11/2026) : 19,8 % avec le RPPS, la propagation, Sirene et FINESS ; 78,4 % avec Ameli ; 79,8 % avec les vérifications à la main.
- **Livrés avec le fichier.** 3 courriers modèles sans aucune offre ni avantage pour le dentiste, un tableau de suivi, un **kit d'information et d'opposition** (mention art. 14 à reprendre, procédure d'opposition, règles de contact, rappel anti-cadeaux, fiche de registre type). Une **liste d'opposition commune** est appliquée à chaque fichier livré.
- **Ma propre prospection** (vers les labos, agents, prestataires) : LinkedIn, courriel, téléphone ; SMS seulement après une conversation.

## A. À trancher avant la première vente

### A1. Mon statut au regard du RGPD
1. Suis-je bien **responsable de traitement** de la base que je constitue et vends, et mes clients responsables **distincts** de leur propre prospection (pas de co-responsabilité, pas de sous-traitance) ? Le dossier s'appuie sur les recommandations CNIL du 12/06/2024, que je n'ai lues qu'à travers une synthèse.
2. La base légale **intérêt légitime** (art. 6.1.f) tient-elle pour la constitution et la **vente** du fichier ? Pouvez-vous valider ou rédiger l'**analyse d'intérêt légitime** ?
3. Faut-il une **analyse d'impact (AIPD)** ? Environ 30 000 structures et leurs praticiens, données professionnelles, aucune donnée de santé, archivage quotidien.
4. Quel **registre des traitements** dois-je tenir (constitution de la base, vente, ma propre prospection, opposition) ?

### A2. Information individuelle des praticiens (art. 14)
5. Comment remplir l'obligation d'information envers des milliers de praticiens dont je ne contacte aucun ? Pistes du dossier : **page publique d'information** (source par champ, finalité, durée, opposition) et **e-mail d'information annuel** aux adresses détenues (≈ 5 % des sites). L'exception d'« effort disproportionné » (art. 14.5.b) peut-elle s'appliquer au reste ?
6. Les clients reprennent une mention art. 14 au premier contact (kit d'information et d'opposition joint). Le texte vous convient-il ?

### A3. Réutilisation des sources
7. **RPPS / Annuaire Santé** : la Licence Ouverte 2.0 et les CGU de l'Annuaire Santé autorisent-elles la **revente** d'un fichier dérivé à des fins de prospection ? Je n'ai **pas lu la charte de réutilisation du RPPS** : pouvez-vous en vérifier les conditions ? Mentions faites aujourd'hui : « Source : RPPS – Annuaire Santé » et la date de l'extraction sur chaque fichier.
8. **Sirene / opposition à la diffusion commerciale.** 55 structures (sur 3 départements mesurés) appartiennent à une unité légale qui s'oppose à la diffusion commerciale de ses données Sirene. Aujourd'hui je ne livre pas le SIRET retrouvé, mais le cabinet reste dans le fichier (ses données viennent du RPPS). Faut-il **exclure tout le cabinet** ?
9. **FINESS** et **BODACC** : conditions de réutilisation ; pour le BODACC (archivé en interne, non livré), l'avertissement de la DILA sur les données personnelles impose-t-il une durée de conservation ou un tri des annonces retirées ?

### A3 bis. Téléphones de l'annuaire santé Ameli et vérification à la main
10. **Revente des téléphones Ameli.** L'annuaire santé Ameli (CNAM) est publié sur data.gouv.fr sous Licence Ouverte 2.0, en application de l'article L1461-2 du code de la santé publique. La page du jeu de données indique qu'il « contient des informations à caractère personnel relatives aux professionnels de santé » et que sa réutilisation « est soumise au respect de la réglementation relative à la protection de la vie privée » ; d'après cette page, l'annuaire a pour finalité l'information des assurés (art. L162-1-11 du code de la sécurité sociale). Fichier des dentistes : 45 454 lignes, dont 31 243 avec un téléphone, et environ 1 000 mobiles (publication du 09/11/2026). Questions :
   - la **revente** de ces numéros à des tiers, **pour la prospection** B2B des cabinets, est-elle compatible avec la finalité de l'annuaire (art. 6.4 RGPD) et avec la Licence Ouverte ?
   - faut-il **exclure les mobiles** (06/07), qui sont souvent personnels ?
   - quelle mention de source et quelle information art. 14 ? Aujourd'hui chaque numéro porte sa source (`source_telephone` = annuaire santé Ameli) et la date de publication.
   - je n'ai **pas lu d'éventuelles conditions propres à l'annuaire** (site ameli.fr) en plus de la licence du jeu de données : pouvez-vous les vérifier ?
11. **Exactitude du rapprochement.** Le fichier Ameli n'a pas de numéro RPPS : je rapproche par nom, premier prénom et code postal, puis l'adresse doit concorder avec celle du RPPS ; une structure qui reçoit plusieurs numéros différents n'en reçoit aucun, sauf s'il y a **un seul fixe** parmi des mobiles (le fixe est livré) ; si l'adresse RPPS est vide, je livre le numéro unique du praticien au même code postal. Contrôle : sur 3 016 structures qui ont déjà un téléphone RPPS, le numéro Ameli rapproché est le même dans 88,4 % des cas ; aucun appel de vérification n'a été fait. La source, la règle et un niveau de confiance par valeur, plus la correction à la demande (un numéro signalé faux est retiré pour tous les clients), suffisent-ils au regard du principe d'**exactitude** (art. 5.1.d RGPD) et de ma responsabilité envers les clients ?
12. **Vérification à la main.** Quand une règle refuse un numéro (praticien qui a peut-être déménagé, cabinet de groupe, numéro majoritaire, seul numéro restant), je propose la valeur et une personne la confirme ; elle est livrée avec la confiance B, la date et l'auteur, et expire au bout de 6 mois (durée **hypothétique**). Aujourd'hui : 331 numéros, tous issus d'Ameli. Prévu aussi, pour les centres de santé : le site de l'**organisme gestionnaire** (une personne morale : mutuelle, association, commune), saisi à la main avec l'adresse de la page et la date, jamais moissonné ; un fichier transmis par un gestionnaire avec son **autorisation écrite** ; un numéro corrigé par un client. Ces pratiques sont-elles admissibles ? Que dois-je conserver comme preuve ? Un numéro signalé par un client peut-il être livré à d'autres clients ?
13. **Standard de l'organisme gestionnaire.** Pour 1 101 centres de santé, je livre dans une colonne séparée (`gestionnaire`, `telephone_gestionnaire`) le nom et le standard de l'entité juridique qui gère le centre, tirés de FINESS. Ce n'est pas la ligne du centre et je ne le compte pas dans la couverture. Est-ce acceptable tel quel ?

### A4. L'archive quotidienne
14. J'archive chaque jour l'extraction RPPS **sans jamais la modifier** (le sous-ensemble dentistes ; une copie complète par mois), pour dater les apparitions. Quelle **durée de conservation** fixer pour ces copies brutes, qui contiennent des données personnelles ? Comment concilier une archive immuable avec une **demande d'effacement ou d'opposition** (exclusion à la livraison suffit-elle, ou faut-il purger les archives) ?

### A5. Coordonnées de praticiens exerçant en nom propre
15. Le téléphone et l'e-mail d'un cabinet individuel sont des données personnelles du praticien ; depuis l'ajout d'Ameli, c'est le cas de la plupart des téléphones livrés. Puis-je les **livrer** à mes clients pour de la prospection B2B, avec la source et un rappel de conformité ? Y a-t-il des précautions particulières (filtrer les mobiles, par exemple) ?

### A6. Liste d'opposition commune
16. Une opposition reçue par un client (ou par moi) est retirée de **tous** les fichiers livrés, pour tous les clients, et conservée au moins 3 ans. Est-ce correct (base légale, durée, information de la personne) ?

### A7. Conditions de vente et licence d'usage (à rédiger)
17. Rédaction des **conditions générales de vente et de la licence d'usage** : finalité déclarée (prospection d'une offre en rapport avec la profession), usage pour le compte du client seulement, interdiction de revente et de diffusion, application de la liste d'opposition, **aucune garantie de résultat**, limitation de responsabilité, durée de conservation des fichiers livrés, licence multi-clients pour les prestataires et agences.
18. Ma responsabilité si un client fait un **usage illicite** du fichier (démarchage hors profession, non-respect des oppositions) : que doivent prévoir les conditions, et quels contrôles raisonnables dois-je faire (finalité déclarée dans le formulaire de commande, engagements cochés) ?
19. Mentions obligatoires du **formulaire de commande** et du **site** (mentions légales, information RGPD des clients). Les commandes passent aujourd'hui par un configurateur que j'utilise moi-même en local (zone, prix, engagements cochés par le client) ; un formulaire Tally reste possible en secours. Paiement par lien Stripe : contrats de sous-traitance (DPA) à signer avec Tally et Stripe ?

### A8. Dispositif anti-cadeaux (art. L1453-x CSP)
20. Ce dispositif me concerne-t-il, comme fournisseur de données et de contenus pour des laboratoires ? Mes courriers modèles ne proposent **aucun** avantage aux dentistes ; le kit le rappelle.
21. **Remise commerciale** entre un labo et un dentiste (art. L1453-6 3°, conventions écrites) : que puis-je écrire dans le kit sans donner de conseil erroné ?
22. Mes propres offres **aux labos** (extrait gratuit de 20 lignes ; réduction sur le premier fichier pour les 10 premiers clients contre un retour d'expérience) posent-elles un problème ?

### A9. Ma propre prospection (vers les labos, agents, prestataires)
23. Les règles que je me suis fixées sont-elles suffisantes ? Courriel professionnel avec information et opposition ; téléphone avec respect immédiat du refus ; **aucun SMS à froid** (art. L34-5 CPCE ; mobiles souvent personnels), SMS seulement après une conversation avec « STOP » ; une seule relance ; données des prospects issues de LinkedIn, d'annuaires de laboratoires et du répertoire Sirene (liste des laboratoires par convention collective IDCC 0993 et code d'activité 32.50A, entreprises seulement, hors opposition à la diffusion commerciale ; la personne à contacter est trouvée à la main sur LinkedIn), tenues à la main. Depuis le 29/11/2026, ces labos sont importés dans ma base locale, classés par un **score de priorité** (taille, ancienneté, forme, cabinets nouveaux à proximité, signaux que je saisis à la main) et filtrés par rayon autour d'un cabinet nouveau. Aucun nom de dirigeant n'est stocké ; pour un entrepreneur individuel, la raison sociale affichée est son nom. Ce classement est-il un profilage à encadrer ? Un filtre sur l'âge du gérant (date de naissance publiée par Sirene) serait-il admissible ? Je ne l'ai pas construit.
24. Les textes d'information en pied de courriel, de message LinkedIn et de formulaire vous conviennent-ils ?
25. **L'extrait de 20 lignes avant toute commande.** Mon premier message ne contient que des comptes sur la zone du prospect (aucune donnée personnelle). L'extrait (18 colonnes au plus), qui contient des noms de praticiens et, quand ils existent, le téléphone et l'e-mail du cabinet avec leur source, n'est envoyé qu'au prospect qui le demande en répondant « extrait ». Puis-je l'envoyer ainsi, avant toute commande et sans qu'il ait accepté les conditions d'usage ? Faut-il y joindre des conditions (usage limité à l'évaluation, liste d'opposition) ou le réduire (par exemple sans les noms) ?

### A10. Sous-traitance (art. 28)
26. Je ne fais aucun envoi pour les clients et n'héberge pas leurs listes (le tableau de suivi est un fichier remis au client). Confirmez-vous qu'aucun contrat de sous-traitance n'est nécessaire ? Qu'en serait-il si un espace client hébergeait plus tard leur suivi ?

### A11. Durées de conservation
27. Fixer les durées : fichiers livrés et journal des livraisons ; données de mes prospects (le dossier retient 3 ans après le dernier contact venant du prospect, d'après le référentiel CNIL de 2021) ; liste d'opposition ; données clients et pièces comptables.

### A12. Mouvements nommés de praticiens (ajoutée le 14/12/2026)
27 bis. En comparant les publications successives du RPPS, je peux dire à un laboratoire qu'un dentiste **nommé** s'installe, déménage, devient salarié ou « n'exerce plus (raison non précisée) ». Un fichier liste ces mouvements dans un rayon autour du labo, les départs d'abord, avec une fiabilité (sûr, probable, à vérifier). Il ne contient aucun numéro RPPS, et les personnes opposées en sont retirées. Rien n'a encore été envoyé.
   - puis-je transmettre à un tiers qu'un praticien nommé **n'exerce plus**, alors que la cause (retraite, maladie, décès, radiation) est inconnue et que le registre peut se tromper ? Faut-il retirer ces lignes, ou le nom ?
   - puis-je livrer le **numéro RPPS**, qui est public ? Aujourd'hui, non, par prudence.
   - le rappel joint au fichier suffit-il : « Dites d'où viennent leurs coordonnées (le RPPS, registre public) ; si quelqu'un refuse d'être contacté, notez-le et ne le recontactez plus » ?

## B. Plus tard (avant d'activer ces options)

28. **Lecture des pages « contact » et « mentions légales » des sites de cabinets** pour y trouver un e-mail générique (robots.txt, 1 requête/s, aucune adresse nominative) : est-ce possible, au vu de la sanction KASPR (CNIL, SAN-2024-020, 05/12/2024) ?
29. **API payantes** (societe.com, Pappers…) : puis-je revendre les champs de contact obtenus ?
30. **Alerte « reprises et cessions »** à partir du BODACC : peut-on livrer ces annonces (ou un signal dérivé) aux clients ?
31. **Licence nationale** et licences pour agences : conditions particulières, plafonds de volume.
32. **Droit des bases de données** : ma propre base est-elle protégeable (droit sui generis), et comment éviter toute extraction substantielle d'une base tierce ?

## Documents à joindre

À générer avec la CLI (voir `README.md`) avant le rendez-vous, avec des données d'exemple :

| Document | Fichier ou commande |
|---|---|
| Dossier (sections 3.3, 3.4, 3.7, 3.14) | `projet.md` / `projet.html` |
| Kit d'information et d'opposition (C3) et 3 courriers modèles (C1) | `uv run prospection contenus` |
| Exemple de fichier livré (colonnes, page de garde, mentions) | `uv run prospection gratuit --dept 23` (petit département) |
| Devis et fiche d'offre | `uv run prospection devis-fichier …` ; `uv run prospection fiche-offre` |
| Formulaire de commande (engagements, mention RGPD) | `docs/formulaire-commande-tally.md` |
| Messages de prospection (LinkedIn, courriel, téléphone, SMS) | `docs/script-conversations.md` et les sorties de `messages-linkedin`, `relances-*` |
| Mesures de couverture par source (sites distincts) | `plans/phaseA-mesures.md` |
| Liens : CGU Annuaire Santé, [annuaire santé Ameli sur data.gouv.fr](https://www.data.gouv.fr/datasets/68e51e04c4258097a201a3cc), Licence Ouverte 2.0, recommandations CNIL du 12/06/2024 | section 8 du dossier |

## Ce qu'il faut demander à l'avocat en pratique

- Un **devis forfaitaire** pour : avis écrit sur les questions 1 à 27 (parties A1 à A11, en commençant par A3 bis), relecture du kit C3, des courriers et des mentions, rédaction des conditions de vente et de la licence d'usage (C4). Budget **non chiffré** dans le dossier.
- Une réponse écrite question par question, pour la reporter dans le dossier (section 0, point 5 et point 12 du statut ; section 3.14).
- Hors avocat : la conformité des **factures** (mentions, facturation électronique) relève plutôt d'un expert-comptable.
