# PRD — I3 « Pack sources du dossier de veille FPA »

| | |
|---|---|
| **Run / source** | A1-2026-12, rapport final du 09/12/2026 |
| **Statut** | Conditionnel. Toutes les règles vérifiables par les données sont atteintes. R1 et R4 sont confirmées par DC-3.2 (332 centres vendeurs). K2 (temps gagné) et R5 (retour sur investissement) attendent une validation auprès des centres. |
| **Niveau d'automatisation** | 2 : sous-tâches enchaînées S1 + S2 + S4 → S9 (version examen) |
| **Responsable** | Le fondateur (seul) |
| **Délai de construction du MVP** | 1 semaine avec Claude Code ; partage l'essentiel de sa chaîne de traitement avec I1 |
| **Version** | v1.0, 09/12/2026 |

---

## 1. Résumé

I3 fournit à chaque stagiaire qui prépare le **titre professionnel Formateur professionnel d'adultes (TP FPA, RNCP37275)** un **pack de sources** personnalisé pour le chapitre 4 de son *dossier technique*, le dossier de veille évalué au bloc 4. Le pack contient quatre parties :
1. Une liste sourcée de sources de veille pour la spécialité du stagiaire.
2. Une **cartographie des acteurs locaux** (formation, emploi et insertion, spécialité) : personnes morales uniquement, chacune avec SIRET, commune, source et date.
3. Des **événements datés de la spécialité** (évolutions des fiches RNCP/RS du NSF du stagiaire).
4. Des **éléments réglementaires datés** (droit de la formation).

**Le stagiaire choisit, vérifie et rédige.** Le pack n'écrit jamais le dossier à sa place. Il est vendu aux **centres de formation qui préparent au titre**, sous forme de licence par promotion.

## 2. Problème

### 2.1 Le problème à résoudre

Le bloc 4 est évalué en partie sur un *dossier technique* de 10 à 15 pages, présenté à l'oral (15 min) puis questionné par le jury (10 min) (RE v07, src-5). La partie veille demande au candidat :
- d'identifier des sources de veille pertinentes pour sa spécialité ;
- de cartographier les acteurs de son territoire (organismes de formation, structures d'emploi et d'insertion, acteurs de la spécialité) ;
- de présenter des éléments de veille datés et sourcés, réglementaires et liés à son métier ou à sa spécialité.

Les candidats rassemblent tout cela à la main, souvent sans méthode. Ils passent **10 à 20 heures** sur ce chapitre (inféré) et aboutissent souvent à des éléments non datés ou non sourcés. Les formateurs des centres doivent expliquer et corriger la même structure à chaque promotion.

### 2.2 Pourquoi maintenant

- 2026 apporte de nombreux sujets de veille : Qualiopi V10, l'arrêté du 28/10/2026, la loi anti-fraudes 2026-534, les évolutions du CPF, l'AI Act. Les candidats ont besoin d'éléments récents et datés.
- **Le RNCP37275 arrive à échéance le 29/04/2028**, et une révision du titre suivra. La veille sur la certification elle-même devient un sujet d'actualité.
- Aucun outil dédié au chapitre 4 n'existe (src-46). Les assistants IA généralistes **inventent des acteurs locaux** quand ils n'ont pas de données sources.

### 2.3 Pourquoi les solutions existantes ne le résolvent pas

| Solution | Prix | Manque |
|---|---|---|
| Modèles de dossier (je-passe-mon-titre-pro, montitrepro) | 9,99 à 44,56 € | Structure seulement, pas de données |
| Coaching | 60 à 100 €/h | Cher, pas de données |
| Préparation de 2 jours (Dawan) | 2 475 € HT | Méthode et répétition, pas de données personnalisées |
| Guides gratuits en ligne | 0 € | Structure seulement (src-33) |
| Assistant IA généraliste | 0 à 20 €/mois | Non sourcé ; acteurs inventés ; risque de rédaction à la place du candidat à l'examen |

### 2.4 Pourquoi I3 le résout

- **Les données sont réelles et sourcées :** chaque acteur a un SIRET et une source, chaque événement une date d'export, chaque texte un NOR. Le candidat peut les montrer au jury.
- **C'est personnalisé :** le pack est construit pour le NSF et le département du stagiaire.
- **C'est sûr pour l'examen :** des sources uniquement, sans texte rédigé. Le candidat reste l'auteur, ce qui le met à l'abri des questions du jury sur la paternité de son dossier.
- **C'est éprouvé :** une construction chronométrée a dépassé tous les seuils (DC-2.1), et les données publiques suffisent pour la cartographie locale (DC-1.4).

