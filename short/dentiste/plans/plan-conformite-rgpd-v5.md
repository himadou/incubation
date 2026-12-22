# Plan : passage à la v5.3 (« Pilotage commercial de zone », conformité RGPD sans courrier)

Rédigé le 20/12/2026 à partir de `docs/simulation-labo/personas/amelioration-rgpd.md`, version **v5.3** (« le
document » ci-dessous). Remplace l'ancien plan du même nom, écrit sur une version antérieure du document et supprimé.
**Statut : décisions D1–D16 prises le 21/12/2026, D17 le 22/12/2026 (porte 1 levée, lot V : vente manuelle), D18 le même jour (cabinets individuels livrés avec leurs données élémentaires, `plan-d18-cabinets-individuels.md`) ; lots R6 à R8 faits le 22/12/2026 ; lot R0 fait le 21/12/2026 ; lot R1 fait le 21/12/2026 (R1.10 remplacé par votre décision) ; en attente : vos 40 verdicts (R1.2) et l'essai réel de la sauvegarde (R1.9) ; lots R2 et R3 faits le 21/12/2026 ; lots R4 et R5 faits le 21/12/2026 (relecture de fin de R4 attendue).** À ne pas confondre avec `plan-v5-local.md` (backend et interface locaux,
terminé).

## 1. En bref

Le moteur ne change pas : archivage, différentiel, rapprochements, calcul de la fiabilité. Ce qui change :

1. **Aucun nom de praticien ne sort de l'outil**, ni gérant ni associé, et aucun numéro RPPS. Sont livrés les signaux
   des **personnes morales** (sociétés d'exercice, SCM, centres), avec dénomination, adresse et téléphone du cabinet.
   Les installations individuelles sont livrées en **indice par commune**.
2. **Conservation limitée** : une base de production sans nom, avec un RPPS pseudonymisé, où une donnée qui a dépassé sa
   durée est réellement supprimée. L'archive locale reste entière pour l'instant (décision de l'auteur, risque noté).
3. **Ce qui est vendu** : un abonnement d'usage mensuel (Essentiel 29 €, Pro 49 €) et non plus un fichier. Il comprend
   le rapport de zone, la veille clients, les alertes concurrents, la veille réglementaire, les tournées et les marchés
   publics.

Le plan suit l'ordre d'implémentation du document (points 1 à 16). Les lots sont regroupés en trois phases, séparées
par deux portes.

| Phase | Lot | Contenu (n° du document) | Taille (hypothèse) |
|---|---|---|---|
| **A. Avant les préventes** | R0 | Décisions, arrêt des sorties nominatives, dossier `projet.md` v5.3 | S |
| | R1 | Mise en conformité du pipeline (1) | L |
| | R2 | Portrait chiffré de zone (2) | S |
| | R3 | Audit du fichier clients et moteur de veille clients (3) | M |
| | R4 | Signaux de structures, indices communaux, exports Terrain / Complet / Interne (4) | L |
| | R5 | Rapport de zone mensuel (5) | M |
| | RJ | Dossier juridique, hors code (en parallèle) | — |
| **Porte 1** | | ~~Réponse écrite de l'ANS + avis de l'avocat (ou de la CNIL) : aucune vente, aucun signal livré avant~~ **levée le 22/12/2026 (D17)** | |
| **V** | V1–V4 | **Vente manuelle sans attendre l'ANS ni l'avocat (D17)** : décision consignée, page publique et documents, circuit de vente, déclaration de réutilisation | M |
| **B. Pendant les conversations** | R6 | Flux Sirene, RNE, BODACC ; fin de l'ancien FINESS (6) | L |
| | R7 | Alertes labos concurrents (7) | M |
| | R8 | Newsletter mensuelle et flashs (8) | M |
| | R9 | Veille réglementaire et modèles de courriers (9) | S |
| | R10 | Simulateur 100 % Santé (10) | S |
| | R11 | Planificateur de visites (11) | M |
| | R12 | Tournées de livraison (12) | L |
| | R13 | Marchés publics (13) | M |
| | R14 | Fiches de préparation de visite (14) | S |
| | R15a | Jeu de production en Parquet : construction locale et contrôles (peut commencer après R4) | M |
| | R15b | Envoi du dossier vers la production, cibles configurables : dossier, Cloud Storage, BigQuery, serveur SSH (écrit et testé en local ; premier envoi réel après le GO) | M |
| **Porte 2** | | **GO commercial : au moins 3 préventes sur 30 conversations** | |
| **C. Après le GO** | | Premier envoi réel en production | |
| | R16 | Intégrations entreprise (15) | M |
| | R17 | Facturation annuelle, garantie de volume, licence mandataire (16) | M |

Les conversations peuvent commencer dès la fin de R2, avec le portrait chiffré et l'audit du fichier clients, qui ne
livrent aucun signal nominatif. La porte 1 bloque la vente et la livraison de signaux, pas les échanges. Les lots de la
phase B peuvent avancer avant la porte 1, en local, parce qu'ils ne livrent rien. **Depuis le 22/12/2026 (D17), la porte 1
est levée** : la vente manuelle commence dès la page publique en ligne (lot V, section 5 bis).

Le schéma de la feuille de route n'est pas dans le fichier Markdown : il n'en reste que la légende (« 4 phases,
2 portes »). Les phases ci-dessus sont reconstituées à partir du texte ; à comparer avec votre schéma.

## 2. Ce que j'ai vérifié dans le code (20/12/2026)

| Point | Constat | Conséquence |
|---|---|---|
| Noms dans le fichier client | `fichier.COLUMNS` contient `praticien_concerne`, `praticiens` (noms mis en forme par `fichier._nom`), `specialites`, `email`, `email_rpps`, `ancien_cabinet`, `contexte_exercice` | R1 / R4 : colonnes à retirer des profils client |
| Noms dans l'export des mouvements | `export_mouvements` : colonnes `praticien`, `rpps`, `ancien_cabinet`, `statut_structure` (« détachée »), `detail`. Le texte de `detail` est construit dans `historique.py` sous la forme « Nom (RPPS n) : … » | `detail` ne peut pas être nettoyé après coup : il faut un libellé neutre construit à part (R4) |
| Noms dans l'historique | Chaque jour de `data/historique/` (214 Mo) garde `nom` et `rpps` des activités ; la table `act` sert aux textes et à `praticien_concerne` | Rien de tout cela n'entre dans la future base de production (R15) |
| E-mails du RPPS | Lus par `ingest/rpps.py` (« Adresse e-mail (coord. structure) »), vérifiés par `enrich/email.py` (MX), livrés dans `fichier`, utilisés dans `cle_contact` de `historique.py` | R1.5 : ne plus les lire en dehors de l'archive brute |
| Diffusion partielle Sirene | Seule `opposition_diffusion_commerciale` est contrôlée, et seulement quand on cherche un SIRET manquant (`enrich/siret.py`). Le statut de diffusion « P » n'est jamais contrôlé pour une structure livrée | R1.3 : exclure la structure, pas seulement masquer son SIRET |
| Rattachement des cabinets de groupe | L'analyse du 20/12/2026 existe seulement sous forme de rapport (`data/out/analyse-groupes/rapport.md` et un classeur). Aucun code dans le dépôt, et elle s'appuie sur un stock Sirene du 01/12/2026 qui n'est pas archivé par `archive.py` | R1.2 : en faire un module reproductible, avec le stock Sirene archivé |
| Oppositions | Deux listes : `data/opposition.csv` (rpps, id_structure, siret) et la table SQLite `opposition` (type rpps / id_structure / telephone / email / siret) | R1.8 : liste minimale unique, identifiant pseudonymisé |
| Journal de livraison | Table `livraison_ligne` (livraison, id_structure) remplie par le fichier client. L'export des mouvements n'y écrit rien | R4.7 : journaliser chaque ligne livrée, quel que soit l'export |
| FINESS | Le flux « FINESS – Structures » est déjà prioritaire. L'ancien flux reste en secours quand le nouveau manque (`enrich/finess.py`, `except FileNotFoundError`) | R6.4 : retirer le secours, surveiller la fraîcheur |
| Découpage administratif | `data/ref/` ne contient que `communes.json.gz` : ni EPCI ni canton | R1.7 : ajouter le COG (commune → EPCI, canton) pour regrouper les indices |
| Profils d'export | `Complet` livre le numéro RPPS et `opposition` dans les deux versions (décision D7 du 17/12/2026) | Le document inverse cette décision : à noter dans `projet.md` (R0) |
| Sorties nominatives de l'auteur | Extrait gratuit de 20 lignes (`vente.py`), « extrait » sur demande (`linkedin.py`), dossier labo avec export Terrain et 5 lignes nommées à juger (`presentation.py`, `plan-evaluation-labos.md`, envois prévus à partir du 05/01/2027) | R0.2 : à arrêter avant le 05/01/2027 |
| Fichiers nominatifs déjà produits | `data/out/` (exports, dossiers labo, échantillons de mesure), `data/eval/` (jeux de vérification), sauvegardes Google Drive non chiffrées | R0.4 et R1.9 |

## 3. Décisions (prises le 21/12/2026)

Le document se contredit sur plusieurs points ; d'autres n'étaient pas tranchés. **L'auteur a accepté D1 à D16 telles
que proposées le 21/12/2026** : la colonne « Décision » s'applique. Les décisions marquées (A) sont aussi à soumettre à
l'avocat.

| | Question | Décision |
|---|---|---|
| **D1** | Le document porte à la fois les numéros v5.0, v5.1, v5.2 et v5.3 | `projet.md` passe en **v5.3**. Une seule liste « Ce qui change par rapport à la v4.16 » |
| **D2** | Correspondance entre l'ancienne et la nouvelle fiabilité | « sûr » confirmé par Sirene → **confirmé par Sirene** ; « sûr » lu tel quel → **lu au registre** ; « probable » → **à confirmer** ; « à vérifier » → **jamais livré**. Calcul inchangé (`categories.fiabilite`) ; `JUSTESSE_MESUREE` est réécrit avec ces libellés |
| **D3** | Trois durées coexistent : la fenêtre d'opportunité (30 / 60 / 90 jours), la conservation par type (180 / 120 / 90 jours, plafond de 12 mois) et l'actuelle `VALIDITE_JOURS` | **« à contacter avant le »** = date + fenêtre ; **« valable jusqu'au »** = date + durée de conservation du type ; `VALIDITE_JOURS` disparaît. Une seule table paramétrable (R1.6) |
| **D4** | Seuils d'anonymat différents : « aucune case de moins de 3 » (portrait), « moins de 5 praticiens » (agrégats CNAM), « sous le seuil » sans valeur (indices communaux) | **Un seul seuil, 3**, pour tout compte de personnes physiques : en dessous, la commune est regroupée à l'EPCI, puis au département, sinon on écrit « moins de 3 ». Les agrégats publiés par la CNAM gardent son propre seuil de 5. (A) |
| **D5** | Numéros douteux : la v4.16 (lot 3 de `plan-export-terrain.md`) les signale sans jamais les retirer ; le document veut les retirer s'ils sont « faux, personnels ou sous opposition » | Retrait automatique : mobile (traité comme personnel), opposition, numéro déclaré faux par un retour vérifié. Les autres doutes restent signalés |
| **D6** | La veille clients est à la fois « la seule brique où les noms sont permis » (Monétisation) et soumise à la ligne rouge 1 (« aucun nom dans les livrables ») | Le labo **récupère les noms qu'il a lui-même fournis**, rien de plus : ni nom ni RPPS tiré du registre, ni nouveau praticien. Cadre : contrat art. 28. (A) |
| **D7** | Alertes concurrents « en procédure », mais aussi « procédures jamais qualifiées dans les livrables » | Libellé neutre : « annonce BODACC publiée le … » avec un lien vers l'annonce ; jamais « redressement » ou « liquidation » dans nos propres mots |
| **D8** | Cabinets de groupe : la méthode stricte rattache 291 cabinets (3,6 %) ; la variante SCM en rattacherait 38 % | Méthode stricte seulement, après la vérification à la main des 40 rapprochements douteux. Dénomination livrée : celle de Sirene pour un cabinet rattaché, jamais la raison sociale RPPS d'un cabinet de groupe ou individuel (elle contient souvent des noms). Variante SCM : question à l'avocat. (A) |
| **D9** | « Salarié, n'exerce plus, lieu inconnu : supprimé partout » — y compris dans la vue interne de l'auteur ? | Retiré de tous les livrables et de la vue par défaut de la page Historique. Le calcul reste, parce qu'il évite de fausses installations, et la vue Interne le montre pour vérifier |
| **D10** | Outils nominatifs de l'auteur : extrait de 20 lignes, « extrait » LinkedIn, dossier labo, courriels d'évaluation 2 à 6 | Les arrêter tout de suite (R0.2). L'évaluation par les labos devient l'**audit du fichier clients** (R3) ; le premier contact devient le portrait chiffré (R2) |
| **D11** | Le document veut une page publique, un formulaire d'opposition, un essai accepté en ligne et une inscription à la newsletter, alors que `CLAUDE.md` interdit toute mise en ligne avant le GO | Exception pour **une seule page statique** (bon usage des données et formulaire d'opposition), publiée après relecture de l'avocat et avant le premier signal livré. Essai de 30 jours : licence signée en PDF. Newsletter : outil d'envoi hébergé dans l'UE (formulaire et double confirmation chez l'outil) |
| **D12** | Archive locale conservée sans limite (votre décision) ; le document recommande une copie pseudonymisée et une date | Construire une **archive dérivée pseudonymisée** (`data/raw-pseudo/`) et faire lire l'historique dessus ; l'archive brute n'est plus lue par aucun traitement. Date de suppression de l'archive nominative : **à fixer par vous** avant R15. Conséquence : la vue Interne n'affiche plus de noms, et les jeux de vérification nominatifs ne peuvent plus être régénérés. (A) **Modifiée le 21/12/2026** : pas d'archive dérivée ; le traitement garde les noms, retirés seulement du fichier Excel final (voir R1.10). |
| **D13** | Sauvegardes non chiffrées sur Google Drive | Chiffrer l'archive de sauvegarde (age ou gpg) avant l'envoi ; clé hors de `data/` et hors de la sauvegarde. Google est cité dans le registre des traitements |
| **D14** | Le fichier de zone ne contient plus de cabinets individuels : ils passent en indice par commune. Le labo perd leurs téléphones | Confirmer : c'est le principal changement de valeur pour un prospecteur terrain. Question à poser pendant les 30 conversations |
| **D15** | Accès aux sources : le flux quotidien Sirene demande une clé de l'API Sirene (portail Insee) ; le RNE demande un compte INPI | Commencer par le **stock Sirene mensuel** (fichier public, sans compte) pour R1.2 ; flux quotidien et RNE en R6, après création des comptes par vous |
| **D16** | Jeux de vérification nominatifs (`data/eval/`) et sorties dans `data/out/` | Garder `data/eval/` 12 mois en interne pour les 100 vérifications par type, puis ne garder que les résultats chiffrés. Supprimer les exports et dossiers nominatifs de `data/out/` après le passage à la v5.3 (liste soumise avant suppression) |

