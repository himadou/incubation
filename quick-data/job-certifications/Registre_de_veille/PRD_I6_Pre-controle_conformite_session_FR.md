# PRD — I6 « Pré-contrôle conformité d'une session »

| | |
|---|---|
| **Run / source** | A1-2026-12, rapport final du 09/12/2026 |
| **Statut** | Conditionnel. R10, K3 et R13 sont atteintes (DC-3.3 : 25/25 lacunes trouvées, 0 fausse alerte). K2 (temps gagné) et R5 (retour sur investissement) attendent une validation auprès d'OF. |
| **Niveau d'automatisation** | 1 : une sous-tâche (S5), « l'IA contrôle, l'humain corrige » |
| **Responsable** | Le fondateur (seul) |
| **Délai de construction du MVP** | 1 semaine avec Claude Code ; checker_v2 existe déjà |
| **Version** | v1.0, 09/12/2026 |

---

## 1. Résumé

L'OF envoie par e-mail les documents d'une session de formation : la **convention de formation**, le **programme** et les **feuilles d'émargement**. En quelques minutes, I6 renvoie un **XLSX d'alertes**. Chaque alerte nomme la lacune, le document et la ligne où elle a été trouvée (ou « absent »), et la **règle Qualiopi V10 ou contractuelle** qui n'est pas respectée. Le formateur corrige ses documents avant le début ou la clôture de la session, bien avant qu'un auditeur ne les demande.

## 2. Problème

### 2.1 Le problème à résoudre

En audit, le certificateur tire un échantillon de sessions et en demande les preuves. Pour chacune, le programme doit contenir les mentions obligatoires (objectifs, prérequis, durée, modalités, évaluation, accessibilité), les heures émargées doivent correspondre à celles de la convention, chaque demi-journée doit être signée, un référent doit être nommé, etc. Une seule mention manquante dans une session de l'échantillon vaut non-conformité. Aujourd'hui, ces vérifications se font à l'œil, session par session (S5, 30 à 60 min par session, inféré), et sont souvent sautées.

### 2.2 Pourquoi maintenant

- **Arrêté du 28/10/2026, en vigueur le 1ᵉʳ/11/2026 :**
  - l'échantillon est communiqué à la réunion d'ouverture, il n'y a donc plus le temps de corriger le jour même ;
  - **une preuve absente le jour de l'audit vaut non-conformité** ;
  - **5 NC mineures valent une NC majeure** (src-9, src-25, src-57).
- **Loi anti-fraudes 2026-534 (27/06/2026) :** contrôles renforcés sur l'assiduité et la réalité des sessions, surtout pour celles financées par le CPF (src-10).
- **Guide de lecture V10 :** indicateurs réécrits, donc les documents bâtis sur d'anciens modèles peuvent ne plus correspondre.

### 2.3 Pourquoi les solutions existantes ne le résolvent pas

| Solution | Manque |
|---|---|
| Digiforma (assistant Pétronille), Hop3team, Queoval | Ne contrôlent les documents **qu'au sein de leur suite** (49 à 992 €/mois). Les OF sous Word et Excel ne sont pas servis (src-52, src-53). |
| Audit blanc (690 € HT, src-59) | Annuel, manuel, sur un échantillon ; trop tard pour les sessions déjà closes |
| Consultant Qualiopi (800 à 1 200 €/jour) | Trop cher par session |
| Assistant IA généraliste | Peut contrôler un dossier s'il est bien guidé, mais n'a pas de base de règles V10, ne cite pas de lignes et ses réponses varient |

### 2.4 Pourquoi I6 le résout

- **Aucune mise en place :** envoyer trois fichiers, recevoir les alertes en 60 s environ, sans compte ni changement de logiciel (pistes C6 et C4).
- **Alertes avec citation de ligne :** chaque alerte pointe le document, la ligne et la règle, donc la correction est rapide (K3).
- **Propre à V10 et à l'arrêté :** la base de règles est tirée du guide de lecture en vigueur.
- **Éprouvé sur des dossiers de test neufs :** 25/25 lacunes trouvées, 0 fausse alerte, 137 s pour 5 dossiers (DC-3.3). Les contrôles par règles sont exacts ; les contrôles par LLM n'ont fait aucune erreur sur 35 appels.

## 3. Clients

### 3.1 Segments

