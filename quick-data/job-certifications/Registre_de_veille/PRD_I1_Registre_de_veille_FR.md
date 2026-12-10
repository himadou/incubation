# PRD — I1 « Registre de veille prêt pour l'audit »

| | |
|---|---|
| **Run / source** | A1-2026-12, rapport final du 09/12/2026 |
| **Statut** | Conditionnel. Toutes les règles vérifiables par les données sont atteintes. K2 (temps gagné) et R5 (retour sur investissement) attendent une validation auprès de prospects. |
| **Niveau d'automatisation** | 2 : sous-tâches enchaînées S1 + S2 + S3 → S9 |
| **Responsable** | Le fondateur (seul) |
| **Délai de construction du MVP** | 1 semaine avec Claude Code |
| **Version** | v1.0, 09/12/2026 |

---

## 1. Résumé

Chaque mois, I1 envoie à un organisme de formation (OF) certifié Qualiopi un **registre de veille** prêt à classer. Il couvre les indicateurs Qualiopi 23, 24 et 25 et arrive en fichier XLSX joint à un e-mail. Chaque ligne est datée et sourcée :
- textes légaux et réglementaires parus au Journal officiel, avec leur NOR, un lien et leur date d'entrée en vigueur ;
- évolutions des fiches RNCP et RS dans le domaine de formation (NSF) de l'OF, calculées entre deux exports officiels datés ;
- éléments de veille pédagogique et technologique.

