# Pack de prospection locale + suivi mensuel pour laboratoires de prothèse dentaire — Version finale vérifiée (v2, 17/11/2026)

> **Décision : GO sous conditions** (préventes d'abord, aucune construction avant ≥ 3 préventes sur 30 conversations).
> **Entrée :** ROME J1410 – Prothèses dentaires · RNCP42629 – Prothésiste dentaire numérique (niveau 6).
> **Cette version v2** reprend la version vérifiée par recherche (17/11/2026) et ajoute la section **3.4 : documents minimaux pour démarrer le pack et le suivi**.
> Les éléments marqués **hypothèse** n'ont pas de source. Les points non vérifiés sont listés en section 7.

---

## 0. Résumé exécutif

| Élément | Décision finale |
|---|---|
| Verdict | **GO sous conditions** : préventes d'abord |
| Ce qui est vendu | **Exécution de la prospection au nom du laboratoire** (DFY). La donnée n'est qu'un ingrédient |
| Prix à tester | Pack de lancement **300 € HT** (test 250–400 €) · Suivi **79–99 € HT/mois** · Option Standard 149 € seulement si la demande existe · Affranchissement et impression refacturés au réel (**hypothèse**) |
| Acheteur | Gérant d'un laboratoire indépendant de 3 à 8 personnes, qui signe seul (**hypothèse**) |
| Offre gratuite | CSV des derniers nouveaux praticiens d'un département + kit d'exemple (1 courrier, 1 email, 1 script), sans aucun avantage au dentiste |
| Encaissement | Virement ou prélèvement SEPA de préférence ; carte d'entreprise chez Stripe : 2,8 % + 0,25 € (grille relevée le 17/10/2026 par Margedaily) |
| Conditions d'arrêt | < 1 décideur indépendant actionnable par mois hors métropoles (jours 1–2), ou 0 prévente sur 30 conversations |
| Objectif de revenu | **500 €/mois** : 2 packs dans le mois, ou 1 pack + 2 à 3 abonnés |

### Ce qui a été corrigé pendant l'analyse

1. **easyfichiers — nouveauté.** Une version antérieure affirmait qu'il n'existait « aucun critère d'ancienneté ». **C'est faux.** La fiche « Fichier des Dentistes » (mise à jour le 16/11/2026) liste « Zone géographique, Période de Création, Effectif du cabinet, Chiffres d'Affaires », propose de cibler « les nouveaux installés » et vise explicitement les « Laboratoires de prothèses ». Ma simulation dans Chrome n'avait pas trouvé ce critère parmi les options avancées : **cette contradiction n'est pas résolue**. La nouveauté n'est donc plus un différenciateur ; **l'exécution** l'est.
2. **easyfichiers — fréquence de mise à jour.** Le texte de la fiche dit « mise à jour quotidiennement », les métadonnées indiquent « Hebdomadaire » : contradiction non résolue.
3. **easyfichiers — droits d'usage.** Fichier acheté : « usage multiple ». Fichier loué : « usage unique », sans accès aux données, via la plateforme Mailkin (1 envoi + 1 relance). Minimum « à partir de 79 euros » confirmé.
4. **Concurrents.** ADNMK annonce une « veille » des « dentistes venant de s'installer » (données de base mises à jour 3 fois par an). Nouveau concurrent : **Ideactif-MD** (année de création à 0,03–0,055 €/adresse, minimum 230 € HT + 80 € HT de frais fixes).
5. **RPPS.** Le fichier Personne_activite ne contient **aucune date de début ou de fin d'activité** ni de motif de fin (seules les situations ouvertes sont extraites). Le champ « Code département » n'est **pas rempli** : utiliser le code postal ou le code commune. La date de début de la carte CPS est un **mauvais indicateur** de nouveauté (cartes renouvelées automatiquement tous les 3 ans).
6. **Anti-cadeaux.** Plafond de 20 € et 3 échantillons par an confirmé, plus **20 €/an pour tout autre produit ou service** : interdit en pratique d'offrir au dentiste un audit ou un service gratuit. Les avantages commerciaux d'une convention d'achat (L1453-6 3°) ne sont pas des « avantages » : piste pour une remise, **à faire valider par un avocat**.
7. **Paiement.** Cartes premium et d'entreprise : 2,8 % + 0,25 € chez Stripe (et non 1,5 %). Les calculs nets retiennent 2,8 %.
8. **Marché.** Une étude descriptive de 2018 dans les Alpes-Maritimes (citée par la thèse Broudin, Lille, 09/10/2025) indique que les chirurgiens-dentistes travaillent en moyenne avec 2,5 prothésistes : chiffre ancien et secondaire, mais il rend réaliste de se faire référencer comme laboratoire supplémentaire. Les dentistes sont décrits comme fidèles et citent le prix en dernier : conversions lentes. Un scénario de résiliation à 10 %/mois a été ajouté.

### Statut des 9 points à vérifier

| # | Point | Statut |
|---|---|---|
| 1 | easyfichiers et autres loueurs | **Corrigé** : critère « Période de Création », « nouveaux installés », droits d'usage, minimum 79 €. CGV, remboursement, option email **non vérifiés** |
| 2 | Champs RPPS, dates, CPS | **Confirmé et corrigé** : pas de dates d'activité ; proxy CPS faible |
| 3 | BODACC | **Partiellement confirmé** : API gratuite, Licence Ouverte 2.0. Filtrage NAF et avance sur le RPPS **non vérifiés** |
| 4 | Anti-cadeaux | **Seuils confirmés**. Cas du prestataire et de la remise : **avocat** |
| 5 | CNIL / RGPD | **Confirmé** : opt-out postal B2B, réutilisateur RPPS responsable de traitement. Exemption mesure d'audience et Digital Omnibus **non vérifiés** |
| 6 | Charte RPPS | **Partiellement confirmé** : CGU 4.1 lues, charte (PDF) repérée mais non lue ; aucune clause anti-prospection trouvée |
| 7 | Réalisme marché | **Partiellement confirmé** : 2,5 labos par dentiste (2018), baromètre 3D Dental Labs. Part des reprises, scan intra-oral, fermetures 2026 **non trouvés** |
| 8 | Consentement à payer | **Corrigé et étayé** : aucune agence pour labos ne publie de prix ; repères de prospection externalisée trouvés |
| 9 | Aspects pratiques | **Confirmé** : Stripe, facturation électronique, plafonds micro, La Poste 2027, exposition ADF. Licences OSRM/ORS et badge ADF d'un non-professionnel **non vérifiés** |

---

## 1. Confirmation de l'occupation et de la certification

| Élément | Constat | Source |
|---|---|---|
| RNCP42629 | Niveau 6. Certificateurs : UNPPD, Association O.R.T., Académie d'Art Dentaire. Enregistrement jusqu'au 17/07/2029 | [France compétences](https://www.francecompetences.fr/recherche/rncp/42629) ; [vae-by-imi.fr](https://www.vae-by-imi.fr/vae/niveau6/vae-prothesiste-dentaire-numerique-cfao-dentaire) |
| ROME J1410 | Définition et savoir-faire fournis par l'utilisateur ; la fiche France Travail n'a pas été relue directement | Entrée utilisateur ; [France Travail](https://candidat.francetravail.fr/metierscope/fiche-metier/J1410) |
| Cohérence | **Correspondance plausible** | — |

Compétences mobilisées (fournies par l'utilisateur) : « Déploiement d'un projet de développement d'un laboratoire », « stratégie de communication… pour se faire connaitre, développer le chiffre d'affaires et fidéliser les clients », « business plan… stratégie marketing et commerciale ».

---

## 2. Idées candidates et choix

| Idée | Total /35 | Sort |
|---|---|---|
| C1 Nouveaux prescripteurs (prospection) | 32 | **Retenue, adaptée** |
| C2 Registre certificats CE / FDS (MDR) | 27 | Tuée : ROI non chiffrable ; CQLAB et EUDAMED existent |
| C3 Comparateur zircone / consommables CFAO | 27 | Non retenu |
| C4 Finder de bibliothèques implantaires | 26 | Probablement fatal (exocad Library Finder gratuit) |
| C5 Kit conformité cobalt CMR | 26 | Probablement fatal (usage ponctuel) |

---

## 3. Les 13 sections du format GO

### 3.1 Problème

- **Tâche.** Le gérant doit trouver, qualifier et démarcher des cabinets dentaires proches, nouveaux ou en cours de reprise, puis suivre les relances et mesurer ce qui marche.
- **Information manquante.** Les fichiers du commerce viennent de Sirene, au niveau de l'entreprise ou de l'établissement : ils ne disent pas libéral/salarié, remplaçant, spécialité, centre ou cabinet. Le RPPS ouvert contient ces informations (mode d'exercice, genre d'activité, savoir-faire, SIRET/FINESS du site : DSFT ANS v3.1), mais ni date d'installation ni fichier différentiel.
- **Coût aujourd'hui.** Fichier easyfichiers : 79 € HT minimum. Affranchissement : 1,52 € la lettre verte en 2026, 1,67 € au 01/01/2027 (La Poste), soit environ 114 € pour 68 lettres en 2027. Temps du gérant : **hypothèse** de 3 h/mois à ≈ 31,5 €/h chargées. Le travail est souvent fait en interne ou pas du tout : le labo numérique Facto recrutait en septembre 2025 un « Chargé.e de prospection » pour des « appels de prospection sur fichier qualifié ».
- **Contexte.** 2 695 entreprises dans la branche en 2024 (−14 %), 88 % de TPE (Xerfi/UNPPD) ; 3 140 labos en 2023 contre 3 800 en 2015 (enquête UNPPD citée par la thèse Broudin). Baromètre 3D Dental Labs (311 labos) : 19 % ont déjà été approchés pour un rachat, 31 % envisagent de vendre.

### 3.2 Acheteur

| Rôle | Organisation | Qui signe |
|---|---|---|
| Gérant ou propriétaire | Laboratoire indépendant, TPE de 3 à 8 personnes | Le gérant, seul (**hypothèse** à tester) |

Les acheteurs sont sous pression, mais une partie prépare plutôt sa sortie (rachat, cession).

### 3.3 Offre

**Un service clé en main (DFY), pas un logiciel ni une base de données.**

1. **Offre gratuite** (sans inscription) : CSV des derniers nouveaux prescripteurs d'**un** département (comparaison de deux extractions RPPS), avec « Source : RPPS – date de mise à jour », et un kit modèle (1 courrier, 1 email, 1 script d'appel) sans aucun avantage au dentiste. Gain pour le prospect : une liste réelle de sa zone, dédoublonnée et qualifiée (libéral, hors remplaçants), qu'un fichier Sirene ne fournit pas, et environ 2 h de rédaction (**hypothèse**). L'offre gratuite s'adresse au labo, non au dentiste.
2. **Pack de lancement** (ponctuel, 300 € HT) : zone qualifiée, courriers et emails personnalisés au nom du labo, script d'appel, tableau de suivi, kit RGPD (documents détaillés en 3.4).
3. **Suivi mensuel** (79–99 € HT/mois) : comparaison mensuelle des extractions, brouillons pour les nouveaux, calendrier de relances, rapport.

**Champs RPPS exploités** (DSFT ANS v3.1) : mode d'exercice (TRE_R23, libéral/salarié) ; genre d'activité (TRE_R22, pour écarter les remplaçants) ; savoir-faire (TRE_R38, spécialité ordinale) ; SIRET site ; FINESS site ; secteur d'activité (TRE_R02) ; code postal et code commune (le « Code département » n'est pas rempli).

**Autres sources :** BODACC (créations, cessions : bulletin A ; radiations : bulletin B ; API DILA gratuite, Licence Ouverte 2.0) ; FINESS (centres de santé).

**Exclus :** garantie de clients, tout avantage au dentiste, adresses MSSanté, données patients, intégration logicielle, scraping contraire aux CGU.

### 3.4 Documents minimaux pour démarrer (pack + suivi)

#### Pack de lancement — minimum pour la première vente

| # | Document | Format | Contenu minimal |
|---|---|---|---|
| P1 | **Liste qualifiée** | Google Sheet ou CSV | Structure, praticien, adresse, commune, distance depuis le labo, statut (nouveau, existant, déménagé), mode d'exercice, spécialité, cabinet ou centre, signal BODACC, score de priorité, colonne « statut de contact » vide. Première feuille : zone, date de mise à jour, mention « Source : RPPS – Annuaire Santé » |
| P2 | **Courriers** | PDF + fichier modifiable | 2 modèles et une version personnalisée par cabinet prioritaire. Un **code à citer** (par exemple « code PRO-xx ») pour l'attribution, en attendant le QR code |
| P3 | **Script d'appel** | PDF, 1–2 pages | Ouverture, questions, réponses aux objections courantes |
| P4 | **Tableau de suivi** | Google Sheet | Un cabinet par ligne : statut, dates de relance (appel J+7, courrier J+21), résultat, source (« comment nous avez-vous connus ? ») |
| P5 | **Kit RGPD** | Texte/PDF | Mention d'information (art. 14), moyen d'opposition simple, source RPPS et date, rappel des règles : **aucun cadeau, aucun avantage, aucun échantillon au-delà du seuil légal** |
| P6 | **Devis / facture** | PDF | Prix, contenu, exclusions (« aucune garantie de résultat ») ; facture compatible facturation électronique |

**À valider avant la première campagne livrée :** le contrat de sous-traitance RGPD (art. 28) et le périmètre anti-cadeaux, par un avocat.

#### Suivi mensuel — minimum pour le premier mois

| # | Document | Format | Contenu minimal |
|---|---|---|---|
| S1 | **Liste du mois** | Google Sheet | Seulement les changements : nouveaux, déménagés, disparus de la liste ouverte, signaux BODACC, avec score |
| S2 | **Brouillons du mois** | Texte/PDF | Courriers et emails pour les nouveaux uniquement |
| S3 | **Tableau de suivi mis à jour** | Google Sheet | Statuts, résultats, relances à faire ce mois |
| S4 | **Rapport mensuel** | PDF, 1 page | 6 indicateurs : courriers envoyés, appels faits, demandes reçues, visites faites, commandes, sources (« comment nous avez-vous connus ? ») ; liste des cabinets à relancer ; oppositions reçues |
| S5 | **Liste d'opposition** | Fichier partagé | Cabinets qui ne veulent plus être contactés |
| S6 | **Facture mensuelle** | PDF | — |

#### À ajouter ensuite (après les premières ventes)

| Document | Pourquoi |
|---|---|
| Fiche de zone en PDF | Présentation plus soignée |
| Tournée de visites (PDF avec carte) | Utile pour les labos qui visitent ; calcul d'itinéraire (OSRM/OpenRouteService, licences non vérifiées) |
| **QR codes + page de destination dédiée** | Meilleure attribution (scans, demandes), sans pixel ; exemption CNIL de la mesure d'audience non vérifiée |
| Guide de démarrage d'une page | Réduit les questions de prise en main |
| Alertes cessation/reprise sur les clients existants | Option Standard à 149 € |

### 3.5 Prix

| Composant | Prix | Justification |
|---|---|---|
| Offre gratuite | 0 € | Démontre la qualification RPPS, impossible à obtenir via Sirene |
| Pack de lancement | **300 € HT** (test 250–400) | Environ une journée de téléprospection externalisée (350–500 € HT/jour selon Paradial 2026 ; ≈ 400 €/jour selon MonsieurLead 2025). Un rendez-vous qualifié externalisé : 250–300 € (Seventic 2025). Conception d'un emailing chez Ideactif-MD : 200–550 € HT |
| Suivi | **79–99 € HT/mois** | Moins que le plus petit abonnement d'agence relevé (Growth Prospect : 1 390 €/mois + 120 € par rendez-vous ; Captain Prospect : dès 1 500 €/mois). Dans la fourchette des logiciels de labo (36–78 €/mois) |
| Affranchissement et impression | Au réel (**hypothèse**) | Lettre verte à 1,67 € en 2027 |

Point faible : aucune agence spécialisée pour labos (Chocolat Noir, Metara) ne publie de prix ; le consentement à payer reste à prouver par les préventes.

### 3.6 ROI (pour le laboratoire)

Formule : (heures économisées par utilisation × coût horaire × utilisations par an) − prix annuel.

| Calcul | Résultat |
|---|---|
| Temps gagné seul : 3 h × 31,5 € × 12 − 99 € × 12 | **−54 €/an** (négatif) |
| Pack + suivi la première année | 300 + 1 188 = **1 488 €** |
| Marge d'un cabinet gagné : 11 400 €/an de CA (exemple unique, Dentaire365) × 35 % (**hypothèse**) | ≈ 3 990 €/an ≈ 332 €/mois |
| Seuil de rentabilité, suivi seul | 1 188 / 3 990 = **0,30 cabinet gagné par an** |
| Seuil de rentabilité, pack + suivi | 1 488 / 3 990 = **0,37 cabinet par an** |
| Retour après un cabinet gagné | ≈ **3,6 mois** (suivi seul) ; ≈ **4,5 mois** (pack + suivi) |

Le ROI ne vient que des clients gagnés. La marge de 35 % n'est pas sourcée (marge nette des labos : 8–20 % selon une source faible) : une marge plus basse allonge le délai.

### 3.7 Positionnement concurrentiel

| Acteur | Offre vérifiée | Ce qui manque |
|---|---|---|
| easyfichiers | Dès 0,05 €/contact, minimum 79 € ; critère « Période de Création » et « nouveaux installés » annoncés ; cible « Laboratoires de prothèses » ; achat à usage multiple | Qualification individuelle (RPPS), rédaction, relances, mesure |
| ADNMK | « veille » des dentistes venant de s'installer ; données de base mises à jour 3 fois par an | Même manque ; prix de la veille non publié |
| Bases & Fichiers | « Dentistes nouvellement installés » tous les 6 mois | Fraîcheur limitée |
| Ideactif-MD | Année de création, 0,03–0,055 €/adresse, minimum 230 € HT + 80 € | Même manque |
| fichierentreprise.fr | 5 610 emails de dentistes pour 79 € | Même manque |
| Agences dentaires (Chocolat Noir, Metara) | Identité visuelle, supports, web ; prix sur devis | Pas de prospection de cabinets affichée |
| FindMyLab / Odontis | Annuaire inversé, gratuit pour le dentiste | Démarche passive |

**Positionnement :** « votre campagne locale prête à poster, qualifiée praticien par praticien, avec suivi et mesure. Ce n'est pas une liste de plus. »

### 3.8 Revue adversariale

| Critère | Verdict | Éléments |
|---|---|---|
| Solutions existantes | **Affaibli (limite)** | Les loueurs proposent date de création, nouveaux installés et veille, et ciblent les laboratoires. Seule l'exécution différencie |
| Consentement à payer | **Affaibli** | Aucun prix publié pour des services à destination des labos ; Facto internalise la prospection |
| Usage récurrent | **Affaibli** | 2 567 primo-inscriptions en 2025 (ONCD) pour 49 913 praticiens en exercice ; dentistes fidèles → pack d'abord |
| Faisable soi-même avec l'IA | **Affaibli / survit de justesse** | Fichier à 79 € + rédaction par IA possibles ; restent la jointure RPPS/FINESS/BODACC, la discipline des relances, la mesure |
| Clarté du ROI | **Survit sous condition** | ROI uniquement via les clients gagnés ; code à citer / QR code / question sur le bon de commande pour l'attribution |
| Juridique / déontologie | **Affaibli, non fatal** | Aucun avantage au dentiste (arrêté du 07/08/2020), opt-out postal B2B ; avocat pour le périmètre anti-cadeaux |

**Conclusion :** aucun critère fatal, cinq affaiblis. Le projet survit parce que les parties faibles (exécution, suivi, mesure) sont ce qui est vendu. **GO sous conditions.**

### 3.9 MVP (≈ 2 jours, environ 16–18 h)

| Bloc | Contenu | Effort |
|---|---|---|
| Pipeline de données | TXT data.gouv.fr, comparaison de deux extractions, filtres mode d'exercice / genre d'activité / savoir-faire, jointure FINESS, signaux BODACC | 1 j |
| Score et sortie | Score de priorité, Google Sheet/CSV, mention « Source : RPPS – date » | 0,5 j |
| Gabarits | Documents P2, P3, P5 (2 courriers, 1 script, kit RGPD) | 0,25 j |
| Vente | Devis, facture, lien de paiement | 0,25 j |
| **Total minimal** | **≈ 2 jours** (QR code, page dédiée et tournée viennent après) | |

Hors MVP : import de la liste clients du labo, scraping des sites de dentistes, comparatifs tarifaires.

### 3.10 Stack

| Étape | Outil | Remarque |
|---|---|---|
| Collecte | Python (Claude Code) ; TXT Annuaire Santé ; API BODACC ; FINESS | Séparateur « \| », UTF-8 ; l'ANS peut ajouter des colonnes, le code doit le tolérer. **Archiver chaque extraction dès maintenant** (historique nécessaire au diff) |
| Traitement | pandas ou DuckDB ; LLM pour rédiger | Aucune donnée patient ni HDS |
| Livraison | Google Sheets, PDF par email | Pas de pixel de suivi |
| Paiement | Virement/SEPA ; Stripe (1,5 % + 0,25 € carte EEE standard ; 2,8 % + 0,25 € carte premium ou d'entreprise) | Sur un pack de 300 € par carte d'entreprise : ≈ 8,65 € de frais |
| Facturation | Outil compatible facture électronique | Réception obligatoire depuis le 01/09/2026 ; émission pour les TPE et micro-entreprises au 01/09/2027 |
| Statut | Micro-entreprise (pistes, pas un conseil) | Plafond 83 600 € (services, 2026) ; franchise de TVA jusqu'à 37 500 € |

### 3.11 Plan de première vente

- **Salon :** Congrès ADF, Palais des Congrès de Paris, congrès du 24 au 28/11/2026, exposition du 25 au 28 (9 h–19 h, samedi 9 h–14 h). Gratuite mais « réservée aux professionnels », badge en ligne : **éligibilité d'un non-professionnel de santé non vérifiée**.
- **Annuaires de labos :** lesprothesistesdentairesfrancais.fr (498 labos), protesia.net (791 en Île-de-France).
- **Autres canaux :** délégués régionaux UNPPD, réseaux ORT et Académie d'Art Dentaire, LinkedIn.
- **Les 10 premiers :** appeler les labos de 3 départements test en leur montrant **leur** liste réelle (offre gratuite).
- **Offre d'ouverture :** pack à 250 € HT pour les 10 premiers, en échange d'un retour d'expérience à 60 jours, sans garantie de résultat.

### 3.12 Risques juridiques

| Risque | Règle vérifiée | Mesure |
|---|---|---|
| Anti-cadeaux | Arrêté du 07/08/2020 : échantillon 20 €, 3 par an ; fournitures 20 €/an ; autre produit ou service 20 €/an ; repas 30 €, 2 par an. UNPPD : les prothésistes « ne peuvent ni proposer ni procurer des avantages aux chirurgiens-dentistes » | Aucun cadeau, aucun « premier cas offert », aucun audit gratuit au dentiste |
| Remise commerciale | L1453-6 3° : les avantages commerciaux accordés dans des conventions régies par les art. L441-3 et L441-9 du code de commerce ne sont pas des avantages | **Avocat** : valider qu'une remise prévue dans une convention écrite est permise |
| Rôle du prestataire | Aucun texte trouvé visant un prestataire qui rédige pour un labo sans avantage | **Avocat** : confirmer que le service n'est pas un avantage « indirect » |
| RGPD, base RPPS | CGU Annuaire Santé : le réutilisateur « devient responsable de traitement » ; source « RPPS » et date obligatoires | Registre, analyse d'intérêt légitime, mention art. 14, conservation 3 ans (source secondaire) |
| RGPD, campagnes | CNIL : prospection postale = information + opposition ; B2B sur l'intérêt légitime si le message est « en rapport avec la profession » | Labo = responsable de traitement ; prestataire = sous-traitant (contrat art. 28, **hypothèse** à valider) ; liste d'opposition |
| BODACC | Licence Ouverte 2.0 ; avertissement DILA sur les données personnelles ; art. L322-2 CRPA | Pas de diffusion brute ; supprimer les avis retirés |
| Traçage | Pixels d'email soumis à consentement (CNIL, 2026) | Pas de pixel |

### 3.13 Hypothèses à tester d'abord (par risque décroissant)

1. **Consentement à payer** du gérant pour une exécution à 250–400 €.
2. **Avantage réel face à easyfichiers** (« Période de Création ») : le gérant perçoit-il la différence de qualification ?
3. **Volume actionnable :** ≥ 1 décideur indépendant par mois et par département hors métropoles.
4. **Conversion des cabinets** malgré leur fidélité : au moins 1 demande sur 60 jours par campagne.
5. **Validation juridique** du périmètre anti-cadeaux et de la remise (avocat).
6. **Rétention** de l'abonnement au-delà de 4 mois sans cabinet gagné.

---

## 4. Liste des idées visitées (à copier-coller)

```text
Radar Prescripteurs : alerte mensuelle des nouveaux chirurgiens-dentistes via comparaison des extractions RPPS (insuffisant seul, abandonné)
Registre des certificats CE, déclarations de conformité et FDS des matériaux pour la documentation MDR annexe XIII (tué : ROI non chiffrable)
Comparateur de prix et d'équivalences des disques zircone et consommables CFAO (non retenu)
Finder de bibliothèques implantaires et Ti-base compatibles exocad/3Shape (probablement fatal : exocad Library Finder gratuit)
Kit de conformité cobalt CMR : étiquetage, justification, information du patient (probablement fatal : usage ponctuel)
Pack de prospection locale + suivi mensuel pour laboratoires de prothèse dentaire (retenu : GO sous conditions, différenciation par l'exécution et non par la donnée)
Veille cessions/rachats de laboratoires de prothèse (31 % envisagent de vendre selon 3D Dental Labs) (repérée, non évaluée)
```

---

## 5. Revenus : scénarios

**Formules.** Abonnés : Sₘ = (P × a / churn) × (1 − (1 − churn)ᵐ). CA du mois : CAₘ = 300 × P + 99 × Sₘ. P = packs vendus par mois ; a = taux d'abonnement après un pack. Pas de montée en charge.

| Scénario (churn 6 %/mois) | P / a | Abonnés M6 / M12 | CA M6 | CA M12 | CA 12 mois |
|---|---|---|---|---|---|
| Prudent | 1 / 40 % | 2,1 / 3,5 | ≈ 505 € | ≈ 646 € | ≈ 6 100 € |
| Base | 3 / 50 % | 7,8 / 13,1 | ≈ 1 667 € | ≈ 2 197 € | ≈ 20 180 € |
| Optimiste | 6 / 60 % | 18,6 / 31,5 | ≈ 3 642 € | ≈ 4 913 € | ≈ 44 110 € |

| Test de résistance (churn 10 %/mois) | Abonnés M6 / M12 | CA M6 | CA M12 | CA 12 mois |
|---|---|---|---|---|
| Prudent | 1,9 / 2,9 | ≈ 486 € | ≈ 584 € | ≈ 5 900 € |
| Base | 7,0 / 10,8 | ≈ 1 596 € | ≈ 1 966 € | ≈ 19 030 € |

**Net au 12e mois, scénario base (churn 6 %) :** 2 197 € − frais Stripe (≈ 26 € sur 3 packs + ≈ 49 € sur 13,1 abonnements) − outils (≈ 197 €, hypothèse) ≈ **1 925 €/mois avant cotisations sociales** (taux non vérifié).

**Lecture.** Les 500 €/mois dépendent surtout du flux de packs. Le scénario optimiste (≈ 44 100 €) dépasse la franchise de TVA de 37 500 € (TVA à facturer) tout en restant sous le plafond micro de 83 600 €. Charge de travail au 12e mois : ≈ 29 h/mois (base), ≈ 65 h/mois (optimiste), avec 3 h par pack et 1,5 h par abonné (**hypothèses**).

---

## 6. Plan de validation sur 14 jours

| Jours | Action | Critère |
|---|---|---|
| J1–2 | Comparer deux extractions RPPS (TXT) sur 3 départements (urbain, intermédiaire, rural) ; comparer avec un export easyfichiers « Période de Création » à 79 € dans un département | **STOP** si < 1 décideur indépendant actionnable par mois hors métropoles, ou si le fichier Sirene couvre déjà ≥ 90 % de la liste RPPS qualifiée (**seuil hypothétique**) |
| J3–5 | Fiche d'une page, CSV gratuit, documents P1 à P6 en version minimale | Prêt à montrer |
| J5–10 | 30 conversations avec des gérants (liste réelle à l'appui ; « que faites-vous après avoir reçu une liste ? » ; « paieriez-vous 250–400 € ? ») | Noter les objections sur easyfichiers et le prix |
| J8–14 | Préventes (lien de paiement ou devis signé) + 5 entretiens avec des dentistes installés depuis moins de 2 ans (« comment avez-vous choisi vos 2 ou 3 laboratoires ? ») | **GO** si ≥ 3 préventes sur 30 ; **AJUSTER** si 1–2 (offre ou prix, puis 15 nouveaux appels) ; **STOP** si 0 |
| En parallèle | Consultation d'un avocat (anti-cadeaux, remise, rôle du prestataire) | Obligatoire avant la première campagne livrée |

---

## 7. Ce qui n'a pas pu être vérifié

- **easyfichiers :** CGV (validité, remboursement), présence effective de « Période de Création » dans le configurateur et sa granularité, option email, absence d'abonnement. Offres actuelles de prospection-medicale.com et de l'Annuaire Dentaire (seule une grille de 2016 trouvée).
- **BODACC :** filtrage par NAF 8623Z (jointure avec Sirene probable, **hypothèse**), délai réel par rapport au RPPS.
- **RPPS :** texte intégral de la charte d'utilisation (PDF repéré, non lu) ; position de l'ANS ou de la CNIL sur la prospection à partir du RPPS.
- **CNIL :** conditions d'exemption de la mesure d'audience pour les scans de QR code ; Digital Omnibus / ePrivacy 2026.
- **Anti-cadeaux :** texte ou jurisprudence sur un prestataire mandaté par un labo ; application des échantillons aux dispositifs sur mesure ; sanctions de l'art. L1454-8 non revérifiées lors de cette passe.
- **Marché :** part des reprises, scan intra-oral en 2026, labos et fermetures 2026 (NAF 32.50B) ; aucune enquête primaire 2025–2026 auprès des dentistes sur le choix du labo.
- **Prix :** Chocolat Noir, Metara, Odontis, CQLAB, offre premium de FindMyLab.
- **Pratique :** licences OSRM et OpenRouteService, badge ADF pour un non-professionnel de santé, taux de cotisations micro-entrepreneur.

---

## 8. Sources

- [easyfichiers – achat fichier dentistes](https://www.easyfichiers.com/fr/achat-fichier-dentistes) · [FAQ utilisation](https://www.easyfichiers.com/fr/faq/utilisation-du-fichier) · [FAQ achat/location](https://www.easyfichiers.com/fr/faq/achat-location)
- [ADNMK – fichier des dentistes](https://www.adnmk.com/fichier-des-dentistes/) · [Ideactif-MD – dentistes](https://www.ideactif-md.com/fichiers/fichier-des-dentistes/) · [Bases & Fichiers](https://www.basesetfichiers.com/fichiers-btob/dentistes) · [fichierentreprise.fr](https://www.fichierentreprise.fr/fichier-email-sante-medecine-social/17-fichier-mailing-des-dentistes.html)
- [ANS – DSFT extractions libre accès v3.1](https://esante.gouv.fr/sites/default/files/media/document/Annuaire_DSFT_Extractions_donnees_libre-acces_v3.1.pdf) · [ANS – évolution des extractions au 02/11/2026](https://esante.gouv.fr/actualites/les-extractions-publiques-de-l-annuaire-sante-evoluent-partir-du-2-novembre-2026) · [Annuaire Santé – CGU](https://annuaire.esante.gouv.fr/cgu) · [ANS – RPPS](https://esante.gouv.fr/ens/offre/rpps) · [ANS – cartes CPS](https://esante.gouv.fr/securite/cartes-et-certificats/CPS)
- [DILA – API BODACC](https://www.dila.gouv.fr/services/api/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales-124/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales) · [data.gouv.fr – BODACC](https://www.data.gouv.fr/datasets/bodacc)
- [Arrêté du 07/08/2020 (avantages de valeur négligeable)](https://www.vigier-avocats.com/wp-content/uploads/2020/08/Arr%C3%AAt%C3%A9-du-7-ao%C3%BBt-2020-fixant-les-montants-des-avantages-de-valeur-n%C3%A9gligeable.pdf) · [Légifrance – L1453-6](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000038888280) · [Ordre des chirurgiens-dentistes – anti-cadeaux](https://www.ordre-chirurgiens-dentistes.fr/actualites/le-nouveau-dispositif-anti-cadeaux-sapplique-des-le-1er-octobre-2020/) · [UNPPD – loi anti-cadeaux](https://www.unppd.org/unppd/actualites/loi-bertrand-prothesistes-dentaires-vous-etes-concernes.html)
- [CNIL – prospection par courrier postal](https://www.cnil.fr/fr/la-prospection-commerciale-par-courrier-postal)
- [Thèse Broudin, Université de Lille (2025)](https://pepite-depot.univ-lille.fr/LIBRE/Th_Chirdent/2025/2025ULILC071.pdf) · [3D Dental Labs – baromètre](https://www.3ddentallabs.fr/blog/initiatives-2/rediffusion-de-webinaire-resultats-du-barometre-de-la-profession-de-prothesiste-dentaire-5) · [Facto – offre de prospection](https://www.cao-facto.fr/offres-demploi/charge-e-de-prospection-h-f)
- [Tarifs postaux 2027](https://tarifs-postaux.org/tarifs-postaux-2027) · [Paradial – tarif prospection téléphonique](https://paradial.io/tarif-prospection-telephonique) · [MonsieurLead](https://monsieurlead.io/blog/tarif-prospection-telephonique) · [Seventic – coût d'une campagne de phoning](https://www.seventic.com/blog/cout-campagne-phoning/)
- [Margedaily – frais Stripe](https://margedaily.com/blog/frais-stripe/) · [Compta-Online – facturation électronique](https://www.compta-online.com/facturation-electronique-ao5562) · [Portail auto-entrepreneur – plafonds](https://www.portail-autoentrepreneur.fr/academie/statut-auto-entrepreneur/plafond-chiffre-daffaires)
- [Congrès ADF – FAQ](https://adfcongres.com/faq/) · [FindMyLab](https://findmylab.fr/) · [Metara](https://metara.dental/)