| **D17** (22/12/2026) | La porte 1 (réponse écrite de l'ANS, avis d'un avocat ou de la CNIL) bloque toute vente alors que tout est prêt ; les autres réutilisateurs du RPPS déclarés sur data.gouv.fr publient sans un tel préalable | **Lever la porte 1** : vente manuelle de livrables réels tout de suite (option 1 : l'auteur livre depuis l'outil local ; en ligne, seulement la page publique, les mentions légales, les CGV et le paiement) ; **règles de livraison de la v5.3 gardées** ; courrier à l'ANS et questions à l'avocat **abandonnés** ; risque juridique accepté par l'auteur, non validé. L'application en ligne et les comptes clients restent après le GO |
| **D18** (22/12/2026) | Avec les seules structures, la vision de la zone reste partielle (36 à 56 % des cabinets visibles un par un) ; la CNIL (recommandations aux réutilisateurs, juin 2024) admet l'intérêt légitime pour un annuaire de professionnels limité aux données élémentaires publiées en données ouvertes, et pour la prospection par courrier, appel humain ou d'entreprise à entreprise | **Livrer les cabinets individuels et de groupe** avec nom d'exercice, adresse et téléphone fixe du cabinet ; numéro RPPS, e-mails, mobiles, parcours toujours interdits, aucun nom pour un centre de santé ; activé seulement une fois la page d'information publiée (`obligations.individuels_livres`) et la réutilisation déclarée. Détail : `plans/plan-d18-cabinets-individuels.md` |

## 4. Phase A — avant les préventes

### R0 — Décisions, arrêt des sorties nominatives, dossier

- **R0.1** Recueillir vos réponses aux décisions D1–D16 et les reporter dans ce plan. **Fait le 21/12/2026** (toutes
  acceptées telles que proposées).
- **R0.2** Arrêter les sorties nominatives de l'auteur, sans supprimer le code (D10) : `presentation.py` ne joint plus
  l'export Terrain et n'écrit plus les courriels 2 à 6 ; `vente.py gratuit` et la réponse « extrait » de `linkedin.py`
  sont désactivés avec un message qui renvoie au portrait (R2). Marquer `plan-evaluation-labos.md` « suspendu (v5.3) ».
  **Avant le 05/01/2027.** Test : aucun fichier produit par `presentation` ne contient de nom tiré de `act.nom`.
  **Fait le 21/12/2026.** Nouveau module `conformite.py` (motif commun `SUSPENDU`, `SortieSuspendue`). Écarts avec le
  texte ci-dessus : les courriels d'évaluation et le choix des 5 lignes sont **retirés** de `presentation.py` (ils
  restent dans l'historique git, commit b99da2d), ainsi que la fiche d'une page, qui décrivait le fichier nominatif et
  l'offre v4.16 avec le mot « sûr » ; le dossier ne contient plus que `1-premier-message.txt`, `1-linkedin.txt` et
  `LISEZMOI.html`, et retire les fichiers d'avant la v5.3 du même jour. Le portrait (R2) n'existant pas encore, la
  demande devient un **échange de 20 minutes** (réponse « oui ») dans le premier courriel (`courriel.py`, écart noté
  avec votre modèle), dans les textes LinkedIn du dossier et de la page Historique, et dans `linkedin.py`.
  `vente.gratuit`, la commande `gratuit` (code de sortie 2), la tâche `extrait` et `POST /v1/prospects/{id}/extrait`
  (409) refusent l'envoi ; seul l'aperçu marqué « NE PAS ENVOYER » reste. Page Prospects : action « Envoyer
  l'extrait » retirée. `plan-evaluation-labos.md` marqué suspendu. Vérifié : 312 tests, `pnpm typecheck`.
- **R0.3** `projet.md` passe en v5.3, selon les conventions de `CLAUDE.md` : section 0 « Ce qui change par rapport à la
  v4.16 », avec les contradictions explicites (D7 de la v4.16 inversée, v4.13 D6 désormais résolue dans le sens du
  document, D5) ; sections 3.1 à 3.15 réécrites ; nouveaux points en section 7 (seuils, 86.23Y, chiffres secondaires) ;
  sources en section 8. Puis `pandoc` et mise à jour de `CLAUDE.md` et des deux README.
  **Fait le 21/12/2026.** Titre « Pilotage commercial de zone pour laboratoires de prothèse dentaire », tableau de
  décision v5.3 et 14 points « Ce qui change par rapport à la v4.16 » ; sections 3.1–3.3, 3.7–3.15, 5 et 6 réécrites ;
  3.4 complétée (sources retenues et écartées, signaux et vocabulaire, cabinets de groupe, colonnes livrées), mesures
  de la v4 gardées comme telles ; 3.6 « Production (v5.3) » ; statut des points 6, 7 et 12 ; section 7 (questions ANS
  et avocat, mesures à faire, chiffres secondaires) ; section 8. `projet.html`, `CLAUDE.md`, README et leurs rendus
  HTML mis à jour (extrait suspendu, réponse « oui »).