Le formateur ne remplit que deux colonnes, « décision » (ce qu'on en fait) et « diffusé à » (qui a été informé), ce qui lui prend 10 à 15 minutes. Une offre d'entrée, le **pack pré-audit**, reconstitue les 12 derniers mois pour que l'OF arrive à son audit avec des preuves complètes.

## 2. Problème

### 2.1 Le problème à résoudre

À chaque audit, tout OF certifié Qualiopi doit prouver :
1. qu'il **assure une veille** légale et réglementaire (ind. 23), sur les emplois, les métiers et les compétences de son domaine (ind. 24), et sur les innovations pédagogiques et technologiques (ind. 25) ;
2. qu'il **exploite** cette veille : décisions, diffusion, adaptations.

Aujourd'hui, cette veille se fait à la main :
- les textes sont collectés sans flux (S1) ;
- les fiches RNCP et RS sont comparées à la main (S2) ;
- les éléments sont remis en forme dans un dossier de preuves avant chaque audit (S9).

Effort estimé (inféré) : 60 à 120 min par semaine pour la veille réglementaire, 30 à 60 min par mois pour la veille métier, 2 à 4 h de remise en forme par audit.

### 2.2 Pourquoi c'est urgent maintenant

- **Guide de lecture du RNQ, version V10 (30/10/2026) :** indicateurs réécrits ; l'indicateur 23 inclut désormais un contrôle du dépôt des comptes annuels (non-dépôt = NC majeure) (src-22, src-24).
- **Arrêté du 28/10/2026, en vigueur le 1ᵉʳ/11/2026 :**
  - l'échantillon audité est communiqué à la réunion d'ouverture ;
  - **une preuve absente le jour de l'audit vaut non-conformité** ;
  - **5 NC mineures valent une NC majeure** ;
  - période transitoire jusqu'au 31/12/2026 (src-9, src-25, src-57).
- **16 476 OF** ont été retirés de la liste de la DGEFP entre le 15/08 et le 01/10/2026 (src-43) : la pression pour rester en conformité est visible.
- Les audits de surveillance ont lieu entre le 14ᵉ et le 22ᵉ mois du cycle de certification : chaque mois, des OF arrivent à l'audit.

### 2.3 Pourquoi les solutions existantes ne le résolvent pas

- **Les digests de veille génériques** (Cipia 39 €/an, FormAveille 19 €/mois, veillernq-facile 149 €/an, Legisocial 20 €/mois) envoient le même contenu national à tous. Ils ne suivent pas **la spécialité de l'OF** et ne produisent pas de registre au format preuve.
- **Kaliio Premium** (22,90 €/mois) et **Formiva** (offre gratuite) centralisent la veille dans une plateforme, de façon générique.
- **Les logiciels de gestion de formation** (Digiforma, Dendreo, 49 à 992 €/mois) gèrent l'administratif Qualiopi, pas les écarts de fiches par NSF.
- **Les assistants IA généralistes** savent citer les grands textes, mais ne peuvent pas comparer des exports RNCP/RS datés sans code, et inventent des références quand ils n'ont pas le texte source.

### 2.4 Pourquoi I1 le résout

- **C'est précis :** la comparaison des exports officiels par NSF est déterministe (lignes de fiches justes à 58/58 dans DC-3.1), et les textes sont extraits du Journal officiel avec leur NOR.
- **C'est rapide à relire :** chaque ligne porte sa source, sa date et son lien, donc une ligne se vérifie en quelques secondes.
- **C'est au format preuve :** un XLSX avec un onglet « depuis votre dernier audit », prêt à montrer à l'auditeur.
- **L'humain garde la main :** les colonnes de décision restent vides pour le formateur. C'est l'« exploitation » qu'attend l'auditeur, et cela évite toute preuve fabriquée (src-56).
- **C'est éprouvé sur données réelles :** les registres de 5 OF certifiés tirés au sort ont été construits uniquement à partir de données publiques, avec une précision stricte de 0,872, en moins de 10 min de calcul chacun (DC-3.1).

## 3. Clients

### 3.1 Segments

| Segment | Taille | Douleur | Priorité |
|---|---|---|---|
| **OF certifiés indépendants et très petites structures** (0 à 5 formateurs) | Environ 74 % des 45 774 OF certifiés (src-20, src-43) | Personne pour la veille ; stress de l'audit | **Principal** |
| OF petits et moyens (6 à 50 formateurs) | L'essentiel des 26 % restants | Responsable qualité débordé ; plusieurs NSF | Secondaire |
| **Consultants Qualiopi et assistant(e)s d'OF en freelance** | Inconnue (Malt, réseaux de freelances) | Font la veille à la main pour de nombreux clients | **Canal partenaire** |
| Certificateurs, Carif-Oref, fédérations | Environ 15 réseaux régionaux, plus les fédérations | Veulent apporter de la valeur à leurs adhérents | Partenaires de distribution |

### 3.2 Personas

- **Sophie, formatrice indépendante en management (NSF 310), seule formatrice, certifiée en 2025.** Son audit de surveillance a lieu en mars 2027. Elle parcourt une newsletter gratuite et ne conserve rien au format preuve. *Ce qu'elle veut :* « Arriver à l'audit avec des preuves datées, sans y passer mes week-ends. »
- **Karim, responsable qualité d'un OF de 12 formateurs (NSF 326 et 332).** Il tient un registre Excel à la main. *Ce qu'il veut :* « Arrêter le copier-coller ; ne faire que décider. »
- **Nathalie, consultante Qualiopi avec 25 OF clients.** *Ce qu'elle veut :* « Livrer la veille à chaque client sans y passer une journée par client. »

### 3.3 Acheteur et utilisateur

L'utilisateur est le formateur ou le responsable qualité. L'acheteur est le dirigeant de l'OF, souvent la même personne dans un OF individuel. L'achat se fait par carte ou sur facture, pour un petit montant, sans procédure d'achat (cycle de vente court, inféré, R12).

## 4. Périmètre

### 4.1 Inclus dans le MVP

| ID | Fonctionnalité | Correspond à |
|---|---|---|
| F1 | **Registre mensuel XLSX** avec les onglets `registre`, `à vérifier` et `depuis <date>` | S9, ind. 23-25 |
| F2 | **Lignes réglementaires S1** : textes du JORF qui concernent tous les OF privés, chacun avec NOR, nature, date, lien, un effet en deux lignes et l'entrée en vigueur (`multiple`, avec les dates par article, si besoin) | S1, CP11/CP12, ind. 23 |
| F3 | **Lignes métier S2** : fiches RNCP/RS ajoutées, échues ou modifiées (statut, date de fin, partenaires, contenu) dont le **NSF principal** est celui de l'OF, avec les deux dates d'export ; les fiches qui ne correspondent qu'à un NSF secondaire vont dans `à vérifier` | S2, ind. 24 |
| F4 | **Lignes pédagogiques et technologiques S3** : courte liste sélectionnée (AI Act, textes sur le numérique et la pédagogie), sourcée | S3, ind. 25 |
| F5 | **Colonnes humaines vides** : `décision`, `action`, `diffusé à`, `date de revue` | Exigence d'exploitation |
| F6 | **Reconstitution rétroactive** : historique sur 12 mois à partir des exports archivés (pack pré-audit) | S9, F-3.3 |
| F7 | **Contrôle du dépôt des comptes (ind. 23 V10)** pour l'OF (pack pré-audit) : comptes déposés ou non, d'après les données publiques d'entreprise | Ind. 23 V10 (argument d'I8) |
| F8 | **Envoi par e-mail** avec le XLSX en pièce jointe, un résumé de 5 lignes et sans compte à créer | Piste C4 |
| F9 | **Formulaire d'inscription** : SIRET (NSF et forme juridique repris de la liste publique des OF), confirmation du NSF principal, date du dernier audit, e-mail | Mode 2 |

