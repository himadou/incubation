# Recherche : sources pour compléter le téléphone des cabinets dentaires en France

## Contexte

Je construis un fichier de cabinets dentaires français (chirurgiens-dentistes libéraux, cabinets de groupe,
sociétés d'exercice, centres de santé), vendu à des laboratoires de prothèse dentaire pour leur prospection
professionnelle (B2B). Unité de comptage : le **site distinct** (même SIRET, ou même adresse avec numéro).
Chaque valeur livrée porte sa source et une note de confiance (A : source officielle ; B : site du cabinet
ou de l'organisme gestionnaire ; C : autre). Aucune valeur n'est devinée.

## Sources déjà utilisées (inutile de me les reproposer)

1. **RPPS / Annuaire Santé (ANS)**, extractions en libre accès sur data.gouv.fr : téléphone de la structure
   rempli pour environ 20 % des sites en France ; « Téléphone 2 » vide.
2. **FINESS** (établissements géolocalisés, extraction du 04/05/2026) : téléphone des centres de santé ;
   n'apporte rien aux centres déjà présents dans le RPPS.
3. **Annuaire santé Ameli (CNAM)**, jeu ouvert sur data.gouv.fr (fichiers PS et CDS) : rapprochement par nom,
   prénom, code postal et adresse. Après cette étape : téléphone sur 66,5 % des sites en Côte-d'Or (21),
   85,7 % dans la Creuse (23), 88,4 % dans le Rhône (69), 77,4 % en France.
4. **API Recherche d'entreprises (Sirene)** : SIRET seulement, aucun téléphone.
5. Testés et écartés : annuaire de l'accessibilité des cabinets (Santé.fr), trop peu de dentistes ;
   ancien jeu « Annuaire santé de la CNAM », retiré de data.gouv.fr.

## Le manque à combler

- La plupart des sites sans téléphone sont des praticiens **présents dans Ameli mais sans numéro publié**,
  souvent des sociétés d'exercice (SELARL, SELAS) et des cabinets individuels.
- Environ 310 sites de **centres de santé** n'ont pas de téléphone ; ils dépendent de 242 organismes
  gestionnaires (mutuelles, associations, communes, groupes privés).



## Ce que je cherche

Des sources **publiques ou sous licence compatible avec la revente**, par exemple :

- jeux de données ouverts nationaux, régionaux ou départementaux (ARS, conseils départementaux,
  observatoires régionaux de santé, plateformes open data régionales) qui contiennent un téléphone
  de cabinet ou de centre ;
- listes publiées par les **organismes gestionnaires de centres de santé** (fédérations mutualistes,
  FNCS, Croix-Rouge, groupes de centres dentaires) ;
- registres officiels qui exposent le téléphone d'une **personne morale** (société d'exercice, association) ;
- API publiques gratuites ou payantes dont les conditions autorisent explicitement la revente des
  coordonnées (citer la clause) ;
- toute autre piste que je n'aurais pas envisagée, si elle respecte les exclusions ci-dessus.

## Pour chaque source trouvée, donne

| Champ | Détail attendu |
|---|---|
| Nom et lien | URL de la page officielle et du jeu ou de l'API |
| Éditeur | Organisme public, privé, associatif |
| Licence / conditions | Citation exacte de la clause sur la réutilisation et la revente |
| Couverture | Dentistes, centres de santé, ou les deux ; national ou local ; volume si indiqué |
| Champ téléphone | Présent ou non ; taux de remplissage si indiqué |
| Clé de jointure | RPPS, FINESS, SIRET/SIREN, nom + adresse… |
| Fraîcheur | Date de dernière mise à jour, fréquence annoncée |
| Coût | Gratuit, prix |
| Risque juridique | Données d'une personne physique ou d'une personne morale ; points à soumettre à un avocat |
| Intérêt estimé | Fort, moyen ou faible, avec la raison |

## Règles

- Vérifie chaque affirmation sur la page source et donne le lien ; marque **non vérifié** ce que tu n'as pas pu
  confirmer. N'invente aucun chiffre.
- Distingue les données de **personnes physiques** (praticien en nom propre) et de **personnes morales**
  (centre de santé, société d'exercice).
- Ne donne pas d'avis juridique définitif : signale seulement les points « à faire valider par un avocat ».
- Classe les sources de la plus prometteuse à la moins prometteuse, puis liste à part celles que tu as
  examinées et écartées, avec la raison.