- **R0.4** Inventaire des fichiers nominatifs existants (`data/out/`, `data/eval/`, `data/clients/`, sauvegardes) en
  XLSX, avec une proposition de sort pour chacun. Rien n'est supprimé sans votre accord. **Fait le 21/12/2026** :
  `data/out/conformite/inventaire-nominatif.xlsx` (237 lignes, colonne « votre décision » à listes fermées ; une case
  vide vaut accord), guide `LISEZMOI-inventaire.html`, script `inventaire.py` à côté (hors du dépôt, comme `data/`).
  Sorts proposés : 142 supprimer (sorties d'avant la v5.3), 51 garder, 13 garder 12 mois, 7 supprimer après usage,
  21 à revoir, 3 chiffrer (sauvegardes). Détection : colonnes de nom, RPPS, e-mail, décideurs, ou « Dr » / « (RPPS n) »
  dans un texte ; PDF et DOCX non lus (« à vérifier »).

### R1 — Mise en conformité du pipeline (point 1)

Objectif : toute sortie destinée à un client passe par **une seule règle** de livraison, testée.

- **R1.1 Module `conformite.py`** : colonnes interdites dans un livrable (noms, prénoms, RPPS, e-mails, spécialités
  individuelles, ancien cabinet hors veille clients, dernière présence, statut « détachée », contexte d'exercice), types
  de structures livrables, mobiles, vocabulaire banni (« n'exerce plus », « reste salarié », « le retrouver à »,
  « détachée », « dernière présence RPPS », « sûr », « certifié CNIL »). Un test parcourt **toutes** les sorties client
  (fichier, export des mouvements en version client, portrait, rapport, newsletter, signaux), à la manière de
  `test_guide_sans_vocabulaire_interne`, et échoue sur une colonne ou un mot interdit, ou sur un nom de praticien du jeu
  de test.
  **Fait le 21/12/2026.** `conformite.py` : `COLONNES_INTERDITES` (noms techniques des deux exports, avec le motif),
  `VOCABULAIRE_BANNI` (`mots_bannis`, casse et apostrophe ignorées, « sûrement » permis), `est_mobile`
  (libphonenumber), `problemes` / `controler` / `textes_xlsx`, registre `SORTIES` (contrôlée / suspendue).
  `tests/test_conformite.py` vérifie chaque entrée du registre et échoue sur une sortie non vérifiée. Sorties
  contrôlées : premier courriel, messages LinkedIn, dossier de présentation, résumé de zone, relances (courriel,
  téléphone, SMS : la promesse d'extrait est retirée). Sorties **suspendues jusqu'à R4** (elles livrent encore des
  noms et des cabinets individuels), aperçu seulement (`APERCU-`, « NE PAS ENVOYER ») : fichier client
  (`segment.produire`, `fichier.build`, CLI `fichier --apercu`, route de production 409 sans `essai`, tâche de
  livraison en échec, bouton « Produire et livrer » désactivé) et version client de l'export des mouvements
  (`ConfigExport.apercu`, API 409, CLI `--apercu`, la page l'envoie d'office) ; la version interne reste.
- **R1.2 Nature de chaque structure** (`rattachement.py`) : `livrable` = société d'exercice (SEL, SCP), SCM, centre de
  santé, ou cabinet de groupe rattaché à une société Sirene par la méthode stricte (D8) ; sinon `indice` (cabinet
  individuel, cabinet de groupe non rattaché). Archivage du stock Sirene mensuel (`archive --source sirene-stock`,
  limité aux NAF 86.23Z / 86.23Y et aux formes juridiques utiles) ; reproduction de l'analyse du 20/12/2026 (mêmes
  chiffres à ±1 % sur la même extraction) ; XLSX pré-rempli et guide HTML pour les 40 rapprochements à vérifier à la
  main.

  **Fait le 21/12/2026.** `ingest/sirene_stock.py` (`archive --source sirene-stock`, hors `--source all` : ≈ 3 Go
  téléchargés, 15 Mo archivés : établissements 86.23Z / 86.23Y et tous ceux des SCM, avec leurs unités légales) ;
  `rattachement.py` (`prospection rattachement [--jour] [--reseau]`) reprend la méthode du script du 20/12/2026
  (retrouvé dans le journal de session). Sur l'extraction du 20/12/2026 et le stock du 01/12/2026 : **mêmes chiffres
  exactement** (A 73, B 1 377 dont 1 159 douteux, C 1 398, N 5 164 ; méthode stricte 291 ; contrôle sur les sociétés
  d'exercice 9 668 / 11 329 ; même tirage des 40). Seule la partie « signaux » diffère légèrement (55 installations et
  reprises au lieu de 54) : elle lit les mouvements du jour. Sorties : `data/out/analyse-groupes/rapport-rattachement.md`
  (comptes, le calcul s'arrête si un nom de praticien y figure), `verification-rattachements.xlsx` + `.html` (jamais
  réécrit une fois un verdict saisi ; remplace `verification-locale.xlsx`, même tirage, encore vide),
  `data/cache/rattachement/<jour>.json` (`nature` livrable / indice, rattachements A et B). `ban.completer` reprend
  désormais après une erreur passagère et garde les réponses reçues. **À faire par vous** : les 40 verdicts (D8).
- **R1.3 Diffusion partielle Sirene** : pour chaque structure livrable, contrôler `statut_diffusion` et
  `opposition_diffusion_commerciale` à chaque mise à jour (cache existant de `sirene.py` / `telephones.py`, puis stock
  mensuel). Statut « P » ou opposition : la structure est **exclue** de tous les livrables, pas seulement son SIRET.
  Compteur dans le tableau de remplissage.
  **Fait le 21/12/2026 sur les caches ; le stock viendra avec R1.2.** `diffusion.py` (`verifier`) lit les réponses en
  cache de l'API Recherche d'entreprises et les fiches Sirene des mouvements, puis `sirene_stock.diffusion()` quand le
  stock sera archivé ; `fichier.exclure_diffusion` retire la structure (SIRET livré ou du RPPS) ; Lisez-moi « Diffusion
  Sirene » : structures retirées et structures dont la diffusion n'est pas vérifiée. Constat sur les caches réels :
  484 unités sur 2 387 connues s'opposent à la diffusion commerciale (souvent des sociétés d'exercice), 4
  établissements en diffusion partielle ; l'API Recherche d'entreprises ne renvoie que des unités « O ».
- **R1.4 Téléphones** : mobile jamais livré, quelle que soit la source (RPPS, Ameli, correction manuelle) ; texte
  « numéro mobile non transmis » ; retraits selon D5 ; numéro Ameli seulement si le praticien figure encore dans le
  dernier fichier Ameli (à vérifier dans `enrich/ameli.py`). `contacts-manuels.csv` n'est pas modifié : le filtre
  s'applique à la livraison.
  **Fait le 21/12/2026 (sauf l'opposition par numéro, reportée à R1.8 : la base l'accepte mais
  `store.exporter_oppositions` ne l'exporte pas).** `correction.resolve` écarte tout numéro mobile (libphonenumber),
  quelle que soit la source, et prend le meilleur fixe restant ; `mobile_retire` donne « numéro mobile non transmis »
  dans `telephone_info` ; la valeur d'origine `telephone_rpps` mobile est masquée à la livraison et le contrôle des
  numéros ne la cite plus. `mesure.py` garde les mobiles (`mobiles=True`) pour rester comparable à la phase A ;
  `telephones.VERSION` = 4. Numéro faux : la règle `invalider` de `contacts-manuels.csv` existait déjà. Ameli : la
  correction lit déjà le dernier fichier archivé seulement (vérifié). Test : `test_mobile_jamais_livre`.
- **R1.5 E-mails du RPPS** : ne plus les lire en dehors de l'archive brute (`ingest/rpps.py` ne sélectionne plus la
  colonne, `cle_contact` sans e-mail, colonnes `email*` retirées de `fichier.COLUMNS`, `enrich/email.py` n'est plus
  appelé). Le cache `data/cache/mx.json` est supprimé.
  **Fait le 21/12/2026.** `ingest/rpps.NON_LUES` : la colonne n'est plus sélectionnée (sortie toujours vide, archive
  brute intacte) ; `cle_contact` = téléphone seul ; plus de contrôle MX ; `email`, `source_email`, `email_rpps`,
  `email_mx_ok`, `a_email` retirés de `fichier.COLUMNS` (`fichier.RETIREES` : une spécification enregistrée les perd
  en silence ; filtre `avec_email` : « avec » ne garde rien) ; `data/cache/mx.json` supprimé. Les jours déjà
  construits de `data/historique/` gardent `email_rpps` : ils seront reconstruits sans e-mail en R1.10.
- **R1.6 Durées paramétrables** : `src/prospection/conservation.toml` = durée par type d'événement (180 / 120 / 90 jours),
  plafond de 365 jours imposé par le code, fenêtre d'opportunité (30 / 60 / 90 jours) ; utilisé par les signaux (R4),
  la période « apparu dans nos données » (au plus 12 mois) et le contenu du jeu de production (R15). Remplace `VALIDITE_JOURS`
  (D3).
  **Fait le 21/12/2026.** `conservation.toml` + `conservation.py` (`valable_jusqu_au`, `a_contacter_avant`,
  `encore_valable`, `controler_periode`) ; une durée hors de 1–365 jours est refusée au chargement ; `segment.Periode`
  refuse plus de 12 mois ; `categories.VALIDITE_JOURS` supprimé (le sous-type donne `validite_jours` et
  `fenetre_jours`, aussi dans l'API). Écart : « arrivée dans une équipe » passe de 90 à 120 jours (nouveau praticien).
- **R1.7 Seuils d'anonymat** (`agregats.py`) : une fonction unique « compte publiable » (D4) et le regroupement commune
  → EPCI → département. Ajout du COG de l'Insee (commune → EPCI, canton) dans `data/ref/`, résolu par l'API
  data.gouv.fr comme les autres sources. Servira à R2, R4, R5 et R8.
  **Fait le 21/12/2026.** `agregats.py` : `SEUIL` = 3, `SEUIL_CNAM` = 5, `compte_publiable`, `regrouper` (commune,
  puis communes sous le seuil réunies par EPCI, puis département, « moins de 3 » en dernier ; cases sans
  recouvrement). Écart : l'EPCI vient de geo.api.gouv.fr (même source que les communes, `data/ref/epci.json.gz`,
  `geo.epci_de` ; arrondissements de Paris, Lyon, Marseille rattachés à leur commune) plutôt que du fichier COG brut ;
  le canton n'est pas repris (D4 n'en a pas besoin).
