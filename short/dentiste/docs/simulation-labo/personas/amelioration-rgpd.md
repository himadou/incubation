# Pilotage commercial de zone pour laboratoires de prothèse dentaire — Version v5.3

Dec 20, 2026 · @Hima

## Résumé exécutif

Le projet devient un **abonnement de pilotage commercial de zone** pour laboratoires de prothèse dentaire, conforme au RGPD **sans aucun courrier aux praticiens** : aucun nom de chirurgien-dentiste n’est livré. Décision : **ADAPTER, GO sous conditions**. Le GO commercial reste fondé sur au moins 3 préventes sur 30 conversations, sur l’abonnement et non sur un fichier.

| Élément | Décision v5.2 |
| --- | --- |
| Ce qui est vendu | Un abonnement qui sert chaque mois, même sans nouveau cabinet : rapport de zone, veille clients, alertes concurrents, signaux d’ouverture de structures, veille réglementaire, outils de visite et de tournée |
| Formules | **Essentiel 29 € HT/mois** · **Pro 49 € HT/mois** (avec tournées de livraison et marchés publics) · **offre entreprise** de veille clients (≈ 200 à 800 €/mois) · produits ponctuels 39 à 249 € · licence mandataire 150 €/mois ; autres pistes classées par priorité dans la section Monétisation |
| Ce qui est livré | Signaux au niveau des personnes morales (sociétés d’exercice, SCM, centres de santé) : dénomination, adresse, téléphone du cabinet, type et date d’événement. Installations individuelles : indice par commune, sans nom |
| Marché | Sur les 28 réutilisations déclarées du jeu RPPS (20/12/2026), aucune ne vend de signaux d’installation à des fournisseurs. Les annuaires nominatifs (Woxup, MonSuiviMédical) fonctionnent sans courrier aux praticiens ; la v5.2, sans aucun nom livré, est plus prudente |
| Pourquoi | Les ouvertures de cabinets sont rares (51 installations et reprises par mois en France) ; et sans courrier, la CNIL n’admet l’information publique seule que si aucune donnée nominative croisée n’est livrée |
| Conformité | Zéro courrier : information publique, page de bon usage des données, note d’exception (art. 14.5.b) pour le traitement interne, RPPS pseudonymisé, AIPD, contrats écrits, opposition commune |
| Revenus (scénario base) | Chiffre de pilotage, personne seule : ≈ 26 000 / 70 000 / 109 000 € (années 1 à 3) ; ≈ 30 000 / 85 000 / 132 000 € avec partenariats hôtes et agents IA (hypothèses non validées) |
| Objectif de 500 €/mois | Atteint avec environ 15 à 17 abonnés |
| Avant toute vente | Courrier à l’ANS, consultation d’avocat (1 à 2 heures) ou accompagnement CNIL, pipeline adapté, dossier de conformité |

**Conditions d’arrêt ou de recadrage.** STOP si 0 prévente sur 30 conversations. AJUSTER si 1 ou 2. Recadrage si les labos refusent de payer un usage mensuel non lié aux signaux, ou si l’absence de nom de praticien les dissuade. Porte ouverte : si la demande pour les installations individuelles est forte, un envoi d’information limité à ces signaux (≈ 1 000 à 1 600 € par an) pourrait être réintroduit plus tard.

## Ce qui change par rapport à la v4.16

La v5.3 garde le moteur (archivage, différentiel, rapprochements, fiabilité) et change ce qui est vendu, ce qui est livré et la façon de le dire. Elle reprend la v5.1 (aucun courrier aux praticiens, donc aucun nom de praticien livré) et ajoute : la revue des réutilisations du jeu RPPS, l’abandon de toute rediffusion brute de données nominatives, la page de bon usage des données la newsletter mensuelle complétée de flashs occasionnels, la mesure du rattachement des cabinets de groupe et la liste hiérarchisée des pistes de monétisation.

| Domaine | v4.16 | v5.1 |
| --- | --- | --- |
| Produit | Fichier configurable + alertes de mouvements | Abonnement « Pilotage de zone », formules Essentiel et Pro |
| Signaux | Mouvements nommés, départs compris | Événements positifs des personnes morales (dénomination, adresse, téléphone du cabinet) ; installations individuelles en indice par commune |
| Noms de praticiens | Livrés | Jamais livrés, y compris gérants et associés |
| Fiabilité | sûr / probable / à vérifier | confirmé par Sirene / lu au registre / à confirmer ; « à vérifier » jamais livré |
| Numéro RPPS | Livrable dans le profil Complet (décision D7) | Clé interne : en clair en local, pseudonymisé en production, jamais exporté (profil « Interne » non exportable vers un client) |
| Colonnes de parcours | ancien cabinet, dernière présence, contexte d’exercice, statut « détachée » | Supprimées |
| Livraison par défaut | Périmètre complet de la zone | Signaux de structures + fichier des structures de la zone |
| Extrait gratuit | 20 lignes nominatives sur simple demande | Newsletter mensuelle, portrait de zone, audit gratuit du fichier clients, essai de 30 jours sous licence |
| Licence multi-clients | Prestataires, agents, agences | Licence mandataire : chaque labo final nommé et signataire |
| Mobiles Ameli | Livrés | Non livrés |
| Unités Sirene en diffusion partielle | SIRET masqué, cabinet livré | Exclues |
| Archive | Copie mensuelle conservée sans limite | Production : base unique, sans fichiers bruts, durées appliquées par suppression réelle. Local : archive complète conservée (décision de l’auteur, voir Conformité) |
| Information des praticiens | Page publique + e-mail annuel | Information publique renforcée, aucun courrier ni e-mail ; e-mails du RPPS non stockés |
| Nouvelles briques | — | Alertes labos concurrents fermés ou cédés, rapport de zone, tournées, simulateur 100 % Santé, veille réglementaire, marchés publics, newsletter |
| Prix | 39–79 € le fichier, 19–29 €/mois | 29 € ou 49 €/mois, produits ponctuels 39–249 € |

## Problème, marché et clients

Un petit laboratoire de prothèse doit trouver de nouveaux cabinets, garder ses clients et organiser ses visites et livraisons, sans temps ni outil dédiés. Les données publiques existent mais sont brutes, et les ouvertures de cabinets sont trop rares pour suffire à justifier un abonnement.

**Le marché des laboratoires** (enquête de branche UNPPD/Xerfi/AG2R, données 2024) : 2 695 entreprises, 88 % de TPE, 1,515 Md€ de CA en recul de 6,2 %, 86 % équipées en CAO, 63 % des dirigeants envisagent de transmettre. Cible principale : environ 1 300 labos de 3 à 9 salariés.

**Le flux de cabinets** (chiffres officiels 2024-2025) : 2 567 primo-inscriptions à l’Ordre en 2025, 1 828 nouveaux installés libéraux (CNAM, 2024), 1 448 départs en retraite (CARCDSF, 2025), 1 452 créations de sociétés d’exercice (2025). Depuis le 1er janvier 2025, en zone non prioritaire, un conventionnement se fait en remplacement d’un praticien qui cesse : la reprise y devient la règle.

**Mesure sur l’archive RPPS** (France, 20/11 au 19/12/2026) : 51 installations et reprises, 164 signaux positifs fiables, 114 coordonnées modifiées et 66 départs en un mois. Par département : médiane de 0 installation et de 1 signal positif par mois. Le RPPS couvre bien les arrivées ; ce sont les ouvertures au sens strict qui sont rares.

| Segment | Besoin principal | Offre | Priorité |
| --- | --- | --- | --- |
| Gérant de labo de 3 à 9 salariés | Trouver et garder des cabinets près de chez lui, sans traiter de données | Essentiel, puis Pro | 1 |
| Labo avec commerciaux ou multi-sites | Plusieurs zones, tournées, marchés publics | Pro, zone élargie | 2 |
| Agent, freelance, prestataire de prise de rendez-vous | Listes à jour pour des labos clients | Licence mandataire | 3 |
| Repreneur ou cédant de labo | Connaître la clientèle et la concurrence d’une zone | Rapport transmission | Ponctuel |