### 4.2 Exclus de la v1

- Assistant conversationnel et tableau de bord web (la phase de test est asynchrone).
- Lignes de branche (IDCC). La liste publique ne donne pas l'IDCC ; elles viendront en v2 via un champ de formulaire.
- Rédiger les décisions ou actions à la place de l'OF. **Jamais**, à cause de K4 et du risque de fraude.
- LMS ou mise à jour des contenus de formation (S7).
- Textes régionaux ou sectoriels hors du NSF de l'OF.

## 5. Données d'entrée

| Source | Contenu | Format, accès | Licence | Historique | Usage |
|---|---|---|---|---|---|
| **Données ouvertes du JORF (DILA)** (echanges.dila.gouv.fr/OPENDATA/JORF) | Tous les textes du JO, avec métadonnées et notices | XML (stock annuel + incréments quotidiens), sans clé | Licence Ouverte | Stock complet ; environ 1 mois d'incréments seulement en ligne, donc **collecte et archivage quotidiens** | S1 |
| **Exports RNCP/RS v4.1 de France compétences** (data.gouv.fr) | Toutes les fiches : statut, dates, NSF, partenaires, blocs | XML zippé, quotidien, sans clé | Licence Ouverte | Quotidien depuis le 19/06/2020 | S2, reconstitution |
| **Liste publique des OF** (Mon Activité Formation) | SIRET, statut Qualiopi, codes NSF, nombre de formateurs | CSV, sans clé | Licence Ouverte | Pas de versions, sauf la Wayback Machine, donc **instantanés dès le premier jour** | Inscription, liste de prospects |
| **API Recherche d'entreprises** | Forme juridique, état, adresse, dépôts financiers | API JSON, sans clé | Licence Ouverte | État actuel | Filtre personnes morales, F7 |
| Sources S3 sélectionnées | AI Act, Centre Inffo, sites ministériels | Web | Selon la source | — | S3 |
| **Formulaire client** | Confirmation du NSF, date du dernier audit, e-mail | Formulaire web | — | — | Personnalisation |

Aucune donnée privée du client n'est nécessaire (R3 atteinte).

## 6. Chaîne de traitement (conception technique)

```
collecte quotidienne : incréments JORF, export RNCP/RS ─► archive (datée, SHA-256)
chaque mois (1er jour ouvré) :
  textes JORF du mois ─► pré-filtre par mots-clés ─► classifieur LLM (S1/S2/BRANCHE/NON)
     ─► filtre déterministe (mot-clé de droit de la formation dans le titre ou la notice ;
        textes sur les agents publics → NON)
     ─► rattachement S2 au NSF ((code NSF) dans le texte → intitulé de fiche → NSF du classifieur)
  pour les lignes S1 ─► extraction de l'entrée en vigueur (notice d'abord, découpage par article)
     ─► règle déterministe « multiple » pour les clauses propres à certains articles (Q-3.1)
  ─► effet en deux lignes (LLM, à partir du seul texte source)
  export RNCP/RS (M) vs (M-1) ─► diff déterministe ─► filtre par NSF principal de chaque OF
  ─► assemblage du XLSX par OF ─► e-mail
```