## 3. Clients

### 3.1 Segments

| Segment | Taille | Rôle | Priorité |
|---|---|---|---|
| **Centres qui vendent le TP FPA sur Mon Compte Formation** | **332 SIRET** (306 SIREN) dans 17 régions (DC-3.2) | **Acheteur** (licence par promotion) | **Principal** |
| Autres partenaires habilités (examen seulement, hors CPF, inactifs) | Environ 670 de plus (1 002 partenaires au total, DC-1.1) | Acheteur | Secondaire |
| Candidats individuels (CPF, VAE, autofinancement) | Environ 2 750 titres délivrés par an (2024, daté, src-27) | Utilisateur ; acheteur du pack à 39 € | Développement |
| Réseaux de certificateurs, Afpa | Quelques-uns | Financeur | Option |

### 3.2 Personas

- **Laurence, coordinatrice pédagogique d'une formation FPA** (12 stagiaires par promotion, 3 promotions par an, titre complet vendu environ 5 000 €). *Ce qu'elle veut :* « Amener chaque stagiaire à un chapitre 4 solide sans refaire les mêmes corrections 36 fois par an. »
- **Mehdi, stagiaire FPA, ancien électricien en reconversion vers la formation** (NSF 255). *Ce qu'il veut :* « Trouver les bonnes sources et les acteurs locaux de mon domaine sans y passer mes soirées, et savoir répondre au jury. »

### 3.3 Acheteur et utilisateur

L'**acheteur** est le centre, qui a le budget : l'offre médiane est de 3 600 € et de 5 000 € pour le titre complet (DC-3.2). L'**utilisateur** est le stagiaire. La licence coûte moins de 1 % du prix payé pour un seul stagiaire.

## 4. Périmètre

### 4.1 Inclus dans le MVP