| Segment | Taille (hypothèse) | Priorité |
|---|---|---|
| **OF certifiés indépendants ou petits, sous Word ou Excel, sans logiciel de gestion de formation** | Environ 34 000 des 45 774 OF certifiés (hypothèse ; 74 % sont des indépendants, src-43) | **Principal** |
| OF dont l'audit a lieu dans les 3 mois | Sous-ensemble renouvelé en continu | **Déclencheur d'entrée** |
| Consultants Qualiopi (lancent le contrôle pour leurs clients) | Inconnue | Canal |
| OF déjà équipés de Digiforma ou d'une autre suite | — | Non ciblés |

### 3.2 Personas

- **Sophie, formatrice indépendante** (même persona que pour I1) : 20 sessions par an, documents sous Word, feuilles d'émargement papier puis scannées. *Ce qu'elle veut :* « Savoir que chaque dossier de session passera, sans relire le guide. »
- **Julien, assistant administratif dans un OF de 6 formateurs**, 150 sessions par an. *Ce qu'il veut :* « Repérer les signatures manquantes et les heures fausses avant la clôture de la session. »

### 3.3 Acheteur et utilisateur

Le dirigeant de l'OF achète ; le formateur ou l'assistant utilise. I6 est la **seconde vente aux clients d'I1** : mêmes acheteurs, même liste.

## 4. Périmètre

### 4.1 Inclus dans le MVP

| ID | Fonctionnalité | Correspond à |
|---|---|---|
| F1 | **Envoi par e-mail :** convention (DOCX ou PDF texte), programme (DOCX ou PDF texte), émargement (CSV ou XLSX) | S5 |
| F2 | **Contrôles par règles** (exacts) : heures émargées par rapport à la durée de la convention (R-DUREE), signatures manquantes par demi-journée (R-SIGN), dates dans la période de la convention, nombre de stagiaires | Preuves des ind. 1 à 12 ; contrat |
| F3 | **Contrôles de présence par LLM** (G1 à G9, 7 mentions) : objectifs du programme, prérequis, durée et horaires, modalités, évaluation, accessibilité et référent handicap, référent nommé, qualification du formateur, étape de satisfaction | Indicateurs RNQ V10 sur l'information et la conception des sessions |
| F4 | **XLSX d'alertes :** identifiant de la lacune, gravité (bloquant / à corriger / conseil), document, ligne ou « absent », règle (indicateur V10 ou clause du contrat), correction suggérée en une ligne | K3 |
| F5 | **E-mail de synthèse :** « 3 points bloquants, 2 à corriger » | C4 |
| F6 | **Dossier de démonstration synthétique** (Mode 3), présenté avec ses alertes | Offre gratuite R13 |
| F7 | **Traitement local et suppression :** les documents sont supprimés après l'envoi du rapport (24 h par défaut) | RGPD |

### 4.2 Exclus