- **Modèles :** MVP sur modèles locaux (qwen3.6 pour l'extraction, gpt-oss:20b pour la classification). En production, passage possible à une API de gamme intermédiaire (environ 2/10 USD par million de tokens), soit **environ 0,15 USD par registre** (inféré).
- **Mutualisation :** la classification et l'extraction S1 sont calculées **une fois par mois pour tous les clients** ; seuls le filtre NSF et l'assemblage tournent par OF (environ 1 s).
- **Reproductibilité :** chaque ligne conserve l'empreinte du fichier source et les dates des exports comparés.

## 7. Livrable

### 7.1 Le registre (XLSX), onglet `registre`

| Colonne | Exemple |
|---|---|
| N° | 2026-11-03 |
| Indicateur | 23 |
| Type | Arrêté |
| Intitulé | Arrêté du 28 octobre 2026 relatif aux modalités d'audit… |
| Référence | NOR TRSD2609878A |
| Lien | https://www.legifrance.gouv.fr/… |
| Date de publication | 01/11/2026 |
| Entrée en vigueur | multiple : 01/11/2026 (art. 1) ; 01/01/2027 (art. 2) |
| Effet (2 lignes) | Échantillon communiqué à l'ouverture ; preuve absente = NC… |
| Source comparée | (lignes S2) export du 01/11/2026 vs 01/12/2026 |
| **Décision** | *(vide : à remplir par le formateur)* |
| **Action / diffusé à** | *(vide)* |
| **Revu le / par** | *(vide)* |

Les autres onglets sont `à vérifier` (fiches à NSF secondaire) et `depuis <date du dernier audit>` (reconstitution rétroactive).

### 7.2 L'e-mail

L'objet est « Votre registre de veille — novembre 2026 (14 éléments, 3 à décider) ». Le corps contient un résumé de 5 lignes sur ce qui a changé et ce qui demande une décision, avec le XLSX en pièce jointe.

### 7.3 Offre gratuite (permanente)

Un **digest mensuel de l'indicateur 23** : les mêmes lignes S1, de même qualité, sans les lignes métier du NSF ni le format registre. Son coût marginal est proche de 0 €, car les lignes S1 sont calculées une seule fois pour tous.

## 8. Qualité : comment mesurer le livrable

### 8.1 Indicateurs de qualité du livrable

| Indicateur | Définition | Cible (MVP) | Preuves à ce jour | Mesure |
|---|---|---|---|---|
| **Précision stricte** | Lignes justes ÷ lignes de l'onglet principal (pertinente pour l'OF, bon événement, bon effet, bonne entrée en vigueur) | ≥ 0,85 par mois, cumulé | 0,872 (DC-3.1), 0,816 (DC-2.2) | Le fondateur étiquette chaque mois 5 registres tirés au sort, à l'aveugle |
| **Rappel S1** | Textes S1 pertinents trouvés ÷ textes S1 pertinents du mois (étiquetage manuel) | ≥ 0,90 | 12/12 (DC-2.2) | Mois de contrôle étiquetés à la main (DC-4.1) |
| **Exactitude de l'entrée en vigueur** | Dates justes, y compris `multiple` | ≥ 95 % | 95 % (DC-2.3) ; 2/4 erreurs sur des clauses propres à certains articles (DC-3.1), corrigées par la règle « multiple » | Vérification ligne à ligne contre le texte |
| **Exactitude des lignes de fiches** | Événements RNCP/RS justes | 100 % (déterministe) | 58/58 (DC-3.1) | Contrôle par sondage contre les deux exports |
| **Références inventées** | Lignes dont la source n'existe pas ou ne dit pas cela | **0** (bloquant) | 0/20 (DC-1.3) | Contrôle automatique que le lien répond et que le NOR existe |
| **Fraîcheur** | Jours entre la fin du mois et la livraison | ≤ 3 jours ouvrés | — | Journaux |
| **Couverture** | Lignes de l'onglet principal par OF et par mois | ≥ 4 (alerte si 0) | 8 à 27 (DC-3.1) | Journaux |