- **R1.8 Pseudonymisation et opposition** : `pseudonyme.py` = HMAC-SHA256 du numéro RPPS avec une clé secrète rangée
  hors de `data/` (par exemple `~/.config/prospection/cle-pseudonyme`, absente des sauvegardes de `data/`). En local,
  le numéro reste en clair ; il est pseudonymisé dans tout ce qui sort de la machine. Liste d'opposition unique et
  minimale (identifiant pseudonymisé, id_structure, SIRET, téléphone ; date ; source) : migration SQLite qui reprend
  `data/opposition.csv`, laquelle devient un export.
  **Fait le 21/12/2026.** `pseudonyme.py` : HMAC-SHA256, clé `~/.config/prospection/cle-pseudonyme` (créée au premier
  usage, droits 600 ; `PROSPECTION_CLE_PSEUDONYME`), `sql()` calcule le même pseudonyme dans DuckDB (`sha256` natif).
  Liste unique = table `opposition` de la base : type `rpps` gardé sous son pseudonyme (les numéros en clair d'avant
  sont pseudonymisés à l'ouverture), nouveau type `telephone` (le numéro seul est retiré, D5 ; « numéro retiré
  (opposition) ») ; export `rpps_pseudo;id_structure;siret;telephone` ; `opposition.load` lit les colonnes par nom et
  pseudonymise une colonne `rpps` en clair (liste d'un client). Écart : pas de migration du fichier `data/opposition.csv`,
  absent des données réelles ; il reste lu s'il existe. Page Oppositions : type Téléphone, pseudonyme abrégé.
- **R1.9 Sauvegardes chiffrées** (D13) : `deploy/sauvegarde-simple.sh` chiffre l'archive avant l'envoi. **Le test réel
  de l'envoi vers Google Drive sera lancé par vous** (la règle locale protège `rclone sync` dans ce script).
  **Fait le 21/12/2026 (testé en local seulement).** gpg symétrique AES-256 dans un tube depuis tar (aucune archive en
  clair), relecture par déchiffrement, archives `.tar.gz.gpg`, phrase de passe `~/.config/prospection/cle-sauvegarde`
  (le script refuse de tourner sans elle ou si ses droits ne sont pas 600), copies locales en clair supprimées,
  `anciennes` / `purger-anciennes` pour les archives non chiffrées restées sur Drive. Essai complet sur des dossiers
  temporaires (destination rclone locale). **À faire par vous** : créer la phrase de passe et la ranger dans un
  gestionnaire de mots de passe, puis lancer une sauvegarde réelle et `purger-anciennes`.
- **R1.10 Archive pseudonymisée** (D12, si acceptée) : `archive_pseudo.py` produit `data/raw-pseudo/<source>/<date>/`
  (noms et prénoms retirés, RPPS remplacé par son pseudonyme, e-mails retirés) à partir de l'archive brute, sans jamais
  la réécrire ; `historique.construire` lit cette archive dérivée ; test : même nombre d'événements par type avant et
  après sur la même période. La suppression de l'archive nominative attend la date que vous fixerez.

  **Remplacé le 21/12/2026 par votre décision (D12 modifiée).** Question posée : les noms servent au second avis
  Ameli (rapprochement par prénom + nom, Ameli n'a pas de numéro RPPS), aux arrivées vues dans Ameli et à la classe A du
  rattachement (R1.2). Votre réponse : garder le traitement comme avant, avec les noms, et les retirer seulement du
  fichier Excel final. Pas d'archive `data/raw-pseudo/` ; l'historique continue de lire l'archive brute. Ce qui garantit
  l'absence de noms dans ce qui sort : R1.1 (colonnes interdites, contrôle des noms de praticiens du jeu de test dans
  chaque sortie client du registre `conformite.SORTIES`, test `test_chaque_sortie_client_est_verifiee`) et la
  suspension des sorties nominatives jusqu'à R4. Restent nominatifs, pour vous seul : la version interne de l'export,
  la page Historique (vue Interne), les aperçus `APERCU-` (« NE PAS ENVOYER ») et les classeurs de vérification. Risque
  résiduel : l'archive brute et l'historique gardent les noms sans limite de durée (même constat que D12).

Fin de R1 : le test de R1.1 passe sur toutes les sorties existantes, ou bien la sortie concernée est désactivée.

### R2 — Portrait chiffré de zone (point 2)

- Fonction `portrait.py` (zone = commune + rayon ou départements) : cabinets, centres, sociétés d'exercice, ODF,
  signaux positifs de l'année par type et par mois, couverture téléphonique en sites distincts ; aucun compte de
  personnes physiques sous le seuil (R1.7). Signale les zones à couverture dégradée (régions citées par le document,
  mesurées et non codées en dur).
- Sorties : une page PDF (même chaîne Jinja2 → WeasyPrint que la fiche d'offre) et un bloc sur la page Historique, qui
  remplace le résumé de zone actuel (commit 8ca1ddb). CLI `prospection portrait --code-postal … --rayon …`.
- `presentation.py` joint le portrait à la place de l'export Terrain. Le premier courriel (`courriel.premier_courriel`)
  garde vos modèles, sans les courriels d'évaluation.
- Test : aucun compte inférieur au seuil dans le PDF ni dans la réponse de l'API.

**Fait le 21/12/2026.** `portrait.py` (`calculer`, `ecrire_pdf`, gabarit `templates/portrait.html.j2`), CLI `prospection
portrait --code-postal | --commune | --depts [--rayon]`, `GET /v1/portrait` (remplace `GET /v1/mouvements/resume`) et
carte « Portrait de la zone » de la page Historique (`historique/Portrait.vue`), `2-portrait-de-zone.pdf` dans le
dossier de présentation. Écarts et ajouts :

- **Soustraction** : un compte masqué se retrouvait par différence avec le total (Paris 10 km : installations « moins
  de 3 » en novembre, 3 en décembre, total 4). Règle ajoutée, `agregats.total_sur` : un total n'est publié que si
  toutes ses parties le sont, sinon « non publié » ; pas de total par ligne dans le tableau mois × type.
- **Premier courriel et LinkedIn** au même seuil : « moins de 3 nouveaux cabinets ouverts », total « plusieurs »,
  « à moins de N km » à partir de 3 changements (`courriel.MIN_PROCHE`), communes citées à partir de 3. Le modèle de
  l'auteur est gardé ; les tests du courriel suivent ces règles.
- **Couverture dégradée** mesurée par région à chaque calcul : signaux positifs pour 1 000 structures, région signalée
  sous la moitié du taux national (`SEUIL_DEGRADE`, hypothèse). Le 21/12/2026 : Centre-Val de Loire, Corse, Guyane,
  La Réunion, Mayotte, Nouvelle-Aquitaine, Pays de la Loire (Bretagne n'y est pas, contrairement au document).
- **Téléphone** : Côte-d'Or 65 % des sites distincts (106 / 163) contre 85,7 % en Phase A : les mobiles ne sont plus
  livrés (R1.4). Paris 10 km : 80 %.
- Le zonage par rayon se fait entre centres de communes (comme les mouvements), pas depuis le code postal comme le
  fichier client.

### R3 — Audit du fichier clients et moteur de veille clients (point 3)

Cadre : le labo est responsable de traitement, l'auteur est son sous-traitant (art. 28), même pour l'audit gratuit.

- **R3.1 Espace étanche** : `data/clients/<id>/sous-traitance/`, avec une date de suppression enregistrée. Aucun code
  de ce module n'écrit dans la base maître, dans `contacts-manuels.csv` ni dans les oppositions ; un test le vérifie
  (aucune écriture hors de l'espace du client).
- **R3.2 Import de la liste** (XLSX / CSV : nom du cabinet ou du praticien, adresse, téléphone) et rapprochement local
  avec le registre (nom + code postal, puis adresse, mêmes règles que `enrich/ameli.py`). Le résultat garde les
  identifiants pseudonymisés, jamais les noms tirés du registre (D6).
- **R3.3 Audit** (XLSX pré-rempli + guide HTML, comme les vérifications à la main) : coordonnées corrigées et leur
  source, cabinets non retrouvés au registre, structures qui ont changé (nouvelle adresse, structure non retrouvée,
  coordonnées modifiées). Ligne par ligne, vérifiable par le labo. Suppression de la liste après livraison, sauf
  abonnement.
- **R3.4 Veille** : à chaque mise à jour, alertes neutres sur les seuls clients du labo : « coordonnées du cabinet mises
  à jour », « votre client a changé d'adresse d'exercice » (cabinet libéral seulement), « structure non retrouvée à la
  dernière mise à jour, à vérifier ». Le suivi passe par les identifiants pseudonymisés, ce qui le rend possible plus
  tard dans la base de production sans nom.
- **R3.5** Modèle de contrat art. 28 (gratuit et payant) dans `templates/` : projet, relu par l'avocat en RJ.
- Mesure : part des lignes retrouvées sur un jeu fictif, puis sur la première vraie liste.

**Fait le 21/12/2026** (`sous_traitance.py`, CLI `prospection sous-traitance importer | auditer | veiller | clore |
contrat | purger`, `templates/contrat-sous-traitance.html.j2`). Choix et écarts :

- **Espace** : `data/clients/<id>/sous-traitance/`, suppression par défaut 30 jours après l'import (**hypothèse**,
  `--conservation-jours`), `purger` à lancer à la main (pas encore de tâche planifiée) ; `clore` après livraison. Le
  test compare toute l'arborescence de `data/` hors de l'espace avant et après import, audit et veille. L'espace est
  dans `data/`, donc dans la sauvegarde chiffrée quotidienne : une liste supprimée y reste jusqu'à la rotation des
  archives (2 sur Drive, 1 en local).
- **Rapprochement** sur les structures livrables du périmètre (`fichier.compute` sans réseau) : une structure en
  opposition ou en diffusion partielle Sirene ressort « non retrouvé », sans dire pourquoi. Les noms du registre
  restent en mémoire, jamais écrits ; le suivi garde les pseudonymes (structure et RPPS) et les coordonnées publiées.
- **Mesure sur un jeu d'essai** tiré du registre réel (`jeu_essai`, 5 présentations : nom complet et adresse, « Dr »
  + nom, nom seul sans adresse, adresse abrégée, « Cabinet » + nom avec un mauvais numéro), comptes seulement : Côte-
  d'Or 130 / 137 retrouvées (94,9 %), Rhône 238 / 250 (95,2 %), **aucune fausse**. Optimiste : le jeu vient du registre
  lui-même ; la vraie mesure reste la première liste d'un labo.
- **Veille** : réservée à l'abonnement ; une alerte par client suivi (deux lignes du labo qui pointent vers le même
  cabinet ont chacune leur alerte). Pas encore de déclenchement automatique après chaque mise à jour de l'historique.
- **Contrat** : projet gratuit / abonnement, marqué « à faire relire par un avocat », à joindre au dossier RJ.
- Pas d'écran dans l'interface pour l'instant (ligne de commande seulement).

### R4 — Signaux de structures, indices communaux, exports (point 4)

- **R4.1 Signaux** (`signaux.py`, au-dessus de `mouvements.lister`, détection inchangée) : seuls les événements
  positifs des structures `livrable` (R1.2) deviennent des signaux, avec les libellés du document : « Nouvelle structure
  inscrite », « Nouveau titulaire dans la structure », « Structure inscrite à une nouvelle adresse », « Nouveau site de
  la structure », « La structure compte désormais N praticiens » (nouveau, déduit de `nb_praticiens`), « Centre de santé
  dentaire ouvert ». « Société d'exercice dentaire créée » arrivera avec R6. Départs, « détachée », salariés et lieux
  inconnus : aucun signal (D9). Arrivées à confirmer : masquées.
- **R4.2 Libellé neutre** : un texte construit à partir de la structure seule (type, dénomination, adresse, date),
  jamais à partir de `detail`. `evenement_court` sert de base.
- **R4.3 Indices par commune** : installations, reprises et nouveaux lieux des structures `indice`, comptés par commune
  et par mois, regroupés selon R1.7. Feuille séparée « Indices par commune ».
- **R4.4 Fiabilité et priorité** : libellés D2 ; « à vérifier » jamais livré ; formulation neutre ; fenêtre
  d'opportunité et dates selon D3 ; sortie du flux à la fin de la durée de conservation.
- **R4.5 Profils** : `TERRAIN` et `COMPLET` réécrits selon le tableau du document (ordre de grandeur du nombre de
  praticiens : 1, 2–3, 4–9, 10 et plus ; colonnes de suivi à listes fermées : à contacter, intéressé, pas intéressé,
  rappeler le, opposition ; aucun texte libre). « Site web » n'a pas de source aujourd'hui : colonne absente tant
  qu'aucune source publique n'est retenue. Nouveau profil **`INTERNE`** : toutes les colonnes, RPPS compris ; refusé par
  `exporter` dès qu'un client ou une commande est fourni, ou quand le mode production est actif. Les profils enregistrés
  en base qui citent une colonne interdite perdent cette colonne à la lecture (mécanisme `avertissements` existant).
- **R4.6 Fichier de zone** : `fichier.py` ne livre plus que les structures `livrable` (D14), plus la feuille d'indices ;
  `segment.SpecV5` (+ `MONTEES`) pour le nouveau périmètre ; le Configurateur suit.
- **R4.7 Traçabilité** : mention des sources et dates sur chaque export, identifiant de commande, filigrane par client
  (feuille de garde + propriétés du classeur), et une ligne `livraison_ligne` pour **chaque** ligne livrée, quel que soit
  l'export (fichier, signaux, essai). Propagation art. 19 : une opposition enregistrée produit la liste des clients qui
  ont reçu la ligne, et un brouillon de courriel par client (jamais envoyé automatiquement).
- **R4.8 Lisez-moi et Guide** : obligations du client (information au premier contact selon le modèle, remontée des
  oppositions sous 72 h, durée de la licence, appels humains seulement, plages d'appel), lien vers la page de bon usage.
- Fin de R4 : export Terrain réel sur une zone test (par exemple Cagnes-sur-Mer, comme le 17/12/2026), relu par vous ;
  test R1.1 vert ; Playwright Historique et Configurateur mis à jour.

**R4.1 à R4.4 faits le 21/12/2026** (`signaux.py` : `construire` sur les lignes client de `mouvements.lister`,
`lister`). Choix : un signal par structure, par libellé et par jour (les praticiens d'un même événement ne font qu'un
signal) ; « La structure compte désormais N praticiens » écrit N en ordre de grandeur (2 à 3, 4 à 9, 10 et plus), par
prudence avec le seuil de 3 ; un nouveau praticien n'est un signal que si l'effectif connu est d'au moins 2 ; les
indices excluent aussi les lignes « à vérifier » et les structures en diffusion partielle ou en opposition
commerciale ; une structure apparue après le dernier rattachement prend la nature de son secteur (cabinet de groupe :
indice). Mesure sur l'historique courant (premier événement le 20/11/2026, donc un mois seulement), France : 29
signaux (15 nouvelles adresses, 8 équipes agrandies, 2 centres ouverts, 2 nouveaux sites, 1 nouvelle structure, 1
nouveau titulaire ; 12 confirmés par Sirene, 9 lus au registre, 8 à confirmer ; 12 avec un téléphone) et 41 cases
d'indices sur deux mois. L'opposition commerciale Sirene écarte 53 lignes, soit presque la moitié des événements
positifs des structures livrables : à mesurer de nouveau quand l'historique sera plus long. Zone de Cagnes-sur-Mer
(40 km) : 1 signal, 4 cases d'indices.

**R4.5 fait le 21/12/2026** (`export_signaux.py`, `GET /v1/signaux`, `GET /v1/signaux/export`, CLI `signaux`, bouton
« Export XLSX » en version client). Choix : un export séparé pour les signaux plutôt qu'une réécriture de
`export_mouvements`, construit praticien par praticien ; ce dernier ne sert plus qu'à l'auteur (profil `Interne`,
refusé avec un client, une commande ou en mode production `PROSPECTION_MODE=production`). Profils intégrés Terrain et
Complet seulement, pas encore de profil enregistré pour les signaux. Colonnes absentes faute de source pour les
signaux : site web, groupe, gestionnaire et son standard. Le Lisez-moi porte déjà les obligations du client (R4.8 en
partie) et les propriétés du classeur le nom du client (R4.7 en partie). **Question ouverte** : une société
d'exercice unipersonnelle porte souvent le nom de son praticien (« SELARL DU DOCTEUR … », 1 praticien) ; la
dénomination est livrée telle que publiée, comme le prévoit le document, mais elle désigne alors une personne : à
poser à l'avocat avec le lot RJ.

**R4.6 fait le 21/12/2026** (`fichier.livrer`, `fichier.COLONNES_CLIENT`, `write(client=True)`, `segment.SpecV5`,
profils du fichier et Configurateur). Choix : les lignes de `fichier.compute` ne changent pas (le portrait, la
sous-traitance et les mesures les lisent) ; la livraison client les filtre et les projette. Retirés aussi du fichier
client : le téléphone brut du RPPS (il peut être un mobile), `nb_decideurs` et `nb_salaries` (petits comptes de
personnes) ; `nb_praticiens` en ordre de grandeur. Un événement « à vérifier » laisse la structure en « Établi ». La
livraison reste suspendue jusqu'à R4.7 (journal ligne par ligne) : seul l'aperçu est produit, au contenu client.
Mesure sur l'extraction du 21/12/2026 (aperçus sans réseau) : Côte-d'Or 111 structures livrées (90 sites), 104 en
indice, téléphone 48,9 % des sites distincts ; Rhône 549 (433 sites), 362 en indice, 88,9 % ; 40 km autour de
Cagnes-sur-Mer 356 (312 sites), 617 en indice, 68,9 %. Le principal changement de valeur (D14) se voit : entre 40 % et
65 % des structures de la zone ne sont plus livrées une par une.

**R4.7 fait le 21/12/2026** (`tracabilite.py`, migration 5 `envoi` / `envoi_ligne`, routes
`/v1/oppositions/{id}/propagation` et `/brouillons`, bouton « Clients concernés » de la page Oppositions). Choix : un
journal propre à toutes les livraisons à côté de `livraison` (gardé pour les commandes) ; par ligne, l'identifiant
livré (`id_structure` ou `id_signal`), la structure, le SIRET et le téléphone livré, jamais un nom ni un numéro RPPS ;
une opposition par numéro RPPS retrouve les structures du praticien dans l'historique courant (par pseudonyme). Le
fichier de zone n'est plus suspendu : il est livré par une commande payée qui a un client (filigrane « Destinataire »
et propriétés du classeur), hors commande seul l'aperçu existe ; sortie `fichier_client` contrôlée. L'export des
signaux devient une livraison dès qu'un client est donné. Le fichier de contrôle (« essai ») n'est pas inscrit : il
n'est jamais envoyé. Rappel : la porte 1 (réponse de l'ANS et avis d'avocat) reste la condition de toute vente ou
livraison réelle, l'outil ne la vérifie pas.

**R4.8 fait le 21/12/2026** (`obligations.py`). Le Lisez-moi du fichier de zone et celui des signaux portent les mêmes
lignes : information au premier contact avec un modèle de mention à lire ou écrire tel quel (sources publiques, refus
possible, lien vers la page), opposition à transmettre sous 72 heures, appels humains seulement dans les plages du
dossier (8 h–20 h en semaine, 9 h–20 h le samedi, jamais le dimanche ni les jours fériés ; le texte de R4.5 disait
« du lundi au vendredi », corrigé), limites de la licence, lien vers la page de bon usage. L'adresse de la page se
règle dans `data/vendeur.toml` (`[bon_usage] url`) ; vide, toute livraison à un client est refusée
(`obligations.exiger_page`), ce qui applique D11 (page publiée avant le premier signal livré). Le modèle de mention
est une proposition : à faire relire par l'avocat avec la page.

**Relecture de fin de R4 (21/12/2026, 40 km autour de Cagnes-sur-Mer)** : signaux
(`data/out/signaux/signaux-06027-40km-2026-12-21.xlsx`, 1 signal, 4 cases d'indices) et aperçu Terrain du fichier de
zone (`data/out/apercu-fichier/relecture-terrain-cagnes/2026-12-21/`, 356 structures, 312 sites, 240 avec un
téléphone). Corrigé après une première lecture : le « Que faire » du fichier renvoyait à la colonne « ancien_cabinet »,
qui n'est plus livrée (textes client `fichier.QUE_FAIRE_CLIENT`, centrés sur la structure, aussi dans le Guide) ; une
même structure était « confirmé par Sirene » dans les signaux et « lu au registre » dans le fichier (le fichier prend
désormais le texte, la fiabilité et la validité de son signal, `fichier.signaux_zone`) ; la feuille « Changements »
avait des en-têtes techniques et un identifiant vide (elle liste maintenant les signaux de la zone, en-têtes lisibles ;
en-têtes du Guide lisibles aussi). Reste ouvert : 132 structures sur 356 ont un seul praticien et leur dénomination le
nomme souvent (question RJ). Relecture de l'auteur attendue pour clore R4.

### R5 — Rapport de zone mensuel (point 5)

- `rapport_zone.py` : portrait (R2) + signaux du mois + indices + évolution sur 12 mois. Sources nouvelles : zonage ARS
  (data.gouv.fr), activité des chirurgiens-dentistes par département (CNAM open data), démographie agrégée (DREES).
  Chaque source est archivée par `archive.py`, avec un manifeste.
- PDF + XLSX ; tâche du worker après chaque `historique` du début du mois.
- Sert de base à la newsletter (R8), aux rapports ponctuels et au calibrage du rayon proposé (2 à 3 signaux par mois
  selon l'historique de la zone ; volume attendu affiché avant l'achat).

**R5.1 et R5.2 faits le 21/12/2026** (`ingest/contexte.py`, `rapport_zone.calculer`). Sources vérifiées sur
data.gouv.fr le 21/12/2026 et archivées par `prospection archive --source contexte` (aussi dans `--source all` ; dans
la tâche du worker, un échec est noté sans bloquer l'historique) :

| Source | Jeu | Licence | Publication archivée |
|---|---|---|---|
| Zonage des chirurgiens-dentistes par commune (arrêtés ARS, méthode de l'arrêté du 20/03/2024) | Atlasanté « Zonages des professionnels de santé libéraux », `t-zonages-com.csv` | Licence Ouverte 2.0 | 14/12/2026 |
| Effectifs, densité et honoraires des chirurgiens-dentistes libéraux par département, 2010–2025 | CNAM, data.ameli.fr (filtré aux dentistes à l'export) | **ODbL** | 22/10/2026 et 12/10/2026 |
| Démographie des chirurgiens-dentistes (RPPS au 1er janvier, 2012–2026) par département, âge, exercice | DREES, classeur « Chirurgiens-dentistes RPPS » | Licence Ouverte 2.0 | 17/11/2026 |

L'URL publiée de la ressource de zonage mène à une page 404 : l'archivage passe par le lien stable de data.gouv.fr
(`datagouv.lien_stable`). Le rapport est calculé en comptes seulement : portrait (R2), signaux du mois par événement et
par fiabilité, indices par commune du mois, évolution sur 12 mois, zonage des communes de la zone (communes et
population par niveau), chiffres CNAM et DREES par département et pour la France (seuil de 5 pour la CNAM), volume
attendu et rayon proposé pour une zone commune + rayon (plus petit rayon de 10 à 100 km qui donne au moins
2 signaux par mois sur tout l'historique : **hypothèse**, `CIBLE_PAR_MOIS`). La liste des signaux n'est jamais dans
le rapport : elle part par l'export des signaux, déjà journalisé (R4.7). Mois par défaut : le dernier mois terminé que
l'historique couvre, même en partie. Mesure du 21/12/2026 (historique depuis le 19/11/2026, 33 jours) : 40 km autour
de Cagnes-sur-Mer, 1 signal en décembre, environ 0,9 signal par mois au rayon choisi et aucun rayon jusqu'à 100 km
n'atteint 2 par mois ; 143 communes, dont 87 très sous-dotées (197 472 habitants) et 8 non prioritaires
(456 079 habitants) ; Paris 10 km : 3 signaux en décembre, environ 5,5 par mois, rayon proposé 10 km. Questions pour
l'avocat (RJ) : la licence ODbL des chiffres CNAM (attribution, partage à l'identique d'une base dérivée) dans un
classeur livré. Restent : R5.3 (PDF et XLSX, livraison au client avec l'export des signaux), R5.4 (tâche du worker
au début du mois, CLI, API, interface).

**R5.3 fait le 21/12/2026** (`rapport_zone.produire`, gabarit `templates/rapport-zone.html.j2`, sortie
`rapport_zone` contrôlée). Un PDF de 2 à 3 pages (ce mois-ci, 12 mois, volume attendu, votre zone, contexte) et un
classeur (Lisez-moi, Ce mois-ci, Indices du mois, Sur 12 mois, Votre zone, Volume attendu, Zonage ARS, Départements),
tous deux en comptes seulement et passés par `conformite.controler`. Sans client : aperçu dans
`data/out/rapports/apercu/<mois>/`, montrable pendant une conversation comme le portrait. Avec un client : page de bon
usage exigée (D11), dossier `data/out/rapports/<client>/<mois>/`, filigrane, et les signaux du mois livrés à côté par
`export_signaux.livrer` (journal ligne par ligne, R4.7) ; le rapport est écrit d'abord, pour qu'un rapport refusé ne
laisse aucune livraison au journal. Le rapport lui-même n'est pas inscrit au journal : il ne contient aucune ligne
livrée. La mention de licence ODbL de la CNAM figure dans les sources du PDF et du classeur. Aperçu réel :
`data/out/rapports/apercu/2026-12/rapport-zone-40-km-autour-de-cagnes-sur-mer-2026-12.pdf` (3 pages ; téléphone
fixe publié pour 569 des 763 lieux d'exercice de la zone, 74,6 %). Reste R5.4.

**R5.4 fait le 21/12/2026 ; R5 terminé.** Tâches du worker `rapport_zone` (aperçu d'une zone, ou livraison au client
d'un abonnement) et `rapports_mensuels`, suite de chaque `historique` : une fois par mois (état `rapports_mensuels` de
la base), une tâche `rapport_zone` par abonnement en cours de la table `abonnement` (actif, commencé, pas fini ; zone
lue dans sa spécification de segment : départements, région, rayon autour d'un code postal ; une zone nationale n'a pas
de rapport). La table `abonnement` existe depuis le plan v5 mais rien ne la remplit encore : aujourd'hui, la tâche
mensuelle ne dépose rien. CLI `prospection rapport-zone`, route `POST /v1/rapport-zone` (aperçu seulement : les
rapports livrés partent des abonnements), bouton « Rapport du mois » sur la carte du portrait de la page Historique.
À faire hors R5 : créer un abonnement depuis une commande payée (interface), quand la porte 1 sera passée.

### RJ — Dossier juridique (hors code, en parallèle)

Le code produit les pièces ; vous les faites relire. Rien ici n'est un conseil juridique.

| Pièce | Contenu | Produit par |
|---|---|---|
| Courrier à l'ANS | Section 5 de la Charte RPPS et données en accès libre ; information publique suffisante sans donnée nominative livrée | Projet à rédiger |
| Questions à l'avocat ou à la CNIL | SCM à l'adresse d'un cabinet de groupe (D8) ; dénomination « SELARL du Docteur X » ; seuil des indices (D4) ; exception de l'art. 14.5.b ; D6, D11, D12 | Mise à jour de `data/out/avocat/` |
| Registre des traitements, test de mise en balance par brique, note art. 14.5.b, AIPD (logiciel PIA de la CNIL) | Avec la méthode de fiabilité et les mesures de R1 | Projets à rédiger |
| CGV et licence, contrat art. 28, contrat d'hôte, limitation de responsabilité | Clauses listées dans la section Conformité du document | Modèles dans `templates/` |
| Page « Réglementation et bon usage des données » | Contenu listé dans le document ; formulaire d'opposition | Page statique (D11) |
| DPO | Désignation d'un DPO externe, ou note expliquant pourquoi l'art. 37 ne s'applique pas | À décider |
| Réutilisation déclarée sur data.gouv.fr (RPPS, Ameli, Sirene) | — | Par vous, après la porte 1 |

## 5. Phase B — pendant les conversations (local, rien n'est livré avant la porte 1)

- **R6 Sources** : flux quotidien Sirene 86.23Z (86.23Y à partir du 01/01/2027, à vérifier sur la source primaire),
  liens de succession, RNE / INPI (créations de SELARL et SELAS, transferts de siège ; ni dirigeant, ni associé, ni
  domicile), BODACC étendu aux labos (rapprochement par SIREN avec la table `labo`). Retrait du secours de l'ancien
  FINESS. Surveillance de fraîcheur par source (alerte de silence dans `GET /v1/historique` ou une route dédiée).
  Mesure de l'objectif annoncé : de 164 à environ 280 signaux fiables par mois en France, une **estimation** à
  confirmer.
- **R7 Alertes concurrents** : labos en société fermés, radiés, cédés, ou avec une annonce BODACC (D7), dans la zone ;
  labos en nom propre en indice par commune ; carte sur la page Recrutement (données existantes de `labos.py`).
- **R8 Newsletter** : générée depuis R5 et R7 (baromètre régional, marchés publics avec un décalage, créations et
  fermetures de labos en chiffres, veille réglementaire, conseil pratique, aperçu chiffré de la zone sans nom ni
  commune) ; 2 à 3 flashs par trimestre. Inscription volontaire avec double confirmation, chez un outil hébergé dans
  l'UE, sans pixel ; les labos de la page Recrutement sont invités, jamais inscrits d'office ; un labo en entreprise
  individuelle n'est jamais nommé. Brouillon relu par vous avant chaque envoi.
- **R9 Veille réglementaire et modèles** : digest mensuel daté et sourcé (100 % Santé, MDR, cobalt CMR, démarchage) ;
  modèles de courriers et d'e-mails du labo avec mentions d'information et d'opposition ; le test anti-cadeaux
  (`test_courriers_modeles_sans_avantage`) est étendu à « offert », « gratuit », « cadeau ».
- **R10 Simulateur 100 % Santé** : honoraires limites publics et bases de remboursement (source à archiver), coût de
  revient saisi par le labo ; jamais de grille recommandée ni d'agrégation des prix des abonnés.
- **R11 Planificateur de visites** : itinéraire d'une journée sur les signaux et le fichier de zone (BAN déjà en place ;
  OSRM sur OpenStreetMap, attribution ODbL).
- **R12 Tournées de livraison** : collectes et livraisons quotidiennes sur les clients du labo (espace de sous-traitance
  R3), zone desservie J/J+1. Choix du solveur à faire (par exemple OR-Tools) : **à décider** en début de lot.
- **R13 Marchés publics** : alertes DECP / BOAMP sur les prothèses à façon, historique des attributaires, kit de pièces
  types ; aucune extraction d'agrégateurs privés.
- **R14 Fiches de préparation de visite** : par structure, type, taille en ordre de grandeur, ancienneté de
  l'établissement, zonage ; aucun nom.

Chaque lot de la phase B commence par une mesure (volume, couverture) consignée dans `plans/`, comme pour les lots
précédents.

**R6, découpage (22/12/2026).** Clé de l'API Sirene fournie par l'auteur (rangée dans
`~/.config/prospection/cle-api-sirene`, mode 600) ; pas de compte INPI : le RNE reste à faire. Lots : R6.1 flux
quotidien Sirene archivé ; R6.2 liens de succession (fichier mensuel public `StockEtablissementLiensSuccession`) ;
R6.3 signal « Société d'exercice dentaire créée » et rapprochement avec les signaux du RPPS ; R6.4 BODACC étendu aux
labos ; R6.5 fin du secours de l'ancien FINESS et fraîcheur par source ; R6.6 mesure du nombre de signaux par mois.

**Mesure de départ (22/12/2026, API Sirene).** Établissements d'activité 86.23Z créés par mois en France, de
décembre 2025 à novembre 2026 : 383 à 1 071 (médiane ≈ 500 ; pic de janvier), dont 63 à 137 par une personne morale
(catégories juridiques 5000 à 6999, médiane ≈ 90). Pour comparer : 29 signaux de structures sur le premier mois
d'historique RPPS (R4.1). Le flux quotidien compte environ 80 établissements traités par jour ouvré.

**R6.1 fait le 22/12/2026** (`ingest/sirene_flux.py`, `prospection archive --source sirene-flux`, aussi dans
`--source all` et, en facultatif, dans la tâche d'archivage du worker). Un dossier par jour de traitement Insee,
archivé une fois terminé et jamais réécrit (jour vide compris) ; premier passage : 31 jours en arrière. L'API renvoie
l'état civil des entrepreneurs individuels : il n'est jamais archivé (`CHAMPS_PERSONNE`). Premier archivage
(20/11 au 20/12/2026) : 1 742 établissements, dont 1 430 d'entrepreneurs individuels, 218 SELARL et 38 SELAS ;
12 sur 82 en diffusion partielle un jour type (gardés pour être exclus à la lecture). Rien ne les lit encore (R6.3).

**R6.2 fait le 22/12/2026** (`sirene_stock.archive_liens`, `sirene_stock.liens`). Le fichier mensuel public
`StockEtablissementLiensSuccession` (≈ 120 Mo) est archivé avec le stock, filtré aux liens dont le prédécesseur ou le
successeur est un établissement archivé (86.23Z / 86.23Y ou SCM) : `liens.parquet.gz`, 1,2 Mo pour décembre 2026,
85 498 liens. Sur 12 mois (décembre 2025 à novembre 2026) : 3 330 liens, dont 97 % entre deux établissements du même
SIREN (déménagements d'un établissement), 200 transferts de siège. Rapprochement avec l'historique courant : 28 des
56 déménagements RPPS qui ont un SIRET en sont le successeur, environ 17 avec un lien daté de moins d'un an avant le
mouvement (l'Insee précède souvent le registre). Confirmation indépendante d'un déménagement : branchée dans la
fiabilité avec R6.3. Le flux quotidien des liens existe dans l'API Sirene ; le fichier mensuel suffit pour l'instant.

**R6.3 fait le 22/12/2026** (`signaux.depuis_sirene`, `signaux_sirene`, `lien_confirme`). Un établissement du flux
Sirene créé dans la période par une personne morale, actif, diffusible, hors opposition (SIRET ou SIREN) et inconnu
du RPPS (aucun signal ni structure courante de même SIRET) devient un signal : « Société d'exercice dentaire créée »
(nouvelle unité légale, établissement siège créé à 31 jours près), « Nouveau site de la structure » (établissement
d'une société existante) ou « Centre de santé dentaire ouvert » (association, mutuelle, organisme public :
catégories 7, 8, 9). Fiabilité « à confirmer » tant que le RPPS ne l'a pas montré (**hypothèse** prudente, à mesurer
quand ces structures apparaîtront au registre) ; pas de téléphone ; colonne « Source du signal » dans le profil
Complet ; les entrepreneurs individuels ne donnent rien de plus (le RPPS les compte déjà dans les indices). Les
signaux Sirene entrent dans l'export des signaux, le rapport mensuel (évolution, volume attendu) et l'API ; pas dans
la feuille « Changements » du fichier de zone, qui suit les structures du RPPS. Un déménagement dont le SIRET succède
à un lien de succession daté de 365 jours avant à 31 jours après passe à « confirmé par Sirene » (jamais une ligne
« à vérifier »). Mesure du 22/12/2026 (historique RPPS depuis le 19/11/2026, flux Sirene depuis le 20/11/2026),
France : **95 signaux au lieu de 29**, dont 66 du flux Sirene (47 sociétés créées, 15 nouveaux sites, 4 centres) ;
écartés du flux : 1 331 entrepreneurs individuels, 99 diffusions partielles ou oppositions commerciales, 73 déjà
connus du RPPS, 72 fermés ; 1 déménagement confirmé par un lien (les autres l'étaient déjà par l'avis Sirene). Zones :
Cagnes-sur-Mer 40 km, 3 signaux dont 2 Sirene ; Paris 10 km, 12 dont 6 Sirene. Les dénominations de sociétés
unipersonnelles nomment souvent leur praticien, comme pour le RPPS : même question pour l'avocat (RJ).

**R6.4 fait le 22/12/2026** (`bodacc.archive_labos`, `bodacc.annonces_labos`, `labos.annonces_bodacc`,
`prospection archive --source bodacc-labos`, aussi dans `--source all` et, en facultatif, dans la tâche d'archivage
du worker). Les annonces d'un labo ne citent pas toujours « dentaire » : elles sont demandées par SIREN (lots de 100)
pour les labos présents en société de la table `labo` (ni entrepreneur individuel, ni opposition commerciale), hors
dépôts des comptes. Une annonce peut nommer un gérant ou un ancien propriétaire : seuls jour, numéro, famille et type
d'annonce, département, greffe, SIREN, code postal, ville et lien sont archivés, jamais le texte (`CHAMPS_LABOS`).
Rattrapage de 24 mois pour chaque SIREN vu pour la première fois (`rattrapage-<jour>/`), puis un dossier par jour de
parution, archivé quatre jours plus tard et jamais réécrit. Mesure du 22/12/2026 : 3 548 labos en société ; 778
annonces sur 24 mois touchant 565 labos (396 modifications, 261 procédures collectives, 72 ventes et cessions, 19
créations, 19 immatriculations, 11 radiations), 32 à 50 par mois ; 354 d'entre elles manquaient à l'archive par mots
clés. Fiche d'un labo sur la page Recrutement : « Annonce BODACC publiée le … », famille telle que le BODACC la nomme
et lien vers l'annonce (D7). Les alertes concurrents de la zone viennent avec R7.

**R6.5 fait le 22/12/2026.** Fin du secours sur l'ancienne extraction FINESS (environ semestrielle) : l'enrichissement
des centres lit seulement FINESS – Structures et échoue sans copie archivée ; l'ancienne extraction n'est plus
archivée par le worker ni par `--source all` (commande explicite gardée). Fraîcheur par source (`fraicheur.py`) :
date amont de la dernière copie archivée de dix sources, comparée à un délai d'alerte (**hypothèses** : RPPS et flux
Sirene 4 jours, BODACC 5, annonces des labos 8, Ameli 10, FINESS – Structures 12, stock Sirene 40, zonage, CNAM et
DREES 400) ; `GET /v1/sources/fraicheur`, commande `prospection fraicheur [--strict]`, alerte sur la page
Historique pour une source archivée par le worker en retard ou absente, avertissement au journal de la tâche
d'archivage (`sources_en_retard`). Au 22/12/2026 : toutes les sources à jour.

**R6.6 fait le 22/12/2026, R6 terminé sauf le RNE** (`mesure_signaux.py`, `prospection mesure-signaux [--du --au]`
→ `plans/mesure-signaux.md`, comptes seulement). France, du 20/11 au 19/12/2026 : la base v4 (mouvements positifs
hors « à vérifier », tous cabinets) donne 161 (les 164 de la v5.3, recomptés avec le code actuel) ; la v5.3 livre
**93 signaux de structures**, dont **21 confirmés par Sirene ou lus au registre** (RPPS 28 : 12 confirmés, 9 lus,
7 à confirmer ; flux Sirene 65, tous à confirmer), plus 8 cases d'indices publiées (25 événements) et 31 non
publiées ; médiane de 0 signal par département, 53 départements sur 101 sans signal. L'estimation « environ 280
signaux fiables par mois » n'est **pas atteinte** dans l'unité livrée : la v4 comptait des praticiens, la v5.3 des
structures ; le RNE, les marchés publics (R10) et FINESS n'ajoutent rien aujourd'hui. **Hypothèse** sur 12 mois :
environ 85 signaux Sirene par mois en moyenne (créations de sociétés : médiane 90, 69 le mois mesuré). À reporter
dans le dossier (section 0, 3.4, 7 : point « Apport de Sirene, du RNE et de BODACC ») à la prochaine révision ;
mesure à refaire chaque mois.

**R7, découpage (22/12/2026).** R7.1 flux Sirene des labos et mesure ; R7.2 alertes de zone (`concurrents.py` :
labo en société fermé, établissement de labo fermé dans la zone, annonce BODACC au libellé neutre D7 ; labos en nom
propre en indices par commune ; export, API, commande, journal des livraisons, comptes dans le rapport de zone) ;
R7.3 carte de la concurrence sur la page Recrutement.

**Mesure de départ (22/12/2026).** L'import hebdomadaire des labos ne garde que les entreprises avec un établissement
actif : un labo qui disparaît est « absent », sans dire pourquoi. Sur les 48 absents des trois imports France, l'API
Sirene en donne 24 cessés et 24 encore actifs (activité changée, établissement sorti du filtre) : une alerte
« fermé » demande Sirene. API Sirene, France, activité 32.50A : 43 établissements fermés en octobre 2026 (30 par une
société), 40 en novembre (27) ; 57 et 45 créés. 32.50A couvre aussi d'autres dispositifs médicaux : le rapprochement
avec la table `labo` (SIREN) reste nécessaire.

**R7.1 fait le 22/12/2026** (`sirene_flux.FLUX["sirene-flux-labos"]`, `prospection archive --source
sirene-flux-labos`, aussi dans `--source all` et, en facultatif, dans la tâche d'archivage du worker ; source suivie
par `fraicheur.py`). Même archivage que R6.1 (jour terminé, jamais réécrit, état civil des entrepreneurs individuels
jamais gardé) pour l'activité 32.50A (NAF 2025 32.50Y), environ 14 établissements par jour ouvré. Premier archivage
(31 jours, du 20/11 au 20/12/2026) : 268 établissements ; 43 fermés depuis le 20/11, dont 33 de labos connus de la
table `labo` (24 de sociétés : 12 dont l'unité légale a cessé, 12 dont un seul établissement ferme ; 9 en nom
propre) ; 34 créés (21 par une société). Annonces BODACC des labos sur la même période (R6.4) : 60 (29 modifications,
19 procédures collectives, 9 ventes et cessions).

**R7.2 fait le 22/12/2026** (`concurrents.py` ; `prospection concurrents --commune X [--rayon 40] | --depts 21
[--du --au] [--exclure-siren S] [--client C --commande N]` → `data/out/concurrents/` ; `GET /v1/concurrents`,
`GET /v1/concurrents/export` ; sortie `alertes_concurrents` dans `conformite.SORTIES` ; livraison inscrite au journal,
type `concurrents`, une ligne par alerte, `id_structure` = `labo:<SIREN>`). Labos suivis : labos certains ou probables
de la table `labo` (les orthopédistes et podologues du même code d'activité sont exclus). Trois alertes : « Labo
fermé » (unité légale cessée, flux Sirene des labos), « Établissement de labo fermé » (dans la zone, société encore
active), « Annonce BODACC publiée le … » avec le lien, sans rubrique (D7 stricte, décision de l'auteur du
22/12/2026). Labos en nom propre : fermetures en indices par commune (seuil 3), jamais listées. Écartés : labo du
client (`exclure_siren`), diffusion Sirene partielle, opposition commerciale. Une alerte reste valable 90 jours
(**hypothèse**). Rapport de zone : feuille et section « Concurrents » (comptes du mois par type) quand la base est
fournie (aperçu CLI, tâche du worker). Mesure, du 20/11 au 19/12/2026 : France 51 alertes (43 annonces BODACC,
5 labos fermés, 3 établissements fermés ; 7 écartées pour diffusion ou opposition) ; Cagnes-sur-Mer 40 km 5 ;
Paris 20 km 8 ; Côte-d'Or 1. **Question pour l'avocat (RJ)** : peut-on donner la rubrique officielle de l'annonce
BODACC (« Ventes et cessions », « Radiations », « Procédures collectives ») sans qualifier la procédure ?

**R7.3 fait le 22/12/2026, R7 terminé** (`labos.carte`, `GET /v1/labos/carte`, composant `recrutement/Carte.vue`,
onglets « Liste / Carte » de la page Recrutement). Mêmes filtres que la liste, toutes pages (au plus 3 000 points) :
chaque labo à son établissement le plus proche du point de référence, coloré selon ses alertes concurrents encore
valables (labo fermé, établissement fermé, annonce BODACC au libellé neutre avec le lien, sans alerte) ; les labos
absents du dernier import qui ont une alerte dans le rayon sont ajoutés ; un labo opposé n'apparaît jamais. Cercle du
rayon et point de référence ; double-clic : fiche du labo. Bibliothèque Leaflet 1.9 ajoutée à l'interface ; fonds de
carte OpenStreetMap chargés par le navigateur (seules les coordonnées des tuiles partent, aucune donnée de labo).
Usage interne : la carte livrée au client viendra avec l'application de production (R15). Paris 20 km : 390 labos,
15 alertes ; France : 2 822 labos, 107 alertes, 7 labos fermés ajoutés.

**R8 fait le 22/12/2026** (`newsletter.py`, gabarits `templates/newsletter.html.j2` et `newsletter.txt.j2`, commande
`prospection newsletter [--mois AAAA-MM] | --flash TITRE --texte FICHIER`, sortie `newsletter` dans
`conformite.SORTIES`). Un **brouillon** par mois dans `data/out/newsletter/<mois>/` : HTML de courriel (tableaux, styles
en ligne, ni image, ni pixel, ni lien suivi), version texte et un Lisez-moi de ce qui reste à faire avant l'envoi ;
rien n'est envoyé par l'outil. Contenu, en chiffres seulement (aucun nom de labo ni de praticien, aucune commune) :
signaux de structures du mois (registre et Sirene) avec le mois précédent, installations, reprises et nouveaux lieux
des cabinets individuels **à la région seulement** (au département, sous le seuil de 3, ils rendaient le total
régional « non publié » dans 7 régions sur 18), établissements de labos dentaires créés et fermés (flux Sirene des
labos : labos certains ou probables de la page Recrutement, plus les sociétés pas encore importées au nom dentaire ;
un entrepreneur individuel pas encore importé n'est pas compté, son nom n'est pas archivé ; diffusion partielle
jamais comptée), au seuil de 3 ; tableau par département pour les structures et les labos. Édito, conseil pratique et
veille réglementaire : textes de l'auteur dans `data/newsletter/<mois>.toml`, sinon « À rédiger » (la veille datée
et sourcée viendra de R9). Flash : un titre et un texte de l'auteur, même mise en page, même contrôle. Marchés
publics avec R13. L'outil d'envoi (hébergé dans l'UE, double confirmation, désinscription, suivi désactivé) reste à
choisir par vous ; aucun labo de la page Recrutement n'est inscrit d'office. Mesure : décembre 2026 (1er au 21) 31
signaux de structures (39 du 19 au 30 novembre), cabinets individuels chiffrés dans 9 régions sur 18 (total France
« non publié » : une région au moins sous le seuil), 3 établissements de labos créés et 12 fermés ; du 19 au 30
novembre, 13 créés et 10 fermés.

## 5 bis. Lot V — Vente manuelle sans attendre l'ANS ni l'avocat (D17, 22/12/2026)

La porte 1 est levée ; les règles de livraison de la v5.3 restent la protection. Rien n'est validé par un avocat : les
textes produits sont des modèles de l'auteur, signalés comme tels.

- **V1 Décision consignée et porte 1 levée dans le code** : D17 dans ce plan, dossier `projet.md` v5.4 (avec les
  mesures de R6 à R8), `CLAUDE.md` ; textes livrés au client qui disaient « à faire valider par un avocat » réécrits
  (modèles de l'auteur, non validés) ; les sorties suspendues pour d'autres raisons que la porte 1 le restent
  (extrait de 20 lignes et version client de l'export des mouvements : ils nommaient des praticiens).
- **V2 Page publique et documents** : page statique « Réglementation et bon usage des données » (D11) avec opposition,
  mentions légales, politique de confidentialité (information art. 14 des praticiens), CGV et licence ; générée depuis
  `templates/` avec les informations de `data/vendeur.toml` ; hébergement à choisir par vous ; son adresse va dans
  `[bon_usage] url` (sans elle, toute livraison reste refusée). Registre des traitements et test de mise en balance
  rédigés comme documents internes.
- **V3 Circuit de vente manuel** : devis et facture de l'abonnement (Essentiel, Pro) et des produits ponctuels ;
  abonnement créé depuis une commande payée (la table `abonnement`, que rien ne remplit encore, alimente les rapports
  mensuels du worker) ; paiement réel par lien de paiement ou virement, saisi à la main ; livraisons par les commandes
  existantes (journal de livraison, filigrane).
- **V4 Déclaration de réutilisation** : texte de la fiche de réutilisation pour data.gouv.fr (RPPS, Ameli, Sirene),
  publié par vous.

**V1 fait le 22/12/2026.** Le même jour, l'auteur écarte aussi les préalables administratifs pendant la phase de
test (SIRET, page publique, hébergement) : **V2 à V4 sont reportés** après les premières conversations. Fait :
`obligations.exiger_page` n'interdit plus rien (avertissement) ; sans page, le contact d'information et d'opposition
des classeurs livrés est le courriel du vendeur (`obligations.contact`). **Dossier de démonstration** (`demo.py`,
commande `prospection demo --commune X | --code-postal X [--rayon 40] [--prospect NOM]` → `data/out/demo/`) :
premier message et portrait, rapport de zone du dernier mois, vrais signaux de structures encore valables (profil
Terrain), alertes concurrents, fiche d'offre Essentiel / Pro avec les chiffres de la zone (`templates/offre-
abonnement.html.j2`, sortie `offre` dans `conformite.SORTIES`) ; signaux et alertes inscrits au journal sous le nom
du prospect. **Mesure du 22/12/2026, signaux encore valables** : Paris 20 km 19 (4 avec téléphone) ; Marseille
30 km 5 (1) ; Cagnes-sur-Mer 40 km 3 (0) ; Toulouse 40 km 3 (0) ; Lyon 30 km 2 (0) ; Bordeaux 40 km 2 (0) ;
Dijon 40 km 1 (0). Hors de Paris, la démonstration montre surtout des sociétés repérées dans Sirene, sans
téléphone : c'est la première chose que les conversations vont juger.

**Téléphone des signaux Sirene (option B de l'auteur, 22/12/2026).** `telephone_adresse.py` : pour un signal Sirene
sans numéro, le dernier fichier Ameli archivé (dentistes et centres de santé) est lu au même code postal et au même
numéro de voie (nom de voie proche, `siret.address_match`) ; le numéro est livré seulement s'il y a **un seul fixe**
(**hypothèse** prudente), jamais un mobile ni un numéro en opposition, aucun nom lu ni livré ; source « Annuaire santé
Ameli (même adresse) », `telephone_info` prévient que ce peut être un autre cabinet du même immeuble ; fiabilité
inchangée. Appelé par `signaux.signaux_sirene` après le filtre de zone ; motifs comptés « Sirene : téléphone Ameli, … ».
France (Ameli du 21/12/2026, 121 signaux Sirene) : 52 avec un seul fixe, 5 plusieurs fixes, 3 seulement des mobiles,
61 sans fiche à l'adresse. Zones de démonstration après l'option B (signaux, dont avec téléphone) : Paris 20 km 19 (6) ;
Marseille 30 km 5 (2) ; Cagnes-sur-Mer 40 km 3 (1) ; Toulouse 40 km 3 (2) ; Lyon 30 km 2 (0) ; Bordeaux 40 km 2 (0) ;
Dijon 40 km 1 (0). Le gain est réel mais petit : le nombre de signaux par zone reste la limite.

## 6. Phase C — après le GO

### R15 — Jeu de production en Parquet et publication

**Principe (décidé le 20/12/2026).** La production ne reçoit qu'un **dossier de fichiers Parquet**, le résultat final
de chaque traitement. Elle n'a ni l'application Python, ni l'archive brute, ni l'historique jour par jour. Tout est
calculé en local ; à chaque calcul, le dossier entier remplace le précédent en production. Toutes les données sont en
Parquet (ni CSV ni JSON), à l'exception d'un petit manifeste.

**Hors de ce plan : l'application de production.** Ce sera une autre application (Nuxt, sur Firebase App Hosting),
développée plus tard ; elle se contentera de lire le dossier publié. Ce plan ne livre que le dossier, son schéma
documenté et les moyens de l'envoyer. Le **contrat** entre les deux est le schéma de R15.2 et le manifeste.

Conséquence utile pour le RGPD : le dossier est **recalculé en entier** à chaque traitement. Une donnée qui a dépassé
sa durée n'est donc pas masquée, elle n'est plus dans le jeu publié. La suppression réelle se fait d'elle-même, sans
purge à écrire. Il reste à limiter les anciennes versions gardées en production et les copies propres à chaque service
de stockage (R15.5).

Deux parties. **R15a** (construction locale et contrôles) peut se faire dès la fin de R4, parce qu'elle ne publie
rien. **R15b** (cibles d'envoi configurables) peut être écrite et testée en local à tout moment ; le premier envoi réel
en production attend le GO.

**R15.1 Contenu du dossier** (`data/production/<version>/`, version = date et heure du calcul) :

| Fichier | Une ligne par | Contenu | Arrive avec |
|---|---|---|---|
| `structures.parquet` | structure livrable | État actuel : dénomination publiée, type, adresse, commune (INSEE), EPCI, coordonnées, téléphone du cabinet et sa source, ordre de grandeur du nombre de praticiens, SIRET, FINESS, gestionnaire et son standard, première apparition dans nos données | R4 |
| `signaux.parquet` | signal | Structure, type, libellé neutre, date, fiabilité livrée, « à contacter avant le », « valable jusqu'au » ; seulement les signaux encore dans leur durée (`conservation.toml`) | R4 |
| `indices_communes.parquet` | commune (ou EPCI) × mois × type | Comptes publiables seulement (seuil R1.7) | R4 |
| `agregats.parquet` | commune × mois × type | Créations, reprises, départs depuis le début de l'archive, pour le rapport de zone et les tendances | R5 |
| `communes.parquet` | commune | Référentiel : code INSEE, nom, codes postaux, centroïde, EPCI, département, zonage ARS ; sert aux filtres de zone et au calcul du rayon | R4 |
| `suivi.parquet` | identifiant pseudonymisé × structure | Pour la veille clients (R3) : relie les identifiants pseudonymisés des clients d'un labo à leur structure actuelle. Aucun nom. **À décider avec l'application de production** : sinon les alertes sont calculées en local et seules les alertes sont publiées | R3 |
| `concurrents.parquet`, `marches.parquet`, … | selon le lot | Ajoutés par R7, R13, etc., chacun avec son schéma déclaré | Phase B |
| `manifest.json` | — | Version du schéma, date des sources (RPPS, Ameli, Sirene…), sha256 et nombre de lignes de chaque fichier, mention des sources à afficher | R15a |

Aucun nom, prénom, numéro RPPS en clair, e-mail ni mobile, dans aucun fichier. La clé de pseudonymisation reste en
local : la production n'en a jamais besoin, puisque tout rapprochement avec des noms (audit d'une liste de clients) se
fait en local. Les colonnes de texte destinées au labo (libellé, action) sont **déjà rédigées** dans les fichiers, pour
que l'application de production n'ait aucune règle métier à réécrire.

**R15.2 Construction** (`production.py`, R15a) : nouvelle tâche du worker `production`, ajoutée à la fin de la chaîne
existante (`historique` → `ban` → `sirene` → `production`, dans `taches.SUITES`), et commande
`prospection production [--cible NOM …] [--sans-publier]`. Elle relit ce que le code produit déjà en version client
(`signaux`, `fichier`, `agregats`, avec les règles de `conformite.py`) et l'écrit avec DuckDB
(`COPY … TO … (FORMAT parquet)`), trié pour que les filtres les plus fréquents (département, commune, date) lisent peu
de données. Le schéma de chaque fichier (colonnes, types, colonnes obligatoires, description) est déclaré dans
`production_schema.py` avec un `SCHEMA_VERSION` (majeure : changement incompatible ; mineure : colonne ajoutée). Un
document `data/production/SCHEMA.md` en est généré : c'est ce que lira le développeur de l'application de production.

**R15.3 Contrôles avant publication** : si l'un échoue, rien n'est envoyé et l'ancienne version reste en place (même
logique que `historique.controler`) :

- schéma conforme à `production_schema.py` ; aucune colonne interdite (liste de `conformite.py`) ;
- aucun signal au-delà de sa durée, aucun au-delà de 365 jours ;
- aucun compte sous le seuil d'anonymat dans `indices_communes` ni dans `agregats` (pour les comptes de personnes) ;
- aucune structure en opposition, en diffusion partielle Sirene ou avec un mobile livré ;
- nombre de lignes par fichier comparé à la version précédente : une baisse de plus de X % bloque (seuil à fixer,
  **hypothèse** 20 %) ;
- les noms du jeu de test n'apparaissent nulle part (test).

Un journal des versions construites, acceptées ou bloquées, et de chaque envoi par cible.

**R15.4 Envoi : des cibles configurables** (`publication.py`, R15b). Une interface commune `Cible` avec trois
opérations : `envoyer(dossier, version)`, `basculer(version)` (rend la version courante, **en dernier**, après un
envoi complet et vérifié), `nettoyer(garder=N)` (supprime les versions au-delà des N dernières ; N = 2 ou 3 pour
pouvoir revenir en arrière). Plus `revenir(version)` pour un retour arrière à la main. Une même exécution peut envoyer
vers plusieurs cibles (par exemple Cloud Storage puis BigQuery) ; une cible en échec n'empêche pas les autres, et
l'échec est journalisé et visible dans `GET /v1/historique` (ou une route dédiée).

La configuration vit **hors du dépôt et hors de `data/`** : `~/.config/prospection/production.toml` (chemin modifiable
par `PROSPECTION_PRODUCTION_CONFIG`). Elle contient des noms de bucket, de projet, de serveur, jamais de clé : les
identifiants viennent de l'authentification propre à chaque service. Exemple :

```toml
[envoi]
cibles = ["gcs"]          # cibles utilisées par défaut, dans l'ordre
garder = 3                # versions gardées en production

[cible.local]             # tests, et en attendant l'adresse du serveur
type = "dossier"
chemin = "/chemin/vers/production"

[cible.gcs]
type = "gcs"
bucket = "nom-du-bucket"
prefixe = "dentiste/"
projet = "projet-gcp"
compte_service = "envoi@projet-gcp.iam.gserviceaccount.com"   # usurpé avec gcloud, sans fichier de clé

[cible.bigquery]
type = "bigquery"
projet = "projet-gcp"
jeu = "dentiste"          # jeu de données stable (vues)
region = "europe-west9"
source = "gcs"            # charge depuis les fichiers déjà envoyés par la cible gcs

[cible.serveur]
type = "ssh"
hote = "serveur.exemple"
chemin = "/srv/dentiste/production"
```

Les bibliothèques Google sont des dépendances **optionnelles** (`uv sync --extra gcp`) : l'installation locale et les
tests n'en ont pas besoin.

**R15.5 Cibles proposées** (toutes en région de l'UE ; à mettre en place selon le choix de l'application de
production, plusieurs possibles en même temps) :

| Cible | Envoi et bascule | Pour | À régler |
|---|---|---|---|
| **Dossier local** (`dossier`) | Copie dans `versions/<version>/`, puis remplacement atomique d'un lien `COURANT` | Tests ; production montée sur un disque partagé | — |
| **Google Cloud Storage** (`gcs`) — recommandée en premier | Envoi des objets sous `versions/<version>/`, vérification des sha256, puis écriture de l'objet `COURANT` (nom de la version) en dernier | Simple, peu coûteuse à ce volume (quelques dizaines de Mo) ; lisible par App Hosting, par BigQuery et par DuckDB | **Suppression douce** activée par défaut (7 jours) et versionnage d'objets : des copies survivent au remplacement. Les désactiver ou assumer une durée courte, et l'écrire dans le registre et l'AIPD |
| **BigQuery** (`bigquery`) | Chargement des Parquet (depuis Cloud Storage) dans un jeu de données propre à la version, puis remplacement des vues du jeu stable pour qu'elles pointent vers lui ; anciens jeux supprimés selon `garder` | Interrogeable en SQL sans copier de fichier ; droits par table ; montée en charge sans effort | Facturation à la requête (faible à ce volume, à mesurer) ; BigQuery garde les données supprimées pendant sa fenêtre de voyage dans le temps (2 à 7 jours) puis sa sécurité intégrée : à écrire dans le registre |
| **Serveur SSH** (`ssh`) | `rsync` vers `versions/<version>/`, puis remplacement atomique d'un lien `COURANT` sur le serveur | Pour un serveur classique, si l'hébergement change | Clé SSH dédiée, limitée à ce dossier |
| **Stockage compatible S3** (`s3`, plus tard si besoin) | Même logique que Cloud Storage | Hébergeurs européens (OVHcloud, Scaleway…) | À ajouter seulement si un hébergement de ce type est retenu |

Règles de sécurité communes :

- stockage privé, aucun accès public ; accès uniforme au niveau du bucket pour Cloud Storage ;
- l'envoi depuis la machine locale passe par un **compte dédié, limité à l'écriture** dans cet emplacement ; l'application
  de production aura plus tard son propre compte, en lecture seule ;
- le chiffrement au repos du service suffit au départ ; une clé gérée par vous (CMEK) reste possible ;
- règle de cycle de vie qui supprime les versions au-delà de `garder`, en filet de sécurité de `nettoyer`.

À vérifier au moment de la mise en place : prix réels, réglage effectif de la suppression douce, durée de conservation
de BigQuery, nom exact de la région.

**R15.6 Ce qui n'est pas dans le dossier** : ce que l'application de production **écrira** elle-même (journal de
livraison, oppositions reçues par le formulaire, comptes clients) serait effacé au remplacement suivant ; il vivra dans
un stockage séparé, à concevoir avec cette application. Prévu dès maintenant, pour ne pas bloquer la suite : la liste
d'opposition unique (R1.8) accepte l'import d'un fichier Parquet d'oppositions venu de la production, lu au début de
chaque `prospection production`, si bien que le dossier suivant les exclut déjà.

**Tests de R15** : construction sur le jeu fictif de `tests/` ; contrôles de R15.3 (un cas bloquant par règle) ;
envoi vers la cible `dossier`, puis lecture de `COURANT` (jamais de version partielle, y compris quand l'envoi échoue
au milieu) ; `nettoyer` et `revenir` ; aucune ligne de plus de 365 jours. Les cibles `gcs` et `bigquery` sont testées
avec des faux clients (aucun appel réseau dans `uv run pytest`) ; un essai réel sur un bucket de test se fera avec vous,
une fois le projet Google Cloud créé.

- **R16 Intégrations entreprise** : échange de fichiers, API et rapport de qualité pour la veille clients ; après les
  premiers pilotes entreprise.
- **R17** Facturation annuelle (deux mois offerts), garantie de volume automatisée (moins de 3 signaux dans le trimestre
  donne le trimestre suivant offert ou un rayon élargi), licence mandataire (labo final nommé et signataire, extraction
  cloisonnée par labo) ; Stripe en mode test jusqu'à la mise en ligne.

## 7. Ce qui ne change pas

- Détection et classement : `historique.py`, `mouvements._rassembler`, `categories.fiabilite`, `sirene.effet`,
  `recoupement.effet`. Seules la présentation et la livraison changent.
- L'archive brute reste immuable (`CLAUDE.md`) : R1.10 en dérive une copie, sans la réécrire.
- La page Recrutement et la base SQLite des prospects (outils internes de l'auteur ; la newsletter n'y inscrit
  personne).
- L'application de production (Nuxt, Firebase App Hosting) : hors de ce plan, développée plus tard ; elle lira
  seulement le dossier Parquet de R15.
- Les commandes et modules v2 hérités (`pack`, `phase1`, `devis`) : pas d'extension, retrait prévu en L5.

## 8. Risques propres au plan

| Risque | Mesure |
|---|---|
| La ligne rouge 1 laisse passer un nom par un texte libre (raison sociale de cabinet, `detail`, action) | R1.1 teste chaque sortie avec les noms du jeu de test ; R4.2 construit le libellé sans `detail` ; D8 écarte la raison sociale RPPS des cabinets non rattachés |
| Le passage à l'archive pseudonymisée change les résultats de l'historique | Comparaison des nombres d'événements par type avant et après (R1.10) ; passage seulement après votre accord |
| Le fichier de zone sans cabinets individuels n'intéresse plus les labos | Question D14 pendant les conversations ; mesure de la part de lignes perdues par zone en R4.6 |
| Charge : le document estime environ 12 semaines pour les nouvelles briques ; les lots R0 à R5 suffisent pour les préventes | Ne rien commencer de la phase B avant la fin de R4, sauf R6 (qui améliore R4) |
| L'application de production (développée plus tard) attend des colonnes absentes du dossier | Schéma versionné et documenté (`SCHEMA.md`, R15.2) ; textes déjà rédigés dans les fichiers |
| Des copies survivent au remplacement du dossier (suppression douce, versionnage, conservation BigQuery) | R15.5 : réglage explicite, écrit dans le registre et l'AIPD |
| Comptes et clés (Insee, INPI, outil de newsletter, clé de pseudonymisation, comptes de service Google Cloud) | Créés par vous ; la clé de pseudonymisation n'est jamais dans le dépôt ni dans `data/` |