- **Corriger les documents automatiquement.** L'OF reste responsable.
- OCR des signatures manuscrites ou scannées (v2 ; le MVP demande un CSV, un XLSX ou un PDF texte pour l'émargement).
- Contrôle de l'ensemble du référentiel Qualiopi (seulement les preuves au niveau de la session).
- Intégration à Digiforma et aux autres suites.

## 5. Données d'entrée

| Source | Contenu | Mode | Usage |
|---|---|---|---|
| **Documents du client** : convention, programme, émargement | Documents privés de session | **Privé** (production) ; **synthétique** (MVP et démo) | Tous les contrôles |
| **Guide de lecture du RNQ V10** et **arrêté du 28/10/2026** | Règles et preuves attendues | Public, codé à la main dans une base de règles | Références des règles |
| **Dossiers synthétiques v2 et v3** (DC-2.5, DC-3.3) | Sessions fictives avec lacunes G1 à G9 insérées | Mode 3 | Tests, démo, non-régression |

**R3 (aucune donnée privée nécessaire pour le MVP) est atteinte :** les données synthétiques suffisent pour construire et démontrer l'outil. En production, les documents des clients contiennent des **données personnelles des stagiaires** (noms, signatures), le RGPD s'applique donc (section 11).

## 6. Chaîne de traitement

```
e-mail reçu ─► lecture des pièces jointes (docx/pdf texte/csv/xlsx) ─► découpage en lignes numérotées
  ├─ moteur de règles (déterministe) : durées, signatures, dates, effectifs
  └─ contrôles de présence par LLM (qwen3.6, température 0, JSON, num_predict 1500) : 7 mentions
        chaque réponse doit citer un numéro de ligne, ou « absent »
  ─► fusion ─► attribution de la gravité ─► XLSX d'alertes ─► e-mail de synthèse ─► suppression des documents
```

- **Vitesse :** environ 27 s par dossier sur le serveur local (137 s pour 5 dossiers, DC-3.3).
- **Coût :** 7 appels LLM par session, moins de 0,02 € aux tarifs d'API intermédiaires (inféré).

## 7. Livrable

**XLSX d'alertes, une ligne par alerte :**

| Lacune | Gravité | Document | Ligne | Règle | Constat | Correction suggérée |
|---|---|---|---|---|---|---|
| G4 | Bloquant | émargement.xlsx | lignes 14-15 | Convention, art. 3 (21 h) | 17,5 h émargées contre 21 h convenues | Vérifier les absences et ajouter un justificatif ou une correction |
| G6 | À corriger | programme.docx | absent | RNQ V10, ind. 26 (accessibilité) | Aucune information sur l'accessibilité ni sur le référent handicap | Ajouter le paragraphe accessibilité et le nom du référent |

Un second onglet liste les **contrôles réussis**, pour que l'OF puisse classer le rapport comme preuve de son contrôle interne.

## 8. Qualité : comment mesurer le livrable

### 8.1 Indicateurs de qualité du livrable

| Indicateur | Définition | Cible | Preuves | Mesure |
|---|---|---|---|---|
| **Rappel des lacunes** | Lacunes insérées ou réelles trouvées ÷ lacunes présentes | ≥ 95 % (≥ 23/25 par jeu de test) | 25/25 (DC-3.3) | Jeux de test synthétiques figés ; dossiers réels étiquetés avec accord |
| **Fausses alertes** | Alertes sans lacune réelle | ≤ 2 par dossier ; cible ≤ 0,5 | 0 par dossier (DC-3.3) | Idem |
| **Couverture par type de lacune** | Chacun des types G1 à G9 testé au moins 3 fois | 9/9 types | G7 non testée (DC-3.3) | DC-4.2 |
| **Exactitude des citations** | L'alerte pointe le bon document et la bonne ligne | 100 % pour les mentions présentes | — | Contrôle par sondage |
| **Robustesse à la rédaction libre** | Rappel sur des dossiers non issus de modèles types | ≥ 90 % | Non testée | DC-4.2, puis documents réels |
| **Stabilité** | Même résultat sur une nouvelle exécution à température 0 | 100 % d'alertes identiques | Pas totalement stable au tour 2 (F-R2.3) | Double exécution ; alerte en cas d'écart |
| **Délai de réponse** | De l'e-mail reçu au rapport envoyé | ≤ 5 min | 27 s de calcul | Journaux |

### 8.2 Indicateurs de résultat pour le client

| Indicateur | Cible | Mesure |
|---|---|---|
| **Temps de correction** (K2) | Moins de 10 min par session, contre 30 à 60 min de contrôle manuel | Les OF pilotes chronomètrent |
| **Résultat d'audit** | 0 NC sur les preuves de session pour les sessions pré-contrôlées | Déclaration du client |
| **Usage** | ≥ 60 % des sessions d'un abonné contrôlées | Journaux |

### 8.3 Protocole de non-régression

Figer les jeux de test (v2, v3 et le jeu en rédaction libre de DC-4.2) avec leurs empreintes. Toute modification du vérificateur doit maintenir un rappel ≥ 95 % et ≤ 0,5 fausse alerte par dossier avant la mise en production.

## 9. Monétisation

### 9.1 Ligne budgétaire remplacée

| Ce que l'OF paie aujourd'hui | Prix | Source |
|---|---|---|
| Audit blanc | 690 € HT | src-59 |
| Journée de consultant | 800 à 1 200 € HT | src-51 |
| Logiciel de gestion de formation avec contrôles intégrés | 49 à 992 €/mois | src-53 |
| Temps interne | 30 à 60 min par session (inféré) | — |

### 9.2 Offres

| Offre | Prix (HT) | Rôle |
|---|---|---|
| **Démo gratuite** (dossier synthétique + alertes) + **1 vrai contrôle gratuit** | 0 € | R13 ; confiance |
| **Balayage pré-audit** : contrôle de toutes les sessions de l'échantillon attendu (jusqu'à 15 sessions), avec un rapport de synthèse | **190 €, une fois** | **Entrée** : environ un quart d'un audit blanc |
| **Illimité mensuel** | **19 €/mois** | **Développement** |
| Paiement à la session | 9 € | Pour les OF qui ont très peu de sessions |
| Offre groupée avec I1 | 39 €/mois (I1 + I6) | Vente croisée |