### 8.2 Indicateurs de résultat pour le client

| Indicateur | Cible | Mesure |
|---|---|---|
| **Temps de relecture** (K2) | ≤ 15 min par registre mensuel, contre 60 à 120 min par semaine avant | 3 à 5 clients pilotes chronomètrent |
| **Taux de remplissage** des colonnes de décision | ≥ 70 % des lignes décidées sous 30 jours | Le client renvoie le registre (facultatif) |
| **Résultat d'audit** | 0 NC sur les indicateurs 23 à 25 pour les clients qui ont classé le registre | Déclaration du client après l'audit (déclenche aussi la garantie C8) |
| **Fidélisation** | ≥ 85 % à 6 mois | Facturation |

### 8.3 Protocole de non-régression

Avant tout changement de prompt, de modèle ou de filtre, relancer les mois étiquetés figés (novembre 2026 et les mois de contrôle) et bloquer la mise en production si la précision stricte baisse de plus de 0,03.

## 9. Monétisation

### 9.1 Ligne budgétaire remplacée

| Ce que l'OF paie aujourd'hui | Prix | Source |
|---|---|---|
| Consultant Qualiopi | 800 à 1 200 € HT/jour (450 à 740 € sur Malt) | src-51, src-40 |
| Assistant(e) d'OF en freelance | 35 à 60 €/h | src-51 |
| Abonnement de veille générique | 19 à 39 € par mois ou par an | src-18, src-54 |
| Audit blanc | 690 € HT | src-59 |

### 9.2 Offres

| Offre | Prix (HT) | Payeur | Rôle |
|---|---|---|---|
| **Digest gratuit** (ind. 23, mensuel) | 0 € | — | Captation de prospects, R13 |
| **Pack pré-audit** : registre rétroactif sur 12 mois + contrôle du dépôt des comptes (ind. 23 V10) | **149 €, une fois** | OF | **Entrée** : environ un quart d'une journée de consultant |
| **Abonnement** : registre mensuel | **29 €/mois** ou 290 €/an | OF | **Développement** |
| **Licence partenaire** (marque blanche pour consultants et assistants) | **12 € par client et par mois** (fourchette 9 à 15 €) | Consultant | Canal |
| Garantie (C8) | Remboursement du pack si l'auditeur relève une NC sur les indicateurs 23 à 25 pour un registre classé | — | Inversion du risque, plafonnée au prix payé |

### 9.3 Économie unitaire (inféré)