**Réutilisations existantes du RPPS.** Le jeu compte 28 réutilisations déclarées au 20/12/2026 ; aucune ne vend de signaux d’installation à des fournisseurs. Ces déclarations ne sont pas vérifiées par data.gouv.fr ni par l’ANS : elles montrent des pratiques, pas leur conformité.

| Réutilisation | Ce qu’elle fait | Différence avec le projet |
| --- | --- | --- |
| [Woxup](https://woxup.fr/professionnels-sante) | Annuaire commercial de 1,08 million de professionnels ; croisement RPPS, Ameli, FINESS, SIRET ; exports et API payants pour la prospection B2B | Données nominatives ; pas de signaux par zone ni d’usage métier pour les labos |
| [MonSuiviMédical](https://monsuivimedical.fr) | Annuaire public (RPPS, Ameli), liens commerciaux vers des services pour professionnels de santé | Destiné aux patients ; données nominatives |
| [OuConsulter](https://ouconsulter.fr), [infirmiers.fr](https://infirmiers.fr) | Annuaires publics gratuits, simple rediffusion | Aucun usage commercial |
| [Croisement des référentiels santé](https://france-data-mcp.vercel.app/) | Outil open source qui croise 13 référentiels publics | Outil technique, sans offre pour les labos |

## Offre v5

L’abonnement garantit au moins quatre moments d’usage par mois, même dans une zone sans aucune ouverture : le rapport de zone, la veille réglementaire, la veille clients et les tournées. Les signaux (ouvertures, concurrents fermés, appels d’offres) viennent par-dessus.

| Brique | Contenu | Essentiel 29 € | Pro 49 € |
| --- | --- | --- | --- |
| Rapport de zone mensuel | Cabinets, centres, ODF, zonage ARS, activité prothétique CNAM du département, démographie agrégée | Oui | Oui |
| Signaux d’ouverture | Société d’exercice créée, centre ouvert, nouvelle adresse ou deuxième site d’une structure, structure qui s’agrandit : dénomination, adresse, téléphone du cabinet. Installations individuelles : indice par commune | Oui | Oui |
| Alertes concurrents | Labos en société fermés, radiés, en procédure ou cédés dans la zone ; labos en nom propre en indice par commune ; carte de la concurrence | Oui | Oui |
| Veille clients | Le labo dépose sa liste ; alertes neutres sur ses seuls clients (en sous-traitance) | Oui | Oui |
| Fichier de zone | Structures de la zone (sociétés, centres, SCM) mises à jour chaque mois | Oui | Oui |
| Veille réglementaire | Digest mensuel : 100 % Santé, MDR, cobalt CMR, démarchage | Oui | Oui |
| Simulateur 100 % Santé | Honoraires limites publics, base de remboursement, coût de revient saisi par le labo | Oui | Oui |
| Modèles de courriers | Courriers et e-mails du labo, avec mentions d’information et d’opposition | Oui | Oui |
| Planificateur de visites | Itinéraire optimisé d’une journée de prospection | Oui | Oui |
| Fiches de préparation de visite | Par structure : type, taille en ordre de grandeur, ancienneté de l’établissement, zonage ; aucun nom de praticien | — | Oui |
| Tournées de livraison | Optimisation quotidienne des collectes et livraisons sur les clients du labo, zone desservie J/J+1 | — | Oui |
| Marchés publics | Alertes DECP/BOAMP sur les prothèses à façon, historique des attributaires, kit de pièces types | — | Oui |

**Produits ponctuels.** Fichier de zone seul : 39 à 79 € selon la taille. Étude de zone (création, deuxième site, financement) : 79 à 149 €. Rapport transmission (clientèle d’une zone, concurrence, labos cédés, repères de prix publics) : 149 à 249 €.

**Licence mandataire** (150 €/mois) : pour un agent ou un prestataire de prise de rendez-vous. Chaque labo final est nommé, accepte les conditions et reste destinataire. L’agence agit comme sous-traitante du labo. Extraction cloisonnée par labo, sans mutualisation.

**Zone et période.** Le rayon proposé est celui qui donne environ 2 à 3 signaux par mois selon l’historique de la zone (25 km à Lyon, 70 km dans la Creuse). Le volume attendu est affiché avant l’achat. Garantie : moins de 3 signaux dans le trimestre donne le trimestre suivant offert ou une extension du rayon. Période « apparu dans nos données » limitée à 12 mois.

**Inversion du risque.** Le labo n’a rien à perdre à essayer : audit gratuit de son fichier clients, essai de 30 jours, garantie de volume (moins de 3 signaux dans le trimestre donne le trimestre suivant offert ou un rayon élargi), résiliation sans frais à tout moment pour les formules mensuelles.

**Trois leviers de croissance.**

- **Plus de clients** : partenariats hôtes (fournisseurs, éditeurs, revues, syndicats qui recommandent l’offre à leurs propres clients), newsletter, portrait de zone.
- **Un panier plus élevé** : passage d’Essentiel à Pro, offre entreprise, produits ponctuels proposés aux abonnés.
- **Plus de fréquence et de durée** : abonnement annuel (deux mois offerts), rapport de zone mensuel, veille clients qui sert même sans nouveau signal.

**Ordre d’implémentation.** Les points 1 à 5 suffisent pour les préventes et un premier client entreprise ; 6 à 10 complètent Essentiel, 11 à 14 complètent Pro, 15 et 16 viennent après le GO.

| Ordre | Fonctionnalité | Raison |
| --- | --- | --- |
| 1 | Mise en conformité du pipeline (purge des noms, pseudonymisation en production, exclusion de la diffusion partielle Sirene, durées paramétrables) | Prérequis à tout le reste et à l’avis de l’avocat |
| 2 | Portrait chiffré de zone | Premier contact des préventes, agrégé |
| 3 | Moteur de veille clients et audit gratuit du fichier clients | Preuve de qualité la plus forte ; base de l’offre entreprise |
| 4 | Signaux de structures et indices communaux (export Terrain) | Cœur de l’abonnement |
| 5 | Rapport de zone mensuel | Alimente la newsletter, le portrait et les rapports ponctuels |
| 6 | Flux Sirene, RNE et BODACC ; migration FINESS | Améliore les signaux, permet les alertes concurrents |
| 7 | Alertes labos concurrents fermés ou cédés | Signal fréquent ; dépend du point 6 |
| 8 | Newsletter mensuelle (générée en grande partie automatiquement) | Acquisition ; réutilise les points 5 et 7 |
| 9 | Veille réglementaire et modèles de courriers | Usage mensuel, contenu rédigé une fois |
| 10 | Simulateur 100 % Santé | Données publiques, usage ponctuel |
| 11 | Planificateur de visites | Base des tournées |
| 12 | Tournées de livraison | Argument principal de Pro ; s’appuie sur le point 11 |
| 13 | Alertes marchés publics et kit de candidature | Formule Pro, indépendant du reste |
| 14 | Fiches de préparation de visite | Formule Pro, réutilise les données existantes |
| 15 | Intégrations entreprise (échange de fichiers, API, rapport de qualité) | Après les premiers pilotes entreprise |
| 16 | Facturation annuelle, garantie de volume automatisée, licence mandataire | Après le GO commercial |

**Exclus de l’offre.** Génération de documents MDR, logiciel de gestion de labo, prise de rendez-vous, fraisage. La conception CAO sous-traitée reste une piste distincte, hors abonnement.

**Parcours gratuit vers l’abonnement.** Quatre marches, de la plus large à la plus engageante, remplacent l’extrait gratuit. La preuve de qualité vient de l’audit du fichier clients : le labo y vérifie chaque ligne sur des cabinets qu’il connaît déjà.

| Étape | Pour qui | Ce que le labo reçoit | Ce que ça prouve | Cadre |
| --- | --- | --- | --- | --- |
| 1. Newsletter mensuelle + flashs | Tous les labos inscrits | Chaque mois : baromètre régional des cabinets, marchés publics (publiés avec un décalage, pour préserver la formule Pro), créations et fermetures de labos en chiffres, veille réglementaire, un conseil pratique, aperçu chiffré de sa zone. En plus, 2 à 3 flashs par trimestre sur un événement marquant | L’utilité régulière | Données agrégées ou de personnes morales ; inscription volontaire |
| 2. Portrait de zone | Sur demande | Cabinets, centres et signaux de l’année dans sa zone, en chiffres | L’ampleur des données | Agrégé, aucune case de moins de 3 |
| 3. Audit du fichier clients | Labo qui envoie sa liste de clients | Coordonnées corrigées, cabinets non retrouvés au registre, structures qui ont changé | La justesse, vérifiable ligne à ligne | Contrat art. 28 même gratuit ; la liste ne sert jamais à enrichir la base |
| 4. Essai de 30 jours | Labo qui accepte la licence en ligne | Formule Essentiel sur sa zone : signaux de structures et indices par commune | La valeur des signaux | Licence de 30 jours, suppression si pas d’abonnement |

Ce qui reste payant : les signaux détaillés (dénomination, adresse et téléphone des structures), les alertes en continu et la veille clients permanente. La newsletter montre ce qui se passe ; l’abonnement dit quelle structure et où. Elle se génère en grande partie depuis le pipeline, pour 2 à 3 heures de rédaction par mois.

## Données et sources

Toutes les sources retenues sont publiques et gratuites, publiées sous Licence Ouverte 2.0 ou une licence équivalente. Ajouter Sirene, le RNE, FINESS et les marchés publics devrait faire passer les signaux fiables d’environ 164 à environ 280 par mois en France (estimation à mesurer).

| Source | Usage | Statut | Règle de conformité |
| --- | --- | --- | --- |
| RPPS (ANS, data.gouv.fr) | Structures, différentiel quotidien | En place | Numéros RPPS en clair en local, pseudonymisés en production ; aucun nom de praticien en production ; mention « Source : RPPS (ANS), extraction du \[date\] » ; e-mails non stockés |
| Annuaire santé Ameli (CNAM, data.gouv.fr) | Téléphone fixe du cabinet | En place | Seulement pour les structures livrées ; mobiles jamais livrés |
| Sirene, flux quotidien 86.23Z (86.23Y dès le 01/01/2027) | Sociétés d’exercice créées, établissements secondaires, transferts, rapprochement des cabinets de groupe avec une SCM ou une SEL | À intégrer, priorité 1 | Dénomination livrée telle que publiée ; statut de diffusion partielle (P) exclu, contrôlé à chaque mise à jour |
| RNE / INPI | Créations de SELARL et SELAS, transferts de siège | À intégrer, priorité 1 | Ni dirigeants, ni associés, ni domicile, ni date de naissance |
| FINESS, flux ANS « finess-structures » | Centres de santé, maisons de santé, standard du gestionnaire | Migration urgente (ancien flux figé au 04/05/2026) | Personnes morales : risque faible |
| BODACC | Labos concurrents fermés, radiés, cédés ; contrôle croisé des fermetures | À intégrer, priorité 1 | Sociétés seulement en nominatif ; procédures jamais qualifiées dans les livrables |
| DECP / BOAMP | Appels d’offres de prothèses à façon (hôpitaux, centres) | À intégrer (formule Pro) | Personnes morales publiques ; aucune extraction d’agrégateurs privés |
| Sirene, liens de succession | Qualifier reprises et transferts | À tester | Idem Sirene |
| CNAM open data agrégé, DREES | Rapport de zone, calibrage de la garantie de volume | À intégrer | Agrégé ; aucune case de moins de 5 praticiens |
| Zonage ARS (AtlaSanté) | Lecture des signaux, rapport de zone | À intégrer | Données publiques |
| Base adresse nationale, OSRM / OpenStreetMap | Géocodage, distances, tournées | En place / à intégrer | Attribution ODbL pour OpenStreetMap |
| Sites des organismes gestionnaires de centres | Standard des centres | En place (saisie manuelle) | URL et date tracées |

**Sources écartées.** Google, Pages Jaunes, Doctolib, annuaire de l’Ordre, Facebook, LinkedIn (pour les dentistes), aspiration du site annuairesante.ameli.fr, sites d’annonces de cession, API payantes, BAL MSSanté, e-mails déduits. La lecture des sites de cabinets est reportée (nécessiterait une AIPD dédiée).

**Retours clients et fichiers de gestionnaires.** Seulement des corrections factuelles au niveau du cabinet (numéro faux, cabinet fermé), vérifiées sur une source publique avant intégration ; aucune donnée nominative de salarié transmise par un gestionnaire.

**Couverture dégradée.** Centre-Val de Loire, Pays de la Loire, Bretagne et Nouvelle-Aquitaine montrent très peu de mouvements sur un mois, probablement un retard de saisie. Le produit les signale comme zones à couverture dégradée et compense avec Sirene et le RNE.

## Signaux et vocabulaire

Un signal décrit ce que montre le registre au sujet d’une structure, avec sa date et sa source. Il ne nomme jamais un praticien : le commercial appelle le cabinet et demande le titulaire, comme il le fait déjà sur le terrain.

| Événement détecté | Libellé livré | Où |
| --- | --- | --- |
| Installation ou reprise dans une société d’exercice, une SCM ou un centre | « Nouvelle structure inscrite » ou « Nouveau titulaire dans la structure » : dénomination, adresse, téléphone du cabinet | Signaux |
| Société d’exercice créée (Sirene, RNE) | « Société d’exercice dentaire créée le … » : dénomination, adresse | Signaux |
| Nouvelle adresse ou deuxième site d’une structure | « Structure inscrite à une nouvelle adresse », « Nouveau site de la structure » | Signaux |
| Structure qui s’agrandit | « La structure compte désormais N praticiens » | Signaux |
| Ouverture d’un centre de santé (FINESS) | « Centre de santé dentaire ouvert » : nom, adresse, téléphone | Signaux |
| Installation, reprise ou nouveau lieu d’un cabinet individuel, ou d’un cabinet de groupe sans société retrouvée | « N installations individuelles ce mois à \[commune\] », regroupé au canton ou à l’intercommunalité sous le seuil | Indice par commune |
| Arrivée dans une équipe à confirmer | Masquée tant qu’elle n’est pas confirmée | — |
| Coordonnées modifiées | « Coordonnées du cabinet mises à jour » | Veille clients |
| Changement d’adresse d’un client | « Votre client a changé d’adresse d’exercice » (cabinet libéral uniquement) | Veille clients |
| Cabinet disparu du registre | « Structure non retrouvée à la dernière mise à jour, à vérifier » | Veille clients |
| Salarié, n’exerce plus, plus aucune activité, lieu inconnu | Rien | Supprimé partout |
| Labo concurrent fermé, radié, cédé | Société : raison sociale, commune, date ; labo en nom propre : indice par commune | Alertes concurrents |
| Appel d’offres | Acheteur, objet, date limite, lien BOAMP | Marchés publics |
| Administratif | Masqué | Interne |

**Cabinets de groupe : rattachement mesuré (20/12/2026).** Sur 8 012 cabinets de groupe du RPPS, 1 450 (18,1 %) se rattachent à une société Sirene à la même adresse, mais 1 159 de ces rattachements sont douteux (société d’un confrère, sans praticien commun) : il en reste 291 (3,6 %). Pour les installations et reprises, la part livrée en entier passe ainsi de 33 % à 35 % seulement ; environ deux tiers restent en indice par commune. Une variante fondée sur les SCM dentaires uniques à l’adresse (38 % des cabinets) porterait cette part à 50 %, mais une SCM ne fait que mettre des moyens en commun : le signal décrirait l’installation d’une personne. Elle n’est pas appliquée sans avis d’avocat. Contrôle de la méthode : la bonne société est retrouvée dans 85 % des cas ; 40 rapprochements restent à vérifier à la main.

**Fiabilité livrée.** « Confirmé par Sirene » (juste 6 fois sur 7 à la vérification), « lu au registre » (3 fois sur 5), « à confirmer » (environ une fois sur deux), livré seulement pour les événements positifs avec une formulation neutre. Les lignes « à vérifier » ne sont jamais livrées. Les règles de calcul restent celles de la v4.16 (valeur de départ, doute sur l’adresse, confirmation Sirene, contrôle Ameli qui ne fait que baisser, valeur la plus faible d’un groupe).

**Priorité.** Une fenêtre d’opportunité par type d’événement remplace la priorité par praticien : nouveau cabinet, à contacter sous 30 jours ; nouveau titulaire, sous 60 jours ; les autres, sous 90 jours. Un signal sort du flux à la fin de sa durée paramétrable (12 mois au plus).

**Vocabulaire banni.** « n’exerce plus », « reste salarié », « le retrouver à », « détachée », « dernière présence RPPS », « sûr », « certifié CNIL », tout nom ou prénom de praticien, « offert », « gratuit » et « cadeau » dans les modèles destinés aux dentistes.

## Exports et colonnes

Deux profils d’export client, sans aucune donnée nominative de praticien, et un profil interne réservé à l’auteur. Le Lisez-moi est toujours livré et rappelle les obligations du client : information au premier contact, opposition, durée de la licence.

| Profil | Colonnes |
| --- | --- |
| Terrain (défaut client) | Structure (dénomination publiée), type, adresse, commune, distance, téléphone du cabinet et sa source, nombre de praticiens en ordre de grandeur, événement, fenêtre d’opportunité, que faire, fiabilité, valable jusqu’au, colonnes de suivi à listes fermées, identifiant de ligne masqué ; une feuille séparée pour les indices par commune |
| Complet (client) | Terrain + SIRET, FINESS, groupe, gestionnaire et son standard, site web, sources et dates de chaque valeur, première apparition dans nos données ; jamais de numéro RPPS |
| Interne (auteur seulement) | Toutes les colonnes, numéro RPPS compris ; techniquement impossible à exporter vers un client ou à envoyer en production |

| Colonne v4.16 | Décision v5.1 |
| --- | --- |
| Noms des praticiens, praticien\_concerne, gérants, associés | Jamais livrés |
| Numéro RPPS | Profil Interne seulement : en clair en local, pseudonymisé en production, jamais livré |
| ancien\_cabinet, telephone\_ancien\_cabinet | Veille clients uniquement |
| derniere\_presence\_rpps, statut « détachée », contexte\_exercice, spécialités individuelles | Supprimés |
| Détail complet (texte libre de parcours) | Supprimé ; remplacé par le libellé neutre de l’événement |
| Lignes de cabinets individuels | Remplacées par l’indice par commune |
| statut « déménagé » | Renommé « nouvelle adresse de la structure » |
| Avis Ameli (attributs conventionnels) | Non livré |
| Mobiles | Jamais livrés |
| Numéros douteux | Signalés ; retirés s’ils sont identifiés comme faux, personnels ou sous opposition |
| Résultat, notes du commercial | Listes fermées : à contacter, intéressé, pas intéressé, rappeler le, opposition ; aucun texte libre sur une personne |

**Avant achat.** Aucun extrait n’est envoyé. Le portrait chiffré de la zone, l’audit gratuit du fichier clients et l’essai de 30 jours sous licence le remplacent (voir le parcours gratuit dans l’offre).

**Traçabilité.** Chaque export porte la mention des sources et dates (« Source : RPPS – ANS, extraction du \[date\] ; Annuaire santé Ameli – CNAM, \[date\] ; Licence Ouverte 2.0 »), l’identifiant de commande et un filigrane par client. Le journal de livraison sait qui a reçu quelle ligne, pour propager rectifications et oppositions.

## Conformité RGPD et juridique

La prospection B2B des chirurgiens-dentistes à partir des données ouvertes est licite sur la base de l’intérêt légitime ; la CNIL cite elle-même la prospection des professionnels de l’Annuaire Santé. Sans courrier, la condition est de ne livrer aucune donnée nominative de praticien : la CNIL n’admet l’information publique seule que pour la simple rediffusion de registres, pas pour des signaux nominatifs croisés destinés à la prospection.

**Rôles.**

- **Fichier, signaux, alertes, rapport de zone** : l’auteur est responsable de traitement pour la constitution et la commercialisation ; chaque labo est responsable distinct de sa prospection.
- **Veille clients et tournées de livraison** : le labo est responsable de traitement ; l’auteur est son sous-traitant (contrat art. 28). La liste des clients ne sert jamais à enrichir la base maître.
- **Licence mandataire** : le labo final reste destinataire ; l’agence est sous-traitante du labo.
- **DPO** : désigner un DPO externe mutualisé, ou documenter pourquoi l’art. 37 ne s’applique pas (suivi régulier à grande échelle discutable).

**Documentation obligatoire avant la première vente.** Registre des traitements ; test de mise en balance par brique ; note justifiant l’exception des efforts disproportionnés (art. 14.5.b) pour le traitement interne (différentiel pseudonymisé, aucune livraison nominative, information publique) ; AIPD (croisement de sources à grande échelle), avec la méthode de fiabilité et ses mesures. Outil conseillé : le logiciel PIA de la CNIL.

**Information des praticiens (art. 14), sans courrier.**

- Aucun courrier ni e-mail individuel : rien de nominatif sur un praticien n’est livré, et les e-mails publiés dans le RPPS ne sont pas stockés (les détenir rendrait l’information par e-mail obligatoire).
- Page publique distincte des CGU, bien référencée : sources, finalités, base légale, destinataires, durées, formulaire d’opposition en un clic.
- Réutilisation déclarée sur data.gouv.fr, au titre des jeux RPPS, Ameli et Sirene.
- Chaque labo délivre sa propre mention au premier contact, en citant ses sources, selon le modèle fourni.
- L’article 14 porte d’abord sur l’obligation d’informer, pas seulement sur le droit de rectifier ou de supprimer : la note d’exception (art. 14.5.b) le traite explicitement.
- Aucune rediffusion brute de données nominatives du RPPS, y compris à la demande d’un labo pour son propre fichier.

**Page « Réglementation et bon usage des données ».** Publique, liée aux CGU et à chaque export. Elle reprend la structure des pages de ce type chez les réutilisateurs existants, adaptée à l’offre : distinction personne morale et personne physique ; source à citer au premier contact ; retrait sous 48 heures de toute personne qui s’oppose ; plages d’appel (8 h–20 h en semaine, 9 h–20 h le samedi, jamais le dimanche ni les jours fériés) ; usages interdits (revente, rediffusion brute, prospection hors lien avec la profession, croisement avec des données sensibles) ; répartition des responsabilités entre l’auteur et le labo.

**Opposition et exclusions.** Une liste d’opposition commune, minimale (identifiant interne), appliquée à chaque export et propagée à tous les destinataires (art. 19) grâce au journal de livraison. Les labos remontent les oppositions sous 72 heures. Sont exclus d’office : unités Sirene en diffusion partielle, praticiens disparus de l’annuaire Ameli (pour leur numéro).

**Architecture et durées de conservation.** Les traitements tournent en local ; à chaque traitement terminé, seul le résultat final met à jour une base unique de production. Aucun fichier téléchargé n’est conservé en production. Une donnée qui dépasse sa durée est réellement supprimée ou agrégée, pas seulement masquée aux requêtes ; les sauvegardes et les journaux suivent les mêmes durées.

| Base de production | Contenu | Durée |
| --- | --- | --- |
| État actuel des structures | Structure, adresse, téléphone, rattachements ; numéro RPPS pseudonymisé, aucun nom de praticien | Tant que la structure figure dans les sources, puis 3 mois |
| Événements détaillés | Installation, reprise, nouvelle adresse, deuxième site, nouveau praticien, société créée | Durée paramétrable par type : 180 jours (installation, reprise), 120 jours (deuxième site, nouveau praticien), 90 jours (nouvelle adresse) ; **plafond de 12 mois** |
| Agrégats | Créations, reprises et départs par commune, mois et type d’événement, depuis le début de l’archive | Sans limite (aucune donnée personnelle) |
| Liste d’opposition | Identifiant interne minimal | Pendant toute l’activité |
| Journal de livraison | Qui a reçu quelle ligne, et quand | 5 ans |
| Données chez le labo | Licence de 12 mois ; prospects 3 ans après leur dernier contact | Contrat |

La base de production répond à toutes les questions sur l’état actuel, sur les événements dans la limite du paramètre, et sur les tendances depuis le début ; elle ne permet pas de retrouver le détail nominatif d’un événement de plus de 12 mois.

**Archive locale : décision de l’auteur.** Les fichiers téléchargés sont conservés en local tels quels, sans suppression pour l’instant, en vue d’autres usages qui ne portent pas sur les données personnelles. Cette conservation sans limite n’est pas conforme au principe de limitation de la conservation (art. 5.1.e du RGPD), qui s’applique aussi au local : c’est le principal risque juridique résiduel du projet. Option recommandée, compatible avec ces usages : garder tous les fichiers en retirant noms et prénoms et en remplaçant le numéro RPPS par un identifiant haché avec une clé secrète (conservation possible à des fins statistiques, art. 89, à documenter). En attendant : disque et sauvegardes chiffrés, aucun usage de ces fichiers bruts en production ni pour un client, et une date de pseudonymisation à fixer avant la mise en ligne.

**Contrats.**

- **CGV et licence** : finalité unique (prospection par le labo de ses propres produits), interdiction de revente, de rediffusion brute, de sous-licence, de croisement et d’enrichissement, information au premier contact, remontée des oppositions sous 72 h, appels humains uniquement (ni SMS ni automate), purge à l’échéance, audit, résiliation.
- **Accord de sous-traitance art. 28** pour la veille clients et les tournées, avec clause d’étanchéité vis-à-vis de la base maître.
- **Limitation de responsabilité** : veille réglementaire et modèles = information générale, datée et sourcée, jamais de conseil juridique individuel (loi n° 71-1130, art. 54).

**Partenariats hôtes et agents IA.**

- **Contrat avec chaque hôte** : part des revenus (20 à 30 % la première année sur les clients apportés), durée, code de suivi par hôte. L’hôte écrit à ses propres clients sous sa responsabilité, avec sa propre base légale et un lien de désinscription ; aucune liste n’est échangée dans un sens ou dans l’autre. Le message est relu par l’auteur avant envoi.
- **Prestataires d’IA** : contrat de sous-traitance, hébergement dans l’UE, aucun entraînement sur les données, inscription au registre et à l’AIPD. Les agents ne publient rien sans relecture humaine ; tout assistant conversationnel destiné aux clients indique qu’il s’agit d’une IA (règlement européen sur l’IA).

**Téléphone.** Le consentement préalable en vigueur depuis le 11/08/2026 vise les consommateurs. Un dentiste appelé sur la ligne de son cabinet au sujet de son activité relève de l’intérêt légitime : identité de l’appelant, information, opposition.

**Newsletter.** Inscription volontaire avec double confirmation ; les labos de la page Recrutement sont invités à s’inscrire dans le premier message, jamais inscrits d’office. Lien de désinscription dans chaque envoi, aucun pixel de suivi, outil d’envoi hébergé dans l’UE. Contenu limité aux chiffres agrégés et aux personnes morales : un labo en entreprise individuelle n’y est jamais nommé, l’aperçu de zone ne donne ni nom ni commune.

**Anti-cadeaux.** Les labos ne peuvent offrir aucun avantage aux dentistes (art. L.1453-1 et s. CSP). Les modèles parlent de délais, qualité, flux numérique et prix ; jamais de « premier cas offert » ni de scanner « mis à disposition » gratuitement. Une remise de bienvenue n’est défendable que facturée, dans une convention commerciale écrite (à faire valider par le conseil du labo). Aucun livrable de l’outil n’est conçu pour être remis gratuitement à un cabinet.

**Concurrence.** Le simulateur 100 % Santé n’affiche que les honoraires limites publics et les coûts propres du labo ; jamais de grille recommandée ni d’agrégation des prix des abonnés.

**MDR.** L’outil ne fabrique pas, n’émet aucune déclaration annexe XIII et ne se présente pas comme personne chargée de veiller au respect de la réglementation.

**Lignes rouges.**

1. Aucun nom, prénom, numéro RPPS ni adresse précise d’un chirurgien-dentiste personne physique (exercice individuel, collaborateur, associé, gérant) dans les livrables.
2. Aucun croisement nominatif livré (RPPS, Ameli, Sirene, RNE), aucun score ni profil de praticien.
3. Aucune exploitation des e-mails du RPPS ni de la messagerie MSSanté.
4. Aucune réutilisation des listes clients des labos pour enrichir la base.
5. Aucune donnée nominative d’entrepreneur individuel en diffusion partielle Sirene ou de labo exploité en nom propre.
6. Aucune qualification de « sous-traitant » pour la base commune : l’auteur en est responsable de traitement.

## Prix et revenus sur 3 ans

Les abonnements seuls rapportent environ 39 000 € en année 3 dans le scénario base. En ajoutant les pistes compatibles avec le temps d’une personne seule, le chiffre à retenir pour piloter est d’environ 26 000 / 70 000 / 109 000 € sur trois ans, et d’environ 30 000 / 85 000 / 132 000 € avec des partenariats hôtes et des agents IA (hypothèses non validées).

*Chart: Abonnements, scénario base : environ 39 000 € en année 3 (Modèle de revenus du 20/12/2026 · hypothèses ci-dessous, non validées par des ventes)*

| Hypothèse | Prudent | Base | Optimiste |
| --- | --- | --- | --- |
| Nouveaux abonnés par mois (50 % les 3 premiers mois) | 3 | 6 | 10 |
| Part de clients en Pro | 35 % | 35 % | 35 % |
| Désabonnement mensuel | Essentiel 4,5 %, Pro 3,5 % | idem | idem |
| Fichiers seuls à 49 € par mois | 2 | 4 | 6 |
| Études de zone à ≈ 110 € par mois | 1 | 2 | 4 |
| Rapports transmission à ≈ 199 € par mois | 0,3 | 0,5 | 1 |
| Licences mandataires à 150 €/mois | 1 dès le mois 18 | 1, puis 2, puis 3 | 2, puis 4, puis 6 |
| Labos recrutés en 3 ans | ≈ 105 | ≈ 210 | ≈ 345 |

**D’où vient l’écart avec la version nominative (≈ 55 600 €).** La mesure des cabinets de groupe montre que seules 35 % environ des installations et reprises restent livrables en entier (sociétés d’exercice et centres de santé). L’hypothèse retenue est donc celle des « structures seulement » : environ 30 % de moins que la version nominative, appliqués à tous les scénarios (estimation, non mesurée).

**Autres sources de revenus (scénario base, hypothèses).**

| CA HT, personne seule | Année 1 | Année 2 | Année 3 |
| --- | --- | --- | --- |
| Abonnements seuls (graphique ci-dessus, base) | ≈ 12 400 € | ≈ 28 800 € | ≈ 39 000 € |
| Toutes pistes compatibles avec le temps disponible (base, plafond ≈ 1 600 h/an) | ≈ 37 000 € | ≈ 92 000 € | ≈ 142 000 € |
| **Chiffre de pilotage** (moyenne prudent / base) | **≈ 26 000 €** | **≈ 70 000 €** | **≈ 109 000 €** |
| Avec partenariats hôtes et agents IA (base, après partage de revenus et coût des outils) | ≈ 42 000 € | ≈ 114 000 € | ≈ 172 000 € |
| **Chiffre de pilotage avec ces leviers** | **≈ 30 000 €** | **≈ 85 000 €** | **≈ 132 000 €** |

Quatre pistes portent l’essentiel : l’abonnement, la veille clients entreprise, la licence aux industriels et la licence aux éditeurs (environ 68 % du CA de base en année 3, avec les deux premières). La somme brute des 25 pistes (≈ 256 000 € en année 3) n’est pas atteignable seul : le temps plafonne avant la demande. Les coûts fixes (≈ 5 000 à 8 000 €/an) ne sont pas déduits. Valeur indicative de l’entreprise en année 3, scénario base seul : 170 000 à 335 000 € (1,5 à 3 fois le revenu récurrent de ≈ 111 000 €).

**Coûts compris.** Frais Stripe (2,8 % + 0,25 € par paiement), DPO externe 600 €/an, assurance RC pro 400 €/an, hébergement et outils ≈ 600 €/an, avocat 2 500 € la première année ; aucun courrier. Pour les abonnements seuls, le net de l’année 3 (avant cotisations sociales et impôt) est d’environ 16 900 € (prudent), 36 000 € (base) et 62 600 € (optimiste). Le temps de développement (≈ 12 semaines) n’est pas compté.

**Sensibilité des abonnements.** Avec 20 % de Pro, le CA de l’année 3 du scénario base est d’environ 35 700 € ; avec 50 %, environ 42 100 €. Avec un désabonnement de 7 % (Essentiel) et 6 % (Pro), il tombe à environ 15 400 €, 31 400 € et 54 000 €. Le nombre de labos recrutés pèse bien plus que la répartition entre formules. Réintroduire plus tard un envoi d’information limité aux installations individuelles et de groupe (≈ 70 €/mois) permettrait de récupérer une grande partie de l’écart avec la version nominative.

**Fiscalité.** Avec les autres sources de revenus, la franchise de TVA (37 500 €) est dépassée dès l’année 2 du scénario base, et le plafond de la micro-entreprise (83 600 €) peut l’être en année 3 : voir un expert-comptable avant le lancement.

## Monétisation : pistes et ordre de priorité

Le projet commence par ce qui réutilise le moteur sans nouveau métier et sans donnée nominative : l’abonnement des labos et la veille clients en offre entreprise. Les pistes suivantes sont classées par priorité ; celles des phases 3 et 4 sont gardées pour mémoire, à rouvrir quand les conditions indiquées seront réunies.

**Principe commun.** Vendre de l’usage, de l’audience ou de la mise en relation consentie, jamais des données nominatives de praticiens. Chaque nouvelle catégorie de clients impose de mettre à jour la notice d’information, le test de mise en balance et l’AIPD avant la première vente.

**Deux leviers transversaux.**

- **Partenariats hôtes** (modèle « host beneficiary ») : un acteur qui a déjà la confiance des labos (éditeur de logiciel, fournisseur de matériaux, distributeur CFAO, revue professionnelle, organisme de formation, syndicat) recommande l’offre à ses propres clients, contre 20 à 30 % des revenus générés la première année. L’hôte écrit à ses clients sous sa propre responsabilité ; aucune liste n’est transmise. Effet supposé : +2 abonnés par mois et un client entreprise de plus par an.
- **Agents IA** : surveillance du pipeline, tri des rapprochements douteux, premiers jets de la newsletter, du digest réglementaire, des rapports de zone et des réponses aux marchés publics, support de premier niveau. Toujours avec relecture humaine. Effet supposé : 300 à 400 heures libérées par an, réaffectées à la vente des pistes 2, 6 et 9. Cadre : prestataires sous contrat de sous-traitance, hébergement dans l’UE, aucun entraînement sur les données, mention dans l’AIPD ; tout assistant conversationnel destiné aux clients signale qu’il s’agit d’une IA.

**Phase 1 — au lancement (année 1).**

| Priorité | Piste | Qui paie | Prix ou revenu indicatif | Point juridique | Condition de démarrage |
| --- | --- | --- | --- | --- | --- |
| 1 | Abonnement « Pilotage de zone » (Essentiel 29 €, Pro 49 €) | Petits labos | ≈ 39 000 € de CA en année 3 (scénario base) | Cadre v5.1 : aucun nom de praticien | Avis d’avocat, réponse de l’ANS, 3 préventes sur 30 |
| 2 | Veille clients en offre entreprise | Groupes de labos, labos à couverture nationale | ≈ 200 à 800 €/mois par client selon le nombre de cabinets suivis | Sous-traitance (art. 28) ; seule brique où les noms sont permis | Contrat art. 28 prêt ; mesure du nombre de labos multi-sites (page Recrutement) |
| 3 | Nettoyage ponctuel de fichiers clients | Labos, fournisseurs | 0,10 à 0,30 € par ligne, minimum 49 à 99 € | Sous-traitance ; fichier supprimé après livraison | Porte d’entrée vers la piste 2 |
| 4 | Produits ponctuels (fichier de structures, étude de zone, rapport transmission) | Labos, repreneurs | 39 à 249 € | Données de structures et agrégées | Dès le lancement |

**Phase 2 — à partir de 6 à 12 mois, quand le socle tourne.**

| Priorité | Piste | Qui paie | Prix ou revenu indicatif | Point juridique | Condition de démarrage |
| --- | --- | --- | --- | --- | --- |
| 5 | Licence aux éditeurs de logiciels de labo (veille intégrée) | Éditeurs, puis leurs labos | 30 à 50 % du prix de l’option, ou forfait par labo actif | Sous-traitance, répartition des rôles dans le contrat | Veille clients stable et documentée (API) |
| 6 | Licence de données de marché aux industriels et distributeurs dentaires | Fabricants, distributeurs | Contrats annuels de 10 000 à 50 000 € | Agrégés, personnes morales, veille de leur fichier en sous-traitance | 2 à 3 références clientes |
| 7 | Sponsoring de la newsletter | Fournisseurs des labos | 150 à 500 € par numéro | Aucune donnée d’abonné transmise, pas de pixel, contenu sponsorisé signalé | 300 abonnés |
| 8 | Observatoire et rapports de marché | Fournisseurs, banques, investisseurs | 200 à 2 000 € le rapport | Agrégés, seuil de diffusion | Rapport de zone automatisé |
| 9 | Observatoire territorial pour les collectivités et acteurs publics | Communes, intercommunalités, départements, CPTS | 3 000 à 20 000 €/an, souvent par marché public | Agrégés : risque très faible | Un premier territoire pilote |
| 10 | Licence aux syndicats et groupements de labos | UNPPD, réseaux | Forfait ou tarif adhérent | Faible | Accord d’un partenaire |

**Phase 3 — à partir de l’année 2, nouveaux marchés.**

| Priorité | Piste | Qui paie | Prix ou revenu indicatif | Point juridique | Condition de démarrage |
| --- | --- | --- | --- | --- | --- |
| 11 | Extension du moteur aux autres professions de santé (pharmacies, kinés, opticiens, médecins…) | Fournisseurs de chaque profession | Marché multiplié par 10 à 20 | Même cadre v5.1 par profession ; notice, test de mise en balance et AIPD propres | Modèle dentaire rentable ; commencer par les professions où les sociétés dominent |
| 12 | Plateforme où les dentistes demandent un labo | Labos (abonnement ou 20 à 60 € par demande) | Élevé si l’audience suit | Consentement explicite du dentiste : noms transmissibles | Contenus d’installation et partenariats pour attirer les dentistes |
| 13 | Plateforme de sous-traitance entre labos (CAO, fraisage, impression) | Labos | Commission de 10 à 15 % | MDR : le labo donneur d’ordre reste fabricant ; CGU et assurance | Base de labos inscrits suffisante |
| 14 | Centre de conception CAO propre | Labos | ≈ 7 à 15 € l’élément | Sous-traitant MDR documenté, RC professionnelle | Recrutement de concepteurs ; activité distincte de l’abonnement |
| 15 | Groupement d’achats pour petits labos | Fournisseurs (commission de 2 à 5 %) | Par exemple 90 000 €/an pour 100 labos achetant 30 000 € chacun | Droit de la concurrence ; transparence des commissions | Base d’abonnés constituée |
| 16 | Recrutement de prothésistes | Labos (15 à 20 % du salaire annuel) | 4 000 à 7 000 € par placement | Consentement des candidats, non-discrimination, gratuité pour les candidats | Temps disponible ou associé |
| 17 | Conformité RGPD pour les labos (kit, DPO mutualisé) | Labos | 30 à 100 €/mois | Pas de consultation juridique personnalisée (loi n° 71-1130) ; partenaire juriste | Dossier de conformité propre terminé |
| 18 | Formation (prospection conforme, 100 % Santé, marchés publics) | Labos, via leur opérateur de compétences | 300 à 900 € par jour et par groupe | Certification Qualiopi pour le financement | Qualiopi obtenue |

**Phase 4 — conditionnées ou gardées pour mémoire.**

| Priorité | Piste | Pourquoi plus tard | Condition |
| --- | --- | --- | --- |
| 19 | Conseil en transmission de labos (honoraires de réussite 3 à 8 %) | Loi Hoguet pour une vente de fonds de commerce | Cession de parts uniquement, ou partenaire titulaire de la carte ; avis d’avocat |
| 20 | Annonces de transmission (50 à 150 € l’annonce) | Valeur liée à l’audience | Sans commission sur la vente |
| 21 | Apport de financements d’équipement (1 à 2 % du montant) | Statut d’intermédiaire en opérations de banque obligatoire | Inscription ORIAS |
| 22 | Affiliation (logiciels, équipements) | Revenu faible, risque de conflit d’intérêts | Signalement clair |
| 23 | Reprise et développement de labos | Capital important, métier de dirigeant | Décision personnelle ; financement |
| 24 | Revente de l’entreprise | Horizon, pas point de départ | Revenus récurrents, conformité documentée, faible dépendance à l’auteur |
| 25 | Envoi d’information limité aux installations individuelles et de groupe (≈ 36 praticiens par mois) | Refus actuel de tout courrier | Demande forte des labos pour ces signaux ; ≈ 70 €/mois d’affranchissement |

**Exclus.** Génération de documents MDR, logiciel de gestion de labo, prise de rendez-vous pour les labos, vente de prothèses aux dentistes, toute vente de données nominatives de praticiens.

## Risques et revue adversariale

Aucun critère n’est fatal. Le risque principal n’est plus juridique : c’est le consentement à payer pour un usage mensuel, à prouver par les préventes.

| Risque | Niveau | Mesure |
| --- | --- | --- |
| Consentement à payer 29 ou 49 €/mois | Élevé | Préventes sur l’abonnement, deux formules présentées côte à côte, inversion du risque (essai, garantie, résiliation libre) |
| Rareté des signaux, mois vides (22 à 37 % de mois sans signal pour 1 à 1,5 signal par mois) | Élevé | Socle d’usage mensuel, rayon adaptatif, digest trimestriel, garantie de volume |
| Temps d’une personne seule (≈ 1 600 h/an), qui plafonne les revenus avant la demande | Élevé | Agents IA sur les tâches répétitives, pistes classées par revenu par heure, apporteur d’affaires ou associé commercial |
| L’absence de nom de praticien dissuade les labos | Moyen | Question posée pendant les 30 conversations ; argument : le commercial appelle le cabinet ; envoi limité aux installations individuelles réintroductible plus tard |
| Dépendance à un partenaire hôte ou mauvaise recommandation | Moyen | Plusieurs hôtes, contrat non exclusif, message relu avant envoi |
| Erreur produite par un agent IA (veille réglementaire, rapport, réponse client) | Moyen | Relecture humaine systématique, sources citées, limitation de responsabilité |
| Un annuaire commercial existant (Woxup) ajoute des alertes d’installation | Moyen | Avancer vite sur l’usage métier mensuel (rapport de zone, tournées, marchés publics, veille clients) et sur la conformité comme argument |
| Désabonnement | Moyen | Option tournées (usage quotidien), abonnement annuel, relance si moins de 4 usages par mois, mesure dès 20 clients |
| Concentration sur trois paris commerciaux (abonnement, veille entreprise, licence aux industriels : ≈ 68 % du CA) | Moyen | Pilote payant à ≈ 5 000 € auprès d’un distributeur avant d’investir ; premier client entreprise visé avant le 6e mois |
| Requalification de la dénomination « SELARL du Docteur X » en donnée personnelle | Faible à moyen | Dénomination livrée telle que publiée, sans aucune donnée de la fiche RPPS individuelle ; avis d’avocat |
| Réidentification par les indices communaux | Faible à moyen | Seuil de regroupement au canton ou à l’intercommunalité |
| Ambiguïté « rediffusion » de la Charte RPPS (janvier 2022, arrêtés de 2009) face aux CGU 2024 | Moyen | Courrier à l’ANS, réponse conservée ; aucune vente avant réponse |
| Exactitude des déductions (« à confirmer » juste une fois sur deux) | Moyen | « À vérifier » jamais livré, formulations neutres, campagne de 100 vérifications par type |
| Plainte d’un praticien | Faible | Aucune donnée nominative livrée, opposition en un clic, AIPD et test de mise en balance prêts |
| Concurrents fichiers (easyfichiers, ADNMK, fichiers nationaux à 79–99 €) | Moyen | Différenciation par l’usage mensuel, la fraîcheur et la conformité, pas par le volume |
| Marché des labos en recul (−6,2 %), transmissions nombreuses | Moyen | Rapport transmission, alertes concurrents fermés ou cédés |
| Dépendance aux sources publiques (cadence, changement de format, FINESS figé) | Faible | Surveillance de fraîcheur par source, alertes de silence |

**Risque juridique résiduel principal : l’archive locale.** La conservation sans limite des fichiers téléchargés, noms et numéros RPPS compris, est le point qu’un contrôle relèverait en premier et le plus dommageable en cas de perte ou de vol de la machine. Mesure : pseudonymisation de l’archive (voir Conformité) à une date fixée avant la mise en ligne ; d’ici là, chiffrement.

**Ce qui tient.** Des données gratuites et publiques, une valeur dans le traitement et l’usage, un coût marginal quasi nul par abonné, une conformité qui devient un argument de vente auprès des labos, eux-mêmes responsables de leurs prospections.

**Ce qui reste fragile.** Le prix, la rétention et le volume réel de signaux sur 12 mois ne sont pas mesurés.

## Feuille de route et plan de validation

La conformité passe avant toute prévente, et la mise en ligne n’a lieu qu’après le GO commercial ; la construction des nouvelles briques avance en parallèle des conversations.

*Diagram: Aucune vente avant l’avis de l’avocat, aucune mise en ligne avant 3 préventes (Feuille de route v5.0 · 4 phases, 2 portes)*

**Questions à poser pendant les 30 conversations.** Comment avez-vous gagné vos cinq derniers cabinets ? Quelle zone, et combien de cabinets clients suivez-vous ? Que vaut un cabinet pour vous (CA et marge) ? Organisez-vous des tournées de livraison ? Répondez-vous aux marchés publics ? Entre Essentiel à 29 € et Pro à 49 €, lequel prendriez-vous, et pourquoi ?

## Points non vérifiés et questions ouvertes

Ces points restent à trancher ou à mesurer avant le lancement ; aucun ne remet en cause la décision.

**À faire confirmer par écrit.**

- **ANS** : la section 5 de la Charte RPPS (« rediffusion », arrêté de 2009) vise-t-elle les données en accès libre ? Indice favorable : des réutilisations commerciales et nominatives figurent sur la page officielle du jeu ; une confirmation écrite reste nécessaire. Une information publique suffit-elle au regard du « droit à l’information préalable » des CGU quand aucune donnée nominative n’est livrée ?
- **Avocat** (consultation de 1 à 2 heures) ou service d’accompagnement de la CNIL, quatre questions : signaux portés par une SCM dentaire à l’adresse d’un cabinet de groupe ; livraison de la seule dénomination « SELARL du Docteur X » ; seuil d’anonymat des indices communaux ; validation de l’exception (art. 14.5.b) pour le traitement interne. Puis relecture des CGV, de la licence, du contrat art. 28, de la page de bon usage, du test de mise en balance et de l’AIPD ; besoin d’un DPO.
- **Conseil des labos** : traitement d’une remise de bienvenue facturée et d’un scanner mis à disposition au regard du dispositif anti-cadeaux.
- **Expert-comptable** : statut et TVA selon le scénario de revenus.

**À mesurer.**

- Signaux par zone sur 12 mois d’archive (saisonnalité inconnue ; une seule mesure sur un mois de décembre).
- Cause de la faible couverture en Centre-Val de Loire, Pays de la Loire, Bretagne et Nouvelle-Aquitaine.
- Volume exploitable de Sirene 86.23Z hors diffusion partielle, et de BODACC pour les labos fermés ou cédés.
- Justesse de la fiabilité sur au moins 100 cas par type d’événement (21 cas seulement à ce jour) et des seuils (18 mois, 2 ans, 31 jours, 2 fichiers).
- Part de labos qui choisissent Pro, désabonnement réel, nombre d’usages par mois.
- Justesse des téléphones Ameli (aucun appel de vérification).

**Chiffres de sources secondaires.** Nouveaux installés CNAM 2024, créations de centres de santé (Cour des comptes), volumes Sirene 86.23Z, équipement des cabinets en scanner (35 à 45 %), décret n° 2026-809 sur la part AMO dentaire, version 2.0 des lignes directrices du CEPD sur l’intérêt légitime : à vérifier sur la source primaire avant de les citer.

## Sources

- **Réutilisation du RPPS** : [Charte de réutilisation des données RPPS (ANS)](https://esante.gouv.fr/sites/default/files/media/document/Charte_d_utilisation_des_donnees_RPPS.pdf) · [CGU de l’Annuaire Santé, édition du 31/05/2024](https://annuaire.esante.gouv.fr/cgu) · [Annuaire Santé (ANS)](https://esante.gouv.fr/produits-services/annuaire-sante) · [Extractions RPPS sur data.gouv.fr](https://www.data.gouv.fr/datasets/annuaire-sante-extractions-des-donnees-en-libre-acces-des-professionnels-intervenant-dans-le-systeme-de-sante-rpps)
- **Annuaire santé Ameli** : [jeu de données CNAM](https://www.data.gouv.fr/datasets/annuaire-sante-ameli) · [descriptif du fichier des professionnels](https://static.data.gouv.fr/resources/annuaire-sante-ameli/20251222-112026/annuaire-sante-ameli-descriptif-du-fichier-professionnels-de-sante-ps-.pdf)
- **CNIL et jurisprudence** : [Recommandations aux réutilisateurs de données publiées sur Internet (06/2024)](https://www.cnil.fr/sites/default/files/2024-06/recommandations_reutilisateurs_donnees_publiees_sur_internet.pdf) · [Prospection par téléphone](https://www.cnil.fr/fr/prospection-commerciale-par-telephone-hors-automate-dappel-quelles-sont-les-regles) · [Sanction KASPR](https://www.cnil.fr/fr/aspiration-de-donnees-sanction-de-240-000-euros-lencontre-de-la-societe-kaspr) · [Sanction Solocal Marketing Services](https://www.cnil.fr/fr/sanction-de-900-000-euros-societe-solocal-marketing-services) · [Liste des traitements soumis à AIPD](https://www.cnil.fr/sites/cnil/files/atoms/files/liste-traitements-aipd-requise.pdf) · [CJUE, C-621/22 KNLTB](https://eur-lex.europa.eu/legal-content/FR/TXT/?uri=CELEX:62022CJ0621)
- **Sirene, RNE, BODACC, FINESS, marchés** : [API Sirene (diffusion partielle)](https://www.data.gouv.fr/dataservices/api-sirene-open-data) · [Base Sirene](https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret) · [Licence des données RNE (INPI)](https://www.inpi.fr/sites/default/files/Licence%20donn%C3%A9es%20RNE_2024_0.pdf) · [BODACC](https://www.data.gouv.fr/datasets/bodacc) · [FINESS](https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements) · [Zonages des professionnels de santé](https://www.data.gouv.fr/datasets/zonages-des-professionnels-de-sante-liberaux)
- **Flux de la profession** : [Rapport d’activité 2025 de l’Ordre](https://www.ordre-chirurgiens-dentistes.fr/wp-content/uploads/2026/07/ONCD_RAPPORT_ACTIVITE_2025.pdf) · [CARCDSF, chiffres clés](https://www.carcdsf.fr/qui-sommes-nous-/chiffres-cles) · [CNAM, activité des chirurgiens-dentistes par département](https://www.assurance-maladie.ameli.fr/etudes-et-donnees/activite-chirurgiens-dentistes-liberaux-departement) · [Régulation du conventionnement en zone non prioritaire](https://www.ameli.fr/chirurgien-dentiste/actualites/mise-en-place-le-1er-janvier-2025-de-la-regulation-du-conventionnement-en-zone-non-prioritaire)
- **Anti-cadeaux** : [Ordre des chirurgiens-dentistes](https://www.ordre-chirurgiens-dentistes.fr/actualites/le-nouveau-dispositif-anti-cadeaux-sapplique-des-le-1er-octobre-2020/) · [UNPPD](https://www.unppd.org/unppd/actualites/loi-bertrand-prothesistes-dentaires-vous-etes-concernes.html)
- **Documents internes** : projet v4.16 (17/12/2026), note sur le calcul de la fiabilité, exports « historique client » du 16/12/2026 (40 km autour de Paris) et du 20/12/2026 (France).

* **Information sans courrier** : [CNIL, réutilisation de données par des annuaires en ligne](https://www.cnil.fr/fr/reutilisation-de-donnees-par-des-annuaires-en-ligne-quels-droits-pour-les-professionnels-concernes) · [Lignes directrices sur la transparence (WP260)](https://www.cnil.fr/sites/default/files/atoms/files/wp260_guidelines-transparence-fr.pdf) · [CNIL, vente de fichiers clients](https://www.cnil.fr/fr/vente-de-fichiers-clients-la-cnil-rappelle-les-regles) · [ANS, SIRET dans l’extraction publique](https://esante.gouv.fr/faq/pour-quelles-structures-le-siret-est-il-present-dans-les-donnees-de-lextraction-publique)

- **Réutilisations du RPPS (consultées le 20/12/2026)** : [page des réutilisations du jeu RPPS](https://www.data.gouv.fr/datasets/annuaire-sante-extractions-des-donnees-en-libre-acces-des-professionnels-intervenant-dans-le-systeme-de-sante-rpps/reuses_and_dataservices) · [Woxup, réglementation et bon usage des données B2B](https://woxup.fr/legal/usage-donnees-b2b) · [Woxup, politique de confidentialité](https://woxup.fr/legal/politique-confidentialite) · [MonSuiviMédical, mentions légales](https://monsuivimedical.fr/mentions-legales)