| ID | Fonctionnalité | Correspond à |
|---|---|---|
| F1 | **Partie 1, sources :** liste de sources officielles et professionnelles pour le NSF (fiches RNCP, observatoires, branches, fédérations, sites officiels), chacune avec URL, type et intérêt | CP12 ; chapitre 4, partie 1 |
| F2 | **Partie 2, cartographie locale :** acteurs de la formation (liste publique des OF), de l'insertion (API SIAE), acteurs publics (API Annuaire : agences France Travail, Missions locales, Cap emploi, DREETS), acteurs de la spécialité. Chaque ligne : personne morale, SIRET, commune, catégorie, source, date | CP11/CP12 ; partie 2 |
| F3 | **Partie 3, événements de la spécialité :** fiches RNCP/RS du NSF créées, échues ou modifiées sur les 12 derniers mois, avec les deux dates d'export | CP12 ; partie 3 |
| F4 | **Partie 4, éléments réglementaires :** textes datés du droit de la formation (lignes S1 d'I1), avec NOR et entrée en vigueur. Marqués « à vérifier par le stagiaire » | CP11/CP12 ; partie 4 |
| F5 | **Page de méthode :** comment utiliser chaque partie, ce que regarde le jury, et le rappel « c'est vous qui rédigez » | Enseigner d'abord (C8) |
| F6 | **Livrables :** un DOCX (pack lisible, au logo du centre) et un XLSX (tableaux bruts à trier et filtrer) par stagiaire | — |
| F7 | **Saisie de la promotion :** le centre envoie un CSV (prénom du stagiaire, NSF, département, deux thèmes de veille) | Mode 2 |

### 4.2 Exclus

- **Rédiger le dossier, ou tout texte que le candidat pourrait coller.** Jamais : c'est un risque de fraude à l'examen.
- Analyse de pratique (APP, CP13), qui correspond à l'idée I5, non retenue.
- Entraînement à l'oral.
- Personnes physiques dans la cartographie (entrepreneurs individuels) : exclues pour des raisons de RGPD (F-4.1).

## 5. Données d'entrée

| Source | Contenu | Accès | Licence | Usage |
|---|---|---|---|---|
| **Exports RNCP/RS v4.1** (data.gouv.fr) | Fiches, NSF, statut, dates, partenaires | XML zippé, quotidien, sans clé | Licence Ouverte | Parties 1 et 3 |
| **Liste publique des OF** | OF par NSF et code postal | CSV, sans clé | Licence Ouverte | Partie 2 (formation) |
| **API SIAE** (emplois.inclusion.beta.gouv.fr) | Structures d'insertion | API, sans clé | Ouverte | Partie 2 (insertion) |
| **API Annuaire de l'administration** | Services publics (France Travail, Missions locales, etc.) | API, sans clé | Licence Ouverte | Partie 2 (public) |
| **API Recherche d'entreprises** | SIRET, forme juridique, état actif | API, sans clé | Licence Ouverte | Filtre de la partie 2 |
| **JORF de la DILA** (partagé avec I1) | Textes du droit de la formation | XML, sans clé | Licence Ouverte | Partie 4 |
| **CSV de promotion fourni par le centre** | Prénom, NSF, département, deux thèmes | Dépôt ou e-mail | — | Personnalisation |

Aucune donnée privée. Le prénom du stagiaire est la seule donnée personnelle, et il est facultatif.

## 6. Chaîne de traitement

```
partagé avec I1 : archive et diff RNCP/RS, lignes S1 du JORF (mensuelles)
par stagiaire (NSF, département) :
  catalogue de sources[NSF] ─► Partie 1
  liste des OF ∩ NSF ∩ département  +  API SIAE ∩ département  +  API Annuaire ∩ département
     ─► filtre personnes morales ─► contrôle de l'état actif ─► Partie 2
  diff RNCP/RS sur 12 mois, filtré par NSF principal ─► Partie 3
  lignes S1 sur 12 mois, filtrées par thème ─► Partie 4 (marquée « à vérifier »)
  ─► DOCX (aux couleurs du centre) + XLSX ─► archive zip par promotion ─► e-mail au centre
```

**Calcul :** quelques minutes par promotion ; coût IA inférieur à 1 € par promotion. Les descriptions de la partie 1 et les lignes d'effet de la partie 4 sont produites par un LLM, à partir du seul texte source.

## 7. Livrable

- **DOCX, « Pack sources — Dossier de veille — <Prénom> — <NSF> — <Département> » :**
  - page de garde et page de méthode (F5) ;
  - parties 1 à 4 sous forme de tableaux, chaque élément avec sa source et sa date ;
  - un pied de page avec la date de constitution du pack et les versions d'export utilisées.
- **XLSX :** un onglet par partie, filtrable.
- **Échantillon gratuit :** un pack complet pour un couple NSF × département, pour que le centre juge avant d'acheter (R13).

## 8. Qualité : comment mesurer le livrable

### 8.1 Indicateurs de qualité du livrable

| Indicateur | Définition | Cible | Preuves | Mesure |
|---|---|---|---|---|
| **Validité des liens** | Part des URL des parties 1 à 4 qui répondent | 100 % (bloquant) | — | Contrôle automatique des liens à la construction |
| **Précision de la cartographie** | Lignes qui sont une personne morale active, située dans le département, dans la bonne catégorie | ≥ 95 % | Seuils de DC-2.1 dépassés | Échantillon de 30 lignes par promotion, vérifié via l'API |
| **Couverture de la cartographie** | Catégories remplies (formation, insertion, public, spécialité) | 4/4, avec au moins 5 lignes chacune | — | Journaux |
| **Exactitude des événements de spécialité** (partie 3) | Événements RNCP/RS justes | 100 % (déterministe) | 58/58 lignes de fiches (DC-3.1) | Contrôle par sondage |
| **Exactitude des éléments réglementaires** (partie 4) | Date, NOR et entrée en vigueur justes | ≥ 0,9 ; marqués « à vérifier » | F-R2.4 : 112 textes sur 231 ne peuvent pas être rattachés à un NSF | Vérification ligne à ligne |
| **Éléments inventés** | Tout élément sans source réelle | **0** (bloquant) | 0/20 (DC-1.3) | Contrôle des sources |
| **Aucun texte rédigé** | Le pack ne contient aucun paragraphe que le candidat pourrait présenter comme le sien | 0 paragraphe de plus de 2 lignes hors page de méthode | — | Contrôle automatique de longueur |

### 8.2 Indicateurs de résultat pour le client

| Indicateur | Cible | Mesure |
|---|---|---|
| **Temps passé sur le chapitre 4** (K2) | De 10-20 h à 3-5 h | Questionnaire aux stagiaires d'une promotion pilote |
| **Temps de correction du formateur par dossier** | −50 % | Estimation de la coordinatrice du centre |
| **Taux de réussite au bloc 4** | Pas de baisse ; viser une hausse | Données du centre (agrégées uniquement) |
| **Renouvellement de la licence** | ≥ 70 % des centres renouvellent pour la promotion suivante | Facturation |

## 9. Monétisation

### 9.1 Ligne budgétaire remplacée

| Ce que paient aujourd'hui centres et candidats | Prix | Source |
|---|---|---|
| Parcours complet TP FPA (CPF) | Médiane de 5 000 € TTC (écart interquartile 3 994 à 6 780 €) | DC-3.2 |
| Préparation de 2 jours | 2 475 € HT | src-55 |
| Coaching | 60 à 100 €/h | src-32 |
| Modèles de dossier | 9,99 à 44,56 € | src-31, src-46 |
| Temps du formateur pour corriger le chapitre 4 | Coût interne | — |

### 9.2 Offres

| Offre | Prix (HT) | Payeur | Rôle |
|---|---|---|---|
| **Échantillon gratuit** (un NSF × un département) | 0 € | — | R13 ; démonstration commerciale |
| **Licence par promotion** (jusqu'à 20 stagiaires, aux couleurs du centre) | **300 €** | Centre | **Entrée** |
| **Licence annuelle** (promotions illimitées) | **790 €/an** | Centre | Montée en gamme pour les centres à 3 promotions ou plus |
| **Pack individuel** | **39 €** | Candidat | **Développement** (VAE, autofinancement) |
| Financement par un certificateur ou un réseau | À négocier | Réseau | Option |

### 9.3 Économie unitaire (inféré)

- Le coût par promotion est inférieur à 1 € d'IA, plus une infrastructure partagée avec I1.
- Le temps du fondateur est d'environ 1 h par promotion au début, surtout pour le contrôle qualité, puis d'environ 15 min.
- La marge brute dépasse 95 %.

### 9.4 Projection de chiffre d'affaires

> **Hypothèses, pas des prévisions.** Vivier d'acheteurs : 332 centres vendeurs (DC-3.2). En moyenne 2 promotions par centre et par an (hypothèse). Licence annuelle pour 30 % des centres à partir de l'année 2. Packs individuels vendus via le référencement naturel et les canaux VAE.

| Hypothèse | Prudente | Centrale | Ambitieuse |
|---|---|---|---|
| Centres payants en fin d'année (A1 / A2 / A3) | 8 / 25 / 45 | 15 / 50 / 90 | 25 / 90 / 150 |
| Packs individuels vendus par an (A1 / A2 / A3) | 50 / 200 / 300 | 100 / 400 / 650 | 200 / 700 / 1 000 |

| Scénario central | Année 1 | Année 2 | Année 3 |
|---|---|---|---|
| Licences par promotion | 30 × 300 € = **9,0 k€** | 70 × 300 € = **21,0 k€** | 126 × 300 € = **37,8 k€** |
| Licences annuelles | — | 15 × 790 € = **11,9 k€** | 27 × 790 € = **21,3 k€** |
| Packs individuels | 100 × 39 € = **3,9 k€** | 400 × 39 € = **15,6 k€** | 650 × 39 € = **25,4 k€** |
| **CA total (HT)** | **≈ 13 k€** | **≈ 48 k€** | **≈ 85 k€** |

| Scénario | Année 1 | Année 2 | Année 3 |
|---|---|---|---|
| Prudent | ≈ 6 k€ | ≈ 22 k€ | ≈ 40 k€ |
| Central | ≈ 13 k€ | ≈ 48 k€ | ≈ 85 k€ |
| Ambitieux | ≈ 25 k€ | ≈ 85 k€ | ≈ 150 k€ |

**Plafond de marché (inféré) :** 1 002 partenaires × environ 300 à 790 €/an ≈ 0,3 à 0,8 M€/an, plus les candidats (environ 2 750 × 39 € ≈ 0,1 M€). **I3 seule est une activité d'appoint, pas une activité à part entière.** Son intérêt : une forte marge, presque aucun développement en plus (elle réutilise la chaîne d'I1), et un accès aux formateurs qui créeront plus tard leur propre OF et deviendront les futurs clients d'I1.

**Saisonnalité :** les promotions démarrent surtout en septembre-octobre et de janvier à mars, et les ventes suivent ce calendrier.

## 10. Mise sur le marché

1. **Liste cible :** les 332 SIRET qui vendent le RNCP37275 sur Mon Compte Formation, avec région, prix et offre à distance (sortie de DC-3.2). Personnes morales, intérêt légitime en B2B.
2. **E-mail « valeur d'abord » :** un pack échantillon gratuit pour le département principal du centre et un NSF courant.
3. **Le livrable fait la distribution :** chaque stagiaire voit le nom de l'outil sur son pack (co-marquage), et beaucoup deviendront formateurs indépendants, avec un besoin d'I1 après le titre.
4. **Partenaires :** l'Afpa et les grands réseaux (licence multi-sites), et les réseaux des DREETS ou des jurys pour la notoriété (information uniquement, sans caution officielle).
5. **Canal individuel :** contenus de référencement sur « dossier de veille FPA » (les guides existants montrent qu'il y a des recherches, src-30, src-33), avec le pack à 39 €.

## 11. Cadre juridique et conformité

- **Intégrité de l'examen :** le produit est présenté et conçu comme un **pack de sources**. Il ne contient aucun texte prêt à coller, et la page de méthode dit clairement que le candidat doit rédiger et vérifier. Aucune règle officielle sur l'usage de l'IA par les candidats n'a été trouvée (recherche refaite le 09/12/2026). Le jury peut tout de même interroger la paternité du dossier : c'est pourquoi « des sources uniquement » est une règle absolue.
- **RGPD :** cartographie limitée aux personnes morales. Le prénom du stagiaire est facultatif, et les packs sont supprimés après 90 jours.
- **Aucun lien avec le ministère ou le certificateur :** à indiquer sur chaque pack.
- **Licences des sources :** Licence Ouverte, sources citées.

## 12. Plan de validation : passer de Conditionnel à Validé

1. Construire des packs échantillons gratuits pour **3 centres** de la liste de DC-3.2 (régions différentes).
2. Proposer une **promotion pilote**. Mesurer les heures des stagiaires sur le chapitre 4 et le temps de correction de la coordinatrice (**K2**).
3. Demander une licence payante pour la promotion suivante, avec bon de commande ou acompte (**R5**).

**Critères de réussite :** 1 centre sur 3 paie, et le temps passé sur le chapitre est divisé par deux.

## 13. Jalons (après I1, qui construit la chaîne commune)

| Jour | Livrable |
|---|---|
| 1 | Module de cartographie locale : liste des OF + API SIAE + API Annuaire, filtres personnes morales et état actif |
| 2 | Catalogue de sources par NSF (partie 1) et événements de spécialité sur 12 mois (partie 3, repris d'I1) |
| 3 | Partie 4 à partir des lignes S1 d'I1 ; modèle DOCX personnalisable ; XLSX |
| 4 | Saisie du CSV de promotion ; archive zip et e-mail ; contrôles des liens et de l'absence de texte rédigé |
| 5 | 3 packs échantillons produits et relus |

## 14. Risques et parades

| Risque | Parade |
|---|---|
| Un jury perçoit le pack comme de la triche | Sources uniquement ; page de méthode ; le candidat rédige ; aucun texte rédigé |
| Données locales maigres dans les départements ruraux | Élargir aux départements voisins et l'indiquer dans le pack |
| CA saisonnier et irrégulier | Licence annuelle ; packs individuels toute l'année |
| Le titre est révisé en 2028 et le bloc 4 change | Suivre la fiche RNCP37275 (elle est dans la chaîne) ; adapter le modèle |
| 112 textes réglementaires sur 231 ne peuvent pas être rattachés à un NSF (F-R2.4) | Partie 4 limitée au droit général de la formation ; la spécialité repose sur les événements RNCP |

## 15. Glossaire

| Terme | Sens |
|---|---|
| **TP FPA** | Titre professionnel Formateur professionnel d'adultes (RNCP37275, niveau 5) |
| **Bloc 4 / chapitre 4** | Bloc qualité et RSE du titre / partie veille du *dossier technique* |
| **Dossier technique** | Écrit de 10 à 15 pages, présenté à l'oral et questionné par le jury |
| **Partenaires habilités** | Centres autorisés par le certificateur à préparer au titre ou à organiser l'examen |
| **Mon Compte Formation / CPF** | Plateforme publique où l'on achète une formation avec son compte personnel de formation |
| **SIAE** | Structures d'insertion par l'activité économique (chantiers d'insertion, etc.) |
| **Mission locale / Cap emploi** | Accompagnement public vers l'emploi des jeunes / des personnes en situation de handicap |
| **DREETS** | Administration régionale du travail ; organise les examens des titres professionnels |
| **NSF** | Code du domaine de formation |
| **VAE** | Validation des acquis de l'expérience |
| **HT / TTC** | Hors taxes / toutes taxes comprises |