- **Coût IA :** environ 0,15 USD par registre aux tarifs d'API intermédiaires, ou environ 0 € sur modèles locaux.
- **Infrastructure :** environ 20 à 50 €/mois (serveur, envoi d'e-mails, stockage).
- **Marge brute :** plus de 95 % sur les abonnements.
- **Temps du fondateur :** environ 0,5 h par pack pré-audit tant qu'il est relu à la main, puis presque rien une fois automatisé. S'y ajoutent environ 4 h par mois d'étiquetage qualité.

### 9.4 Projection de chiffre d'affaires

> **Tous les chiffres ci-dessous sont des hypothèses de planification, pas des prévisions.** Hypothèses : capacité de prospection d'environ 400 prospects par mois (10 à 15 h de travail seul pour 100 prospects, inféré), taux de conversion indiqués, attrition de 3 % par mois. À valider par la prévente (section 12).

| Hypothèse | Prudente | Centrale | Ambitieuse |
|---|---|---|---|
| Packs vendus par mois (moyenne de l'année 1) | 4 | 8 | 15 |
| Conversion pack → abonnement | 25 % | 40 % | 50 % |
| Abonnements directs issus du digest gratuit, par mois | 1 | 3 | 6 |
| Consultants partenaires au 12ᵉ mois (× 10 clients) | 2 | 5 | 10 |
| Croissance des ventes nouvelles en années 2 et 3 | × 1,5 | × 2 | × 2,5 |

| Scénario central | Année 1 | Année 2 | Année 3 |
|---|---|---|---|
| Packs pré-audit | 96 × 149 € = **14,3 k€** | 150 × 149 € = **22,4 k€** | 220 × 149 € = **32,8 k€** |
| Abonnements (OF payants en fin d'année) | ≈ 65 | ≈ 250 | ≈ 500 |
| CA abonnements (base moyenne × 29 € × 12) | **11,1 k€** | **55,7 k€** | **130 k€** |
| Licences partenaires (clients en fin d'année) | 50 | 300 | 600 |
| CA partenaires | **3,6 k€** | **25,2 k€** | **64,8 k€** |
| **CA total (HT)** | **≈ 29 k€** | **≈ 103 k€** | **≈ 228 k€** |
| Revenu mensuel récurrent (MRR) en fin d'année | ≈ 2,5 k€ | ≈ 10,9 k€ | ≈ 21,7 k€ |

| Scénario | Année 1 | Année 2 | Année 3 |
|---|---|---|---|
| Prudent | ≈ 13 k€ | ≈ 40 k€ | ≈ 80 k€ |
| Central | ≈ 29 k€ | ≈ 103 k€ | ≈ 228 k€ |
| Ambitieux | ≈ 55 k€ | ≈ 200 k€ | ≈ 450 k€ |

**Contrôle de cohérence avec le marché :** le TAM vaut 45 774 OF × 290 €/an ≈ 13 M€/an (src-20 ; les 290 € sont une hypothèse). L'année 3 du scénario central représente environ **1,7 % du TAM**, soit environ 1,1 % des OF certifiés en abonnés. C'est plausible pour un fondateur seul qui s'appuie sur un canal partenaire.

**Seuil de rentabilité :** les coûts d'infrastructure sont couverts dès 3 abonnés. Un revenu net d'environ 3 k€ par mois pour le fondateur demande environ 60 à 70 k€ de CA annuel, atteint au début de l'année 2 dans le scénario central.

## 10. Mise sur le marché

1. **Prospection « valeur d'abord » :** chaque e-mail contient l'écart de spécialité gratuit du prospect pour le dernier mois, calculé à partir des données publiques.
   - Destinataires : personnes morales uniquement (F-4.1).
   - Base légale : intérêt légitime en B2B, message en rapport avec la fonction du destinataire, lien de désinscription, sans pixel de suivi (CNIL, src-38).
2. **Ciblage par échéance :** les OF dont la date anniversaire de certification place l'audit de surveillance (mois 14 à 22) dans les 3 mois. Les dates de certification viennent de la liste publique, quand elles y figurent.
3. **Partenaires :** consultants et assistants Qualiopi (licence partenaire), réseaux Carif-Oref et fédérations (digest gratuit offert à leurs adhérents).
4. **Déclencheurs de conversion dans le digest gratuit :** « Votre audit est dans X semaines : obtenez votre registre sur 12 mois » et « 3 nouvelles fiches dans votre NSF ce mois-ci ».
5. **Seconde vente :** I6, le pré-contrôle des sessions.

## 11. Cadre juridique et conformité

- **Jamais d'antidatage :** les lignes reconstituées portent leur date de publication, et le registre indique « constitué le <date> ». Les colonnes de décision sont remplies uniquement par l'OF (src-56).
- **Aucune garantie de conformité :** l'outil fournit de la matière de veille, et l'OF reste responsable. La garantie C8 est plafonnée au prix payé.
- **RGPD :** les données client sont un e-mail professionnel et un SIRET. La prospection est en B2B, sur la base de l'intérêt légitime, avec possibilité d'opposition. Aucune donnée personnelle n'est traitée dans les registres.
- **Licences des sources :** Licence Ouverte. Citer la DILA et France compétences en pied de document.

## 12. Plan de validation (cette semaine) : passer de Conditionnel à Validé

1. Produire les registres de novembre et les packs pré-audit sur 12 mois pour **5 OF** de la liste publique (NSF et tailles variés), avec le pipeline de DC-3.1. Le fondateur relit chaque ligne S1.
2. Les envoyer, et demander à chaque OF de chronométrer sa veille actuelle et sa relecture du registre (**K2**).
3. **Prévendre** le pack à 149 € avec acompte ou paiement à la livraison (**R5**, signal direct pour R11).
4. Lancer DC-4.1 (mois de contrôle, règle « multiple ») avant d'automatiser l'envoi.

**Critères de réussite :** au moins 2 OF sur 5 paient, et la relecture prend 15 min ou moins.

## 13. Jalons (semaine du MVP)

| Jour | Livrable |
|---|---|
| 1 | Collecteurs quotidiens (JORF, RNCP/RS) avec archive et empreintes ; inscription d'un OF à partir de son SIRET |
| 2 | Classifieur, filtre et rattachement S2 (réutilisation des scripts du tour 3) |
| 3 | Extraction de l'entrée en vigueur avec la règle « multiple » ; lignes d'effet |
| 4 | Diff RNCP/RS par NSF principal ; constructeur de reconstitution rétroactive |
| 5 | Assemblage du XLSX (3 onglets) et envoi par e-mail ; digest gratuit |
| 6 | Jeu de non-régression et fiche d'étiquetage ; rapport qualité |
| 7 | 5 registres pilotes produits, relus et envoyés |

## 14. Risques et parades

| Risque | Impact | Parade |
|---|---|---|
| Le filtre S1 a été ajusté sur novembre et pourrait ne pas se généraliser (F-3.1) | La précision chute (0,55 sans filtre) | DC-4.1 sur des mois de contrôle ; étiquetage mensuel ; seuil de non-régression |
| Peu de textes S1 par mois, donc une erreur se répète dans tous les registres | Erreurs visibles | Relecture humaine des lignes S1 communes avant envoi (environ 15 min par mois pour tous) |
| NSF principal pris comme le premier code listé (pas d'indicateur dans le XML) | Mauvaises lignes métier | Fiches à NSF secondaire dans `à vérifier` ; le client confirme son NSF à l'inscription |
| Incréments du JORF en ligne pendant environ 1 mois seulement | Trous dans l'historique | Collecte et archivage quotidiens dès le premier jour |
| Concurrents bon marché ou gratuits | Pression sur les prix | Se différencier par l'historique de spécialité et le format preuve, pas par le prix |
| Les règles Qualiopi changent encore | Format du registre dépassé | Format calé sur le guide de lecture, lui-même suivi en S1 |

## 15. Questions ouvertes

- Les auditeurs accepteront-ils un registre de veille construit par un outil et décidé par un humain ? À poser à 2 ou 3 certificateurs.
- Pour les OF indépendants, un prix annuel (290 €) fonctionne-t-il mieux qu'un prix mensuel ?
- Faut-il ajouter les lignes de branche (IDCC) par un champ de formulaire en v2 ?

## 16. Glossaire

| Terme | Sens |
|---|---|
| **OF** | Organisme de formation |
| **Qualiopi / RNQ** | Certification qualité obligatoire pour les OF qui reçoivent des fonds publics ou mutualisés, et son référentiel national (33 indicateurs) |
| **Ind. 23 / 24 / 25** | Indicateurs Qualiopi : veille légale et réglementaire / veille emplois, métiers et compétences / veille pédagogique et technologique |
| **Guide de lecture V10** | Guide officiel qui précise les preuves attendues pour chaque indicateur (30/10/2026) |
| **NC** | Non-conformité relevée en audit ; depuis le 1ᵉʳ/11/2026, 5 mineures valent une majeure |
| **JORF / DILA / NOR** | Journal officiel / direction qui le publie / identifiant unique d'un texte publié |
| **RNCP / RS** | Répertoire national des certifications professionnelles / Répertoire spécifique |
| **NSF** | Nomenclature des spécialités de formation (code du domaine de formation) |
| **Exploitation de la veille** | Preuve que la veille a donné lieu à des décisions et à une diffusion |
| **Reconstitution rétroactive** | Reconstruction des 12 derniers mois à partir des données officielles archivées, datée par publication |
| **Précision stricte** | Part des lignes entièrement justes (pertinence, événement, effet, date) |
| **HT** | Hors taxes |
| **MRR** | Revenu mensuel récurrent |
| **Marque blanche** | Produit revendu par un partenaire sous son propre nom |