### 9.3 Économie unitaire (inféré)

- Environ 0,02 € d'IA par session, et environ 2 min de temps du fondateur par balayage pour la synthèse.
- La marge brute dépasse 95 %.

### 9.4 Projection de chiffre d'affaires

> **Hypothèses, pas des prévisions.** I6 se vend surtout aux clients et prospects d'I1. Ses chiffres dépendent du scénario central d'I1, avec un lancement au 4ᵉ mois.

| Hypothèse | Prudente | Centrale | Ambitieuse |
|---|---|---|---|
| Balayages pré-audit par mois (moyenne de l'année 1, à partir du 4ᵉ mois) | 2 | 5 | 10 |
| Conversion balayage → abonnement | 20 % | 35 % | 50 % |
| Part des abonnés d'I1 qui prennent l'offre groupée | 10 % | 25 % | 35 % |
| Attrition mensuelle | 4 % | 3 % | 2 % |

| Scénario central | Année 1 | Année 2 | Année 3 |
|---|---|---|---|
| Balayages pré-audit | 45 × 190 € = **8,6 k€** | 120 × 190 € = **22,8 k€** | 180 × 190 € = **34,2 k€** |
| Abonnés en fin d'année (seuls + offre groupée) | ≈ 30 | ≈ 120 | ≈ 250 |
| CA abonnements (base moyenne × 19 € × 12) | **2,7 k€** | **17,1 k€** | **42,2 k€** |
| **CA total (HT)** | **≈ 11 k€** | **≈ 40 k€** | **≈ 76 k€** |

| Scénario | Année 1 | Année 2 | Année 3 |
|---|---|---|---|
| Prudent | ≈ 5 k€ | ≈ 18 k€ | ≈ 35 k€ |
| Central | ≈ 11 k€ | ≈ 40 k€ | ≈ 76 k€ |
| Ambitieux | ≈ 22 k€ | ≈ 75 k€ | ≈ 140 k€ |

**TAM (hypothèse) :** environ 34 000 OF indépendants ou petits × 15 €/mois ≈ 6 M€/an. I6 se lit surtout comme **un revenu ajouté par client d'I1** : il fait passer la valeur annuelle d'un client d'environ 290 € à environ 520 € pour ceux qui prennent l'offre groupée.

### 9.5 Vue d'ensemble (I1 + I3 + I6, scénario central, hypothèses)

| | Année 1 | Année 2 | Année 3 |
|---|---|---|---|
| I1 | 29 k€ | 103 k€ | 228 k€ |
| I3 | 13 k€ | 48 k€ | 85 k€ |
| I6 | 11 k€ | 40 k€ | 76 k€ |
| **Total** | **≈ 53 k€** | **≈ 191 k€** | **≈ 389 k€** |

## 10. Mise sur le marché

1. **Vente croisée** dans les e-mails d'I1 et le digest gratuit : « Votre échantillon d'audit sera tiré à la réunion d'ouverture : pré-contrôlez vos sessions dès maintenant. »
2. **Même liste de prospection** qu'I1 (OF certifiés, personnes morales). L'argument : la démo synthétique et un vrai contrôle gratuit.
3. **Canal consultants :** les consultants lancent des balayages pour leurs clients (prix partenaire de 120 €).
4. **Calendrier :** cibler les OF 1 à 3 mois avant leur audit de surveillance ou de renouvellement.

## 11. Cadre juridique et conformité

- **Données personnelles (production) :** les feuilles d'émargement contiennent les noms et signatures des stagiaires.
  - L'OF est **responsable de traitement** et le fournisseur de l'outil est **sous-traitant** (RGPD, art. 28). Un **contrat de sous-traitance** (DPA) doit être signé avant tout traitement de documents réels.
  - Les données sont minimisées et traitées dans l'UE ou en local.
  - Les documents sont supprimés après le rapport (24 h par défaut), et aucune donnée ne sert à entraîner un modèle.
  - Un registre des traitements est tenu.
- **Simple conseil :** les alertes sont des recommandations ; l'OF reste responsable de sa conformité et de ses documents. À indiquer dans le rapport et les conditions générales.
- **Aucune caution officielle :** le produit n'est approuvé ni par le ministère ni par un certificateur.
- **Le MVP et la démo utilisent uniquement des données synthétiques.** Les documents réels ne sont traités qu'avec l'accord écrit du client, après signature du contrat de sous-traitance.

## 12. Plan de validation : passer de Conditionnel à Validé

1. Lancer **DC-4.2** (lacune G7 et dossiers en rédaction libre) pour s'assurer de la robustesse du vérificateur avant les documents réels.
2. Faire **un vrai pré-contrôle gratuit pour 3 OF** (contrat de sous-traitance signé, traitement local). Mesurer la précision sur documents réels et le temps de correction des alertes par l'OF (**K2**).
3. Prévendre le **balayage à 190 €** à au moins l'un d'eux (**R5**).

**Critères de réussite :** rappel ≥ 90 % et ≤ 1 fausse alerte par dossier réel ; au moins 1 balayage payé.

## 13. Jalons

| Jour | Livrable |
|---|---|
| 1 | Réception par e-mail et lecture des fichiers (DOCX, PDF texte, CSV, XLSX) ; numérotation des lignes |
| 2 | Moteur de règles (réutilisation de checker_v2) ; attribution de la gravité ; table des références aux règles V10 |
| 3 | XLSX d'alertes et e-mail de synthèse ; tâche de suppression |
| 4 | Jeu de test en rédaction libre (DC-4.2) ; lanceur de non-régression |
| 5 | Page de démo synthétique ; modèle de contrat de sous-traitance ; conditions générales |
| 6-7 | 3 contrôles pilotes sur documents réels (avec accord) |

## 14. Risques et parades

| Risque | Parade |
|---|---|
| Les documents réels diffèrent des modèles types (rédaction libre, scans) | DC-4.2 ; OCR en v2 ; alertes « illisible » plutôt que des oublis silencieux |
| Résultats du LLM pas totalement stables (F-R2.3) | Température 0 ; double exécution avec alerte en cas d'écart ; contrôles par règles partout où c'est possible |
| Responsabilité si une lacune manquée entraîne une NC | Conditions de « simple conseil » ; responsabilité plafonnée au prix ; garantie limitée au remboursement |
| Violation du RGPD | Traitement local, suppression, contrat de sous-traitance, conservation minimale |
| Les suites logicielles (Digiforma) améliorent leurs contrôles | Cibler les OF sans suite ; rester indépendant des suites |
| Mauvaise interprétation des règles V10 | Base de règles relue par un consultant Qualiopi (rémunéré une fois) et versionnée |

## 15. Glossaire

| Terme | Sens |
|---|---|
| **Convention de formation** | Contrat entre l'OF et l'acheteur (entreprise ou particulier) : durée, dates, prix |
| **Programme** | Document qui décrit objectifs, prérequis, contenu, modalités, évaluation et accessibilité |
| **Feuille d'émargement** | Feuille de présence signée par demi-journée par les stagiaires et le formateur ; preuve principale d'assiduité |
| **Échantillon d'audit** | Sessions tirées par l'auditeur ; depuis l'arrêté, communiqué à la réunion d'ouverture |
| **Lacunes G1 à G9** | Types d'oublis testés (mentions du programme, heures, signatures, accessibilité, référent, qualification du formateur, satisfaction) |
| **Moteur de règles / contrôle par LLM** | Contrôles par code déterministe (exacts) / contrôles par modèle de langage de la présence de mentions |
| **Rappel / fausse alerte** | Part des lacunes réelles trouvées / alerte levée sans lacune réelle |
| **Contrat de sous-traitance (DPA)** | Contrat prévu par l'article 28 du RGPD entre le responsable de traitement (l'OF) et le sous-traitant (le fournisseur) |
| **Audit blanc** | Audit de simulation réalisé par un consultant |
| **Mode 3** | Données synthétiques (fictives) servant à construire et démontrer l'outil |
