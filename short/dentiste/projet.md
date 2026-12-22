# Pilotage commercial de zone pour laboratoires de prothèse dentaire — Version v5.4 (22/12/2026)

> **Décision : ADAPTER, pas rejeter. GO sous conditions** (GO commercial seulement après ≥ 3 préventes sur 30 conversations, **sur l'abonnement** et non plus sur un fichier ; **v5.4 : la vente manuelle commence sans attendre l'ANS ni un avocat** (décision D17 de l'auteur, 22/12/2026), avec les règles de livraison de la v5.3 ; seuls une page publique statique et le paiement réel sont mis en ligne, l'application en ligne et les comptes clients restent après le GO).
> **Entrée :** ROME J1410 – Prothèses dentaires · RNCP42629 – Prothésiste dentaire numérique (niveau 6).
> **Cette version v5.4** remplace la v5.3 (21/12/2026) : l'auteur **lève la porte 1** (réponse écrite de l'ANS et avis d'un avocat avant toute vente) et **vend dès maintenant, à la main**, des livrables réels (rapport de zone, signaux de structures, alertes concurrents, fichier de zone), comme le font les autres réutilisateurs du RPPS ; le courrier à l'ANS et les questions à l'avocat sont **abandonnés**. Les règles de livraison de la v5.3 restent toutes en place (aucun nom ni numéro RPPS de praticien, signaux de personnes morales, indices par commune, pas de mobiles). Les mesures des lots R6 à R8 (Sirene, BODACC, alertes concurrents, newsletter) sont reportées. Le risque juridique devient un **risque accepté**, non validé. Le même jour, les préalables administratifs (page publique, SIRET, hébergement) sont reportés pendant la phase de test, un dossier de démonstration est prêt pour les vrais labos, et les signaux Sirene reçoivent le fixe trouvé à la même adresse dans l'annuaire Ameli (43 % d'entre eux) ; les signaux restent **peu nombreux par zone** hors de Paris (section 0, « Ce qui change par rapport à la v5.3 »).
> La v5.3 remplaçait la v4.16 (17/12/2026) : le produit devient un **abonnement de pilotage commercial de zone** (Essentiel 29 € HT/mois, Pro 49 € HT/mois), conforme au RGPD **sans aucun courrier aux praticiens**, parce qu'**aucun nom de praticien n'est livré**, ni numéro RPPS. Sont livrés les signaux des **personnes morales** (sociétés d'exercice, SCM, centres de santé : dénomination, adresse, téléphone du cabinet) et, pour les installations individuelles, un **indice par commune**. L'abonnement doit servir chaque mois même sans nouveau cabinet (rapport de zone, veille clients, alertes concurrents, veille réglementaire, tournées, marchés publics) : sur un mois d'archive, la France compte **51 installations et reprises** et la médiane par département est de **0 installation** (section 3.1). Le moteur (archivage, différentiel, rapprochements, fiabilité) ne change pas. Sources : proposition de l'auteur du 20/12/2026 (`docs/simulation-labo/personas/amelioration-rgpd.md`) et ses décisions D1 à D16 du 21/12/2026 (`plans/plan-conformite-rgpd-v5.md`) (section 0, « Ce qui change par rapport à la v4.16 »).
> La v4.16 remplaçait la v4.15 (15/12/2026) : l'export de l'historique devenait **lisible sur le terrain** pour un prospecteur de labo, à partir d'un test utilisateur **simulé** (pas d'un labo réel) : **profils d'export** (« Terrain » par défaut en version client, « Complet », profils enregistrés), feuille « À faire » **regroupée par visite et triée par priorité** (Cagnes-sur-Mer, 40 km : 17 → 13 lignes), vocabulaire sans sigles, et **numéros douteux signalés** sans être retirés (section 0, « Ce qui change par rapport à la v4.15 » ; `plans/plan-export-terrain.md`).
> La v4.15 remplaçait la v4.14 (14/12/2026) : le classement des mouvements est **mesuré et corrigé** (comparaison des adresses, annuaire Ameli comme second avis, Base adresse nationale), et l'export reçoit les **téléphones complétés** : lignes de « À faire » joignables **14 % → 45 %**, aucune erreur affirmée sur les premiers verdicts de l'auteur, mais **62 % de justes et 8 erreurs affirmées sur 21 cas neufs** (point 9) ; **Sirene**, première source indépendante du RPPS, confirme 29 mouvements (« sûr » 44 → 72). Pour tester le format, l'auteur a levé deux réserves en attendant l'avocat (section 0, « Ce qui change par rapport à la v4.14 » ; `plans/plan-amelioration-classement-v2.md`, `plans/bilan-classement-v2.md`). La v4.14 rendait l'historique lisible par un labo (une ligne par praticien et par déplacement, une action par ligne).
> La v4.13 remplaçait la v4.12 (03/12/2026) : les **changements vus dans le RPPS sont classés pour un labo** (6 catégories depuis le 01/12/2026 : installation, reprise, nouveau lieu, équipe, départ, contact) et une **proposition de classification** (décembre 2026) est intégrée par étapes : sous-types, priorités par sous-type, identifiant d'événement, fiabilité, durée de validité, feuille « Changements » ; le fichier livré reste le **périmètre complet**. Premières mesures (13 jours d'archive) : autour d'un labo, **moins d'une installation par mois** dans 40 km pour la moitié des labos ; à confirmer sur un mois (section 0, « Ce qui change par rapport à la v4.12 » ; `plans/plan-classification-prospection.md`).
> La v4.12 remplaçait la v4.11 (29/11/2026) : la **liste des laboratoires à contacter** pour le test de la demande devient un outil local (page « Recrutement ») : labos tirés de Sirene par la convention collective des prothésistes dentaires (**IDCC 0993**) en plus du code 32.50A, importés dans la base locale, filtrés par profil et par rayon autour d'un cabinet nouveau. Côte-d'Or, 29/11/2026 : **17** labos certains (IDCC 0993), dont **6** de 3 à 9 salariés diffusibles (section 0, « Ce qui change par rapport à la v4.11 »).
> La v4.11 remplaçait la v4.10 (26/11/2026) : un **« nouveau cabinet » n'est plus toute structure nouvelle du RPPS**, mais seulement celle où un praticien devient décideur libéral à une adresse où il ne l'était pas. Les rattachements par l'ANS d'une activité existante et les changements administratifs (société créée au même cabinet) sont comptés à part et livrés « existant ». Sur les extractions du 19 au 25/11/2026 : « nouveau cabinet » 45 → **13**, « nouveau praticien » 84 → **5** (section 0, « Ce qui change par rapport à la v4.10 »).
> La v4.10 remplaçait la v4.9 (25/11/2026) : l'ANS **retire parfois la structure d'un cabinet en gardant le praticien inscrit en libéral, sans structure** ; ces structures ne sont plus comptées « disparues » mais « détachées », et restent livrées avec leur adresse de dernière présence. Sur les extractions du 19 au 25/11/2026 : « disparu » 20 → 5 (section 0, « Ce qui change par rapport à la v4.9 »).
> La v4.9 remplaçait la v4.8 (24/11/2026) : l'ANS **change parfois l'identifiant d'un cabinet** sans que rien ne change sur place ; l'historique rattache désormais la nouvelle structure à l'ancienne (« succession ») au lieu de compter une disparition et une apparition. Sur les extractions du 19 au 24/11/2026 : « disparu » 26 → 15, « apparu » 55 → 39 (section 0, « Ce qui change par rapport à la v4.8 »).
> La v4.8 remplaçait la v4.7 (23/11/2026) : la **cadence réelle des extractions RPPS** est mesurée sur data.gouv.fr : 66 jours de publication sur 80 (04/09 → 22/11/2026), jusqu'à 3 jours sans publication, et les fichiers antérieurs ne sont pas conservés (section 0, « Ce qui change par rapport à la v4.7 »).
> La v4.7 remplaçait la v4.6 (23/11/2026) : deux **règles de rapprochement Ameli** en plus (un seul fixe parmi plusieurs numéros ; adresse RPPS vide), téléphone France **77,4 → 78,4 %** des sites ; **liste nationale à compléter** avec propositions pré-remplies, confirmées à la main (section 0, « Ce qui change par rapport à la v4.6 »).
> La v4.6 remplaçait la v4.5 (23/11/2026) : FINESS lu dans le flux quotidien de l'ANS, **standard de l'organisme gestionnaire** des centres de santé livré dans une colonne séparée, **vérification manuelle sourcée** (confiance B) pour les contacts restants et les retours des clients ; ROR vérifié et écarté (section 0, « Ce qui change par rapport à la v4.5 »).
> La v4.5 remplaçait la v4.4 (22/11/2026) : une **nouvelle source de téléphones**, l'annuaire santé Ameli de la CNAM (données ouvertes, Licence Ouverte 2.0), mesurée le 23/11/2026 : en **sites distincts**, le téléphone passe de 13,4 % à 66,5 % en Côte-d'Or, de 17,9 % à 85,7 % dans la Creuse, de 42,3 % à 88,4 % dans le Rhône (section 0, « Ce qui change par rapport à la v4.4 »). Sa réutilisation est **à faire valider par un avocat**.
> La v4.4 remplaçait la v4.3 (22/11/2026) : décision de construire **dès maintenant, en local**, le backend complet et une interface web (Nuxt 4 + Nuxt UI 4) qui remplace le formulaire Tally, sans attendre le GO (section 0, « Ce qui change par rapport à la v4.3 » ; `plans/plan-v5-local.md`).
> La v4.3 remplaçait la v4.2 (22/11/2026) : le **premier contact donne de la valeur avant de demander** (portrait chiffré de la zone du prospect, sans donnée personnelle ; extrait de 20 lignes sur réponse seulement ; conversation ensuite) et la liste des laboratoires à contacter est tirée du répertoire Sirene (section 0, « Ce qui change par rapport à la v4.2 »).
> La v4.2 remplaçait la v4.1 (22/11/2026) : elle intégrait les **mesures de la Phase A** (correction gratuite des contacts mesurée étape par étape en **sites distincts** sur la Côte-d'Or, la Creuse et le Rhône, nombre réel de sites, premier différentiel) et le **recadrage** qu'elles déclenchaient (section 0, « Ce qui change par rapport à la v4.1 »).
> La v4.1 remplaçait la v4 (22/11/2026) : elle intégrait la **mesure réelle des contacts du RPPS**, un **plan de correction de la qualité des données avec des sources gratuites** et les constats sur easyfichiers (section 0, « Ce qui change par rapport à la v4 »). Le reste vient de la v4, qui remplaçait la v3 (21/11/2026) et ajoutait : le **configurateur** (zone, période, filtres, modes), la **livraison du périmètre complet** avec colonnes indicatrices, la **cadence quotidienne** du traitement, les **garde-fous de robustesse**, l'**architecture backend** (noyau complet, fonctions exposées selon la formule, documentation générée) et une **réduction du périmètre du premier lancement**.
> Les éléments marqués **hypothèse** n'ont pas de source. Les points non vérifiés sont listés en section 7.

---

## 0. Résumé exécutif

| Élément | Décision v5.4 |
|---|---|
| Verdict | **ADAPTER** ; **GO sous conditions** : ventes sur l'abonnement d'abord ; v5.4 : vente manuelle sans attendre l'ANS ni l'avocat (décision D17, risque accepté) |
| Rôle de l'auteur | **Curation de données et de contenus.** Ni qualification de leads, ni appels, ni envois au nom du labo, **ni courrier aux praticiens** |
| Ce qui est vendu | Un **abonnement « Pilotage de zone »** qui sert chaque mois, même sans nouveau cabinet : rapport de zone, signaux d'ouverture de structures, alertes concurrents, veille clients, fichier de zone (structures), veille réglementaire, simulateur 100 % Santé, modèles de courriers, planificateur de visites. **Pro** ajoute les fiches de préparation de visite, les tournées de livraison et les marchés publics (section 3.3) |
| Ce qui est livré | Signaux des **personnes morales** : dénomination publiée, adresse, téléphone du cabinet, type et date d'événement, fiabilité. Installations individuelles : **indice par commune**, sans nom. **Jamais** : nom, prénom ou numéro RPPS d'un praticien (gérants et associés compris), mobiles, e-mails du RPPS (sections 3.4 et 3.14) |
| Formules et prix (**hypothèses**) | **Essentiel 29 € HT/mois** · **Pro 49 € HT/mois** · offre entreprise de veille clients ≈ 200 à 800 €/mois · produits ponctuels 39 à 249 € · licence mandataire 150 €/mois (section 3.8) |
| Volume de signaux (**mesuré**, France, 20/11 → 19/12/2026) | 51 installations et reprises, 164 signaux positifs fiables, 114 coordonnées modifiées, 66 départs ; par département, **médiane de 0 installation** et de 1 signal positif par mois. Cabinets de groupe : 3,6 % rattachés sans doute à une société, donc livrables en entier (section 3.4) |
| Fraîcheur | Traitement **quotidien** (l'ANS publie environ 5 jours sur 6, mesuré en v4.8) ; rapport de zone et newsletter **mensuels** |
| Qualité des contacts (**mesurée les 22 et 23/11/2026**, sur tout le périmètre) | En **sites distincts**, avec l'annuaire santé Ameli : téléphone **66,5 % / 85,7 % / 88,4 %** (Côte-d'Or, Creuse, Rhône), France 78,4 % des sites ; RPPS seul : 19,8 %. En lignes d'activité : téléphone 31 %, SIRET 62 %. La couverture des **seules structures livrées en v5.3** n'est pas mesurée (section 7) |
| Conformité | Information publique (page « Réglementation et bon usage des données »), note d'exception de l'art. 14.5.b pour le traitement interne, RPPS pseudonymisé en production, AIPD, contrats écrits, liste d'opposition commune ; **non validé** par un avocat ni par l'ANS (décision D17 : risque accepté, section 3.14) |
| Objectif de revenu | **500 €/mois** avec environ 15 à 17 abonnés (**hypothèse**). Chiffre de pilotage, personne seule : ≈ 26 000 / 70 000 / 109 000 € HT sur les années 1 à 3 (**hypothèses non validées**, section 5) |
| Avant la première vente (v5.4) | Page publique « Réglementation et bon usage des données » avec opposition, mentions légales, CGV et licence, registre des traitements et test de mise en balance rédigés par l'auteur, réutilisation déclarée sur data.gouv.fr (section 6). Plus de courrier à l'ANS ni d'avocat (D17) |
| Conditions d'arrêt | **STOP** si 0 prévente sur 30 conversations ; **AJUSTER** si 1 ou 2 ; **recadrage** si les labos refusent de payer un usage mensuel non lié aux signaux, ou si l'absence de nom de praticien les dissuade. La condition de la v4 « < 1 nouvel installé par mois et par département » est **atteinte** par la mesure (médiane 0) : elle ne porte plus la décision, l'abonnement ne reposant plus sur les seuls signaux |

### Ce qui change par rapport à la v5.3

Source : décision D17 de l'auteur du 22/12/2026 (`plans/plan-conformite-rgpd-v5.md`, lot V) et mesures des lots R6 à R8 (`plans/mesure-signaux.md`, même plan).

1. **Porte 1 levée (décision D17).** La v5.3 interdisait toute vente et tout signal livré avant la réponse écrite de l'ANS et l'avis d'un avocat. L'auteur lance **sans attendre**, en s'alignant sur les réutilisateurs du RPPS déclarés sur data.gouv.fr (page des réutilisations de « La démographie des médecins (RPPS) », consultée le 22/12/2026 : 18 réutilisations, presque toutes des statistiques agrégées ; un annuaire commercial nominatif, Woxup ; [data.gouv.fr](https://www.data.gouv.fr/datasets/la-demographie-des-medecins-rpps/reuses_and_dataservices)). Ces déclarations ne sont vérifiées ni par data.gouv.fr ni par l'ANS : leur existence ne prouve pas leur conformité. Le **courrier à l'ANS** et les **questions à l'avocat** sont **abandonnés** ; les questions de la section 3.14 restent **sans réponse** et le risque est **accepté par l'auteur**, ce n'est pas un avis juridique.
2. **Ce qui ne change pas.** Toutes les règles de livraison de la v5.3 restent la protection principale : aucun nom, prénom ni numéro RPPS de praticien ; signaux des seules personnes morales ; installations individuelles en indice par commune (seuil de 3) ; « à vérifier » jamais livré ; mobiles jamais livrés ; diffusion partielle et opposition commerciale Sirene exclues ; journal de livraison, liste d'opposition commune propagée aux destinataires. Le **GO** reste fondé sur au moins 3 ventes sur l'abonnement en 30 conversations.
3. **Ce qui remplace la porte 1** (reporté le même jour, voir le point 8). Avant le premier signal livré : la page publique « Réglementation et bon usage des données » avec un moyen de s'opposer (décision D11, sans relecture d'avocat), des mentions légales, les CGV et la licence, un registre des traitements et un test de mise en balance rédigés par l'auteur, la déclaration de la réutilisation sur data.gouv.fr. Vente **manuelle** : devis, paiement réel (lien de paiement ou virement), livraison des fichiers par l'auteur depuis l'outil local. L'**application en ligne** et les **comptes clients** restent après le GO (lots R15 à R17).
4. **Risques résiduels, non résolus et acceptés** : portée de la section 5 de la Charte RPPS (« rediffusion ») ; dénomination « SELARL du Docteur X » ; seuil des indices communaux ; exception de l'art. 14.5.b ; archive locale conservée sans limite (date de suppression toujours **à fixer** avant l'application en ligne) ; licence ODbL des chiffres de la CNAM dans le rapport de zone. Un signalement (plainte d'un praticien, demande de l'ANS ou de la CNIL) entraîne l'arrêt de la brique concernée et un avis juridique à ce moment-là (**hypothèse** de conduite, section 3.11).
5. **Volume de signaux mesuré avec Sirene** (`plans/mesure-signaux.md`, 20/11 → 19/12/2026, France) : la base v4 donne **161** mouvements positifs ; la v5.3 livre **93 signaux** de structures, dont 21 « confirmé par Sirene » ou « lu au registre », plus les indices communaux ; Sirene ajoute des sociétés d'exercice et des centres avant le registre (66 des 95 signaux du 22/12/2026). L'estimation de la v5.3 (« de 164 à environ 280 signaux fiables par mois ») **n'est pas atteinte** : environ 93 signaux livrables par mois en France. Le RNE n'est pas intégré (pas de compte INPI).
6. **Alertes concurrents mesurées** (même période, France) : **51 alertes** (43 annonces BODACC au libellé neutre, 5 labos fermés, 3 établissements fermés) ; Cagnes-sur-Mer 40 km : 5 ; Paris 20 km : 8 ; Côte-d'Or : 1. La disparition d'un labo de l'import hebdomadaire n'est pas une fermeture (24 sur 48 encore actifs dans Sirene). Carte de la concurrence sur la page Recrutement (usage interne).
7. **Newsletter** : brouillon mensuel en chiffres (décembre 2026, du 1er au 21 : 31 signaux de structures, 3 établissements de labos créés et 12 fermés) ; les installations individuelles n'y sont données qu'à la région (au département, le seuil masquait le total de 7 régions sur 18). L'outil d'envoi (hébergé dans l'UE, double confirmation) reste à choisir.
8. **Préalables administratifs reportés (décision de l'auteur, même jour).** Le projet est en phase de test : l'auteur ne veut plus de préalable avant de montrer le produit à de vrais labos. **Contredit le point 3** : la page publique, les mentions légales, les CGV, le SIRET, l'hébergement et la déclaration sur data.gouv.fr ne sont plus exigés avant le premier signal livré ; ils sont reportés après les premières conversations (lot V, étapes V2 à V4). Tant que la page n'existe pas, le contact d'information et d'opposition indiqué dans les classeurs livrés est le courriel de l'auteur. Les règles de livraison du point 2 ne changent pas. **Risque accepté** : un praticien qui veut s'opposer n'a pas de page publique, seulement le contact transmis par le labo.
9. **Dossier de démonstration** pour un vrai labo (commande `demo`) : premier message, portrait de zone, rapport du dernier mois, vrais signaux encore valables de la zone, alertes concurrents et une offre d'une page (Essentiel 29 €, Pro 49 € HT/mois, 50 % pour les labos testeurs, **hypothèses** de prix), inscrits au journal de livraison au nom du labo. **Mesure du 22/12/2026, signaux encore valables par zone** : Paris 20 km 19 ; Marseille 30 km 5 ; Cagnes-sur-Mer et Toulouse 40 km 3 ; Lyon 30 km et Bordeaux 40 km 2 ; Dijon 40 km 1. Hors de Paris, un labo voit 1 à 5 sociétés, surtout repérées dans Sirene : la promesse « signaux de structures » est **faible en volume** à ce stade, et le rapport, les alertes concurrents et la veille clients portent l'essentiel de la valeur montrée (**hypothèse** à juger dans les conversations).
10. **Téléphone des signaux Sirene (décision de l'auteur, même jour).** Sirene ne donne aucun numéro. Pour un signal Sirene, le numéro est cherché dans le dernier fichier de l'annuaire santé Ameli (dentistes et centres de santé) au **même code postal et même numéro de voie** ; il est livré seulement s'il y a **un seul numéro fixe** à cette adresse (règle prudente, **hypothèse**), jamais un mobile ni un numéro en opposition ; aucun nom n'est lu ni livré. Source affichée « Annuaire santé Ameli (même adresse) », avec la mention que ce peut être un autre cabinet du même immeuble ; la fiabilité reste « à confirmer ». Mesure (Ameli du 21/12/2026, 121 signaux Sirene en France) : **52 avec un numéro (43 %)**, 5 avec plusieurs fixes, 3 avec seulement des mobiles, 61 sans fiche à l'adresse. Signaux avec téléphone par zone, avant → après : Paris 20 km 4 → 6 ; Marseille 30 km 1 → 2 ; Cagnes-sur-Mer 40 km 0 → 1 ; Toulouse 40 km 0 → 2 ; Lyon, Bordeaux, Dijon 0 → 0. Justesse non mesurée (aucun appel de vérification). Ajoute un usage des téléphones Ameli au risque déjà accepté de leur réutilisation (section 3.14, point 12 du statut).

### Ce qui change par rapport à la v4.16

Source : proposition de l'auteur (`docs/simulation-labo/personas/amelioration-rgpd.md`, v5.3 du 20/12/2026), décisions D1 à D16 de l'auteur du 21/12/2026 et plan de mise en œuvre (`plans/plan-conformite-rgpd-v5.md`). Le moteur (archivage, différentiel, rapprochements, calcul de la fiabilité) ne change pas ; ce qui est vendu, ce qui est livré et ce qui est conservé changent.

1. **Produit.** Le fichier configurable et ses alertes de mouvements deviennent un **abonnement de pilotage de zone** en deux formules (Essentiel 29 €, Pro 49 € HT/mois), des produits ponctuels (39 à 249 €) et une offre entreprise de veille clients. La **licence multi-clients** (prestataires, agents, agences) devient une **licence mandataire** : chaque labo final est nommé, signe et reste destinataire ; l'agence agit comme sous-traitante du labo (section 3.3).
2. **Aucun nom de praticien livré**, gérants et associés compris, et **aucun numéro RPPS**. Le numéro RPPS devient une clé interne : en clair en local, pseudonymisé en production, jamais exporté (profil « Interne » réservé à l'auteur). **Contradiction résolue** : la décision D7 de la v4.16 (numéro RPPS dans le profil Complet en version client) et la levée du 15/12/2026 (v4.15, point 7) sont **abandonnées** ; la décision D6 de la v4.13 (numéro RPPS non livré) est rétablie et étendue aux noms.
3. **Signaux et indices.** Seuls les événements positifs des **personnes morales** sont livrés en détail ; les installations, reprises et nouveaux lieux d'un cabinet individuel, ou d'un cabinet de groupe sans société retrouvée, sont livrés en **indice par commune** (seuil de 3, regroupement à l'intercommunalité puis au département en dessous, décision D4, **hypothèse** à faire valider par un avocat). Les départs, « n'exerce plus », « reste salarié », « lieu inconnu », la dernière présence et le statut « détachée » ne sont plus livrés : la livraison des structures « détachées » (v4.10) est abandonnée. Le calcul reste, parce qu'il évite de fausses installations.
4. **Fiabilité livrée** : « confirmé par Sirene », « lu au registre », « à confirmer » ; les lignes « à vérifier » ne sont **jamais livrées** et le mot « sûr » n'est plus employé (décision D2). Le calcul de la v4.15 ne change pas ; seuls les libellés remplacent la définition affichée de la v4.15 (point 8).
5. **Durées** (décision D3) : une **fenêtre d'opportunité** par type (nouveau cabinet à contacter sous 30 jours, nouveau titulaire sous 60 jours, autres sous 90 jours) donne « à contacter avant le » ; une **durée de conservation** par type (180 jours pour une installation ou une reprise, 120 jours pour un deuxième site ou un nouveau praticien, 90 jours pour une nouvelle adresse ; plafond de 12 mois) donne « valable jusqu'au » et remplace la durée de validité de la v4.13 ; la période « apparu dans nos données » est limitée à 12 mois. Durées : **hypothèses**.
6. **Téléphones.** Les **mobiles ne sont jamais livrés**, quelle que soit la source. Un numéro douteux est **retiré** s'il est mobile, sous opposition ou déclaré faux par un retour vérifié ; les autres doutes restent signalés (décision D5). Cela **contredit** la v4.16 (point 4 : « signalé, jamais retiré ») ; la v5.3 l'emporte. Les numéros Ameli ne servent qu'aux structures livrées.
7. **Unités Sirene en diffusion partielle ou opposées à la diffusion commerciale** : la structure est **exclue** de tous les livrables (la v4.2 masquait le SIRET et livrait le cabinet, question laissée à l'avocat).
8. **Information des praticiens sans courrier.** Aucun courrier ni e-mail individuel ; les e-mails publiés dans le RPPS ne sont plus stockés (les détenir rendrait l'information par e-mail attendue) ; page publique renforcée, réutilisation déclarée sur data.gouv.fr. L'« e-mail d'information annuel » de la v4.1 (section 3.14) est abandonné.
9. **Premier contact et parcours gratuit.** Plus d'extrait de 20 lignes (v4.3), d'exemple de fichier joint ni d'évaluation par cinq changements nommés (`plans/plan-evaluation-labos.md`, suspendu le 21/12/2026). Le premier contact donne le **portrait chiffré** de la zone et propose un échange de 20 minutes. Parcours gratuit : newsletter mensuelle, portrait de zone, **audit du fichier clients** du labo (en sous-traitance, art. 28), essai de 30 jours sous licence. Arrêt fait dans le code le 21/12/2026 (plan v5.3, R0.2).
10. **Conservation.** En production, un **jeu de fichiers Parquet** recalculé à chaque traitement : aucun nom, RPPS pseudonymisé, aucune donnée échue, aucun fichier brut (section 3.6). En local, l'**archive brute reste conservée sans limite** (décision de l'auteur), ce qui n'est **pas conforme** au principe de limitation de la conservation (art. 5.1.e du RGPD) : c'est le principal risque juridique résiduel, **non résolu**. Une copie pseudonymisée est prévue (décision D12) ; la date de suppression de l'archive nominative est **à fixer** avant la mise en ligne ; les sauvegardes seront chiffrées (décision D13).
11. **Nouvelles briques** : rapport de zone mensuel, alertes labos concurrents fermés ou cédés, veille clients, veille réglementaire, simulateur 100 % Santé, planificateur de visites, tournées de livraison, marchés publics, newsletter. Le **fichier de zone** ne contient plus que des structures livrables (décision D14) : le labo perd les téléphones des cabinets individuels, question posée pendant les 30 conversations.
12. **Marché** : revue des **28 réutilisations déclarées** du jeu RPPS (20/12/2026) : aucune ne vend de signaux d'installation à des fournisseurs ; les annuaires nominatifs (Woxup, MonSuiviMédical) fonctionnent sans courrier aux praticiens (section 3.10). Ces déclarations ne sont vérifiées ni par data.gouv.fr ni par l'ANS.
13. **Volume mesuré sur un mois** (20/11 → 19/12/2026) : il confirme le constat de la v4.13 (moins d'une installation par mois autour de la moitié des labos). La condition d'arrêt « < 1 nouvel installé par mois et par département » est atteinte ; elle est remplacée par les conditions du résumé.
14. **Revenus** : nouveaux scénarios sur l'abonnement et 25 pistes de monétisation classées (section 5) ; les scénarios de la v4 sont dans l'historique git.

Le reste de la v4.16 est conservé pour mémoire (mesures, classement des mouvements, architecture locale).

### Ce qui change par rapport à la v4.15

Source : une proposition d'amélioration issue d'un **test utilisateur simulé** (personas de prospecteurs de labo, `docs/simulation-labo/personas/amelioration-v3.md`), pas d'un retour de labo réel ; son utilité reste à confirmer avec de vrais labos (section 7). Aucun changement de la détection ni du classement des mouvements.

1. **Profils d'export** (décisions D1 à D6 de l'auteur, 17/12/2026) : un profil choisit les colonnes, leur ordre et leur libellé dans « À faire » et « Détail ». « **Terrain** » (version client par défaut) garde 14 colonnes visibles dans « À faire » (commune, distance, événement court, praticien, colonnes de suivi, téléphones et source du numéro, que faire, fiabilité, date), plus l'identifiant du mouvement masqué ; « **Complet** » (version interne par défaut) garde toutes les colonnes, sous leur nom technique. Les profils de l'auteur sont enregistrés dans la base locale. Les colonnes de suivi, la fiabilité et l'identifiant du mouvement ne peuvent pas être retirés ; le Lisez-moi reste toujours livré. Les textes du Guide et du Lisez-moi ne citent que les colonnes livrées, sous leur libellé affiché. Mêmes profils dans le Configurateur pour le fichier client (D1) : « Terrain » par défaut, avec les colonnes de suivi « Votre client ? », « Contacté le », « Résultat » (décision D8 de l'auteur, 17/12/2026), « Complet » = l'ancien fichier standard ; « Essentielles » disparaît de l'interface. La spécification de segment (v4) garde la liste résolue des colonnes et des options, pour qu'une commande livrée reste reproductible. Le contrôle des numéros (point 4) s'applique aussi au fichier client (colonne « Info téléphone » ; Dijon, 30 km : 169 lignes, 98 avec un numéro, 3 signalés). Dans « Terrain », les lignes sont triées par priorité et les téléphones écrits au format national (« 03 80 53 19 49 ») ; « Complet » et les spécifications antérieures gardent le format international E.164 de la section 3.4.
2. **« À faire » lisible sur le terrain** (profil Terrain) : une ligne par visite quand plusieurs praticiens d'un même événement vont à la même adresse (praticiens listés, action au pluriel, identifiants gardés ; « Détail » garde une ligne par praticien) ; tri par **priorité, puis distance, puis date** ; événement résumé en une phrase sans nom de 150 caractères au plus ; vocabulaire sans sigles (registre public des professionnels de santé, répertoire officiel des entreprises, annuaire santé de l'Assurance maladie). Export réel Cagnes-sur-Mer, 40 km (17/12/2026) : **17 → 13 lignes**, la priorité 1 en tête. Le départ d'un cabinet de plusieurs praticiens (18/12/2026) groupe leurs devenirs (exercent ailleurs, restent salariés, lieu d'exercice non indiqué…, la ville et la distance seulement) au lieu de les écrire à la suite ; « Détail » donne une ligne par praticien, avec l'adresse, sous le même identifiant (centre Vauban, Nice : 12 praticiens).
3. **Numéro de l'ancien cabinet utile seulement** (tous profils) : dans « À faire », il n'apparaît que si le cabinet n'a pas de numéro et que l'ancien cabinet est toujours inscrit au registre, et l'action dit à quoi il sert (« appeler son ancien cabinet … pour avoir ses nouvelles coordonnées », ou « son cabinet principal » pour un deuxième site). Le numéro d'un centre sorti du registre n'est plus proposé. Hors du rayon, l'action ne propose plus de « suivre » le praticien : « il part exercer hors de votre zone ».
4. **Contrôle des numéros** : un numéro douteux est **signalé, jamais retiré ni corrigé**, et la fiabilité du mouvement ne change pas : format invalide ; indicatif fixe d'une autre région (comparé aux départements où ce préfixe est utilisé par les cabinets dentaires du registre et de l'annuaire Ameli ; seuils de 30 numéros, 10 % et départements voisins à 100 km : **hypothèses** ; la table officielle de l'ARCEP n'a pas été vérifiée) ; numéro partagé avec des cabinets d'autres adresses ; portable ; autre numéro donné par Ameli. France, 241 lignes de « À faire » dont 112 avec un numéro (17/12/2026) : **6 portables, 5 numéros partagés, 2 indicatifs d'une autre région** (dont le centre de santé Vauban, à Nice, joint par un 04 42 des Bouches-du-Rhône) ; aucun désaccord avec Ameli. Aucun contrôle automatique ne dit si le numéro répond.
5. **Numéro RPPS dans « Complet » en version client** (décision D7 de l'auteur, 17/12/2026, pour tester le format) : « Complet » a désormais les mêmes colonnes dans les deux versions, numéro RPPS et colonne d'opposition compris ; le profil Terrain n'a jamais le numéro RPPS, et la version client retire toujours les personnes opposées. Comme la levée du 15/12/2026 (v4.15, point 7), cela **contredit** la décision D6 de la v4.13 : **non résolu**, à trancher avec l'avocat **avant tout envoi à un labo** (section 3.14).

Le reste de la v4.15 est conservé.

### Ce qui change par rapport à la v4.14

1. **Un jeu de référence vérifié à la main** (`data/eval/reference-mouvements.xlsx`, rempli par l'auteur seul) et un classement de départ figé le 14/12/2026 mesurent chaque changement. Sur 15 paires tranchées : **4 justes et 5 erreurs affirmées au départ, 9 justes et aucune erreur affirmée** après les étapes C2 à C5. Les règles d'adresse ont été réglées sur une partie de ces paires : ce n'est **pas une mesure indépendante** ; il faut des verdicts sur d'autres paires (départs, reprises).
2. **Comparaison des adresses** (numéro, indice, type de voie, nom de voie) : un numéro ou un indice ajouté est une correction d'écriture, pas un déménagement ; même rue et autre numéro, autre code postal ou autre type de voie restent « à vérifier ». Déménagements en France (mêmes extractions) : **80 → 65**. Un titulaire déjà salarié ailleurs « ferme son cabinet ; reste salarié », il ne « devient » plus salarié.
3. **Annuaire santé Ameli : pas une source indépendante.** Le descriptif de la CNAM dit que son système est « alimenté par des informations en provenance du répertoire RPPS » ; Ameli a pourtant souvent une adresse **avant** le RPPS public (176 des 568 adresses apparues au RPPS du 19/11 au 14/12/2026). Il ne « confirme » donc jamais : il abaisse une priorité (changement peut-être ancien) ou met « à vérifier » (départ encore listé, ancienne adresse seule). Relecture de 15 arrivées masquées : 6 réelles, 2 déjà là, aucune adresse fausse sur 8 cas tranchés ; **50 arrivées** qu'Ameli montre à la même adresse sortent du masquage, toujours « à vérifier », 110 restent masquées.
4. **Téléphones complétés dans l'export** : les numéros de la correction gratuite (surtout Ameli) pour les cabinets sans téléphone au RPPS, avec une colonne `telephone_source`. Lignes de « À faire » joignables : **33 → 106 sur 235** (14 % → 45 %) ; reprises 83 %, arrivées affichées 72 %, déménagements 32 %, deuxièmes sites 0 %.
5. **Base adresse nationale, réduite** : seules des adresses sont envoyées au service de géocodage de l'IGN. Même point adresse pour les deux adresses d'un déménagement → correction (1 cas en France) ; commune retrouvée pour 12 des 14 lignes qui n'en avaient pas ; distance entre les deux adresses donnée comme information, jamais comme critère.
6. **Fiabilité plus prudente** : parmi les changements (hors arrivées), « à vérifier » passe de **23 à 48**, « sûr » de 50 à 43. Il reste 98 lignes « à vérifier » sur 235 dans « À faire » (50 arrivées, 23 adresses douteuses, 20 avis Ameli, 5 départs sans lieu connu). **LLM non retenu** : moins de 20 déménagements douteux par mois (16 lignes du 01 au 14/12/2026 ; **hypothèse** de seuil du plan).
7. **Décisions de l'auteur du 15/12/2026, pour tester le format en attendant l'avocat** : l'avis d'Ameli et ses téléphones vont aussi dans la version client ; **toutes les colonnes peuvent être choisies dans les deux versions**, numéro RPPS compris (jamais par défaut en version client). Cela **contredit** la décision D6 de la v4.13 (« numéro RPPS non livré avant avis ») et la réserve de la v4.5 sur la revente des téléphones Ameli : **non résolu**, à trancher avec l'avocat **avant tout envoi à un labo** (section 3.14). Les personnes opposées restent retirées de la version client.

8. **Sirene comme confirmation (décision de l'auteur, 15/12/2026, option A).** Le répertoire Sirene de l'Insee ne copie pas le RPPS : c'est la première source indépendante. Un établissement créé dans l'année avant le registre, à la même adresse, confirme une installation, une reprise, un deuxième site ou un déménagement ; un établissement fermé confirme un départ ; un mouvement « probable » ainsi confirmé passe en **« sûr »**, qui veut désormais dire « lu dans le registre, ou confirmé par Sirene » (cela **remplace** la définition de la v4.14). Un départ dont l'établissement est encore actif passe en « à vérifier ». Seul le SIRET est envoyé à l'API Recherche d'entreprises. France, 235 lignes de « À faire » : 126 ont un SIRET ; « sûr » **44 → 72**, « probable » 93 → 64 ; 9 départs encore actifs dans Sirene, 3 fermés ; verdicts de l'auteur inchangés. Les dates de création de Sirene précèdent souvent le RPPS de plusieurs mois (**hypothèse** à mesurer sur plus de cas). **Précision du 16/12/2026 (décision de l'auteur, après vérification de 33 départs et reprises)** : un départ lu dans le registre seul n'est plus « sûr » mais au plus « probable » (un départ « sûr » vérifié était faux : cabinet toujours ouvert) ; il ne devient « sûr » que si Sirene montre l'établissement fermé. Mesure sur 29 cas jugés : 20 justes, 1 erreur affirmée ; « sûr » 72 → 67 sur 235 lignes de « À faire ». **Même jour (décision de l'auteur)** : un déménagement douteux (même rue, autre numéro ; autre type de voie) dont l'établissement Sirene est à la nouvelle adresse depuis plus de 2 ans devient une correction d'adresse, retirée de « À faire » ; créé moins de 18 mois avant le registre, il redevient un déménagement « probable » (seuils : **hypothèses** tirées de 4 groupes vérifiés). « À faire » 235 → 226 lignes ; 22 cas justes sur 29, mesure circulaire car la règle vient de ces verdicts.
9. **Première mesure indépendante (16/12/2026).** Les mesures précédentes étaient flatteuses : les règles avaient été réglées sur les verdicts qui servaient à les juger. Un troisième jeu de 23 cas jamais vus (12 déménagements, 4 installations, 4 nouveaux praticiens, 3 deuxièmes sites ; ordre tiré au hasard, sans hypothèse de l'outil), vérifié par l'auteur, donne **13 justes sur 21 tranchés (62 %) et 8 erreurs affirmées**. Selon la fiabilité affichée : « sûr » confirmé par Sirene **6 sur 7**, « sûr » lu dans le registre seul 3 sur 5, « probable » **4 sur 9**. Erreurs : 3 déménagements qui n'en sont pas (2 corrections d'adresse, 1 mouvement à l'envers), 2 installations qui sont des deuxièmes sites (le praticien garde son ancien cabinet, le registre ne le montre pas), 1 installation qui est un nouveau praticien rejoignant un cabinet, 1 « nouveau praticien » déjà titulaire, 1 deuxième site qui est une correction. Les trois jeux réunis : 35 justes sur 50, 9 erreurs affirmées (classement de départ : 28 et 15). Cela **contredit** l'« aucune erreur affirmée » du point 1, qui ne valait que pour les paires ayant servi à régler les règles. Conséquence pour un labo : seul le « sûr » confirmé par Sirene est fiable ; un « probable » est faux environ une fois sur deux (échantillon de 21 cas : taux **indicatifs**). Aucun départ neuf n'existait : la règle des départs « probable » reste à juger. **Même jour (décision de l'auteur)** : un déménagement ou une installation dont le praticien figure, dans le dernier fichier Ameli, à la nouvelle adresse **et** à une autre passe en « à vérifier » (« peut-être un deuxième site ou une correction d'adresse ») : aucun des 20 vrais déménagements vérifiés n'a ce signal, les 2 cas qui l'ont n'étaient pas des déménagements (**hypothèse** sur 2 cas). 7 lignes touchées ; erreurs affirmées 9 → 7 sur les trois jeux. Ameli ne fait toujours que baisser la fiabilité.

Le reste de la v4.14 est conservé.

### Ce qui change par rapport à la v4.13

1. **Un mouvement = un praticien, un déplacement, une ligne.** Les événements du RPPS qui décrivent le même déplacement sont réunis (même praticien, à 3 extractions près : **hypothèse**). Les départs sont classés selon la destination : déménagement, hors zone, exerce ailleurs, salarié, n'exerce plus, lieu inconnu. Sur 22 extractions (19/11 → 13/12/2026) : **430** mouvements utiles en France.
2. **Zone du labo** : une commune et un rayon à vol d'oiseau ; une ligne est gardée si l'ancienne **ou** la nouvelle adresse est dans la zone.
3. **Fiabilité à trois valeurs** : sûr (lu tel quel dans le RPPS, pas vérifié sur place), probable, à vérifier. Remplace « certaine / déduite » (v4.13), y compris dans le fichier client.
4. **Adresses réécrites** : « 118 B » → « 118 BIS » n'est plus un déménagement. « Nouveau lieu » passe de **94 à 70** événements en France ; la règle vaut aussi pour le fichier client et la page Recrutement.
5. **Export pour un labo** : feuilles « À faire » (une action par ligne, colonnes de suivi à remplir), « Détail », « Guide », « Lisez-moi ». **Décisions de l'auteur (14/12/2026)** : toute la période envoyée par défaut pendant le test ; une version interne complète et une version client aux colonnes au choix ; les départs en tête ; une ligne par titulaire. Le numéro RPPS reste hors de la version client (décision D6, v4.13).
6. **Volume** : autour d'Argentan (40 km), 5 mouvements en 25 jours, tous liés au même regroupement de cabinets. Cela va dans le sens de la mesure de la v4.13 (moins d'une installation par mois pour la moitié des labos) : un fichier plus lisible ne change pas ce nombre. À montrer à de vrais labos avant d'aller plus loin. Condition d'arrêt : toujours **non tranchée**.

Le reste de la v4.13 est conservé.

### Ce qui change par rapport à la v4.12

1. **Catégories pour un labo (construit le 01/12/2026, consigné ici).** L'historique détecte des changements techniques du RPPS (apparition, succession, rattachement…), dont plus de la moitié n'ont aucune réalité sur le terrain. Ils sont regroupés en 6 catégories qui répondent à la question du labo « ce dentiste choisit-il ou revoit-il ses fournisseurs ? » : **Installation**, **Reprise d'un cabinet** (collaborateur ou salarié devenu titulaire à la même adresse), **Nouveau lieu** (déménagement ou nouveau site), **Équipe qui s'agrandit** (praticien inconnu du RPPS auparavant), **Départ d'un dentiste**, **Contact mis à jour** ; plus « Administratif » (masqué) et, dans le fichier client, « Établi ». Le fichier client commence par les colonnes `evenement`, `priorite`, `que_faire` et une feuille « Guide » (définitions, exemples inventés). Les priorités sont une **hypothèse** de jugement. Un site dont l'adresse désigne une clinique ou un hôpital est signalé « en établissement » (souvent des vacations).
2. **Proposition de classification** (document de l'auteur, version 3, décembre 2026 : `plans/Proposition Classification des structures de chirurgiens-dentistes pour la prospection.md`) et plan d'intégration (`plans/plan-classification-prospection.md`, étapes K0 à K6). Elle ne remplace pas la méthode ; elle la précise. **Décisions de l'auteur (03/12/2026)** :
   1. Le fichier livré reste le **périmètre complet** (section 3.3) ; une feuille **« Changements »** (une ligne par événement des catégories 1 à 4) s'y ajoute, et « seulement les changements » devient une option du segment, pas le défaut. La proposition limitait le fichier aux catégories 1 à 4.
   2. **Priorités par sous-type** sur l'échelle de la proposition (forte, moyenne, faible) : nouveau cabinet à une adresse sans dentiste = forte ; reprise, passage au statut de titulaire, deuxième site = moyenne ; déménagement, arrivée dans une équipe = faible. Remplace l'échelle du 01/12/2026 (reprise et installation au même rang). Toujours une **hypothèse**.
   3. « Contact mis à jour » **sort du fichier client** (le nouveau numéro est déjà dans `telephone`) ; il reste sur la page Historique.
   4. Un praticien qui rejoint une structure déjà occupée est en « Équipe », pas en « Installation » ; construit seulement après la vérification à la main des arrivées (point 4 ci-dessous).
   5. Un départ reste **« à confirmer »** tant qu'une seconde source ne le corrobore pas : annuaire santé Ameli (absence au fichier suivant), « devenir » RPPS, établissement fermé ou lien de succession Sirene. BODACC reste un signal interne, jamais livré.
   6. Le **nom** du praticien concerné par un événement est livré ; son **numéro RPPS** ne l'est pas avant l'avis de l'avocat (section 3.14).
3. **Ce que la proposition ajoute au calcul** (à construire) : sous-types (reprise / passage au statut de titulaire ; deuxième site / déménagement ; avec / sans successeur), **identifiant d'événement** qui réunit un départ et une arrivée à la même adresse (un repreneur extérieur est aujourd'hui compté « Installation » + « Départ »), adresse déjà occupée ou non, **fiabilité** (certaine : lue dans le RPPS ; déduite : rapprochement par l'adresse ou par le temps), ancien cabinet et son téléphone, **date de fin de validité** par sous-type (**hypothèse**). Le rôle du praticien (titulaire, associé, collaborateur) est bien lu dans le RPPS (`Code rôle`) : la distinction reprise / équipe est lue quand le praticien reste dans la même structure, déduite sinon.
4. **Mesures du 03/12/2026** (`plans/mesure-classification.md` ; historique de 11 extractions, 19/11 → 02/12/2026, soit 13 jours ; ordres de grandeur seulement) :
   1. **Autour d'un labo** (1 789 labos certains IDCC 0993, hors groupes et opposition ; événement placé au centroïde de sa commune ; ramené à 30 jours) : dans un rayon de **40 km**, **61,7 %** des labos n'ont eu aucune installation, **73,2 %** aucune reprise ; médiane **0** installation par mois, 3e quartile ≈ 2. À 50 km : 55,4 % sans installation. En France : 17 installations, 12 reprises, 53 nouveaux lieux, 10 « équipe », 16 départs en 13 jours.
   2. **Condition d'arrêt (section 0)** : 29 installations et reprises en 13 jours font environ 67 par mois, soit **moins d'un par département et par mois en moyenne**, sous le seuil d'arrêt « < 1 nouvel installé indépendant par mois et par département hors métropoles ». L'archive a moins d'un mois et les reprises par un confrère extérieur ne sont pas encore comptées (étape K2) : **non tranché**, à refaire après le 19/12/2026 (un mois d'archive).
   3. **Arrivées d'un praticien dans une structure déjà présente** : 456 en 13 jours (contre 10 « équipe »). À l'extraction précédente, 47,8 % étaient inscrits en libéral **sans structure** (rattachement par l'ANS probable), 33,1 % dans une structure **à une autre adresse** (dont 71 sur 151 arrivent dans un centre de santé), 12,3 % absents du RPPS, 5,0 % à la même adresse ; 138 gardent leur structure précédente (second lieu). Un échantillon de 30 est à vérifier à la main avant de construire la catégorie « Équipe » élargie. Vérification d'un échantillon de 30 (04/12/2026, partielle) : l'annuaire santé Ameli archivé (09/11 et 30/11) en tranche 14 (6 vraies arrivées, 3 réorganisations ANS, 5 salariés de centre) ; les 16 autres, surtout des collaborateurs, ne se vérifient pas par des sources publiques. Une « Équipe » élargie serait donc livrée « à confirmer » ; à recalculer sur les fichiers Ameli suivants.
   4. **Reconnaissance d'adresse** : 60 successions avec adresses ; la règle actuelle (même code postal, même numéro) en juge 38 à la même adresse et 15 différentes au même code postal. Vérification à la main du 03/12/2026 (45 paires, **provisoire** : source unique, des résumés IA de Google, à recouper sur la Base Adresse Nationale ou l'annuaire santé Ameli) : 0 faux positif sur 30 paires jugées même adresse ; 2 ou 3 faux négatifs sur 15 jugées différentes (un cabinet scindé au numéro voisin, un lieu-dit réécrit en rue). La règle ne change pas avant l'étape K2.
   5. **Annuaire santé Ameli d'un fichier à l'autre** (09/11 → 30/11/2026, dentistes) : 446 entrées nouvelles et 329 disparues (clé nom, prénom, code postal, voie) ; 15 à 20 % sont le même praticien au même code postal avec une autre voie ; 10 à 13 % se rapprochent d'un praticien entré ou sorti d'une structure dans l'historique RPPS. Les périodes ne se recouvrent qu'en partie : indice, pas mesure.
5. **Autres jeux de données repérés** (03/12/2026 ; détail dans le plan, section 7) : **FINESS**, déjà archivé, connaît les **maisons de santé** (catégorie 603 : **3 107** établissements dans l'extraction du 12/05/2026) et la date d'ouverture des centres ; l'**annuaire santé Ameli** donne la nature d'exercice (libéral intégral, activité salariée, temps partiel hospitalier : 214 dentistes) ; **Sirene** publie chaque mois les **liens de succession** entre établissements (SIRET prédécesseur, successeur, date ; liens déclarés seulement) et les fermetures, pour confirmer une reprise ou un départ des structures qui ont un SIRET ; l'**API FHIR Annuaire Santé** pourrait dater les changements (non vérifié, clé requise). Écartés pour l'instant : zonage ARS des dentistes (aucun jeu national ouvert trouvé, arrêtés régionaux), RNE de l'INPI (recoupe BODACC, contient les dirigeants : pas avant l'avocat), démographie agrégée CNAM et DREES (contexte seulement).
6. **Hypothèses** : priorités et durées de validité par sous-type ; « le laboratoire habituel du cabinet est souvent conservé » et « un déménagement change rarement les habitudes » (proposition) n'ont pas de source.
7. **Sous-types construits (04/12/2026, étape K1)** : la priorité d'un événement est celle de son sous-type (reprise et passage au statut de titulaire = moyenne, deuxième site = moyenne, déménagement = faible, nouveau praticien = faible, installation = forte) ; le sous-type se lit sur le statut actuel de la structure d'origine du titulaire (retirée du RPPS : reprise, déménagement). **Hypothèse** : le RPPS ne dit pas si le précédent titulaire part. « Contact mis à jour » est sorti du fichier client. Sur l'historique du 19/11 au 03/12/2026 : installation 18, reprise 4, passage au statut de titulaire 9, deuxième site 10, déménagement 48, nouveau praticien 10.
8. **Adresse déjà occupée et événements liés (04/12/2026, étape K2)** : une installation à une adresse où d'autres structures étaient inscrites à l'extraction précédente est « adresse déjà occupée » (priorité moyenne ; « aucun dentiste » ne vaut que pour notre archive, qui commence le 19/11/2026) ; une arrivée et un départ à la même adresse au même moment forment **un seul événement** (`id_evenement`) : l'arrivée devient une reprise (y compris par un confrère venu d'ailleurs), le départ « avec successeur ». Chaque événement dit sa **fiabilité** : certaine (lue dans le RPPS sur une structure) ou déduite (rapprochement par l'adresse ou le temps). Sur l'historique du 19/11 au 03/12/2026 : 9 nouvelles adresses, 9 adresses déjà occupées, 4 reprises, dont 2 liées à un départ à la même adresse (toutes deux par un ancien collaborateur : aucun repreneur venu d'ailleurs sur ces 13 jours), 2 départs avec successeur sur 22. **Pas fait** : corroboration par les liens de succession Sirene (fichier à archiver d'abord).
9. **Arrivées dans une équipe (04/12/2026, étape K3, filtre prudent)** : un praticien qui rejoint un cabinet existant devient un événement « Arrivée dans une équipe (à confirmer) », masqué par défaut et **hors fichier client** tant que le filtre n'est pas validé (décision D4 : construit sans attendre la vérification complète des arrivées, à la demande de l'auteur). Le filtre écarte les praticiens inscrits sans structure la veille, ceux venus d'un autre cabinet à la même adresse et les salariés de centre de santé : **hypothèse** non mesurée, à recalibrer avec les fichiers Ameli d'après le 19/12/2026. Du 19/11 au 03/12/2026 : 480 arrivées, 107 retenues.
10. **Fichier client détaillé (04/12/2026, étape K4)** : chaque structure porte, après `que_faire`, le **sous-type** de son événement retenu, l'**identifiant d'événement**, le **nom du praticien concerné** (jamais son numéro RPPS, décision D6), l'**ancien cabinet** et son téléphone (celui livré s'il est encore au périmètre, sinon celui du RPPS à sa dernière présence), le **contexte d'exercice** (seul ou nombre de praticiens ; adresse déjà occupée), la **fiabilité** et la **date de fin de validité**. Durées de validité par sous-type (**hypothèse**) : 180 jours pour une installation, une reprise ou un passage au statut de titulaire, 120 pour un deuxième site ou un nouveau praticien, 90 pour un déménagement ; au-delà, la structure redevient « Établi ». Une feuille **« Changements »** donne une ligne par événement valide de la zone (priorité puis date, contacts de la structure). La spécification de segment passe en **v2** (filtres `evenements`, `sous_types`, `seulement_changements` ; une spécification v1 reste lisible). L'extrait gratuit montre d'abord les événements de priorité forte et moyenne ; la page Recrutement compte une reprise liée à un départ comme un seul événement. Le prix reste calculé sur les sites distincts livrés.

Le reste de la v4.12 est conservé.

### Ce qui change par rapport à la v4.11

1. **Décision de l'auteur (29/11/2026).** Construire, dans l'application locale, une page « Recrutement » qui sert à choisir les laboratoires à contacter pendant le test de la demande (entretiens, validation de l'outil) et les ajoute aux prospects. Brief : `plans/brief-recrutement-labos.md`. Elle **alimente** la liste des prospects ; elle ne change ni l'offre, ni les prix, ni la condition de GO (≥ 3 préventes sur 30 conversations). Aucun message n'est envoyé par l'outil.
2. **Source et sélection** ([API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/), Licence Ouverte 2.0). Union par SIREN de la convention collective **IDCC 0993** ([prothésistes dentaires et personnels des laboratoires de prothèse dentaire](https://www.legifrance.gouv.fr/affichIDCC.do?idConvention=KALICONT000005635414)) : labo **certain** ; et du code d'activité **32.50A**, qui couvre aussi l'orthopédie et la podologie : labo **probable** si le nom est dentaire, sinon **à revoir** à la main. La v4.3 n'utilisait que le code 32.50A et le nom. L'IDCC n'existe que pour les entreprises qui emploient du personnel : les labos tenus par une personne seule n'y sont pas (part non mesurée, section 7). Les groupes industriels (orthopédie, plusieurs dizaines d'établissements) sont écartés par défaut.
3. **Mesuré en Côte-d'Or le 29/11/2026** (entreprises actives avec au moins un établissement actif dans le département) : **55** entreprises, dont **17** labos certains (IDCC 0993), **6** probables par le nom, **28** à revoir, **4** groupes. Parmi les 17 labos certains : **6** de 3 à 9 salariés (tranche Insee 2024), **5** opposés à la diffusion commerciale (aucun des 6), **3** créés depuis 2022. 11 autres entreprises ressortaient du filtre départemental par un établissement **fermé** du département ; elles ne sont pas gardées.
4. **Constats sur l'API** (29/11/2026) : le filtre par code NAF 2025 (32.50Y) est **refusé** (seule la NAF rév. 2 est acceptée) ; interrogée par département, l'API ne renvoie que les établissements de ce département (les autres établissements d'un labo sont retrouvés par une requête sur son nom) ; il n'existe pas de filtre sur la date de création.
5. **Règles de conformité** : entreprises opposées à la diffusion commerciale exclues de la liste et jamais ajoutées aux prospects (seul leur nombre est affiché) ; **aucun nom de dirigeant** stocké ni affiché (la personne à contacter reste trouvée à la main) ; le filtre « gérant proche de la retraite » (date de naissance des dirigeants) n'est **pas construit** et ne le sera qu'après avis de l'avocat ; source et date Sirene affichées. La raison sociale d'un entrepreneur individuel est son nom : elle est affichée comme nom d'entreprise. Question n° 23 pour l'avocat complétée (section 3.14).
6. **Hypothèses** : le score de priorité des labos (3 à 9 salariés, société, indépendant, récent, cabinets nouveaux à proximité, signaux saisis à la main) et ses poids sont à ajuster après les 10 premiers entretiens ; le seuil de 5 établissements pour un groupe aussi.

Le reste de la v4.11 est conservé.

### Ce qui change par rapport à la v4.10

1. **Constat (26/11/2026).** L'auteur a cherché à l'Insee (Annuaire des entreprises) les 45 « nouveau cabinet » de l'historique (extractions du 19 au 25/11/2026) pour mesurer le délai entre l'inscription et l'apparition dans l'archive. Les dates vont du 10/11/2026 (SELARL PLACE ANATOLE FRANCE, 69600) à 1990 (Cabinet du Dr VENDEVILLE, 59300) ; 10 structures sont introuvables.
2. **Ce que mesure la date Insee.** C'est la création de l'unité légale (SIREN). Pour une société d'exercice, c'est bien sa création : le RPPS enregistre une société nouvelle **2 semaines à 5 mois** après l'Insee (PLACE ANATOLE FRANCE 10/11 → 24/11 ; LES ARCADES DENTAIRES 09/11 → 24/11 ; SELARL DOCTEUR VICTOR RIGHEZZA 16/09 → 20/11 ; SELARL DRS ZEHLER ET PETIOT 26/06 → 20/11/2026 ; 7 cas, pas une mesure). Pour un cabinet en nom propre (« Cabinet du Dr … »), le RPPS ne donne pas de SIRET ; le SIREN retrouvé est celui du praticien, créé à sa première installation. Pour VENDEVILLE, le cabinet est celui d'une collaboratrice devenue titulaire le 22/11/2026 à la même adresse : le SIREN de 1990 n'est probablement pas le sien (non vérifié).
3. **Ce qu'étaient les 45, lu dans les extractions archivées** (toutes les lignes RPPS des praticiens à l'extraction précédente) : aucun praticien n'était absent du RPPS. **29** avaient un décideur inscrit en libéral **sans structure** la veille, ligne qui disparaît : rattachement d'une activité existante, l'inverse du détachement de la v4.10 (ex. SELAS DRS COMPAGNONE ET DURET, société créée en 2009). **3** avaient un décideur déjà décideur d'une autre structure **à la même adresse** : changement administratif (SELARL DU DOCTEUR MIKE MARANGONE, LES ARCADES DENTAIRES, SELAS CABINET SANTE DENTAIRE VERNEUIL). **13** sont des cabinets nouveaux : 9 collaborateurs ou salariés devenus décideurs (dont 2 venus d'un centre de santé, SENEL et GESTIN), 3 nouveaux sites de praticiens déjà décideurs ailleurs, 1 première structure libérale. De même, sur 82 « nouveaux praticiens », 76 étaient déjà au RPPS la veille avec une ligne sans structure : la règle ne regardait que les structures du périmètre.
4. **Nouvelle définition** (décision de l'auteur, 26/11/2026 ; section 3.6, garde-fou 2) : un **« nouveau cabinet »** est une structure jamais vue où un praticien devient **décideur libéral à une adresse où il ne l'était pas** (première installation, collaborateur ou salarié devenu titulaire, nouveau site). Ordre de classement : « rattachée » si un décideur était libéral sans structure la veille, sinon « changement administratif » s'il était décideur à la même adresse, sinon nouveau cabinet. Un **« nouveau praticien »** n'apparaît dans aucune ligne du RPPS auparavant. Dans les fichiers livrés, `statut` = nouveau seulement pour un cabinet nouveau : une structure rattachée ou changée administrativement est « existant », avec la date d'apparition « stock » (rattachée) ou celle de la structure d'origine ; une structure déjà présente où arrive un décideur reste « existant ». Résultat : **13** « nouveau cabinet » (au lieu de 45), 29 « rattachée », 3 « changement administratif », **5** « nouveau praticien » (au lieu de 84) ; sur l'extraction du 24/11/2026, 4 structures « nouveau » au lieu de 20.
5. **Conséquences pour l'offre.** Les nouveaux installés sont beaucoup moins nombreux que les structures nouvelles du RPPS : 13 cabinets nouveaux en France en 6 jours. Extrapolé (**hypothèse**, une semaine seulement), cela ferait environ 65 par mois, soit **moins d'un par département et par mois** en moyenne, sous la condition d'arrêt de la section 0. À mesurer sur au moins un mois avec la nouvelle définition avant de conclure (section 6). Le RPPS arrive après l'Insee pour les sociétés : un concurrent qui suit les créations Sirene (NAF 86.23Z) verrait les sociétés nouvelles plus tôt (**hypothèse**, section 7).
6. **Non tranché.** Le classement par priorité laisse une zone grise : SELARL DOCTEUR VICTOR RIGHEZZA (société créée le 16/09/2026, praticien déjà décideur d'une autre société à Marseille 8e, nouvelle adresse dans le 13790) et SELARL DRS ZEHLER ET PETIOT (société créée le 26/06/2026) sont classées « rattachée » parce qu'un décideur était sans structure la veille ; ce pourraient être de vrais cabinets nouveaux. L'archive ne dit pas depuis quand un praticien est sans structure avant le 19/11/2026. À vérifier à la main ou par appel.

Le reste de la v4.10 est conservé.

### Ce qui change par rapport à la v4.9

1. **Faux « disparus » constatés (25/11/2026).** En relisant l'export des disparus, l'auteur a trouvé sur l'[annuaire santé Ameli](https://annuairesante.ameli.fr/) des cabinets signalés « disparus » : SELARL MAUD COTRET (1 place Paul Jamot, 51100 Reims) et SELARL DOCTEUR AMELIE REIBEL DOMERGUE (147 rue de la Pompe, 75116 Paris). Un troisième cas figurait à la fois dans les disparus et les nouveaux, sous une raison sociale différente : « Cabinet du Dr CHABBERT » puis « SELAS DR CHABBERT » (884 avenue du Chemin Neuf, 34190).
2. **Cause, lue dans les extractions RPPS archivées.** À partir du 20/11/2026, ces praticiens gardent leur ligne d'activité **libérale** (mode L, rôle « associé » ou « titulaire »), mais **sans structure** : identifiant, raison sociale, adresse et SIRET vides. Parfois la ligne est d'abord entièrement vide, mode d'exercice compris, puis redevient libérale sans structure (CABINET DU DR MANO, Rennes ; SELARL CABINET BENODENTAIRE). Le périmètre ne garde que les lignes avec une structure : la structure sortait du périmètre et devenait « disparue » après 3 extractions. Pour CHABBERT, la ligne est restée sans structure les 20, 22 et 24/11, puis a été rattachée le 25/11 à la nouvelle SELAS. C'était hors de la fenêtre de 3 extractions de la règle « succession » (v4.9), d'où une disparition suivie d'une apparition. Cet état n'est pas rare : environ **3 890 chirurgiens-dentistes libéraux** ont une ligne libérale sans structure dans chaque extraction du 19 au 25/11/2026, un nombre stable.
3. **Ampleur** (20 « disparu », extractions du 19 au 25/11/2026, France) : **14** structures dont un décideur est resté sans structure (faux disparus) ; **1** rattachée ensuite à une nouvelle structure à la même adresse (CHABBERT) ; **3** fermetures d'un site par un praticien qui garde un autre site ; **1** fin d'activité libérale (il ne reste qu'un poste hospitalier) ; **1** praticien absent du RPPS. Dans la copie Ameli du 09/11/2026 (antérieure au retrait), tous les praticiens des 14 étaient présents à la même adresse, sauf un. Aucune copie Ameli postérieure n'est archivée : leur présence actuelle n'est vérifiée à la main que pour COTRET et REIBEL DOMERGUE.
4. **Nouveau statut « détachée »** (section 3.6, garde-fou 2) : la structure n'est plus dans le RPPS, mais un de ses décideurs y a, à chaque extraction depuis, plus de lignes sans structure (libérales ou vides) qu'à la dernière présence de la structure. Elle n'est pas « disparue ». L'événement « détachée » est émis après 3 extractions, comme une disparition. Le statut vaut dès la première absence. Si le décideur est rattaché à une nouvelle structure, c'est une **succession, quelle que soit la durée du détachement**. Si sa ligne sans structure disparaît sans rattachement, la structure devient « disparue » à cette date. Résultat sur les mêmes extractions : **5 « disparu »** (au lieu de 20), 15 « détachée » (dont CHABBERT, rattachée ensuite), 24 successions (au lieu de 23), 45 « apparu » (au lieu de 46). Au 25/11/2026, **31 structures** ont le statut « détachée », dont 17 détachées depuis moins de 3 extractions.
5. **Fichiers livrés.** Décision de l'auteur (25/11/2026) : les structures détachées **restent livrées**, avec l'adresse et les valeurs RPPS de leur dernière présence, `statut` = « détachée » et une nouvelle colonne `derniere_presence_rpps` (section 3.4). `source_et_date` et la source des contacts RPPS portent la date de cette extraction, pas celle de l'extraction courante. Les sources plus récentes s'appliquent comme aux autres structures, par exemple le téléphone Ameli (rapprochement par nom, prénom, code postal et adresse). Une structure qui reprend une structure détachée (CHABBERT) est « existant » et garde la date `apparu_le` de l'ancienne.
6. **Non tranché.** Les ~3 890 praticiens libéraux sans structure qui n'ont jamais eu de structure dans l'archive ne sont dans aucun fichier : ce trou de couverture n'est pas mesuré, et Ameli pourrait donner leur adresse (section 7). Le sens exact de l'état « sans structure » côté ANS n'est pas documenté (**hypothèse** : structure en cours de mise à jour ou non déclarée).
7. **Devenir des praticiens d'un « disparu » (26/11/2026).** L'auteur a retrouvé sur l'annuaire santé Ameli deux des 5 disparus : CABINET DU DR BITTON (4 rue des Réservoirs, 94410) et CABINET DU DR TRUJILLO (2 rue Ferdinand Lesseps, 04000). Dans le RPPS, leur ligne libérale a été supprimée le 20/11/2026 sans ligne sans structure à la place : Maxime Bitton garde son autre cabinet libéral (24 avenue des Canadiens, Saint-Maurice), Tom Trujillo ne reste inscrit que comme salarié d'un centre de santé à Toulon. La copie Ameli du 09/11/2026, antérieure au changement, a les deux adresses ; on ne sait pas lequel des deux annuaires est à jour (Ameli en retard sur le RPPS ou erreur du RPPS : non vérifié, un appel trancherait). La règle ne change pas ; le détail de chaque « disparu » dit maintenant ce que deviennent ses décideurs à cette extraction, d'après toutes leurs lignes de chirurgien-dentiste : toujours libéral ailleurs (structure et adresse), désormais salarié seulement, ou plus aucune activité au RPPS (section 3.6, garde-fou 2).

Le reste de la v4.9 est conservé.

### Ce qui change par rapport à la v4.8

1. **Faux « disparus » constatés (25/11/2026).** Le CABINET DU DR MAGNAN (Chamonix, 74400) était signalé « disparu, dernière présence le 19/11/2026 » ; l'auteur a appelé le cabinet le 25/11/2026, qui a confirmé son adresse (225 rue du Docteur Paccard). Dans les extractions RPPS archivées, la structure du 19/11 (deux praticiens) est remplacée le 20/11 par **deux nouvelles structures, une par praticien**, à la même adresse réécrite. L'historique, qui ne suivait que l'identifiant de structure, comptait donc une disparition et deux apparitions.
2. **Ampleur** (extractions du 19, 20, 22 et 24/11/2026, France) : sur 26 « disparu », 11 avaient leurs praticiens à la même adresse sous un autre identifiant, 5 sous une nouvelle structure à une autre adresse (vrais déménagements) et 10 n'étaient retrouvés nulle part. Les « apparu » étaient gonflés du même effet. Ces changements d'identifiant touchaient aussi la date « apparu dans nos données » des fichiers livrés et le statut « nouveau » (section 3.4) : corrigé, voir le point 5.
3. **Nouvelle règle « succession »** (section 3.6, garde-fou 2) : une structure en reprend une autre absente depuis peu quand elles partagent un praticien décideur d'un côté ou de l'autre (n'importe quel praticien si l'ancienne n'a pas de décideur), et que la structure qui reprend est **nouvelle** dans les 3 extractions suivantes ou **existe déjà à la même adresse** (fusion). Un déménagement s'ajoute si le numéro de voie ou le code postal change. Résultat sur les mêmes extractions : **15 « disparu »** (au lieu de 26), **39 « apparu »** (au lieu de 55), 19 successions. Le critère « décideur » vise à ne pas prendre pour une reprise le départ d'un salarié vers une autre structure (**hypothèse** ; faux rattachements à surveiller).
4. **Conséquence pour l'offre** : un « disparu » n'est plus vendu comme une fermeture certaine ; c'est une structure absente de 3 extractions sans successeur trouvée dans le RPPS. Vérification par appel sur un échantillon à faire (**hypothèse** : la plupart des 15 restants sont de vraies cessations).
5. **Fichiers livrés (même jour).** La même règle s'applique au statut et à la date d'apparition (section 3.4). Une structure qui en reprend une autre est « existant » à la même adresse, « déménagé » ailleurs, jamais « nouveau ». Sa date `apparu_le` est celle de la structure reprise **à la même adresse**, de proche en proche ; une reprise à une autre adresse reste un site nouveau à cette adresse, avec sa propre date. Sur l'archive du 19 au 25/11/2026 (France) : **54** structures apparues depuis le début de l'archive au lieu de **66** ; les deux structures du cabinet Magnan sont « existant » et « stock ».

Le reste de la v4.8 est conservé.

### Ce qui change par rapport à la v4.7

1. **Cadence réelle des extractions RPPS (mesurée le 24/11/2026).** D'après l'[historique d'activité du jeu sur data.gouv.fr](https://www.data.gouv.fr/api/1/activity/?related_to=69025e6c73d1f9b79ca3c365), l'ANS a publié **66 jours sur 80** entre le 04/09 et le 22/11/2026 (≈ 82 %), et non tous les jours. Jours sans publication : 21/09 ; 07, 13, 16, 20, 21, 23, 24, 25/10 ; 10, 11, 12, 16, 21, 23/11. Écart le plus long : **3 jours** (23–25/10 et 10–12/11). Ces jours ne suivent pas le calendrier (des jours ouvrés manquent, des dimanches sont publiés). Heure de publication : le plus souvent entre 11 h 30 et 13 h 50 UTC, parfois le soir (13/11 vers 20 h, 17/11 vers 22 h 45, 02/11 vers 23 h 25 UTC). L'affirmation « mise à jour quotidienne » de l'ANS (v4) reste vraie pour l'Annuaire Santé en ligne, mais pas pour les extractions publiées.
2. **Pas de versions antérieures sur data.gouv.fr.** Chaque publication remplace la ressource ; l'adresse du fichier du 19/11/2026 renvoie une erreur 404 le 24/11/2026. Une publication que l'on n'a pas archivée est **perdue** : seule notre archive permet le différentiel (point déjà supposé en section 6, J1 ; il est maintenant vérifié).
3. **Conséquences.** Le traitement reste lancé plusieurs fois par jour et ne fait rien quand il n'y a pas de nouvelle publication. Le délai avant « disparu » compte des **extractions**, pas des jours : 3 extractions représentent 3 à 6 jours calendaires environ (section 3.6). La surveillance « fichier inchangé » n'alerte que lorsque la dernière extraction archivée a **5 jours ou plus**, soit plus de 3 jours sans publication (seuil **hypothèse**) ; elle est calculée à chaque lecture de l'état, pour qu'un worker arrêté soit vu. La promesse « jusqu'à 24 à 48 h après la publication de l'ANS » ne change pas, mais les dates d'apparition ont une précision de 1 à 4 jours selon les trous.
4. **Code** : quand l'archivage d'une source échoue, la tâche du worker garde désormais la fin du message d'erreur (avant, la cause était perdue ; échec constaté le 23/11/2026 à 02 h 12 UTC, cause inconnue, rattrapé au passage suivant). Le tableau de bord affiche les alertes de silence et d'échec d'archivage.
5. **Reprise automatique sur une machine locale (décision de l'auteur, 24/11/2026).** L'archivage reste sur la machine de l'auteur, qui peut être éteinte des heures ou des jours, ou s'arrêter au milieu d'un téléchargement. Au démarrage, le worker archive aussitôt la publication du moment et l'historique **continue à partir de la dernière extraction valide**, quel que soit l'écart : les événements sont calculés entre deux extractions acceptées consécutives et affichés « entre le X et le Y ». Ce qui est perdu pendant un arrêt : la date exacte et les événements brefs (un contact changé puis rétabli, un cabinet apparu puis disparu dans l'intervalle) ; aucun cabinet, praticien ni déménagement n'est perdu. Vérification toutes les **2 h** (téléchargement seulement si nouvelle publication), nouvel essai après 15, 30 puis 60 min en cas d'échec. Chaque fichier est **contrôlé contre la taille et la somme sha1 publiées par data.gouv.fr** ; un téléchargement partiel n'est repris que s'il vient de la même publication. La **couverture** (publications archivées sur publications réelles) est mesurée et affichée ; si elle reste basse, l'archivage passera sur une machine toujours allumée (seuil ≈ 90 %, **hypothèse**).

Le reste de la v4.7 est conservé.

### Ce qui change par rapport à la v4.6

1. **Mesure des cas Ameli écartés** (23/11/2026, données du 22/11) : en France, 945 structures sans téléphone avaient un numéro Ameli écarté par le rapprochement (« adresse discordante » ou « plusieurs numéros »). Répartition : un seul fixe parmi des mobiles 165 ; numéro partagé par plus de praticiens 99 ; autres numéros déjà livrés à un autre site 96 ; adresse RPPS vide 75 ; cabinet de groupe, une ligne par praticien 183 ; numéro d'un autre site du praticien 79 + 38 ; déménagement possible 201 ; autres 9.
2. **Deux règles automatiques en plus** (confiance A, règle indiquée dans la source) : plusieurs numéros à la bonne adresse dont **un seul fixe**, les autres mobiles → le fixe ; **adresse RPPS vide** → le numéro Ameli unique du praticien au même code postal, sauf s'il est à l'adresse d'une autre structure RPPS du même praticien. La règle de la v4.5 « plusieurs numéros différents = aucun » reste vraie pour les autres cas. Gain mesuré : **+296 structures** ; téléphone en sites distincts **66,5 % / 85,7 % / 88,4 %** (inchangé en 21, 23, 69) et **77,4 → 78,4 %** en France.
3. **Liste nationale à compléter** (`a-completer --national`) : 5 022 sites sans téléphone, par priorité. Les 531 lignes de priorité 1 portent une **proposition** pré-remplie par une règle (déménagement possible 192, cabinet de groupe 160, numéro majoritaire 89, seul numéro restant 81) ; elle n'entre dans `data/contacts-manuels.csv` (confiance B) qu'après confirmation à la main. Les numéros d'un autre site du praticien ne sont plus proposés. Un LLM a été envisagé et écarté : les cas faciles se règlent par des règles explicables, les cas difficiles demandent l'adresse actuelle du cabinet, donc le web et les sources exclues (**hypothèse** de jugement, non mesurée).
4. **Correction** : un numéro de voie écrit avec un zéro initial (« 08 RUE ») ne correspondait pas au même numéro sans zéro (11 structures ; rapprochements Ameli et SIRET).

Le reste de la v4.6 est conservé.

### Ce qui change par rapport à la v4.5

1. **ROR vérifié, écarté.** Les données publiques du Répertoire national de l'offre et des ressources en santé ([data.gouv.fr, ANS](https://www.data.gouv.fr/datasets/6177b42dcc97a215ddd09ca5), Licence Ouverte 2.0, XML par région) ne contiennent presque pas de centres dentaires (3 sur 145 en Provence-Alpes-Côte d'Azur, 0 en Bourgogne-Franche-Comté) et aucun cabinet libéral (mesuré le 23/11/2026). L'annuaire de l'accessibilité des cabinets (Santé.fr) est aussi écarté : 533 chirurgiens-dentistes seulement.
2. **FINESS lu dans le flux quotidien de l'ANS** (« [FINESS – Structures](https://www.data.gouv.fr/datasets/69fb10fd3d405934d1077e01) », JSON, Licence Ouverte 2.0, quotidien ; une copie archivée par semaine). Il remplace l'extraction géolocalisée du 04/05/2026 pour les centres de santé. Gain mesuré : **1 téléphone de centre** en France ; la couverture en sites distincts ne change pas.
3. **Standard de l'organisme gestionnaire, colonne séparée.** Le même flux donne l'entité juridique qui gère chaque centre et son téléphone. Livré dans `gestionnaire` et `telephone_gestionnaire` pour 1 101 centres (France), dont 67 des 310 centres encore sans téléphone. Ce n'est **pas** la ligne du centre : ce standard ne remplit jamais `telephone` et n'est pas compté dans la couverture. Exemple : le centre de Sombernon (21) n'a de numéro dans aucune source officielle ; son gestionnaire, VYV3 Bourgogne, a un standard à Dijon.
4. **Vérification manuelle sourcée** (`data/contacts-manuels.csv`, confiance B, priorité la plus basse). Chaque ligne est un fait vérifié par une personne, avec son motif (site de l'organisme gestionnaire, fichier transmis par le gestionnaire avec autorisation écrite, retour ou appel d'un client), sa source et sa date. Google, Pages Jaunes, Doctolib, l'annuaire de l'Ordre, Facebook et LinkedIn sont refusés comme sources. Une valeur officielle passe toujours avant ; un numéro signalé faux peut être retiré ; une vérification expire après 6 mois (**hypothèse**). C'est aussi le support des **retours des clients** prévus en section 3.4. La commande `a-completer` liste les sites encore sans téléphone, centres regroupés par gestionnaire.
5. **Points juridiques ajoutés** (section 3.14) : lecture des sites des organismes gestionnaires (personnes morales) ; fichiers transmis par les gestionnaires avec autorisation écrite. **À faire valider par un avocat.** Les cabinets libéraux sans numéro publié ne sont pas recherchés ailleurs (risque signalé en section 3.14, sanction KASPR).

Le reste de la v4.5 est conservé.

### Ce qui change par rapport à la v4.4

1. **Nouvelle source de téléphones : l'annuaire santé Ameli** ([data.gouv.fr, CNAM](https://www.data.gouv.fr/datasets/68e51e04c4258097a201a3cc)). Jeu de données ouvert, Licence Ouverte 2.0, publication hebdomadaire, publié en application de l'article L1461-2 du code de la santé publique ; il « contient des informations à caractère personnel relatives aux professionnels de santé » et sa réutilisation « est soumise au respect de la réglementation relative à la protection de la vie privée » (page du jeu de données). Fichier des professionnels : 45 454 lignes « Dentistes » en France, dont 31 243 avec un téléphone (69 %) et environ 1 000 mobiles (06/07) ; fichier séparé des centres de santé, avec numéro FINESS (mesuré le 23/11/2026, publication du 09/11/2026). La v4.1 classait le téléphone parmi les champs que seules des sources payantes ou la lecture des sites pouvaient compléter : ce n'est plus le cas.
2. **Pas de numéro RPPS dans le fichier Ameli.** Le rapprochement se fait par nom, premier prénom et code postal, puis l'adresse doit concorder avec celle du RPPS (même numéro de voie, nom de voie proche : règle déjà utilisée pour le SIRET, seuil **hypothèse**). Une structure qui reçoit plusieurs numéros différents n'en reçoit aucun. Priorité la plus basse : la valeur RPPS, la propagation et FINESS passent avant. Confiance A (source officielle).
3. **Mesures du 23/11/2026, en sites distincts** (`plans/phaseA-mesures.md`) : téléphone **13,4 → 66,5 %** (21), **17,9 → 85,7 %** (23), **42,3 → 88,4 %** (69), **19,8 → 77,4 %** (France). Justesse : sur 3 016 structures qui ont déjà un téléphone RPPS et un rapprochement Ameli accepté, le numéro est le même dans **88,4 %** des cas ; les écarts relevés sont surtout une autre ligne du même cabinet ou un mobile au lieu du fixe. Aucun appel de vérification n'a été fait.
4. **Effet sur le recadrage, non tranché.** La v4.2 déclenchait un recadrage en Côte-d'Or et en Creuse (téléphone < 40 % des sites). Avec Ameli, les 3 départements mesurés dépassent le seuil. La levée du recadrage et le prix restent **à décider par l'auteur**, et dépendent de l'avis de l'avocat sur la réutilisation d'Ameli (section 3.14). En attendant, le taux de téléphone n'est toujours pas annoncé aux prospects.
5. **Point juridique ajouté** (section 3.14, section 7) : revente à des tiers, pour la prospection, de numéros issus de l'annuaire Ameli (dont des mobiles de praticiens en nom propre) ; mention de la source ; information de l'article 14. **À faire valider par un avocat.**

Le reste de la v4.4 est conservé.

### Ce qui change par rapport à la v4.3

1. **Construction avant le GO, en local (décision de l'auteur, 22/11/2026).** Les v4.1 à v4.3 réservaient le noyau backend (phase B) à l'après-GO et l'interface (phase C) à l'après-ventes. La v4.4 décide de construire les deux **maintenant**, en local seulement (`plans/plan-v5-local.md`) : API FastAPI, base métier, différentiel quotidien complet, et une interface **Nuxt 4 + Nuxt UI 4** (tableau de bord, configurateur de commande avec aperçu et prix, commandes, prospects, conversations, relances, devis, oppositions, mesures). Motif : voir le parcours entier et piloter le test de demande depuis une seule interface.
2. **Ce qui ne change pas.** Le **GO reste fondé sur les préventes réelles** (≥ 3 sur 30). Les conversations commencent en parallèle de la construction. Rien n'est exposé aux clients avant le GO et l'avis de l'avocat : pas de mise en ligne, Stripe en mode test seulement, pas de comptes clients. Le formulaire Tally n'est plus nécessaire pour le test : les commandes sont saisies dans l'interface locale à partir de l'échange avec le client.
3. **Risque assumé, non résolu :** du temps de construction (estimé à 3 à 5 semaines, **hypothèse**) est engagé avant de savoir si quelqu'un paie, ce que la règle « on ne construit pas au-delà de la porte courante » des versions précédentes cherchait à éviter. La contradiction est consignée ici et tranchée par l'auteur ; si le test donne STOP, ce temps est perdu.

Le reste de la v4.3 est conservé.

### Ce qui change par rapport à la v4.2

1. **Premier contact : la valeur d'abord.** La v4.2 proposait 20 minutes d'échange dès le premier message, avec l'extrait en contrepartie. Désormais, le message envoyé après l'acceptation LinkedIn donne d'abord un **portrait chiffré de la zone** du prospect, calculé sur l'extraction RPPS du jour : cabinets distincts et chirurgiens-dentistes, répartition par département quand un rayon déborde, cabinets à 2 praticiens ou plus et centres de santé, cabinets apparus depuis le début de l'archive, communes les plus denses. Le prospect juge la valeur avant d'accorder du temps. Exemple (rayon de 40 km autour de Charnay-lès-Mâcon, extraction du 20/11/2026) : 142 cabinets distincts et 330 chirurgiens-dentistes ; 61 dans l'Ain, 42 dans le Rhône, 38 en Saône-et-Loire ; 86 cabinets à 2 praticiens ou plus, dont 7 centres de santé. Effet sur le taux de réponse : **hypothèse**, à mesurer dans le tableur de suivi.
2. **Extrait de 20 lignes sur réponse seulement.** Le prospect répond « extrait » pour le recevoir ; les 20 minutes d'échange sont proposées ensuite. Le portrait ne contient que des comptes et des noms de communes ; l'extrait, qui contient des noms de praticiens, n'est **jamais envoyé à froid** ni joint au premier message (prudence ; question ajoutée pour l'avocat, **à faire valider par un avocat**). Le taux de téléphone n'est pas annoncé (recadrage de la v4.2).
3. **Liste des laboratoires à contacter tirée du répertoire Sirene** (API Recherche d'entreprises, code d'activité 32.50A, établissements actifs, 22/11/2026) : 169 laboratoires retenus par leur nom dans les départements 21, 69, 71, 75, 89 et 92. Le code 32.50A couvre aussi l'orthopédie et la podologie : le tri par nom est imparfait, chaque laboratoire est vérifié avant contact. Entreprises opposées à la diffusion commerciale exclues ; noms de dirigeants **non utilisés** ; la personne à contacter est trouvée à la main sur LinkedIn. Ce n'était pas une source prévue par la section 3.13 (annuaires de labos, LinkedIn) : question n° 19 pour l'avocat mise à jour.
4. **Section 3.13 et section 6** mises à jour (accroche et ordre du premier contact). Le nombre de nouveaux installés n'est cité que lorsque l'archive en montre : au 22/11/2026, 0 à 2 par zone de prospect, l'archive ne remontant qu'au 19/11/2026.
5. **Point non résolu, ajouté en section 7 :** le **rythme des apparitions** (cabinets apparus par mois et par zone) n'est pas mesuré. Il fonde la promesse de fraîcheur, l'abonnement et l'alerte. Mesure prévue après 4 semaines d'archive (vers le 20/12/2026).

Le reste de la v4.2 est conservé.

### Ce qui change par rapport à la v4.1

Mesures de la Phase A du 22/11/2026 (`plans/phaseA-mesures.md`) : extraction RPPS du 20/11/2026 comparée à celle du 19/11/2026, FINESS du 12/05/2026, API Recherche d'entreprises. Périmètre : cabinets individuels, cabinets de groupe, sociétés d'exercice, centres de santé. **Site distinct** = même SIRET, ou même adresse normalisée avec numéro de voie.

1. **Correction gratuite mesurée, en sites distincts** (remplace les hypothèses de la v4.1, section 3.4) :

   | Après correction | Côte-d'Or (21) | Creuse (23) | Rhône (69) | France (RPPS seul) |
   |---|---|---|---|---|
   | Structures / sites distincts | 216 / 164 | 30 / 28 | 928 / 660 | 30 266 / 23 257 |
   | Téléphone (sites) | 13,4 % | 17,9 % | 42,3 % | 19,8 % |
   | E-mail (sites) | 5,5 % | 7,1 % | 3,5 % | 4,9 % |
   | SIRET (sites) : avant → après | 54,3 % → 89,0 % | 28,6 % → 67,9 % | 67,6 % → 92,0 % | 48,7 % (sans API) |

   Le dédoublonnage et la propagation ajoutent 123 téléphones et 41 e-mails au niveau des structures (France), **aucun** au niveau des sites. Le contrôle E.164 et MX retire très peu de valeurs. **FINESS n'ajoute rien** : les centres de santé sans téléphone RPPS n'en ont pas non plus dans FINESS. Seul le SIRET progresse nettement.
2. **Recadrage déclenché.** Le critère de la section 6 (téléphone < 40 % après correction, seuil **hypothétique**) est atteint en Côte-d'Or et en Creuse, pas dans le Rhône. Le discours devient « **adresses + fraîcheur + SIRET** », contacts en bonus quand ils existent. Le **prix** doit être revu selon la même règle : **non tranché** dans cette version ; les paliers 39/59/79 € restent l'hypothèse testée pendant les conversations (section 3.8). Le téléphone semble mieux renseigné en métropole (une seule métropole mesurée : **hypothèse**).
3. **SIRET retrouvé.** L'hypothèse de 85–90 % est atteinte en Côte-d'Or (89 %) et dans le Rhône (92 %), pas en Creuse (68 %). Contrôle manuel de 8 SIRET retrouvés : 8 corrects (échantillon trop petit pour conclure). **Constat nouveau :** 55 structures (10 + 5 + 40) n'ont pas reçu de SIRET parce que l'unité légale s'oppose à la diffusion commerciale de ses données Sirene. Faut-il aussi exclure ces cabinets du fichier ? **Avocat** (section 3.14).
4. **Nombre réel de sites distincts : 23 257** en France (30 266 structures du périmètre), contre 30 000–38 000 estimés d'après les fichiers concurrents (hypothèse infirmée). Les 47 000 « dentistes » d'easyfichiers comptent une autre unité (praticiens ou adresses, **non vérifié**).
5. **Paliers de prix comptés en sites distincts** (incohérence de la v4.1 corrigée : la section 0 parlait de sites, la section 3.8 de structures). Côte-d'Or (164) et Creuse (28) : palier petit ; Rhône (660) : palier moyen.
6. **Mode d'exercice renseigné** sur 100 % des lignes avec structure de l'extraction téléchargée. Le « mode d'exercice vide » de la v4.1 venait de l'API tabulaire de data.gouv.fr (section 3.4 corrigée).
7. **Premier différentiel** (19/11 → 20/11/2026, un jour, délai avant « disparu » non appliqué) : France 36 nouveaux, 13 déménagés, 26 disparus ; Côte-d'Or et Creuse 0, Rhône 1 / 1 / 1. Trop court pour tester « ≥ 1 nouvel installé par mois et par département » (hypothèse inchangée).
8. **BODACC (repère de test, toujours non livré)** : sur 12 mois, 3 créations classées « cabinet » sans SIREN dans le RPPS en Côte-d'Or, 0 en Creuse, 21 dans le Rhône (à vérifier à la main) ; concordance avec le différentiel et délais encore vides (un jour d'archive).
9. **Pipeline** : il lit bien les 3 fichiers TXT non zippés publiés depuis le 02/11/2026 (point « à vérifier » de la section 3.5 levé). Archive quotidienne du sous-ensemble dentistes, copie complète une fois par mois.
10. **Incohérence corrigée** : la v4.1 listait encore le téléphone comme condition d'arrêt (section 0) alors que sa section 6 et son changement n° 1 en faisaient un critère de recadrage. La v4.2 retient le **recadrage**.
11. **Prix d'une commande de plusieurs départements** (non tranché en v4.1) : calcul le plus favorable au client, soit en pratique un palier unique sur le total des sites, plafonné à 79 € HT (section 3.8).

Le reste de la v4.1 est conservé.

### Ce qui change par rapport à la v4 (conservé de la v4.1)

1. **Mesure réelle des contacts (22/11/2026).** Sur le RPPS ouvert, pour les chirurgiens-dentistes avec une structure : téléphone **31 %**, e-mail **4,4 %**, SIRET **62 %**, « Téléphone 2 » **0 %** (section 3.4). Le seuil de 50 % de téléphones posé comme hypothèse est donc dépassé dans le mauvais sens avant correction. Il n'est plus un arrêt à lui seul : il devient un critère à mesurer **après** correction.
2. **Plan de correction avec des sources gratuites seulement** : dédoublonnage par site avec propagation des contacts, SIRET via l'API Recherche d'entreprises, FINESS pour les centres, validation MX et de la numérotation ; lecture des sites de cabinets seulement après avis juridique. Les degrés attendus sont des **hypothèses** à mesurer sur un département pilote.
3. **Contacts « quand ils existent ».** La promesse de livrer téléphone et e-mail à tous les clients est maintenue, mais l'absence de valeur est affichée, jamais comblée par une valeur devinée. Chaque fichier porte un **tableau de remplissage**, une **source et une date par valeur** et une colonne de confiance.
4. **Argument de vente recentré** sur la fraîcheur, la zone et le rayon, les nouveaux installés et la transparence, pas sur le volume de contacts. Le prix est compté en **sites distincts**. **Risque nouveau** : des fichiers nationaux se vendent 79–99 € (d'après le rapport de recherche), ce qui peut rendre des paliers départementaux moins attractifs pour un client multi-départements (sections 3.8 et 3.11).
5. **Constats sur easyfichiers** (pages consultées le 22/11/2026) : fichier dentistes mis à jour le 20/11/2026 avec 47 188 adresses postales, 23 804 téléphones fixes, 1 111 mobiles, 44 300 dirigeants et 330 fax, **sans nombre d'e-mails affiché** ; aucun fichier dédié aux laboratoires de prothèses dans la catégorie Santé (section 3.10).
6. **Cohérence du périmètre** (incohérence de la v4 corrigée) : la jointure Sirene du lancement ne sert qu'à retrouver le SIRET. La date de création Sirene et BODACC ne sont pas livrées au lancement ; ils servent seulement de repères de test en J1 (sections 3.12 et 6).
7. **Juridique complété** : coordonnées de praticiens en nom propre, information individuelle (article 14), lecture des sites de cabinets, droit des bases de données, conditions de revente des API payantes (section 3.14). Recommandations CNIL du 12/06/2024 lues via le rapport de recherche (texte à relire).
8. **Hors périmètre confirmé** : Google Places (hors identifiant), Pages Jaunes, Doctolib, annuaire de l'Ordre, e-mails nominatifs devinés, API payantes avant avis juridique.

Le reste de la v4 (configurateur, modes, architecture, cadence, prix de base, contenus) est conservé.

### Ce qui change par rapport à la v3 (conservé de la v4)

1. **Configurateur.** Zone, période, filtres, colonnes, format et mode sont enregistrés dans une **spécification de segment** unique, exécutée par un seul moteur. Les trois modes (ponctuel, abonnement, alerte) en découlent (section 3.3 et 3.6).
2. **Livraison du périmètre complet.** Par défaut, le client reçoit toutes les structures de sa zone avec des colonnes indicatrices et filtre lui-même. Le prix suit la taille du périmètre, pas les filtres : plus simple, et le client ne rate aucun résultat.
3. **Période honnête.** Le RPPS ne contient aucune date d'installation. La période porte sur **« apparu dans nos données »**, depuis le début de votre archive. Avant cette date, les lignes sont du « stock ».
4. **Cadence.** Traitement **quotidien** : l'ANS indique que l'Annuaire Santé est mis à jour quotidiennement, mais la fréquence dépend de la source des données (section 3.5).
5. **Robustesse.** Contrôles avant publication, délai avant « disparu », table des identifiants déjà vus, journal de livraison, surveillance (section 3.6).
6. **Architecture backend.** Noyau complet et documenté (documentation d'API générée + README), droits par formule, commande en ligne d'abord, tests sur jeu réel, schéma de spécification versionné.
7. **Périmètre réduit au lancement.** Reportés ou retirés du premier lancement : score de priorité élaboré, date de création Sirene, signaux BODACC, jointure FINESS avancée, script d'appel, licences agences et groupements, espace client en libre-service, export national en libre-service (section 3.12).
8. **Produits simplifiés.** Trois modes seulement ; la fréquence (quotidienne, hebdomadaire, mensuelle) est un paramètre, pas un produit.
9. Les corrections de la v3 sont conservées (445 fermetures = déclaration parlementaire ; 11 400 €/an = un seul cas ; marge de 35 % non sourcée).

### Statut des points à vérifier

| # | Point | Statut |
|---|---|---|
| 1 | easyfichiers et autres loueurs | **Confirmé** (pages consultées le 22/11/2026) : « + de 47 000 dentistes », critère « Période de Création », cible explicite des laboratoires, dès 0,05 €/contact, minimum 79 € ; compteurs : 47 188 adresses postales, 23 804 téléphones fixes, 1 111 mobiles, 44 300 dirigeants, 330 fax, **aucun nombre d'e-mails affiché** ; pas de fichier dédié aux laboratoires de prothèses dans la catégorie Santé. **Non vérifié** : CGV, droits d'usage, grille dégressive, option e-mail |
| 2 | Champs RPPS | **Confirmé** (DSFT v3.1) : téléphone 1 et 2, fax, email de la structure ; aucune date ; « Code département » non rempli ; SIRET seulement pour certaines structures. **Mesuré le 22/11/2026** : téléphone 31 %, e-mail 4,4 %, SIRET 62 % des lignes avec structure ; « Téléphone 2 » vide ; mode d'exercice renseigné sur 100 % des lignes de l'extraction ; en sites distincts (France) : téléphone 19,8 %, e-mail 4,9 %, SIRET 48,7 % (section 3.4) |
| 3 | Fréquence de mise à jour | **Confirmé** : l'ANS indique une mise à jour quotidienne de l'Annuaire Santé ; la fréquence dépend de la source des données. Extractions « stock » (pas de fichier de différences). **Mesuré le 24/11/2026** ([historique data.gouv.fr](https://www.data.gouv.fr/api/1/activity/?related_to=69025e6c73d1f9b79ca3c365)) : extractions publiées 66 jours sur 80, jusqu'à 3 jours sans publication, le plus souvent entre 11 h 30 et 13 h 50 UTC ; pas de versions antérieures conservées (v4.8) |
| 4 | BODACC, FINESS, Sirene | **Partiellement confirmé** (BODACC : API gratuite, Licence Ouverte 2.0). **Confirmé le 03/12/2026** : Sirene publie chaque mois le fichier des liens de succession entre établissements, en CSV jusqu'au 01/01/2027 puis en parquet ([Insee](https://www.insee.fr/fr/information/3591226)) ; FINESS : 3 107 maisons de santé (catégorie 603) dans l'extraction du 12/05/2026, extraction TXT plus mise à jour sur data.gouv.fr. Conditions d'usage des API **non vérifiées** |
| 5 | Anti-cadeaux | **Seuils confirmés**. L'UNPPD questionne le scanner « mis à disposition ». Cas du prestataire et de la remise : **avocat** |
| 6 | CNIL / RGPD | **v5.3** : aucun nom de praticien livré ; information publique sans courrier, note art. 14.5.b, AIPD. **v5.4** : non validé par un avocat, risque accepté par l'auteur (D17, section 3.14). **Confirmé** : B2B possible sur l'intérêt légitime si l'objet est en rapport avec la profession, avec information et opposition ; le consentement préalable au démarchage téléphonique (11/08/2026) vise les consommateurs. **Lu via le rapport de recherche** : recommandations CNIL du 12/06/2024 (intérêt légitime dans la quasi-totalité des cas ; information de l'article 14 requise) ; texte intégral à relire |
| 7 | Charte RPPS | **v5.3** : la section 5 (« rediffusion », arrêté de 2009) est citée par le document de l'auteur ; sa portée sur les données en accès libre devait faire l'objet d'un courrier à l'ANS ; **v5.4** : courrier abandonné, vente sans réponse (D17, risque accepté) ; texte intégral non relu par moi. Avant : **non lue** ; les CGU de l'Annuaire Santé (Licence Ouverte 2.0, mention « RPPS » et date obligatoires) sont connues par le rapport de recherche |
| 8 | Marché | **Partiellement confirmé** : enquête de branche UNPPD/Xerfi/AG2R. **Non trouvé** : budgets commerciaux des labos, nombre de labos par dentiste récent |
| 9 | Consentement à payer | **Non vérifiable** sur sources ; indices : mission freelance à moins de 500 €, listes à quelques dizaines d'euros |
| 10 | Sources gratuites de correction (API Recherche d'entreprises, Sirene, FINESS) | **Confirmé par le rapport de recherche** : Sirene ne fournit ni téléphone ni e-mail ; FINESS fournit téléphone et SIRET pour les établissements ; API gratuite limitée à 7 requêtes/s par IP. **Mesuré le 22/11/2026** (21, 23, 69) : 313 SIRET retrouvés ; FINESS n'ajoute ni téléphone ni SIRET aux centres déjà dans le RPPS ; 55 structures écartées pour opposition à la diffusion commerciale (section 3.4). **Ajouté le 23/11/2026** : annuaire santé Ameli (CNAM, Licence Ouverte 2.0), téléphone de 69 % des lignes « Dentistes » ; FINESS – Structures (ANS, quotidien) : +1 téléphone de centre, standard du gestionnaire pour 1 101 centres. ROR : 3 centres dentaires sur 145 en PACA, écarté |
| 11 | Taux de couverture après correction | **Mesuré le 22/11/2026** en sites distincts : SIRET 89 % / 68 % / 92 % (21 / 23 / 69 ; hypothèse 85–90 %) ; téléphone 13,4 % / 17,9 % / 42,3 % sans Ameli ; e-mail 3,5–7,1 %. **Mesuré le 23/11/2026** avec l'annuaire santé Ameli : téléphone **66,5 % / 85,7 % / 88,4 %**, France 77,4 % des sites, 78,4 % avec les règles de la v4.7 ; numéro identique au RPPS dans 88,4 % des cas comparables. **Reste une hypothèse** : e-mail 15–25 % avec la lecture des sites de cabinets (après avis juridique) |
| 12 | v5.3 : dénomination « SELARL du Docteur X », signaux portés par une SCM, seuil des indices communaux, exception art. 14.5.b, archive locale, noms rendus au labo dans la veille clients. Avant : revente de données d'API payantes ; lecture des sites de cabinets ; revente des téléphones de l'annuaire Ameli (v4.5 ; v5.4 : aussi le fixe trouvé à l'adresse d'un signal Sirene) ; lecture des sites des organismes gestionnaires et fichiers transmis par eux (v4.6) | **Non vérifié** ; v5.4 : plus d'avocat consulté, risque accepté (D17) |

---

## 1. Confirmation de l'occupation et de la certification

| Élément | Constat | Source |
|---|---|---|
| RNCP42629 | Niveau 6. Certificateurs : UNPPD, Association O.R.T., Académie d'Art Dentaire. Enregistrement jusqu'au 17/07/2029 | [France compétences](https://www.francecompetences.fr/recherche/rncp/42629) |
| ROME J1410 | Définition fournie par l'utilisateur ; fiche France Travail non relue directement | [France Travail](https://candidat.francetravail.fr/metierscope/fiche-metier/J1410) |
| Cohérence | **Correspondance plausible** | — |

Le rôle retenu (curation de données et de contenus pour la prospection) applique directement les compétences de développement commercial et de communication d'un laboratoire, sans qualification de leads.

---

## 2. Idées candidates et choix

| Idée | Total /35 | Sort |
|---|---|---|
| C1 Nouveaux prescripteurs (prospection) | 32 | **Retenue, adaptée en v3, v4 et v5.3** : fichier configurable + contenus (v4), puis abonnement de pilotage de zone sans nom de praticien (v5.3) |
| C2 Registre certificats CE / FDS (MDR) | 27 | Tuée : ROI non chiffrable |
| C3 Comparateur zircone / consommables CFAO | 27 | Non retenu |
| C4 Finder de bibliothèques implantaires | 26 | Probablement fatal (exocad Library Finder gratuit) |
| C5 Kit conformité cobalt CMR | 26 | Probablement fatal (usage ponctuel) |

---

## 3. Les sections du format GO (v5.3)

### 3.1 Problème

- **Tâche.** Un petit laboratoire de prothèse doit trouver de nouveaux cabinets, garder ses clients et organiser ses visites et ses livraisons, sans temps ni outil dédiés. Dans les petits labos, c'est le gérant qui prospecte.
- **Information manquante.** Le RPPS ouvert est gratuit mais brut : fichiers nationaux volumineux, plusieurs lignes par praticien, SIRET absent pour les cabinets individuels ou de groupe, aucune date d'installation. Les fichiers du commerce (Sirene) ne disent pas libéral ou salarié, remplaçant ou centre de santé.
- **Les ouvertures sont rares.** Mesure sur l'archive RPPS (France, 20/11 → 19/12/2026, exports « historique client » du 20/12/2026) : **51 installations et reprises**, 164 signaux positifs fiables, 114 coordonnées modifiées et 66 départs en un mois ; par département, **médiane de 0 installation** et de 1 signal positif par mois. Le RPPS couvre bien les arrivées ; ce sont les ouvertures au sens strict qui sont rares. Une seule mesure, sur un mois de décembre : la saisonnalité est inconnue (section 7). Conséquence : un abonnement fondé sur les seuls signaux laisserait des mois vides ; il doit servir chaque mois autrement (rapport de zone, veille clients, veille réglementaire, tournées).
- **Flux de la profession** : 2 567 primo-inscriptions à l'Ordre en 2025 ([rapport d'activité 2025 de l'Ordre](https://www.ordre-chirurgiens-dentistes.fr/wp-content/uploads/2026/07/ONCD_RAPPORT_ACTIVITE_2025.pdf)), 1 448 départs en retraite en 2025 ([CARCDSF](https://www.carcdsf.fr/qui-sommes-nous-/chiffres-cles)) ; 1 828 nouveaux installés libéraux en 2024 (CNAM) et 1 452 créations de sociétés d'exercice en 2025 sont des chiffres de sources secondaires, **à vérifier** sur la source primaire (section 7). Depuis le 01/01/2025, en zone non prioritaire, un conventionnement se fait en remplacement d'un praticien qui cesse ([Ameli](https://www.ameli.fr/chirurgien-dentiste/actualites/mise-en-place-le-1er-janvier-2025-de-la-regulation-du-conventionnement-en-zone-non-prioritaire)) : la reprise y devient la règle.
- **Comment les labos prospectent aujourd'hui** (rapport de recherche) : la relation, la compétence, la proximité et la durée comptent plus que le prix (décision 03-D-52 du Conseil de la concurrence, source ancienne) ; l'essai est le levier visible (« trois premiers cas » chez Dentaixel, « premier cas offert » chez Labora Dental, scanner intra-oral mis à disposition chez LABO ONE et Jasper), pratique que l'UNPPD questionne ; puis le téléphone et le terrain par un commercial. Aucun budget commercial chiffré de labo n'a été trouvé.
- **Contexte de marché.** Enquête de branche UNPPD/Xerfi/AG2R (données 2024, publiée le 08/01/2026) : 2 695 entreprises (−14 %), 88 % de TPE, CA de 1,515 Md€ hors importateurs (−6,2 %), 86 % équipées en CAO, **63 % des dirigeants envisagent de transmettre**. « 445 laboratoires fermés entre 2023 et 2024 » est une déclaration parlementaire (JO du 27/01/2026) ; l'UNPPD parle de 800 entreprises perdues en deux ans puis de « près de 1 000 » : chiffres non indépendants. Cible (**mon calcul, approximatif**) : environ 1 300 labos de 3 à 9 salariés.

### 3.2 Clients et modèle par segment

| Segment | Besoin principal | Offre | Priorité |
|---|---|---|---|
| **Gérant de labo de 3 à 9 salariés** | Trouver et garder des cabinets près de chez lui, sans traiter de données | Essentiel, puis Pro | 1 |
| **Labo avec commerciaux ou multi-sites** | Plusieurs zones, tournées, marchés publics | Pro, zone élargie | 2 |
| **Groupe de labos, labo à couverture nationale** | Suivre un grand nombre de cabinets clients | Offre entreprise de veille clients (≈ 200 à 800 €/mois, **hypothèse**) | 2 |
| **Agent, freelance, prestataire de prise de rendez-vous** | Listes à jour pour des labos clients | Licence mandataire (chaque labo final nommé et signataire) | 3 |
| **Repreneur ou cédant de labo** | Connaître la clientèle et la concurrence d'une zone | Rapport transmission | Ponctuel |
| **Fournisseurs, éditeurs, revues, syndicats** | Recommander un service à leurs propres clients | **Partenaires hôtes** (part des revenus la première année), pas des clients au lancement | Levier d'acquisition |

### 3.3 Offre

**Un abonnement d'usage mensuel, pas un fichier.** L'abonnement garantit au moins quatre moments d'usage par mois, même dans une zone sans aucune ouverture : le rapport de zone, la veille réglementaire, la veille clients et les tournées. Les signaux (ouvertures de structures, concurrents fermés, appels d'offres) viennent par-dessus.

| Brique | Contenu | Essentiel 29 € | Pro 49 € |
|---|---|---|---|
| Rapport de zone mensuel | Cabinets, centres, orthodontistes, zonage ARS, activité prothétique CNAM du département, démographie agrégée | Oui | Oui |
| Signaux d'ouverture | Société d'exercice créée, centre ouvert, nouvelle adresse ou deuxième site d'une structure, structure qui s'agrandit : dénomination, adresse, téléphone du cabinet. Installations individuelles : indice par commune | Oui | Oui |
| Alertes concurrents | Labos en société fermés, radiés, cédés ou avec une annonce BODACC dans la zone ; labos en nom propre en indice par commune ; carte de la concurrence | Oui | Oui |
| Veille clients | Le labo dépose sa liste ; alertes neutres sur ses seuls clients (en sous-traitance) | Oui | Oui |
| Fichier de zone | Structures de la zone (sociétés, centres, SCM) mises à jour chaque mois | Oui | Oui |
| Veille réglementaire | Digest mensuel : 100 % Santé, MDR, cobalt CMR, démarchage | Oui | Oui |
| Simulateur 100 % Santé | Honoraires limites publics, base de remboursement, coût de revient saisi par le labo | Oui | Oui |
| Modèles de courriers | Courriers et e-mails du labo, avec mentions d'information et d'opposition | Oui | Oui |
| Planificateur de visites | Itinéraire optimisé d'une journée de prospection | Oui | Oui |
| Fiches de préparation de visite | Par structure : type, taille en ordre de grandeur, ancienneté de l'établissement, zonage ; aucun nom de praticien | — | Oui |
| Tournées de livraison | Optimisation quotidienne des collectes et livraisons sur les clients du labo, zone desservie J/J+1 | — | Oui |
| Marchés publics | Alertes DECP/BOAMP sur les prothèses à façon, historique des attributaires, kit de pièces types | — | Oui |

**Produits ponctuels.** Fichier de zone seul : 39 à 79 € selon la taille. Étude de zone (création, deuxième site, financement) : 79 à 149 €. Rapport transmission (clientèle d'une zone, concurrence, labos cédés, repères de prix publics) : 149 à 249 €. Prix : **hypothèses**.

**Licence mandataire** (150 €/mois, **hypothèse**) : pour un agent ou un prestataire de prise de rendez-vous. Chaque labo final est nommé, accepte les conditions et reste destinataire ; l'agence agit comme sous-traitante du labo ; extraction cloisonnée par labo, sans mutualisation.

**Zone et période.** Le rayon proposé est celui qui donne environ 2 à 3 signaux par mois selon l'historique de la zone (25 km à Lyon, 70 km dans la Creuse : **hypothèses** du document de l'auteur, à recalculer sur 12 mois d'archive). Le volume attendu est affiché avant l'achat. Période « apparu dans nos données » limitée à 12 mois. National : sur licence seulement (inchangé). Le moteur de segments de la v4 (zone, période, filtres, aperçu, prix) sert au fichier de zone et aux rapports.

**Inversion du risque.** Audit gratuit du fichier clients, essai de 30 jours, **garantie de volume** (moins de 3 signaux dans le trimestre donne le trimestre suivant offert ou un rayon élargi), résiliation sans frais à tout moment pour les formules mensuelles.

**Parcours gratuit vers l'abonnement** (il remplace l'extrait gratuit de 20 lignes) :

| Étape | Pour qui | Ce que le labo reçoit | Ce que ça prouve | Cadre |
|---|---|---|---|---|
| 1. Newsletter mensuelle + flashs | Labos inscrits | Baromètre régional des cabinets, marchés publics (avec un décalage, pour préserver Pro), créations et fermetures de labos en chiffres, veille réglementaire, un conseil pratique, aperçu chiffré de sa zone ; 2 à 3 flashs par trimestre | L'utilité régulière | Données agrégées ou de personnes morales ; inscription volontaire |
| 2. Portrait de zone | Sur demande | Cabinets, centres et signaux de l'année dans sa zone, en chiffres | L'ampleur des données | Agrégé, aucune case de moins de 3 |
| 3. Audit du fichier clients | Labo qui envoie sa liste de clients | Coordonnées corrigées, cabinets non retrouvés au registre, structures qui ont changé | La justesse, vérifiable ligne à ligne | Contrat art. 28 même gratuit ; la liste ne sert jamais à enrichir la base |
| 4. Essai de 30 jours | Labo qui accepte la licence | Formule Essentiel sur sa zone : signaux de structures et indices par commune | La valeur des signaux | Licence de 30 jours (signée en PDF avant la mise en ligne, décision D11), suppression sans abonnement |

Ce qui reste payant : les signaux détaillés (dénomination, adresse et téléphone des structures), les alertes en continu et la veille clients permanente. La newsletter se génère en grande partie depuis le pipeline, pour 2 à 3 heures de rédaction par mois (**hypothèse**).

**Ordre d'implémentation** (détail : `plans/plan-conformite-rgpd-v5.md`) : 1 mise en conformité du pipeline ; 2 portrait chiffré de zone ; 3 veille clients et audit ; 4 signaux de structures et indices communaux ; 5 rapport de zone mensuel (1 à 5 suffisent pour les préventes) ; 6 flux Sirene, RNE et BODACC ; 7 alertes concurrents ; 8 newsletter ; 9 veille réglementaire et modèles ; 10 simulateur (6 à 10 complètent Essentiel) ; 11 planificateur ; 12 tournées ; 13 marchés publics ; 14 fiches de visite (11 à 14 complètent Pro) ; 15 intégrations entreprise et 16 facturation annuelle, garantie automatisée, licence mandataire après le GO.

**Exclus :** appels et qualification de leads, envois au nom du labo, courriers aux praticiens, garantie de clients, tout avantage au dentiste, génération de documents MDR, logiciel de gestion de labo, prise de rendez-vous, fraisage, toute vente de données nominatives de praticiens. La conception CAO sous-traitée reste une piste distincte, hors abonnement.

### 3.4 Données et sources

#### Sources retenues (v5.3)

Toutes les sources retenues sont publiques et gratuites, sous Licence Ouverte 2.0 ou une licence équivalente. Ajouter Sirene, le RNE, FINESS et les marchés publics ferait passer les signaux fiables d'environ 164 à environ 280 par mois en France (**estimation** à mesurer).

| Source | Usage | Statut | Règle de conformité |
|---|---|---|---|
| RPPS (ANS, data.gouv.fr) | Structures, différentiel quotidien | En place | Numéros RPPS en clair en local, pseudonymisés en production ; aucun nom de praticien en production ; mention « Source : RPPS (ANS), extraction du [date] » ; e-mails non stockés |
| Annuaire santé Ameli (CNAM) | Téléphone fixe du cabinet | En place | Seulement pour les structures livrées ; mobiles jamais livrés |
| Sirene, flux quotidien 86.23Z (86.23Y à partir du 01/01/2027, **à vérifier**) | Sociétés d'exercice créées, établissements secondaires, transferts, rapprochement des cabinets de groupe avec une société | À intégrer, priorité 1 | Dénomination livrée telle que publiée ; diffusion partielle (P) et opposition exclues, contrôlées à chaque mise à jour |
| RNE / INPI | Créations de SELARL et SELAS, transferts de siège | À intégrer, priorité 1 (compte INPI à créer) | Ni dirigeants, ni associés, ni domicile, ni date de naissance |
| FINESS, flux ANS « FINESS – Structures » | Centres de santé, maisons de santé, standard du gestionnaire | Déjà prioritaire dans le code ; retirer le secours vers l'ancien flux | Personnes morales : risque faible |
| BODACC | Labos concurrents fermés, radiés, cédés ; contrôle croisé des fermetures | À intégrer, priorité 1 | Sociétés seulement en nominatif ; procédures jamais qualifiées dans nos propres mots |
| DECP / BOAMP | Appels d'offres de prothèses à façon (hôpitaux, centres) | À intégrer (Pro) | Personnes morales publiques ; aucune extraction d'agrégateurs privés |
| Sirene, liens de succession | Qualifier reprises et transferts | À tester | Idem Sirene |
| CNAM open data agrégé, DREES | Rapport de zone, calibrage de la garantie de volume | À intégrer | Agrégés ; seuil de la source respecté |
| Zonage ARS | Lecture des signaux, rapport de zone | À intégrer | Données publiques ; zonage des dentistes en données ouvertes non trouvé en v4.13 (section 7) |
| Base adresse nationale, OSRM / OpenStreetMap | Géocodage, distances, tournées | En place / à intégrer | Attribution ODbL pour OpenStreetMap |
| Sites des organismes gestionnaires de centres | Standard des centres | En place (saisie manuelle) | URL et date tracées |

**Sources écartées.** Google, Pages Jaunes, Doctolib, annuaire de l'Ordre, Facebook, LinkedIn (pour les dentistes), aspiration du site annuairesante.ameli.fr, sites d'annonces de cession, API payantes, BAL MSSanté, e-mails déduits. La lecture des sites de cabinets est reportée (elle demanderait une AIPD dédiée).

**Retours clients et fichiers de gestionnaires.** Seulement des corrections factuelles au niveau du cabinet (numéro faux, cabinet fermé), vérifiées sur une source publique avant intégration ; aucune donnée nominative de salarié transmise par un gestionnaire.

**Couverture dégradée.** Centre-Val de Loire, Pays de la Loire, Bretagne et Nouvelle-Aquitaine montrent très peu de mouvements sur un mois, probablement un retard de saisie (**hypothèse**). Le produit les signale comme zones à couverture dégradée et compense avec Sirene et le RNE.

#### Signaux livrés et vocabulaire (v5.3)

Un signal décrit ce que montre le registre au sujet d'une **structure**, avec sa date et sa source. Il ne nomme jamais un praticien : le commercial appelle le cabinet et demande le titulaire.

| Événement détecté | Libellé livré | Où |
|---|---|---|
| Installation ou reprise dans une société d'exercice, une SCM ou un centre | « Nouvelle structure inscrite » ou « Nouveau titulaire dans la structure » : dénomination, adresse, téléphone du cabinet | Signaux |
| Société d'exercice créée (Sirene, RNE) | « Société d'exercice dentaire créée le … » : dénomination, adresse ; téléphone seulement si l'annuaire Ameli donne un seul fixe à la même adresse (v5.4) | Signaux |
| Nouvelle adresse ou deuxième site d'une structure | « Structure inscrite à une nouvelle adresse », « Nouveau site de la structure » | Signaux |
| Structure qui s'agrandit | « La structure compte désormais N praticiens » | Signaux |
| Ouverture d'un centre de santé (FINESS) | « Centre de santé dentaire ouvert » : nom, adresse, téléphone | Signaux |
| Installation, reprise ou nouveau lieu d'un cabinet individuel, ou d'un cabinet de groupe sans société retrouvée | « N installations individuelles ce mois à [commune] », regroupé à l'intercommunalité puis au département sous le seuil | Indice par commune |
| Arrivée dans une équipe à confirmer | Masquée tant qu'elle n'est pas confirmée | — |
| Coordonnées modifiées ; changement d'adresse d'un client (cabinet libéral) ; cabinet disparu du registre | « Coordonnées du cabinet mises à jour » ; « Votre client a changé d'adresse d'exercice » ; « Structure non retrouvée à la dernière mise à jour, à vérifier » | Veille clients |
| Salarié, n'exerce plus, plus aucune activité, lieu inconnu | Rien | Supprimé partout |
| Labo concurrent fermé, radié, cédé | Société : raison sociale, commune, date ; labo en nom propre : indice par commune | Alertes concurrents |
| Appel d'offres | Acheteur, objet, date limite, lien BOAMP | Marchés publics |

**Fiabilité livrée** (décision D2) : « confirmé par Sirene » (juste 6 fois sur 7 à la vérification de la v4.15), « lu au registre » (3 fois sur 5), « à confirmer » (le « probable » de la v4.15 : 4 fois sur 9, environ une fois sur deux), livrée seulement pour les événements positifs, avec une formulation neutre. Les lignes « à vérifier » ne sont jamais livrées. Échantillon de 21 cas : taux **indicatifs** ; une campagne de 100 vérifications par type est prévue.

**Vocabulaire banni** dans les livrables : « n'exerce plus », « reste salarié », « le retrouver à », « détachée », « dernière présence RPPS », « sûr », « certifié CNIL », tout nom ou prénom de praticien ; « offert », « gratuit » et « cadeau » dans les modèles destinés aux dentistes.

#### Cabinets de groupe : rattachement mesuré (20/12/2026)

Analyse ponctuelle de l'auteur (RPPS du 20/12/2026, stock Sirene du 01/12/2026 ; rapport local, non versionné) : sur **8 012 cabinets de groupe** du RPPS, 1 450 (18,1 %) se rattachent à une société Sirene à la même adresse, mais 1 159 de ces rattachements sont douteux (société d'un confrère, sans praticien commun) : il en reste **291 (3,6 %)**. Pour les installations et reprises, la part livrable en entier passe ainsi de 33 % à 35 % seulement ; environ deux tiers restent en indice par commune. Une variante fondée sur les SCM dentaires uniques à l'adresse (38 % des cabinets) porterait cette part à 50 %, mais une SCM ne fait que mettre des moyens en commun : le signal décrirait l'installation d'une personne. Elle **n'est pas appliquée sans avis d'avocat** (décision D8). Contrôle de la méthode : la bonne société est retrouvée dans 85 % des cas ; 40 rapprochements restent à vérifier à la main. Dénomination livrée : celle de Sirene pour un cabinet rattaché, jamais la raison sociale RPPS d'un cabinet de groupe ou individuel (elle contient souvent des noms).

#### Colonnes livrées (v5.3)

Deux profils client, sans aucune donnée nominative de praticien, et un profil interne réservé à l'auteur. Le Lisez-moi est toujours livré et rappelle les obligations du client : information au premier contact, opposition, durée de la licence.

| Profil | Colonnes |
|---|---|
| **Terrain** (défaut client) | Structure (dénomination publiée), type, adresse, commune, distance, téléphone du cabinet et sa source, nombre de praticiens en ordre de grandeur, événement, fenêtre d'opportunité, que faire, fiabilité, valable jusqu'au, colonnes de suivi à listes fermées, identifiant de ligne masqué ; une feuille séparée pour les indices par commune |
| **Complet** (client) | Terrain + SIRET, FINESS, groupe, gestionnaire et son standard, sources et dates de chaque valeur, première apparition dans nos données ; **jamais de numéro RPPS** (le site web n'a pas de source retenue : colonne absente) |
| **Interne** (auteur seulement) | Toutes les colonnes, numéro RPPS compris ; refusé dès qu'un client ou une commande est en jeu, absent de la production |

| Colonne de la v4.16 | Décision v5.3 |
|---|---|
| Noms des praticiens, `praticien_concerne`, gérants, associés | Jamais livrés |
| Numéro RPPS | Profil Interne seulement |
| `ancien_cabinet`, `telephone_ancien_cabinet` | Veille clients uniquement |
| `derniere_presence_rpps`, statut « détachée », `contexte_exercice`, spécialités individuelles, `email*` | Supprimés |
| Détail complet (texte libre de parcours) | Supprimé ; remplacé par le libellé neutre de l'événement |
| Lignes de cabinets individuels | Remplacées par l'indice par commune |
| Statut « déménagé » | Renommé « nouvelle adresse de la structure » |
| Avis Ameli | Non livré |
| Mobiles | Jamais livrés |
| Numéros douteux | Signalés ; retirés s'ils sont mobiles, sous opposition ou déclarés faux |
| Résultat, notes du commercial | Listes fermées : à contacter, intéressé, pas intéressé, rappeler le, opposition ; aucun texte libre sur une personne |

**Traçabilité.** Chaque export porte la mention des sources et dates (« Source : RPPS – ANS, extraction du [date] ; Annuaire santé Ameli – CNAM, [date] ; Licence Ouverte 2.0 »), l'identifiant de commande et un filigrane par client. Le journal de livraison sait qui a reçu quelle ligne, pour propager rectifications et oppositions (art. 19).

**Mesures de la v4 ci-dessous.** Les mesures de remplissage portent sur **tout le périmètre**, cabinets individuels compris ; elles restent vraies mais ne décrivent plus ce qui est livré en v5.3 (section 7).

#### Fichier exemple et mesures de la v4

#### Fichier exemple `sites_21.csv` (extraction du 19/11/2026, Côte-d'Or)

| Mesure | Valeur |
|---|---|
| Structures | 216 (dont ≈ 98 à Dijon, code postal 21000) |
| Praticiens / décideurs nommés | 328 / 251 |
| Types | 103 sociétés d'exercice, 56 cabinets individuels, 52 cabinets de groupe, 5 centres de santé |
| Structures de ≥ 3 praticiens | 17 |
| Statut | « non comparé » sur toutes les lignes |
| Communes vides | 30 (14 %) |
| Lignes sans SIRET | 108 (50 %) : normal, le SIRET n'est présent que pour certaines structures |
| Adresses partagées par plusieurs structures | 38 |
| Praticiens présents dans plusieurs structures | 9 |
| Spécialité renseignée | 8 lignes |
| Téléphone, email | Absents du CSV ; colonnes à ajouter depuis l'extraction (taux national mesuré ci-dessous) |

**Piste à tester (hypothèse) :** les lignes sans commune ont presque toutes des identifiants de structure élevés, donc probablement récents. Seul le différentiel le confirmera.

#### Taux de remplissage du RPPS (mesuré le 22/11/2026)

**Méthode.** API tabulaire de data.gouv.fr sur la ressource « ps-libreacces-personne-activite » (dernière mise à jour affichée : 20/11/2026 ; 2 318 377 lignes au total), profession « Chirurgien-Dentiste » (code 40). Les comptages portent sur des **lignes d'activité**.

| Mesure (France entière) | Lignes | Taux |
|---|---|---|
| Lignes chirurgien-dentiste | 75 999 | — |
| … avec structure rattachée | 60 018 | 79 % des lignes |
| … avec téléphone de la structure | 18 742 | **31 %** des lignes avec structure |
| … avec e-mail de la structure | 2 635 | **4,4 %** des lignes avec structure |
| … avec « Téléphone 2 » | 0 | 0 % |
| … avec SIRET du site | 37 063 | **62 %** des lignes avec structure |

**Côte-d'Or (estimation).** 401 lignes pour les codes postaux 21000 à 21999 (filtre par plage) : 81 avec téléphone (20 %), 24 avec e-mail (6 %). Chiffre non comparable aux 216 structures de `sites_21.csv`, qui sont regroupées par structure.

**Limites.** Lignes d'activité, pas praticiens ni structures : un praticien dans deux structures compte deux fois. Le mode d'exercice paraissait vide via l'API tabulaire ; il est renseigné sur 100 % des lignes avec structure de l'extraction téléchargée (mesuré le 22/11/2026, Phase A) : libéraux et salariés peuvent être séparés. La validité des numéros n'est pas vérifiée. Les taux sont bas parce que l'ANS ne publie pas les coordonnées de correspondance des praticiens en libre accès.

#### Remplissage par structure et par site (mesuré le 22/11/2026, Phase A)

**Méthode.** Extraction téléchargée du 20/11/2026 ; périmètre : cabinets individuels, cabinets de groupe, sociétés d'exercice, centres de santé (secteurs SA05, SA07, SA08, SA09). Un **site distinct** regroupe les structures de même SIRET ou de même adresse normalisée avec numéro de voie ; un site « a » un champ si l'une de ses structures l'a. Détail : `plans/phaseA-mesures.md`.

| RPPS seul | Côte-d'Or (21) | Creuse (23) | Rhône (69) | France |
|---|---|---|---|---|
| Structures / sites distincts | 216 / 164 | 30 / 28 | 928 / 660 | 30 266 / 23 257 |
| Téléphone (sites) | 13,4 % | 17,9 % | 42,3 % | 19,9 % |
| E-mail (sites) | 5,5 % | 7,1 % | 3,5 % | 4,9 % |
| SIRET (sites) | 54,3 % | 28,6 % | 67,6 % | 48,7 % |

Les taux par site sont nettement plus bas que les taux par ligne d'activité (téléphone 31 %). Explication probable (**hypothèse**) : les lignes avec téléphone sont surreprésentées dans les grandes structures et hors du périmètre (hôpitaux, établissements).

**Nombre de sites distincts : 23 257** (France, mesuré), contre 30 000–38 000 estimés d'après les fichiers concurrents dans la v4.1.

#### Colonnes du fichier livré en v4.16 (remplacées en v5.3, voir « Colonnes livrées (v5.3) »)

Identité et lieu : `id_structure`, `type_structure`, `raison_sociale`, `enseigne`, `adresse`, `code_postal`, `commune`, `siret`, `source_siret`, `finess_site`, `groupe_id` (dédoublonnage).
Personnes : `praticiens`, `nb_praticiens`, `nb_decideurs`, `specialites`.
Contacts : `telephone`, `email`, `site_web`, `source_telephone`, `source_email`, `date_verification_contact`, `confiance_contact` (A : source officielle ; B : site du cabinet ou vérification manuelle sourcée, v4.6 ; C : autre), `gestionnaire` et `telephone_gestionnaire` (centres de santé, v4.6), `email_mx_ok`. `telephone_2` est retiré du jeu standard (vide dans le RPPS).
Statut et dates : `statut` (nouveau, existant, déménagé, détachée depuis la v4.10 ; depuis la v4.11, « nouveau » = cabinet nouveau seulement, voir section 0), `apparu_le`, `derniere_presence_rpps` (v4.10), `derniere_verification`, `source_et_date`. Depuis la v4.9, un changement d'identifiant RPPS (même praticien, même adresse) ne rend pas une structure « nouvelle » et ne change pas sa date `apparu_le`. Depuis la v4.10, une structure retirée du RPPS dont un décideur reste inscrit en libéral sans structure est livrée avec le statut « détachée », l'adresse de sa dernière présence et la date de cette extraction (`derniere_presence_rpps`). Les structures disparues ne sont pas livrées ; elles sont suivies dans l'historique.
Indicateurs : `est_groupe`, `est_centre`, `a_telephone`, `a_email`, `distance_km` (si rayon), `geocode_ok`.
Événement (v4.13, en tête du fichier) : `evenement`, `priorite`, `que_faire`, `sous_type`, `id_evenement`, `praticien_concerne` (nom seulement), `ancien_cabinet`, `telephone_ancien_cabinet`, `contexte_exercice`, `fiabilite`, `valide_jusqu_au` ; feuille « Changements » (une ligne par événement).

#### Compléments à produire (v4.1 ; en v5.3, les e-mails ne sont plus lus ni livrés et la lecture des sites de cabinets est reportée)

| Donnée | Comment | Priorité |
|---|---|---|
| Téléphone et email de la structure | Reprendre les colonnes de l'extraction (taux **mesurés**, ci-dessus) ; normaliser (+33, format E.164) ; valider la syntaxe puis l'enregistrement MX des e-mails (l'ANS signale quelques adresses mal formatées) | 1 |
| Statut nouveau / existant / déménagé | Différentiel entre extractions archivées | 1 |
| Date d'apparition et dernière vérification | Issues de l'archive quotidienne | 1 |
| Commune vide | Reconstituer à partir du code commune ou du code postal | 2 |
| Coordonnées GPS, distance | Géocodage en lot avec l'API de géocodage de l'État (**à vérifier**), repli sur le code postal pour les lignes non localisées | 2 |
| Doublons et **propagation des contacts** | Regrouper par site (SIRET, sinon adresse normalisée + identifiant de structure) ; propager à toutes les lignes du site un téléphone ou un e-mail présent sur une seule ; compter les **sites distincts** | 1 |
| Score de priorité simple | Taille, type de structure, statut (version élaborée reportée) | 3 |
| SIRET manquant | API Recherche d'entreprises (gratuite, 7 requêtes/s) : nom de la structure ou du praticien + commune + NAF 86.23Z ; n'accepter qu'un résultat **unique, actif**, dont l'adresse géocodée est proche de celle du RPPS (seuil à calibrer) | 1 |
| Téléphone des centres de santé | Jointure FINESS (téléphone, SIRET) ; ne concerne pas les cabinets libéraux | 2 |
| Standard de l'organisme gestionnaire (v4.6) | FINESS – Structures : entité juridique du centre et son téléphone ; colonne séparée, jamais dans `telephone` | 2 |
| Vérification manuelle (v4.6) | `data/contacts-manuels.csv` : site de l'organisme gestionnaire, fichier transmis avec autorisation écrite, retour client ; confiance B ; expiration 6 mois (**hypothèse**) ; **sites des gestionnaires et fichiers : à faire valider par un avocat** | 2 |
| Téléphone manquant (v4.5) | Annuaire santé Ameli (CNAM, Licence Ouverte 2.0, hebdomadaire) : praticien retrouvé par nom, premier prénom et code postal, adresse concordante avec le RPPS ; plusieurs numéros différents = aucun, sauf un seul fixe parmi des mobiles (v4.7) ; adresse RPPS vide : numéro unique du praticien au même code postal (v4.7) ; centres de santé par numéro FINESS ; **réutilisation à faire valider par un avocat** | 1 |
| E-mail et site web des cabinets | Lecture des pages « contact » et « mentions légales » des sites ; **seulement après avis juridique** ; test sur un échantillon du département pilote ; robots.txt, 1 requête/s par domaine ; aucune adresse nominative ou devinée | 3 |

**À ne pas chercher à compléter :** les SIRET de dentistes en nom propre masqués par la diffusion partielle de Sirene (limite structurelle), spécialité (peu renseignée par nature), adresses MSSanté (exclues), matériel du cabinet (non disponible en données ouvertes).


#### Degré de correction avec des sources gratuites (attendu en v4.1, mesuré en Phase A le 22/11/2026)

| Étape gratuite | Effet attendu (v4.1) | Mesuré (sites distincts, 21 / 23 / 69) |
|---|---|---|
| Dédoublonnage et propagation intra-site | Gain de téléphones et d'e-mails, non chiffré | Aucun gain par site ; au niveau des structures, +123 téléphones et +41 e-mails (France). Propagation seulement entre structures liées (même SIRET, ou même adresse et un praticien commun) |
| SIRET par l'API Recherche d'entreprises | De 62 % à environ 85–90 % ; plafond : dentistes en nom propre masqués | 54 → 89 % / 29 → 68 % / 68 → 92 % ; 313 SIRET acceptés, 55 structures écartées pour opposition à la diffusion commerciale ; seuil de concordance d'adresse : **hypothèse** ; 8 contrôles manuels sur 8 corrects |
| FINESS pour les centres de santé | Téléphone et SIRET des centres seulement (une analyse secondaire du 02/11/2026 relève un téléphone sur 84 % des structures FINESS) | **0 téléphone, 0 SIRET** ajoutés : les centres sans valeur RPPS n'en ont pas dans FINESS |
| Validation MX et numérotation | Retire les valeurs invalides, n'en ajoute pas | Retire très peu (France : téléphone 19,9 → 19,8 % des sites) |
| Lecture des sites de cabinets (après avis juridique) | E-mail de 4,4 % à environ 15–25 % ; les vendeurs de fichiers affichent 16–18 % | Non testé (avis juridique d'abord) ; **hypothèse** |
| Téléphone avec les seules sources gratuites | **Inconnu** ; 55–70 % annoncés avec une API payante, non retenue au lancement | 13,4 % / 17,9 % / 42,3 % : **aucun gain** ; sous le seuil de recadrage en 21 et 23 |
| FINESS – Structures, flux quotidien (v4.6, mesuré le 23/11/2026) | Non prévu | +1 téléphone de centre (France) ; standard du gestionnaire pour 1 101 centres, **non compté** |
| ROR, données publiques (v4.6) | Non prévu | 3 centres dentaires sur 145 en PACA, 0 en Bourgogne-Franche-Comté : écarté |
| Annuaire santé Ameli (v4.5, mesuré le 23/11/2026) | Non prévu en v4.1 | **66,5 % / 85,7 % / 88,4 %** ; France 19,8 → 77,4 % (78,4 % en v4.7) ; numéro identique au RPPS dans 88,4 % des 3 016 cas comparables ; avis juridique avant toute vente |

**Hors périmètre (v4.1) :** API payantes (societe.com, Pappers) avant avis juridique sur la revente des contacts ; Google Places (seul l'identifiant du lieu est stockable) ; Pages Jaunes, Doctolib et annuaire de l'Ordre ; OpenStreetMap (licence ODbL, partage à l'identique) ; adresses nominatives devinées ; boîtes MSSanté.

**Mise à jour des contacts pour tous les clients :** base officielle quotidienne ; **retours des clients** (numéros faux, cabinets fermés, oppositions) réinjectés dans le fichier maître ; contrôles techniques sans contact (syntaxe, format, enregistrement MX) ; pas de mélange avec des fichiers achetés dont la licence interdit la revente ; la lecture des sites de cabinets n'est ajoutée qu'après avis juridique. Email et téléphone sont livrés **à tous les clients quand ils existent**, avec leur source et un rappel de conformité ; l'absence de contact est indiquée.

**Indicateurs de qualité :** % de lignes avec téléphone et email **par source**, % de SIRET retrouvés, % d'e-mails valides (MX), taux de retours d'erreur, ancienneté moyenne des lignes.

### 3.5 Cadence et fraîcheur

**Principe :** le traitement est **quotidien** et **incrémental** ; la **livraison** suit le rythme choisi par le client. **v5.3 :** les signaux restent quotidiens ; le rapport de zone et la newsletter sont mensuels ; le jeu de production est recalculé à chaque traitement (section 3.6).

- L'ANS indique que les données de l'Annuaire Santé sont mises à jour quotidiennement, mais précise que la fréquence dépend de la source des données. **Mesuré le 24/11/2026 :** les extractions sont publiées sur data.gouv.fr **66 jours sur 80** (04/09 → 22/11/2026), sans calendrier régulier, avec jusqu'à 3 jours d'écart, le plus souvent entre 11 h 30 et 13 h 50 UTC, parfois le soir ; chaque publication remplace la précédente, sans versions conservées ([historique d'activité](https://www.data.gouv.fr/api/1/activity/?related_to=69025e6c73d1f9b79ca3c365)). Aller plus vite qu'une fois par jour n'apporte rien ; aller plus lentement fait perdre de la fraîcheur et de la précision sur la date d'apparition.
- Les extractions sont des extractions « stock » : elles contiennent toutes les données, sans fichier de différences. Le calcul des changements est à votre charge.
- Depuis le 02/11/2026, les extractions sont accessibles uniquement sur data.gouv.fr ; la version ZIP s'arrête fin 2026. **Vérifié le 22/11/2026 (Phase A) :** le pipeline lit les 3 fichiers TXT non zippés. L'API tabulaire de data.gouv.fr (utilisée pour la mesure du 22/11/2026) permet aussi des comptages sans télécharger le fichier d'environ 833 Mo.

| Tâche | Fréquence |
|---|---|
| Téléchargement et détection de changement (date amont, puis taille et sha1 publiés par data.gouv.fr) | Vérification toutes les 2 h ; téléchargement seulement si nouvelle publication (v4.8) |
| Normalisation, différentiel, événements | Quotidienne, sur les lignes modifiées |
| Géocodage et validation des contacts | Immédiate pour les lignes nouvelles ou modifiées ; contrôle complet mensuel |
| Correction gratuite (SIRET, FINESS, MX) | Sur les lignes nouvelles ou modifiées, dans la limite des débits des API (7 requêtes/s pour l'API Recherche d'entreprises) ; passe complète mensuelle |
| Alertes | Évaluées juste après le traitement quotidien, envoyées le jour même |
| Abonnements | Au rythme choisi, construits à la volée à partir de l'historique |
| Achat ponctuel | Sur l'état du jour, avec la mention « données du [date] » |

**Promesse commerciale (hypothèse à tester) :** « jusqu'à 24 à 48 heures après la publication de l'ANS ». Le délai d'inscription à l'Ordre n'est pas connu. Heure de publication et cadence de BODACC, FINESS et Sirene : non vérifiées.

**Archivage :** conserver chaque jour le sous-ensemble des chirurgiens-dentistes (volume réduit, **hypothèse**) et le fichier brut complet une fois par mois. Archiver **plus souvent que l'on ne livre** permet de dater l'apparition (« apparu entre le 3 et le 10 décembre »). **Machine éteinte ou arrêt en cours de téléchargement (v4.8) :** au redémarrage, la publication du moment est archivée et l'historique reprend à partir de la dernière extraction valide ; les publications parues pendant l'arrêt sont perdues (data.gouv.fr ne les garde pas), ce qui ne coûte que la précision des dates et les événements brefs. La couverture des publications est mesurée à chaque archivage à partir de l'historique d'activité de data.gouv.fr.

### 3.6 Architecture technique et robustesse

#### Couches

```text
Sources : RPPS (data.gouv.fr) · FINESS · BODACC · Sirene, BAN
        │
Ingestion et archivage       snapshots datés, jamais écrasés
        │
Normalisation et enrichissement   doublons, commune, GPS, SIRET, contacts, sources
        │
Base : table courante + historique des changements
        │
Moteur de segments  ◄── Configurateur (aperçu et prix)
        │
Modes : achat ponctuel · abonnement · alerte
        │
Livraison, facturation, conformité   fichier, paiement, liste d'opposition
```

#### Spécification de segment (exemple, schéma versionné)

```json
{
  "version": 1,
  "zone": {"type": "rayon", "code_postal": "21000", "km": 40},
  "periode": {"type": "apparus_entre", "du": "2026-11-01", "au": "2026-11-30"},
  "filtres": {
    "types_structure": ["societe", "groupe", "centre"],
    "taille_min": 2,
    "statuts": ["nouveau", "demenage"],
    "avec_telephone": true,
    "avec_email": false,
    "exclure_specialites": ["ODF"]
  },
  "colonnes": "standard",
  "format": "csv",
  "mode": {"type": "alerte", "frequence": "quotidienne"}
}
```

Les autres types de zone sont `departements` (liste de codes), `region` et `national` (licence). Les trois modes partagent cette spécification : ponctuel = exécution unique ; abonnement = exécution planifiée (fichier complet ou changements) ; alerte = exécution planifiée sur les événements depuis la dernière livraison, envoi seulement si le résultat n'est pas vide.

#### Modèle de données (tables principales)

| Table | Rôle |
|---|---|
| `snapshot` | Extraction datée : source, empreinte, nombre de lignes |
| `structure`, `praticien`, `praticien_structure` | État courant normalisé, avec `first_seen`, `last_seen`, statut |
| `evenement` | Changement détecté : nouveau cabinet, rattachée et changement administratif (v4.11), nouveau praticien, succession (v4.9), déménagé, détachée (v4.10), disparu, contact modifié, avec les deux extractions qui l'encadrent |
| `ids_vus` | Tous les identifiants déjà observés (évite de présenter un retour comme un nouvel installé) |
| `geo_commune` | Commune, département, région, coordonnées (zones et rayon) |
| `enrichissement` | Valeur ajoutée à une structure : champ, valeur, **source**, méthode, date, confiance (A/B/C). Sépare la donnée d'origine RPPS de la donnée enrichie |
| `client`, `commande`, `abonnement` | Clients, spécifications, version du schéma, extraction utilisée, prix, prochain envoi |
| `livraison`, `livraison_ligne` | Journal : fichiers livrés, empreinte, cabinets déjà envoyés (anti-doublon des alertes) |
| `opposition` | Personnes ou structures à ne plus contacter, appliquée à chaque export |
| `droits_formule` | Zones, filtres et volumes autorisés par formule |

#### Garde-fous de robustesse

1. **Contrôles avant publication :** fichier conforme à la taille et à la somme sha1 publiées par data.gouv.fr (v4.8 ; un écart bloque l'archivage, sauf si deux téléchargements complets donnent le même fichier : il est alors archivé avec la mention « discordant »), nombre de lignes cohérent, chute anormale bloquante, schéma de colonnes toléré (l'ANS peut en ajouter).
2. **Délai avant « disparu » :** 3 extractions consécutives d'absence (**hypothèse**). Comme l'ANS ne publie pas tous les jours (v4.8), cela représente 3 à 6 jours calendaires environ. Depuis la v4.9, une structure n'est « disparue » que si **aucune autre ne la reprend** : l'ANS change parfois l'identifiant d'un cabinet ou le scinde en une structure par praticien ; la reprise (même praticien décideur, nouvelle structure dans les 3 extractions ou structure existante à la même adresse) est un événement « succession », pas une disparition suivie d'une apparition. Depuis la v4.10, une structure dont un décideur reste inscrit en libéral **sans structure** (ou avec une ligne vide) est « détachée », pas disparue. Elle reste livrée avec son adresse de dernière présence. Si le décideur est rattaché plus tard à une nouvelle structure, c'est une succession, quel que soit le délai. Elle ne devient « disparue » que lorsque sa ligne sans structure prend fin sans rattachement. Depuis le 26/11/2026, le détail d'un « disparu » dit ce que deviennent ses décideurs (ses praticiens s'il n'en a pas) : toujours libéral ailleurs, salarié seulement, ou plus aucune activité au RPPS ; le RPPS ne donne pas la cause (retraite, vente, changement de lieu). Depuis la v4.11, une structure jamais vue n'est un « nouveau cabinet » que si un praticien y devient décideur libéral à une adresse où il ne l'était pas ; sinon elle est « rattachée » (un décideur était libéral sans structure la veille) ou « changement administratif » (décideur déjà décideur à la même adresse), et livrée « existant ». « Nouveau praticien » : absent de toute ligne du RPPS auparavant.
3. **Table des identifiants vus :** un professionnel qui se réinscrit à son ordre réapparaît dans le RPPS ; il ne doit pas être traité comme nouveau.
4. **Journal de livraison et idempotence :** une alerte ne renvoie jamais le même cabinet ; un traitement relancé après une panne ne crée pas de doublons.
5. **Surveillance :** alerte pour l'auteur si la dernière extraction archivée a 5 jours ou plus (écart le plus long observé : 3 jours sans publication, v4.8 ; seuil **hypothèse**) ou si le dernier archivage a échoué ; état visible (« dernière extraction le … »).
6. **Reproductibilité :** chaque fichier livré porte l'identifiant de commande, la date de l'extraction et la version de la spécification.
7. **Tests sur un jeu réel** (extrait de la Côte-d'Or) pour le différentiel, les zones et le rayon.
8. **Enrichissement prudent :** colonnes d'origine RPPS séparées des colonnes enrichies (le code des relations entre le public et l'administration interdit d'altérer ou de dénaturer les données publiques) ; rapprochement automatique accepté seulement sur résultat unique et adresse concordante ; limites de débit, robots.txt et pause entre requêtes respectés ; valeur douteuse = non livrée.

#### Principes du backend

- **Noyau complet, fonctions limitées :** les capacités (zones, filtres, modes, prix, journal, opposition) sont construites une fois ; les fonctions exposées dépendent de la formule (section 3.3).
- **API d'abord, documentée automatiquement :** documentation d'API générée à partir du code (le frontend la lit directement, un outil sans code aussi), plus un **README** qui décrit les concepts, des exemples complets de spécification, les codes d'erreur, les limites d'usage, la cadence et la conformité. Un README seul se périme.
- **Opérations principales :** aperçu de segment (comptage, prix, échantillon masqué), création de commande, téléchargement par lien signé à durée limitée, création d'abonnement ou d'alerte, état du système, liste des zones, droits de la formule.
- **Commande en ligne d'abord :** les mêmes opérations sont disponibles par scripts (`ingest`, `diff`, `preview`, `export`, `run-alerts`), ce qui permet de vendre avant d'avoir un frontend.
- **Schéma de spécification versionné** : les anciennes commandes restent lisibles.

#### Frontend (par étapes)

| Étape | Contenu |
|---|---|
| 0 | Formulaire simple (Google Forms ou Tally) qui produit la spécification ; l'auteur lance les scripts ; lien de paiement |
| 1 | Formulaire web avec aperçu et prix automatique, paiement en ligne |
| 2 | Abonnements et alertes planifiés |
| 3 | Espace client en libre-service, seulement si les ventes le justifient |

#### Stack (pistes, à valider)

Python (libphonenumber pour les téléphones, Base Adresse Nationale pour les adresses) ; fichiers Parquet avec DuckDB pour les données ; Postgres ou SQLite pour clients, commandes et spécifications ; Stripe (paiement ponctuel et abonnements ; 2,8 % + 0,25 € pour une carte d'entreprise, 1,5 % + 0,25 € pour une carte EEE standard) ; tâches planifiées ; stockage de fichiers avec liens signés ; facturation compatible facture électronique (réception obligatoire depuis le 01/09/2026, émission pour les TPE au 01/09/2027) ; micro-entreprise (plafond 83 600 €, franchise de TVA jusqu'à 37 500 € ; pistes, pas un conseil).

#### Production (v5.3)

Les traitements tournent en local ; à chaque traitement terminé, seul le **résultat final** est publié en production, sous la forme d'un **dossier de fichiers Parquet** (structures livrables, signaux dans leur durée de conservation, indices par commune, agrégats, référentiel des communes, manifeste). Aucun nom, aucun numéro RPPS en clair, aucun fichier brut. Le dossier est recalculé en entier et remplace le précédent : une donnée qui a dépassé sa durée n'est plus dans le jeu publié. Envoi par des cibles configurables (dossier, Google Cloud Storage, BigQuery, serveur SSH ; région de l'UE), contrôles avant publication et bascule atomique. L'application de production (Nuxt, Firebase App Hosting) est une autre application, développée plus tard ; elle lira seulement ce dossier. Rien n'est publié avant le GO (`plans/plan-conformite-rgpd-v5.md`, R15).

| Base de production | Contenu | Durée |
|---|---|---|
| État actuel des structures | Structure, adresse, téléphone, rattachements ; numéro RPPS pseudonymisé, aucun nom | Tant que la structure figure dans les sources, puis 3 mois |
| Événements détaillés | Installation, reprise, nouvelle adresse, deuxième site, nouveau praticien, société créée | 180 jours (installation, reprise), 120 jours (deuxième site, nouveau praticien), 90 jours (nouvelle adresse) ; **plafond de 12 mois** |
| Agrégats | Créations, reprises et départs par commune, mois et type | Sans limite (aucune donnée personnelle, comptes publiables seulement) |
| Liste d'opposition | Identifiant interne minimal | Pendant toute l'activité |
| Journal de livraison | Qui a reçu quelle ligne, et quand | 5 ans |
| Données chez le labo | Licence de 12 mois ; prospects 3 ans après leur dernier contact | Contrat |

Durées : **hypothèses** du document de l'auteur, à faire valider par un avocat.

### 3.7 Contenus et documents minimaux

| # | Document | Format | Contenu minimal |
|---|---|---|---|
| C1 | **Modèles de courriers et d'e-mails du labo** | Texte modifiable + PDF | Écrits pour le labo, envoyés par lui : nouvelle structure, cabinet de groupe, centre de santé. Délais, qualité, flux numérique, prix ; **aucune offre d'essai, aucun cadeau, aucun avantage**. Mention d'information (sources citées), moyen d'opposition |
| C2 | **Tableau de suivi** | Tableur | Structure, statut, date du dernier contact, canal, prochaine relance, opposition reçue ; résultats en **listes fermées**, aucun texte libre sur une personne ; aucun pixel de suivi |
| C3 | **Page « Réglementation et bon usage des données »** | Page publique statique | Sources, finalités, base légale, destinataires, durées, formulaire d'opposition en un clic ; distinction personne morale et personne physique ; plages d'appel ; usages interdits ; répartition des responsabilités (section 3.14) |
| C4 | **CGV et licence d'usage** | PDF | Finalité unique, interdictions (revente, rediffusion brute, sous-licence, croisement, enrichissement), information au premier contact, remontée des oppositions sous 72 h, appels humains seulement, purge à l'échéance, audit, résiliation |
| C5 | **Contrat de sous-traitance (art. 28)** | PDF | Veille clients, audit et tournées, avec clause d'étanchéité vis-à-vis de la base maître |
| C6 | **Veille réglementaire** | Digest mensuel | Information générale, datée et sourcée, jamais de conseil juridique individuel (loi n° 71-1130, art. 54) |
| C7 | **Devis / facture / lien de paiement** | PDF | Compatible facturation électronique |

**À valider avant la première vente :** C3, C4, C5, registre des traitements, test de mise en balance, note art. 14.5.b et AIPD, par un avocat (section 3.14).

### 3.8 Prix (hypothèses à tester)

| Composant | Prix | Justification |
|---|---|---|
| **Essentiel** | **29 € HT/mois** | Hypothèse ; quatre usages par mois même sans signal |
| **Pro** (tournées, marchés publics, fiches de visite) | **49 € HT/mois** | Hypothèse ; part de Pro retenue : 35 % |
| Abonnement annuel | Deux mois offerts | Hypothèse ; durée et rétention |
| Offre entreprise de veille clients | ≈ 200 à 800 €/mois selon le nombre de cabinets suivis | Hypothèse ; sous-traitance art. 28 |
| Nettoyage ponctuel de fichiers clients | 0,10 à 0,30 € par ligne, minimum 49 à 99 € | Hypothèse ; porte d'entrée vers l'offre entreprise |
| Fichier de zone seul | 39 à 79 € | Hypothèse ; reprend les paliers de la v4.2 en sites distincts |
| Étude de zone | 79 à 149 € | Hypothèse |
| Rapport transmission | 149 à 249 € | Hypothèse |
| Licence mandataire | 150 €/mois | Hypothèse |

**Principe :** on vend de l'**usage**, pas du volume de données. La règle de la v4 (« le prix dépend de la taille du périmètre et du mode ») ne vaut plus que pour le fichier de zone seul. **Garantie de volume** : moins de 3 signaux dans le trimestre donne le trimestre suivant offert ou une extension du rayon. **Repères** : fichiers nationaux à 79–99 € (d'après le rapport de recherche), easyfichiers dès 0,05 €/contact avec un minimum de 79 € ; aucun prix publié pour un service d'usage mensuel destiné aux labos. **Point faible :** le consentement à payer un usage mensuel non lié aux signaux reste à prouver.

### 3.9 ROI (pour le client)

Le ROI vient toujours des **cabinets gagnés ou gardés** ; la veille clients et les tournées ajoutent un gain de temps non chiffré.

| Calcul | Essentiel (348 € HT/an) | Pro (588 € HT/an) |
|---|---|---|
| Marge d'un cabinet gagné à 35 % (11 400 €/an × 35 % ≈ 3 990 €, **hypothèses**) | **0,09 cabinet par an** | **0,15 cabinet par an** |
| À 15 % de marge (≈ 1 710 €) | 0,20 cabinet par an | 0,34 cabinet par an |
| À 7,6 % de marge (≈ 866 €, marge nette observée dans un labo) | 0,40 cabinet par an | 0,68 cabinet par an |

**Fragilités (inchangées) :** les 11 400 €/an correspondent à un seul cas de presse, pas à une moyenne ; la marge de 35 % n'est pas sourcée. La bonne mesure est la **marge sur coûts variables d'un cabinet additionnel** : à demander au gérant pendant les conversations.

### 3.10 Positionnement concurrentiel

| Acteur | Offre vérifiée | Différence avec le projet |
|---|---|---|
| [Woxup](https://woxup.fr/professionnels-sante) | Annuaire commercial de 1,08 million de professionnels ; croisement RPPS, Ameli, FINESS, SIRET ; exports et API payants pour la prospection B2B | Données nominatives ; pas de signaux par zone ni d'usage métier pour les labos |
| [MonSuiviMédical](https://monsuivimedical.fr) | Annuaire public (RPPS, Ameli), liens commerciaux vers des services pour professionnels de santé | Destiné aux patients ; données nominatives |
| [OuConsulter](https://ouconsulter.fr), [infirmiers.fr](https://infirmiers.fr) | Annuaires publics gratuits, simple rediffusion | Aucun usage commercial |
| [Croisement des référentiels santé](https://france-data-mcp.vercel.app/) | Outil open source qui croise 13 référentiels publics | Outil technique, sans offre pour les labos |
| easyfichiers | « + de 47 000 dentistes », critère « Période de Création », dès 0,05 €/contact, minimum 79 € ; cible explicite : laboratoires (consulté le 22/11/2026) | Fichier nominatif ; pas d'usage mensuel |
| ADNMK | 36 000 fiches, veille mensuelle des nouveaux installés ; frais fixes de 150 € HT | Concurrent le plus proche de la veille ; nominatif |
| Génération Prospects, Fichiers des professionnels | Fichiers nationaux à 79,63 € HT et 99 € (d'après le rapport, non vérifié) | Volume, pas d'usage |

**Réutilisations du RPPS.** Le jeu compte **28 réutilisations déclarées** au 20/12/2026 ; aucune ne vend de signaux d'installation à des fournisseurs ([page des réutilisations](https://www.data.gouv.fr/datasets/annuaire-sante-extractions-des-donnees-en-libre-acces-des-professionnels-intervenant-dans-le-systeme-de-sante-rpps/reuses_and_dataservices)). Ces déclarations ne sont vérifiées ni par data.gouv.fr ni par l'ANS : elles montrent des pratiques, pas leur conformité.

**Positionnement v5.3 :** « le pilotage commercial de votre zone, chaque mois : ce qui s'ouvre, ce que deviennent vos clients et vos concurrents, vos visites et vos tournées, sans traiter de données personnelles ». La différence porte sur l'**usage mensuel**, la fraîcheur et la **conformité comme argument**, pas sur le volume.

### 3.11 Revue adversariale

| Risque | Niveau | Mesure |
|---|---|---|
| Consentement à payer 29 ou 49 €/mois | Élevé | Préventes sur l'abonnement, deux formules côte à côte, inversion du risque (essai, garantie, résiliation libre) |
| Rareté des signaux, mois vides (22 à 37 % de mois sans signal pour 1 à 1,5 signal par mois, **calcul du document de l'auteur**) | Élevé | Socle d'usage mensuel, rayon adaptatif, digest trimestriel, garantie de volume |
| Temps d'une personne seule (≈ 1 600 h/an), qui plafonne les revenus avant la demande | Élevé | Agents IA sur les tâches répétitives, pistes classées par revenu par heure, apporteur d'affaires ou associé commercial |
| L'absence de nom de praticien dissuade les labos | Moyen | Question posée pendant les 30 conversations ; argument : le commercial appelle le cabinet ; envoi d'information limité aux installations individuelles réintroductible plus tard |
| Un annuaire commercial existant (Woxup) ajoute des alertes d'installation | Moyen | Avancer vite sur l'usage métier mensuel et sur la conformité comme argument |
| Désabonnement | Moyen | Tournées (usage quotidien), abonnement annuel, relance si moins de 4 usages par mois, mesure dès 20 clients |
| Concentration sur trois paris (abonnement, veille entreprise, licence aux industriels : ≈ 68 % du CA de base en année 3) | Moyen | Pilote payant à ≈ 5 000 € auprès d'un distributeur avant d'investir ; premier client entreprise visé avant le 6e mois |
| Dépendance à un partenaire hôte ; erreur d'un agent IA | Moyen | Plusieurs hôtes, contrat non exclusif, message relu ; relecture humaine systématique, sources citées |
| Requalification de la dénomination « SELARL du Docteur X » en donnée personnelle | Faible à moyen | Dénomination livrée telle que publiée, sans donnée de la fiche RPPS individuelle ; v5.4 : sans avis d'avocat, risque accepté (D17) |
| Réidentification par les indices communaux | Faible à moyen | Seuil de 3, regroupement à l'intercommunalité puis au département |
| Ambiguïté « rediffusion » de la Charte RPPS face aux CGU de 2024 | Moyen | v5.4 : pas de courrier à l'ANS (D17) ; aucune donnée nominative livrée, réutilisation déclarée, page publique ; arrêt de la brique et avis juridique si l'ANS se manifeste |
| Exactitude des déductions (« à confirmer » juste une fois sur deux) | Moyen | « À vérifier » jamais livré, formulations neutres, 100 vérifications par type |
| Archive locale conservée sans limite | Principal risque juridique résiduel | Copie pseudonymisée, date de suppression à fixer avant la mise en ligne, chiffrement en attendant |
| Plainte d'un praticien | Faible | Aucune donnée nominative livrée, opposition en un clic, registre et test de mise en balance prêts ; v5.4 : avis juridique pris à ce moment-là |
| Marché des labos en recul (−6,2 %), transmissions nombreuses | Moyen | Rapport transmission, alertes concurrents fermés ou cédés |
| Dépendance aux sources publiques (cadence, format) | Faible | Surveillance de fraîcheur par source, alertes de silence |

**Conclusion :** aucun critère fatal. v5.4 : le risque juridique n'est plus levé avant la vente, il est **accepté** (D17). Le risque principal reste commercial : c'est le **consentement à payer pour un usage mensuel**, à prouver par les préventes. **Ce qui tient** : données gratuites et publiques, valeur dans le traitement et l'usage, coût marginal quasi nul par abonné, conformité qui devient un argument. **Ce qui reste fragile** : prix, rétention et volume réel de signaux sur 12 mois, non mesurés. **ADAPTER ; GO sous conditions.**

### 3.12 Périmètre : lancement, puis plus tard

| Avant les préventes (points 1 à 5) | Pendant les conversations, en local (points 6 à 14) | Après le GO (points 15, 16 et mise en ligne) | Exclu |
|---|---|---|---|
| Pipeline mis en conformité ; portrait chiffré de zone ; audit du fichier clients et veille clients ; signaux de structures et indices communaux ; rapport de zone mensuel | Flux Sirene, RNE, BODACC ; alertes concurrents ; newsletter ; veille réglementaire et modèles ; simulateur ; planificateur ; tournées ; marchés publics ; fiches de visite ; construction du jeu de production | Publication du jeu Parquet, application Nuxt de production, intégrations entreprise, facturation annuelle, garantie de volume automatisée, licence mandataire | Données nominatives de praticiens, courriers aux praticiens, documents MDR, logiciel de gestion de labo, prise de rendez-vous, lecture des sites de cabinets (sans AIPD dédiée) |

**Feuille de route** (`plans/plan-conformite-rgpd-v5.md`) : phase A avant les préventes (lots R0 à R5, plus le dossier juridique) ; **porte 1** : réponse écrite de l'ANS et avis de l'avocat, **levée en v5.4** (D17 : vente manuelle sans attendre, lot V) ; phase B pendant les conversations, en local (R6 à R14) ; **porte 2** : GO commercial (≥ 3 préventes sur 30) ; phase C après le GO (production, R15 à R17). Le temps de développement des nouvelles briques est estimé à environ 12 semaines (**hypothèse**).

### 3.13 Plan de première vente

- **Gérants de labos :** liste tirée de la page locale « Recrutement » (Sirene, IDCC 0993 et code 32.50A), LinkedIn, annuaires de labos, délégués régionaux UNPPD. Premier contact : le **portrait chiffré** de leur zone (des comptes seulement, aucune donnée personnelle), puis la proposition d'un **échange de 20 minutes** (réponse « oui »). Aucun fichier de cabinets n'est envoyé (fait dans le code le 21/12/2026).
- **Preuve de qualité :** l'**audit du fichier clients**, sous contrat art. 28 même gratuit (modèle non relu par un avocat, D17) ; puis l'essai de 30 jours sous licence.
- **Newsletter :** les labos de la page Recrutement sont invités à s'inscrire dans le premier message, jamais inscrits d'office.
- **Partenaires hôtes :** fournisseurs, éditeurs, revues, syndicats qui recommandent l'offre à leurs propres clients contre 20 à 30 % des revenus la première année (**hypothèse**) ; aucune liste échangée.
- **Questions des 30 conversations :** comment avez-vous gagné vos cinq derniers cabinets ? Quelle zone, et combien de cabinets clients suivez-vous ? Que vaut un cabinet pour vous (CA et marge) ? Organisez-vous des tournées de livraison ? Répondez-vous aux marchés publics ? Entre Essentiel à 29 € et Pro à 49 €, lequel prendriez-vous, et pourquoi ? L'absence de nom de praticien vous gêne-t-elle ?
- **Offre d'ouverture :** les labos testeurs auront ensuite 50 % de réduction (premier courriel de l'auteur), sans garantie de résultat.

### 3.14 Risques juridiques

La prospection B2B des chirurgiens-dentistes à partir des données ouvertes est possible sur la base de l'intérêt légitime ; la CNIL cite elle-même la prospection des professionnels de l'Annuaire Santé ([recommandations du 06/2024](https://www.cnil.fr/sites/default/files/2024-06/recommandations_reutilisateurs_donnees_publiees_sur_internet.pdf)). Sans courrier, la condition retenue est de **ne livrer aucune donnée nominative de praticien** : d'après la lecture de l'auteur, la CNIL n'admet l'information publique seule que pour la simple rediffusion de registres, pas pour des signaux nominatifs croisés destinés à la prospection ([CNIL, annuaires en ligne](https://www.cnil.fr/fr/reutilisation-de-donnees-par-des-annuaires-en-ligne-quels-droits-pour-les-professionnels-concernes) ; [WP260](https://www.cnil.fr/sites/default/files/atoms/files/wp260_guidelines-transparence-fr.pdf)). Tout ce qui suit devait être validé par un avocat ; **v5.4** : l'auteur lance sans cette validation (décision D17, risque accepté). Ce n'est pas un avis juridique.

**Rôles.** Fichier, signaux, alertes, rapport de zone : l'auteur est responsable de traitement pour la constitution et la commercialisation ; chaque labo est responsable distinct de sa prospection. Veille clients, audit et tournées : le labo est responsable de traitement, l'auteur son sous-traitant (art. 28) ; la liste des clients ne sert jamais à enrichir la base maître. Licence mandataire : le labo final reste destinataire, l'agence est sous-traitante du labo. DPO : désigner un DPO externe mutualisé, ou documenter pourquoi l'art. 37 ne s'applique pas.

**Documentation avant la première vente.** Registre des traitements ; test de mise en balance par brique ; note justifiant l'exception des efforts disproportionnés (art. 14.5.b) pour le traitement interne (différentiel pseudonymisé, aucune livraison nominative, information publique) ; AIPD (croisement de sources à grande échelle, [liste CNIL](https://www.cnil.fr/sites/cnil/files/atoms/files/liste-traitements-aipd-requise.pdf)), avec la méthode de fiabilité ; outil conseillé : le logiciel PIA de la CNIL.

**Information des praticiens (art. 14), sans courrier.** Aucun courrier ni e-mail individuel ; e-mails du RPPS non stockés ; page publique distincte des CGU, bien référencée ; réutilisation déclarée sur data.gouv.fr (RPPS, Ameli, Sirene) ; chaque labo délivre sa propre mention au premier contact, selon le modèle fourni ; aucune rediffusion brute de données nominatives du RPPS, même à la demande d'un labo. La page « Réglementation et bon usage des données » est publiée, avec les mentions légales et les CGV, avant le premier signal livré (décision D11 ; la relecture de l'avocat est abandonnée par D17 ; v5.4 : reportée après les premières conversations, le courriel de l'auteur sert de contact d'opposition en attendant, section 0) : personne morale et personne physique, source à citer, retrait sous 48 heures de toute personne qui s'oppose, plages d'appel (8 h–20 h en semaine, 9 h–20 h le samedi, jamais le dimanche ni les jours fériés), usages interdits, répartition des responsabilités.

**Opposition et exclusions.** Liste commune minimale (identifiant interne), appliquée à chaque export et propagée à tous les destinataires (art. 19) grâce au journal de livraison ; oppositions remontées par les labos sous 72 heures. Exclus d'office : unités Sirene en diffusion partielle ou opposées à la diffusion commerciale, numéros des praticiens disparus de l'annuaire Ameli.

**Conservation.** Base de production et durées : section 3.6. Une donnée qui dépasse sa durée est réellement supprimée ou agrégée ; les sauvegardes et les journaux suivent les mêmes durées. **Archive locale** : conservée sans limite par décision de l'auteur ; non conforme au principe de limitation de la conservation (art. 5.1.e), qui s'applique aussi au local. Option retenue (décision D12) : une copie dont noms et prénoms sont retirés et dont le numéro RPPS est remplacé par un identifiant haché avec une clé secrète (conservation à des fins statistiques, art. 89, à documenter), lue par tous les traitements ; date de suppression de l'archive nominative **à fixer** avant la mise en ligne ; disque et sauvegardes chiffrés en attendant.

**Contrats.** CGV et licence (C4), contrat art. 28 (C5), limitation de responsabilité pour la veille réglementaire et les modèles (C6). **Partenaires hôtes** : contrat avec part des revenus, durée, code de suivi ; l'hôte écrit à ses propres clients sous sa responsabilité ; aucune liste échangée ; message relu par l'auteur. **Prestataires d'IA** : sous-traitance, hébergement dans l'UE, aucun entraînement sur les données, inscription au registre et à l'AIPD ; aucune publication sans relecture humaine ; un assistant destiné aux clients dit qu'il est une IA (règlement européen sur l'IA).

**Téléphone.** Le consentement préalable en vigueur depuis le 11/08/2026 vise les consommateurs ; un dentiste appelé sur la ligne de son cabinet au sujet de son activité relève de l'intérêt légitime : identité de l'appelant, information, opposition ([CNIL](https://www.cnil.fr/fr/prospection-commerciale-par-telephone-hors-automate-dappel-quelles-sont-les-regles)).

**Newsletter.** Inscription volontaire avec double confirmation ; lien de désinscription ; aucun pixel ; outil d'envoi hébergé dans l'UE ; chiffres agrégés et personnes morales seulement ; un labo en entreprise individuelle n'y est jamais nommé.

**Anti-cadeaux.** Les labos ne peuvent offrir aucun avantage aux dentistes (art. L1453-1 et s. CSP ; arrêté du 07/08/2020). Les modèles parlent de délais, qualité, flux numérique et prix ; jamais de « premier cas offert » ni de scanner « mis à disposition » gratuitement. Une remise de bienvenue n'est défendable que facturée, dans une convention commerciale écrite (à faire valider par le conseil du labo). Aucun livrable n'est conçu pour être remis gratuitement à un cabinet.

**Concurrence.** Le simulateur 100 % Santé n'affiche que les honoraires limites publics et les coûts propres du labo ; jamais de grille recommandée ni d'agrégation des prix des abonnés. **MDR.** L'outil ne fabrique pas, n'émet aucune déclaration annexe XIII et ne se présente pas comme personne chargée de veiller au respect de la réglementation.

**Lignes rouges.**

1. Aucun nom, prénom, numéro RPPS ni adresse précise d'un chirurgien-dentiste personne physique (exercice individuel, collaborateur, associé, gérant) dans les livrables.
2. Aucun croisement nominatif livré (RPPS, Ameli, Sirene, RNE), aucun score ni profil de praticien.
3. Aucune exploitation des e-mails du RPPS ni de la messagerie MSSanté.
4. Aucune réutilisation des listes clients des labos pour enrichir la base.
5. Aucune donnée nominative d'entrepreneur individuel en diffusion partielle Sirene ou de labo exploité en nom propre.
6. Aucune qualification de « sous-traitant » pour la base commune : l'auteur en est responsable de traitement.

**Points de la v4 toujours valables.** Sanction KASPR (240 000 €, 05/12/2024) contre le moissonnage hors cadre ; droit des bases de données (Pages Jaunes, Doctolib, Google exclus) ; BODACC sans diffusion brute ; OpenStreetMap sous ODbL ; liste de recrutement des labos : opposition à la diffusion commerciale exclue, aucun nom de dirigeant stocké (question n° 23) ; Ameli : finalité d'information des assurés, mobiles non livrés.

**Questions laissées sans réponse** (v5.4, D17 : ni courrier à l'ANS ni avocat ; section 7) : portée de la section 5 de la Charte RPPS (« rediffusion ») sur les données en accès libre ; suffisance de l'information publique quand aucune donnée nominative n'est livrée ; signaux portés par une SCM à l'adresse d'un cabinet de groupe ; livraison de la seule dénomination « SELARL du Docteur X » ; seuil d'anonymat des indices communaux ; exception de l'art. 14.5.b ; archive locale ; noms rendus au labo dans la veille clients (décision D6).

### 3.15 Hypothèses à tester d'abord (par risque décroissant)

1. **Consentement à payer** 29 ou 49 €/mois un usage mensuel, par segment, et part qui choisit Pro.
2. **Usage sans signal** : le labo utilise-t-il le rapport de zone, la veille clients et les tournées les mois sans ouverture ?
3. **Absence de nom de praticien** : dissuade-t-elle les labos ?
4. **Volume de signaux sur 12 mois** par zone (une seule mesure, en décembre) et rayon adaptatif.
5. **Offre entreprise** : nombre de labos multi-sites et intérêt pour la veille clients.
6. **Questions juridiques de la section 3.14** : sans réponse (D17) ; à suivre si un praticien, l'ANS ou la CNIL se manifeste.
7. **Justesse de la fiabilité** sur au moins 100 cas par type d'événement (21 cas à ce jour).
8. **Rétention** et nombre d'usages par mois ; désabonnement réel.
9. **Couverture dégradée** de quatre régions : retard de saisie ou réalité ?
10. **Apport de Sirene, du RNE et de BODACC** : estimé de 164 à environ 280 signaux fiables par mois ; mesuré en v5.4 : environ 93 signaux livrables par mois en France avec Sirene, sans le RNE.

---

## 4. Liste des idées visitées (à copier-coller)

```text
Radar Prescripteurs : alerte mensuelle des nouveaux chirurgiens-dentistes via comparaison des extractions RPPS (devenu le statut « nouveau » du fichier configurable)
Registre des certificats CE, déclarations de conformité et FDS des matériaux pour la documentation MDR annexe XIII (tué : ROI non chiffrable)
Comparateur de prix et d'équivalences des disques zircone et consommables CFAO (non retenu)
Finder de bibliothèques implantaires et Ti-base compatibles exocad/3Shape (probablement fatal : exocad Library Finder gratuit)
Kit de conformité cobalt CMR : étiquetage, justification, information du patient (probablement fatal : usage ponctuel)
Pack de prospection locale + suivi mensuel pour laboratoires de prothèse dentaire (v2 : abandonné car exécution hors du rôle de l'auteur)
Fichier de prospection par département ou rayon + contenus pour labos, agents, freelances et prestataires (v3 : retenu)
Fichier configurable (zone, période, filtres, mode ponctuel/abonnement/alerte), livraison du périmètre complet, traitement quotidien, backend à noyau complet documenté (v4 : retenu, ADAPTER, GO sous conditions)
Veille cessions/rachats de laboratoires de prothèse (63 % des dirigeants envisagent de transmettre selon l'enquête de branche ; 31 % envisagent de vendre selon 3D Dental Labs) (repérée, non évaluée)
Correction gratuite de la qualité des données du fichier (dédoublonnage et propagation, SIRET par API, FINESS pour les centres, validation MX) avec tableau de remplissage et source par valeur (v4.1 : retenu)
Fichier des laboratoires de prothèses dentaires pour leurs fournisseurs (aucun fichier dédié trouvé chez easyfichiers le 22/11/2026) (repérée, non évaluée)
Abonnement de pilotage commercial de zone pour labos (Essentiel 29 €, Pro 49 €), signaux des personnes morales et indices communaux, aucun nom de praticien, aucun courrier (v5.3 : retenu, ADAPTER, GO sous conditions)
Veille clients en offre entreprise pour groupes de labos, en sous-traitance art. 28 (v5.3 : piste 2)
Licence de données de marché agrégées aux industriels et distributeurs dentaires (v5.3 : piste 6, après 2 à 3 références)
Extension du moteur aux autres professions de santé (v5.3 : piste 11, après un modèle dentaire rentable)
```

---

## 5. Revenus : scénarios

Modèle de revenus de l'auteur du 20/12/2026 (`docs/simulation-labo/personas/amelioration-rgpd.md`) : **toutes les valeurs sont des hypothèses, non validées par des ventes**. Prix € HT.

| Hypothèse | Prudent | Base | Optimiste |
|---|---|---|---|
| Nouveaux abonnés par mois (50 % les 3 premiers mois) | 3 | 6 | 10 |
| Part de clients en Pro | 35 % | 35 % | 35 % |
| Désabonnement mensuel | Essentiel 4,5 %, Pro 3,5 % | idem | idem |
| Fichiers seuls à 49 € par mois | 2 | 4 | 6 |
| Études de zone à ≈ 110 € par mois | 1 | 2 | 4 |
| Rapports transmission à ≈ 199 € par mois | 0,3 | 0,5 | 1 |
| Licences mandataires à 150 €/mois | 1 dès le mois 18 | 1, puis 2, puis 3 | 2, puis 4, puis 6 |
| Labos recrutés en 3 ans | ≈ 105 | ≈ 210 | ≈ 345 |

| CA HT, personne seule (scénario base sauf mention) | Année 1 | Année 2 | Année 3 |
|---|---|---|---|
| Abonnements seuls | ≈ 12 400 € | ≈ 28 800 € | ≈ 39 000 € |
| Toutes pistes compatibles avec le temps disponible (plafond ≈ 1 600 h/an) | ≈ 37 000 € | ≈ 92 000 € | ≈ 142 000 € |
| **Chiffre de pilotage** (moyenne prudent / base) | **≈ 26 000 €** | **≈ 70 000 €** | **≈ 109 000 €** |
| Avec partenariats hôtes et agents IA (après partage de revenus et coût des outils) | ≈ 42 000 € | ≈ 114 000 € | ≈ 172 000 € |
| **Chiffre de pilotage avec ces leviers** | **≈ 30 000 €** | **≈ 85 000 €** | **≈ 132 000 €** |

**Lecture.**

- **Écart avec une version nominative (≈ 55 600 € d'abonnements en année 3).** Seules 35 % environ des installations et reprises restent livrables en entier (section 3.4) ; l'hypothèse « structures seulement » retire environ 30 % à tous les scénarios (**estimation, non mesurée**).
- Quatre pistes portent l'essentiel : l'abonnement, la veille clients entreprise, la licence aux industriels et la licence aux éditeurs. La somme brute des 25 pistes (≈ 256 000 € en année 3) n'est pas atteignable seul : le temps plafonne avant la demande. Les coûts fixes (≈ 5 000 à 8 000 €/an) ne sont pas déduits de ces CA.
- **Coûts compris dans le net** : frais Stripe (2,8 % + 0,25 € par paiement), DPO externe 600 €/an, assurance RC pro 400 €/an, hébergement et outils ≈ 600 €/an, avocat 2 500 € la première année ; aucun courrier. Abonnements seuls, net de l'année 3 avant cotisations sociales et impôt : ≈ 16 900 € (prudent), 36 000 € (base), 62 600 € (optimiste). Le temps de développement (≈ 12 semaines) n'est pas compté.
- **Sensibilité.** Avec 20 % de Pro, le CA d'abonnements de l'année 3 (base) est d'environ 35 700 € ; avec 50 %, environ 42 100 €. Avec un désabonnement de 7 % (Essentiel) et 6 % (Pro), il tombe à environ 15 400 €, 31 400 € et 54 000 €. Le nombre de labos recrutés pèse bien plus que la répartition entre formules.
- **Objectif de 500 €/mois** : environ 15 à 17 abonnés.
- **Fiscalité.** Avec les autres sources de revenus, la franchise de TVA (37 500 €) est dépassée dès l'année 2 du scénario base, et le plafond de la micro-entreprise (83 600 €) peut l'être en année 3 : voir un expert-comptable avant le lancement.
- Valeur indicative de l'entreprise en année 3, scénario base seul : 170 000 à 335 000 € (1,5 à 3 fois le revenu récurrent de ≈ 111 000 €), **hypothèse**.

**Pistes de monétisation, par ordre de priorité** (principe commun : vendre de l'usage, de l'audience ou de la mise en relation consentie, jamais des données nominatives de praticiens ; chaque nouvelle catégorie de clients impose de mettre à jour la notice d'information, le test de mise en balance et l'AIPD avant la première vente).

| Phase | Pistes |
|---|---|
| 1 — au lancement | (1) abonnement « Pilotage de zone » ; (2) veille clients en offre entreprise ; (3) nettoyage ponctuel de fichiers clients ; (4) produits ponctuels |
| 2 — après 6 à 12 mois | (5) licence aux éditeurs de logiciels de labo ; (6) licence de données de marché agrégées aux industriels et distributeurs (10 000 à 50 000 €/an) ; (7) sponsoring de la newsletter (à partir de 300 abonnés) ; (8) observatoire et rapports de marché ; (9) observatoire territorial pour les collectivités ; (10) licence aux syndicats et groupements |
| 3 — à partir de l'année 2 | (11) extension à d'autres professions de santé ; (12) plateforme où les dentistes demandent un labo (consentement explicite) ; (13) sous-traitance entre labos ; (14) centre de conception CAO ; (15) groupement d'achats ; (16) recrutement de prothésistes ; (17) conformité RGPD pour les labos ; (18) formation (Qualiopi) |
| 4 — conditionnées | (19) conseil en transmission (loi Hoguet) ; (20) annonces de transmission ; (21) apport de financements (ORIAS) ; (22) affiliation ; (23) reprise de labos ; (24) revente de l'entreprise ; (25) envoi d'information limité aux installations individuelles (≈ 36 praticiens par mois, ≈ 70 €/mois d'affranchissement) |

Conditions de démarrage et points juridiques de chaque piste : document de l'auteur, section « Monétisation ». **Deux leviers transversaux** : les partenariats hôtes (+2 abonnés par mois et un client entreprise de plus par an : **hypothèse**) et les agents IA avec relecture humaine (300 à 400 heures libérées par an : **hypothèse**).

---

## 6. Plan de validation et feuille de route (v5.4)

La conformité des livrables passe avant toute vente ; v5.4 : la vente manuelle commence sans attendre l'ANS ni un avocat (D17) ; l'application en ligne n'a lieu qu'après le GO commercial ; les nouvelles briques avancent en local en parallèle des conversations. Détail par lot : `plans/plan-conformite-rgpd-v5.md`.

| Étape | Action | Critère |
|---|---|---|
| Fait le 21/12/2026 | Arrêt des sorties nominatives de l'auteur (extrait de 20 lignes, exemple joint, évaluation par cinq changements nommés) ; inventaire des fichiers nominatifs | Plus aucun nom de praticien envoyé à un labo |
| Phase A | Pipeline mis en conformité (noms retirés des livrables, pseudonymisation, diffusion partielle exclue, durées paramétrables) ; portrait chiffré de zone ; audit du fichier clients ; signaux de structures et indices communaux ; rapport de zone mensuel | Tests de conformité sur toutes les sorties ; un portrait et un rapport réels relus par l'auteur |
| Avant la première vente (v5.4, lot V) | Page de bon usage avec opposition, mentions légales, CGV et licence, contrat art. 28 (modèle), registre des traitements, test de mise en balance, réutilisation déclarée sur data.gouv.fr ; expert-comptable. Plus de courrier à l'ANS ni d'avocat (D17) | Page publiée et adresse renseignée dans l'outil avant le premier signal livré |
| Dès la fin du portrait | **30 conversations** : premier contact chiffré, échange de 20 minutes, questions de la section 3.13 | Noter usages, objections, choix entre Essentiel et Pro, tolérance à l'absence de nom |
| Dès la page publiée (v5.4) | **Ventes** sur l'abonnement (devis signé, paiement réel par lien ou virement), livraisons manuelles depuis l'outil local ; essais de 30 jours sous licence | **GO** si ≥ 3 ventes sur 30 ; **AJUSTER** si 1–2 ; **STOP** si 0 |
| Phase B (local) | Sources Sirene, RNE, BODACC ; alertes concurrents ; newsletter ; veille réglementaire ; simulateur ; planificateur ; tournées ; marchés publics ; fiches de visite ; jeu de production en Parquet | Mesure de chaque lot consignée dans `plans/` |
| Après le GO | Publication du jeu de production, application de production, facturation, garantie de volume, licence mandataire | Date de suppression de l'archive nominative fixée avant la mise en ligne |
| 12 mois d'archive | Signaux par zone sur 12 mois, saisonnalité, rayon adaptatif | Recalibrer la garantie de volume |

---

## 7. Ce qui n'a pas pu être vérifié

- **v5.3, à faire confirmer par écrit** (v5.4 : courrier et consultation abandonnés par l'auteur, D17 ; ces points restent **non vérifiés** et le risque est accepté) : **ANS** : la section 5 de la Charte RPPS (« rediffusion », arrêté de 2009) vise-t-elle les données en accès libre ? Une information publique suffit-elle au regard du « droit à l'information préalable » des CGU quand aucune donnée nominative n'est livrée ? (Indice favorable : des réutilisations commerciales et nominatives figurent sur la page officielle du jeu ; une confirmation écrite reste nécessaire.) **Avocat ou CNIL** : SCM à l'adresse d'un cabinet de groupe ; dénomination « SELARL du Docteur X » ; seuil d'anonymat des indices communaux ; exception de l'art. 14.5.b ; archive locale ; noms rendus au labo dans la veille clients ; puis relecture des CGV, de la licence, du contrat art. 28, de la page de bon usage, du test de mise en balance et de l'AIPD ; besoin d'un DPO. **Conseil des labos** : remise de bienvenue facturée et scanner mis à disposition. **Expert-comptable** : statut et TVA.
- **v5.3, à mesurer :** signaux par zone sur 12 mois (une seule mesure, en décembre) ; cause de la faible couverture en Centre-Val de Loire, Pays de la Loire, Bretagne et Nouvelle-Aquitaine ; volume exploitable de Sirene 86.23Z hors diffusion partielle et de BODACC pour les labos fermés ou cédés ; justesse de la fiabilité sur au moins 100 cas par type et des seuils (18 mois, 2 ans, 31 jours, 2 fichiers) ; part de labos en Pro, désabonnement réel, nombre d'usages par mois ; justesse des téléphones Ameli (aucun appel de vérification ; v5.4 : y compris le fixe trouvé à l'adresse d'un signal Sirene, qui peut être celui d'un autre cabinet du même immeuble) ; **couverture téléphonique des seules structures livrées** (les mesures de la section 3.4 portent sur tout le périmètre) ; part des installations livrables en entier une fois Sirene et le RNE intégrés ; 40 rapprochements de cabinets de groupe à vérifier à la main ; rayons « 25 km à Lyon, 70 km dans la Creuse ».
- **v5.3, chiffres de sources secondaires à vérifier sur la source primaire avant de les citer :** nouveaux installés CNAM 2024 (1 828) ; créations de sociétés d'exercice en 2025 (1 452) ; créations de centres de santé (Cour des comptes) ; volumes Sirene 86.23Z ; passage au code 86.23Y le 01/01/2027 ; équipement des cabinets en scanner (35 à 45 %) ; décret n° 2026-809 sur la part AMO dentaire ; version 2.0 des lignes directrices du CEPD sur l'intérêt légitime ; nombre de 28 réutilisations déclarées (page consultée par l'auteur le 20/12/2026, non relue par moi).
- **v5.3, modèle de revenus :** toutes les valeurs de la section 5 (nouveaux abonnés, part de Pro, désabonnement, pistes, leviers) sont des hypothèses du modèle de l'auteur du 20/12/2026, dont le fichier de calcul n'est pas dans le dépôt.
- **easyfichiers :** CGV, droits d'usage détaillés, option e-mail (le lien « Achat emails entreprises » n'a pas été exploré ; aucun nombre d'e-mails n'est affiché pour les dentistes), grille dégressive, contradiction « mise à jour quotidienne » (texte) / « hebdomadaire » (métadonnées).
- **RPPS :** taux de remplissage **pour les seuls libéraux** (mesuré le 22/11/2026 par structure et par site, sans séparer les modes d'exercice) ; charte de réutilisation (texte intégral) ; position de l'ANS ou de la CNIL sur la prospection à partir du RPPS ; taille des fichiers ; nombre d'installations de dentistes par département ; délai entre l'inscription à l'Ordre et l'apparition dans le RPPS.
- **CNIL :** texte intégral des recommandations du 12/06/2024 (lu via le rapport de recherche) ; Digital Omnibus / ePrivacy 2026.
- **Anti-cadeaux :** texte ou jurisprudence sur un fournisseur de données ou de contenus mandaté par un labo.
- **BODACC, FINESS, Sirene :** cadence de publication, filtrage par NAF 8623Z.
- **Outils :** conditions d'usage et limites de l'API de géocodage de l'État et de l'API Sirene.
- **Correction gratuite :** taux d'e-mails trouvés sur les sites de cabinets ; débit effectif de l'API Recherche d'entreprises ; part de dentistes masqués par la diffusion partielle ; justesse des SIRET retrouvés au-delà de 8 contrôles manuels et calibrage du seuil de concordance d'adresse ; traitement des unités opposées à la diffusion commerciale (avocat) ; attribution réelle des téléphones remplis (le format est contrôlé, pas le titulaire) ; taux de téléphone hors des 3 départements mesurés ; conditions de revente des API payantes ; conformité de la lecture des sites de cabinets. Les chiffres des concurrents venant du rapport de recherche (Génération Prospects, Fichiers des professionnels) n'ont pas été vérifiés par moi.
- **Marché :** nombre moyen de labos par dentiste (thèse de Nice 2018 inaccessible), budgets commerciaux des labos, marge sur coûts variables d'un cabinet additionnel, valeur moyenne d'un cabinet client, fermetures de laboratoires (sources non indépendantes).
- **Fraîcheur et premier contact (v4.3) :** rythme des apparitions par mois et par zone (archive depuis le 19/11/2026) ; taux de réponse au premier message « valeur d'abord » et part des prospects qui demandent l'extrait ; envoi de l'extrait avant commande (avocat).
- **Annuaire santé Ameli (v4.5) :** compatibilité de la revente pour la prospection avec la finalité de l'annuaire (information des assurés) et avec la réglementation sur la vie privée (avocat) ; justesse des numéros au-delà de la comparaison avec le RPPS (aucun appel de vérification) ; seuil de concordance d'adresse (**hypothèse**) ; mise à jour réelle (fichier des professionnels publié le 09/11 puis le 30/11/2026 d'après l'archive, alors que le jeu est annoncé hebdomadaire).
- **Vérification manuelle (v4.6) :** durée de validité d'une vérification (6 mois, **hypothèse**) ; volume réel de centres complétés depuis les sites des gestionnaires ; conditions des fichiers transmis par les gestionnaires (avocat).
- **Structures détachées (v4.10) :** activité réelle des 14 cabinets détachés au-delà des 2 vérifiés à la main sur Ameli (aucune copie Ameli archivée après le 09/11/2026) ; sens de l'état « libéral sans structure » côté ANS et durée habituelle avant rattachement ; nombre de praticiens libéraux qui n'ont jamais de structure (≈ 3 890 lignes libérales sans structure par extraction) et part qu'Ameli permettrait de livrer.
- **Cabinets nouveaux (v4.11) :** nombre réel de cabinets nouveaux par département et par mois avec la nouvelle définition (6 jours d'archive seulement : 13 en France) ; cas de la zone grise (décideur sans structure la veille mais société récente, ex. SELARL DOCTEUR VICTOR RIGHEZZA, SELARL DRS ZEHLER ET PETIOT) ; délai Insee → RPPS mesuré sur 7 sociétés seulement. **Hypothèse** : les créations Sirene (NAF 86.23Z, données ouvertes) donneraient les sociétés nouvelles plus tôt que le RPPS ; non mesuré, réutilisation à vérifier.
- **Liste de recrutement des labos (v4.12) :** part des labos sans salarié, donc sans IDCC 0993, et justesse du classement par le nom (28 entreprises « à revoir » en Côte-d'Or, surtout orthopédie, podologie et entrepreneurs individuels nommés par leur nom) ; poids du score de priorité (**hypothèse**) ; ordres de grandeur hors Côte-d'Or (import national non lancé) ; date de mise à jour réelle des tranches d'effectif (année 2024 dans les réponses).
- **Classification des changements (v4.13) :** taux d'erreur de la reconnaissance d'adresse (45 paires vérifiées le 03/12/2026 à partir de résumés IA, à recouper sur une source primaire) ; nature réelle des 456 arrivées de praticiens dans des structures existantes (échantillon de 30 du 04/12/2026 : 14 tranchées par l'annuaire Ameli archivé, 6 vraies arrivées, 3 réorganisations ANS, 5 salariés de centre ; 16 collaborateurs non vérifiables par des sources publiques) ; volume par labo sur un mois et plus (13 jours d'archive) ; délai entre la première apparition dans le RPPS et l'ouverture réelle du cabinet ; part des reprises déclarées dans les liens de succession Sirene ; dates de mise à jour de l'API FHIR Annuaire Santé ; colonnes du fichier RPPS des diplômes (`dipl-autexerc`, jamais archivé) ; zonage ARS des dentistes en données ouvertes (non trouvé).
- **Mouvements pour un labo (v4.14) :** justesse des mouvements réunis et des départs (relecture à la main de toute la France non faite) ; fenêtre de 3 extractions ; utilité réelle du fichier pour un gérant de labo ; réaction si un concurrent reçoit le même fichier.
- **Classement des mouvements (v4.15) :** justesse sur des paires non utilisées pour régler les règles (départs, reprises, lignes 22 à 72 du jeu de référence) ; canal par lequel Ameli devance le RPPS public (déclarations à la CPAM ou RPPS interne avant publication : **hypothèse**) ; retard normal d'Ameli sur une ancienne adresse (2 fichiers, **hypothèse**) ; seuils de score de la BAN (0,8 / 0,3 / 0,6, **hypothèses**) ; fenêtre de confirmation Sirene (création au plus un an avant le registre, 31 jours après : **hypothèses**) et seuils de l'arbitrage des déménagements douteux par Sirene (2 ans, 18 mois : **hypothèses**, tirées de 4 groupes) ; justesse réelle du classement (21 cas neufs seulement : 62 %, « probable » juste 4 fois sur 9) ; part des lignes sans SIRET (109 sur 235) ; justesse des téléphones Ameli sur les mouvements (aucun appel de vérification) ; 8 arrivées seulement tranchées à la main, réticence des praticiens au téléphone.
- **Export terrain (v4.16) :** utilité réelle des profils, du regroupement par visite et du vocabulaire simple pour un prospecteur (proposition issue d'un test **simulé**, à montrer à de vrais labos) ; seuils du contrôle des indicatifs (30 numéros, 10 %, 100 km) ; part des numéros signalés qui sont réellement faux (aucun appel de vérification fait).
- **Prix et construction :** consentement à payer par segment, prix des agences dentaires, durée réelle de la phase B, coûts d'hébergement.

---

## 8. Sources

- **v5.3 – Réutilisation du RPPS** : [Charte de réutilisation des données RPPS (ANS)](https://esante.gouv.fr/sites/default/files/media/document/Charte_d_utilisation_des_donnees_RPPS.pdf) · [CGU de l'Annuaire Santé, édition du 31/05/2024](https://annuaire.esante.gouv.fr/cgu) · [Annuaire Santé (ANS)](https://esante.gouv.fr/produits-services/annuaire-sante) · [réutilisations du jeu RPPS (consultées le 20/12/2026)](https://www.data.gouv.fr/datasets/annuaire-sante-extractions-des-donnees-en-libre-acces-des-professionnels-intervenant-dans-le-systeme-de-sante-rpps/reuses_and_dataservices) · [ANS – SIRET dans l'extraction publique](https://esante.gouv.fr/faq/pour-quelles-structures-le-siret-est-il-present-dans-les-donnees-de-lextraction-publique)
- **v5.3 – Réutilisateurs** : [Woxup – professionnels de santé](https://woxup.fr/professionnels-sante) · [Woxup – réglementation et bon usage des données B2B](https://woxup.fr/legal/usage-donnees-b2b) · [Woxup – politique de confidentialité](https://woxup.fr/legal/politique-confidentialite) · [MonSuiviMédical](https://monsuivimedical.fr) · [MonSuiviMédical – mentions légales](https://monsuivimedical.fr/mentions-legales) · [OuConsulter](https://ouconsulter.fr) · [infirmiers.fr](https://infirmiers.fr) · [Croisement des référentiels santé](https://france-data-mcp.vercel.app/)
- **v5.3 – CNIL, information sans courrier** : [CNIL – réutilisation de données par des annuaires en ligne](https://www.cnil.fr/fr/reutilisation-de-donnees-par-des-annuaires-en-ligne-quels-droits-pour-les-professionnels-concernes) · [Lignes directrices sur la transparence (WP260)](https://www.cnil.fr/sites/default/files/atoms/files/wp260_guidelines-transparence-fr.pdf) · [CNIL – vente de fichiers clients](https://www.cnil.fr/fr/vente-de-fichiers-clients-la-cnil-rappelle-les-regles) · [CNIL – prospection par téléphone](https://www.cnil.fr/fr/prospection-commerciale-par-telephone-hors-automate-dappel-quelles-sont-les-regles) · [CNIL – sanction KASPR](https://www.cnil.fr/fr/aspiration-de-donnees-sanction-de-240-000-euros-lencontre-de-la-societe-kaspr) · [CNIL – sanction Solocal Marketing Services](https://www.cnil.fr/fr/sanction-de-900-000-euros-societe-solocal-marketing-services) · [CNIL – liste des traitements soumis à AIPD](https://www.cnil.fr/sites/cnil/files/atoms/files/liste-traitements-aipd-requise.pdf) · [CJUE, C-621/22 KNLTB](https://eur-lex.europa.eu/legal-content/FR/TXT/?uri=CELEX:62022CJ0621)
- **v5.3 – Sirene, RNE, BODACC, FINESS, zonage** : [API Sirene (diffusion partielle)](https://www.data.gouv.fr/dataservices/api-sirene-open-data) · [Licence des données RNE (INPI)](https://www.inpi.fr/sites/default/files/Licence%20donn%C3%A9es%20RNE_2024_0.pdf) · [Zonages des professionnels de santé](https://www.data.gouv.fr/datasets/zonages-des-professionnels-de-sante-liberaux)
- **v5.3 – Flux de la profession** : [Ordre – rapport d'activité 2025](https://www.ordre-chirurgiens-dentistes.fr/wp-content/uploads/2026/07/ONCD_RAPPORT_ACTIVITE_2025.pdf) · [CARCDSF – chiffres clés](https://www.carcdsf.fr/qui-sommes-nous-/chiffres-cles) · [CNAM – activité des chirurgiens-dentistes libéraux par département](https://www.assurance-maladie.ameli.fr/etudes-et-donnees/activite-chirurgiens-dentistes-liberaux-departement) · [Ameli – régulation du conventionnement en zone non prioritaire](https://www.ameli.fr/chirurgien-dentiste/actualites/mise-en-place-le-1er-janvier-2025-de-la-regulation-du-conventionnement-en-zone-non-prioritaire)
- **v5.3 – Documents internes** : `docs/simulation-labo/personas/amelioration-rgpd.md` (proposition de l'auteur, 20/12/2026) · `plans/plan-conformite-rgpd-v5.md` (décisions D1–D16, 21/12/2026) · exports « historique client » du 16/12/2026 (40 km autour de Paris) et du 20/12/2026 (France) · analyse ponctuelle du rattachement des cabinets de groupe (20/12/2026, rapport local, non versionné)
- **Concurrents (fichiers)** : [easyfichiers](https://www.easyfichiers.com/fr/achat-fichier-dentistes) · [ADNMK](https://www.adnmk.com/fichier-des-dentistes/) · [Ideactif-MD](https://www.ideactif-md.com/fichiers/fichier-des-dentistes/) · [Bases & Fichiers](https://www.basesetfichiers.com/fichiers-btob/dentistes) · [fichierentreprise.fr](https://www.fichierentreprise.fr/fichier-email-sante-medecine-social/17-fichier-mailing-des-dentistes.html)
- **RPPS / Annuaire Santé** : [ANS – DSFT extractions libre accès v3.1](https://esante.gouv.fr/sites/default/files/media/document/Annuaire_DSFT_Extractions_donnees_libre-acces_v3.1.pdf) · [data.gouv.fr – extractions RPPS](https://www.data.gouv.fr/datasets/annuaire-sante-extractions-des-donnees-en-libre-acces-des-professionnels-intervenant-dans-le-systeme-de-sante-rpps) · [data.gouv.fr – historique d'activité du jeu RPPS (dates des publications)](https://www.data.gouv.fr/api/1/activity/?related_to=69025e6c73d1f9b79ca3c365) · [ANS – Annuaire Santé (mise à jour quotidienne)](https://esante.gouv.fr/annuaire-sante) · [ANS – Annuaire Santé (sécurité)](https://esante.gouv.fr/securite/annuaire-sante) · [ANS – description des extractions « stock »](https://industriels.esante.gouv.fr/sites/default/files/media/document/ANS_Description-des-nouvelles-extractions-en-libre-acces_V1.2.pdf) · [ANS – FAQ (disparition et réapparition dans le RPPS)](https://esante.gouv.fr/index%2Ephp/node/1544) · [ANS – évolution des extractions au 02/11/2026](https://esante.gouv.fr/actualites/les-extractions-publiques-de-l-annuaire-sante-evoluent-partir-du-2-novembre-2026) · [Annuaire Santé – CGU](https://annuaire.esante.gouv.fr/cgu) · [data.gouv.fr – BAL MSSanté](https://www.data.gouv.fr/datasets/6902546dfc27585fa038d104)
- **BODACC** : [DILA – API BODACC](https://www.dila.gouv.fr/services/api/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales-124/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales/api-bodacc-bulletin-officiel-des-annonces-civiles-et-commerciales) · [data.gouv.fr – BODACC](https://www.data.gouv.fr/datasets/bodacc)
- **Anti-cadeaux** : [Arrêté du 07/08/2020](https://www.vigier-avocats.com/wp-content/uploads/2020/08/Arr%C3%AAt%C3%A9-du-7-ao%C3%BBt-2020-fixant-les-montants-des-avantages-de-valeur-n%C3%A9gligeable.pdf) · [Légifrance – L1453-6](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000038888280) · [Ordre des chirurgiens-dentistes](https://www.ordre-chirurgiens-dentistes.fr/actualites/le-nouveau-dispositif-anti-cadeaux-sapplique-des-le-1er-octobre-2020/) · [UNPPD – loi anti-cadeaux](https://www.unppd.org/unppd/actualites/loi-bertrand-prothesistes-dentaires-vous-etes-concernes.html) · [UNPPD – scanner intra-oral mis à disposition](https://www.unppd.org/unppd/actualites/scanner-intra-oral-mis-a-disposition-innovation-ou-infraction.html)
- **CNIL / prospection B2B** : [CNIL – prospection par courrier postal](https://www.cnil.fr/fr/la-prospection-commerciale-par-courrier-postal) · [FirmData – règles de prospection B2B](https://firmdata.fr/blog/prospection-b2b-email-telephone-regles.html)
- **Pratiques de prospection des labos** : [Conseil de la concurrence – décision 03-D-52](https://www.economie.gouv.fr/files/files/directions_services/dgccrf/boccrf/04_01/a0010033.htm) · [Dentaixel](https://www.dentaixel.com/) · [LABO ONE](https://labo-one.fr/) · [Labora Dental](https://laboradental.fr/camera-optique-dentaire) · [Jasper Dental](https://www.jasperdental.fr/blog/scanners-intra-oraux-guide) · [Facto – offre de prospection](https://www.cao-facto.fr/offres-demploi/charge-e-de-prospection-h-f)
- **Marché** : [Question orale n°551, Assemblée nationale (27/01/2026)](https://questions.assemblee-nationale.fr/dyn/17/questions/QANR5L17QOSD551.pdf) · [Question écrite n°17400 (28/07/2026)](https://questions.assemblee-nationale.fr/dyn/17/questions/QANR5L17QE17400) · [Thèse Broudin, Université de Lille (2025)](https://pepite-depot.univ-lille.fr/LIBRE/Th_Chirdent/2025/2025ULILC071.pdf) · [3D Dental Labs – baromètre](https://www.3ddentallabs.fr/blog/initiatives-2/rediffusion-de-webinaire-resultats-du-barometre-de-la-profession-de-prothesiste-dentaire-5)
- **Marge des labos** : [Pappers – exemple de laboratoire](https://www.pappers.fr/entreprise/laboratoire-de-protheses-dentaires-mp-414211003) · [Fusacq – annonce de cession](https://www.fusacq.com/vente-entreprise-laboratoire-de-protheses-dentaires-nord-ouest-de-la-france,89851_fr_)
- **Prix et pratique** : [Tarifs postaux 2027](https://tarifs-postaux.org/tarifs-postaux-2027) · [Margedaily – frais Stripe](https://margedaily.com/blog/frais-stripe/) · [Compta-Online – facturation électronique](https://www.compta-online.com/facturation-electronique-ao5562) · [Portail auto-entrepreneur – plafonds](https://www.portail-autoentrepreneur.fr/academie/statut-auto-entrepreneur/plafond-chiffre-daffaires) · [Congrès ADF – FAQ](https://adfcongres.com/faq/)
- **Classement des mouvements (v4.15)** : `plans/bilan-classement-v2.md` · `plans/mesure-mouvements.md` · `plans/mesure-ameli.md` · [CNAM – descriptif du fichier des professionnels de santé de l'annuaire santé Ameli](https://static.data.gouv.fr/resources/annuaire-sante-ameli/20251222-112026/annuaire-sante-ameli-descriptif-du-fichier-professionnels-de-sante-ps-.pdf) · [IGN – service de géocodage de la Géoplateforme](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/geocodage/) · [Géoplateforme – openapi du géocodage](https://data.geopf.fr/geocodage/openapi.yaml)
- **Mesures internes (Phase A, 22/11/2026)** : `plans/phaseA-mesures.md` (extraction RPPS du 20/11/2026 comparée à celle du 19/11/2026) · [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/) · [data.gouv.fr – FINESS, extraction du fichier des établissements](https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements)
- **Classification et autres jeux de données (v4.13)** : `plans/mesure-classification.md` · [data.gouv.fr – base Sirene (dont liens de succession)](https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret) · [Insee – base Sirene open data](https://www.insee.fr/fr/information/3591226) · [Insee – lettre Sirene open data n° 2 (liens de succession)](https://www.insee.fr/fr/information/3897526) · [data.gouv.fr – API FHIR Annuaire Santé](https://www.data.gouv.fr/dataservices/api-fhir-annuaire-sante) · [data.gouv.fr – discussion FINESS (fin des fichiers TXT)](https://www.data.gouv.fr/datasets/finess-extraction-du-fichier-des-etablissements/discussions) · [ARS Centre-Val de Loire – guide du zonage des chirurgiens-dentistes (2024)](https://www.centre-val-de-loire.ars.sante.fr/system/files/2024-09/2024_08_09_Zonage_Chirurgien_Dentiste_Guide.pdf) · [ARS PACA – zonage des chirurgiens-dentistes](https://www.paca.ars.sante.fr/media/139787/download) · [INPI – accès à l'API formalités du RNE](https://www.inpi.fr/ressources/formalites-dentreprises/acces-lapi-formalite-rne) · [data.gouv.fr – effectifs des libéraux par type d'exercice (CNAM)](https://www.data.gouv.fr/datasets/professionnels-de-sante-liberaux-effectif-par-type-dexercice-liberal-et-par-territoire-departement-region) · [DREES – démographie des chirurgiens-dentistes (2025)](https://drees.solidarites-sante.gouv.fr/jeux-de-donnees/DATA_250728-demographie-pharmaciens-chirurgiens-dentistes-sages-femmes)
- **Certification** : [France compétences – RNCP42629](https://www.francecompetences.fr/recherche/rncp/42629)
- **Qualité des données et enrichissement (v4.1)** : [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/) · [Insee – diffusion partielle Sirene](https://www.insee.fr/fr/information/7722095) · [societe.com – API](https://www.societe.com/solutions/api) · [Pappers – API](https://www.pappers.fr/api) · [Scalon – base FINESS](https://scalon.fr/blog/base-finess) · [CNIL – recommandations aux réutilisateurs de données publiées sur Internet (06/2024)](https://www.cnil.fr/sites/default/files/2024-06/recommandations_reutilisateurs_donnees_publiees_sur_internet.pdf) · [Annuaire Santé – CGU](https://annuaire.esante.gouv.fr/cgu) · [Génération Prospects – dentistes](https://www.generation-prospects.fr/dentistes) · [Fichiers des professionnels – chirurgiens-dentistes](https://www.fichiers-des-professionnels.fr/fichier-des-chirurgiens-dentistes-c102x1126366) · [easyfichiers – fichier des dentistes (consulté le 22/11/2026)](https://www.easyfichiers.com/fr/achat-fichier-dentistes) · [easyfichiers – fichiers santé et médecine](https://www.easyfichiers.com/fr/fichiers-sante-medecine) · mesure du RPPS du 22/11/2026 : API tabulaire de data.gouv.fr (ressource « ps-libreacces-personne-activite ») · [data.gouv.fr – Annuaire santé Ameli (CNAM)](https://www.data.gouv.fr/datasets/68e51e04c4258097a201a3cc) · [data.gouv.fr – FINESS – Structures (ANS)](https://www.data.gouv.fr/datasets/69fb10fd3d405934d1077e01) · [data.gouv.fr – ROR, offres de santé (ANS)](https://www.data.gouv.fr/datasets/6177b42dcc97a215ddd09ca5) · [ANS – ROR national](https://esante.gouv.fr/produits-et-services/repertoire-ror) · [data.gouv.fr – annuaire de l'accessibilité des cabinets (Santé.fr)](https://www.data.gouv.fr/datasets/annuaire-de-laccessibilite-des-cabinets-sante-fr) · [annuairesante.ameli.fr](https://annuairesante.ameli.fr/) · [Légifrance – article L1461-2 du code de la santé publique](https://www.legifrance.gouv.fr/affichCodeArticle.do?cidTexte=LEGITEXT000006072665&idArticle=LEGIARTI000031923894)