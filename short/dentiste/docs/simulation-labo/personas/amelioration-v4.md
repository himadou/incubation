Écris une fonction qui génère un email de prospection personnalisé pour un laboratoire de prothèse dentaire, à partir du modèle et des règles ci-dessous. Adapte-toi au langage et à la structure du projet existant. S'il n'y en a pas, utilise Python.

## Entrée

Un objet avec ces champs (chacun peut être absent ou null s'il est inconnu) :

- prenom : prénom du gérant
- code_postal : code postal du labo
- date_debut, date_fin : période d'observation (dates)
- rayon_zone : rayon de la zone en km (40 par défaut)
- nb_ouvertures, nb_reprises, nb_demenagements, nb_equipes, nb_departs : nombre de changements par type dans la zone
- distances_km : liste des distances (en km) entre le labo et chaque changement de la zone
- source_adresse : où l'adresse email du labo a été trouvée

## Sortie

Un objet { objet, corps } en texte brut.

## Modèle

Objet : {total_proche} cabinets dentaires ont bougé à moins de {rayon_proche} km de votre labo

Bonjour {prenom},

Du {date_debut} au {date_fin}, le registre public des dentistes (RPPS) montre {total_zone} changements dans un rayon de {rayon_zone} km autour de {code_postal}, dont {total_proche} à moins de {rayon_proche} km de votre labo :

[LISTE]

C'est souvent à ces moments-là qu'un dentiste choisit ou change de labo.

Je prépare un service qui repère ces changements chaque mois pour les labos de prothèse. Avant de le lancer, je cherche 3 labos dans votre zone pour le tester.

Si ça vous intéresse, répondez simplement « exemple » : je vous envoie le détail de ces {total_zone} changements (cabinet, type de changement, téléphone quand il existe). C'est gratuit. En échange, j'aimerais votre avis franc, y compris sur le prix. Les labos testeurs auront ensuite 50 % de réduction.

Cordialement,

[Prénom Nom]
[Fonction]
[Courriel] · [Téléphone]
[Profil LinkedIn]

J'ai trouvé votre adresse sur {source_adresse}. Pour ne plus recevoir de message, répondez « STOP ».

## Règles

1. Valeur inconnue (absente ou null) : laisse le placeholder tel quel, accolades comprises (ex. « Bonjour {prenom}, »). Il sera rempli à la main. N'invente jamais de valeur et ne supprime pas la phrase.
2. Dates : format JJ/MM.
3. total_zone = somme des cinq compteurs. Si un seul compteur est inconnu, laisse {total_zone} partout.
4. rayon_proche et total_proche, calculés à partir de distances_km : essaie 5, puis 10, puis 15 km, et garde le premier rayon qui contient au moins 2 changements (distance <= rayon).
   - Si distances_km est inconnu : laisse {rayon_proche} et {total_proche} tels quels.
   - Si distances_km est connu mais qu'aucun rayon jusqu'à 15 km ne contient 2 changements :
     - objet = « {total_zone} cabinets dentaires ont bougé autour de {code_postal} en 4 semaines » (en remplissant les valeurs connues) ;
     - supprime le segment « , dont {total_proche} à moins de {rayon_proche} km de votre labo ».
5. [LISTE] : une ligne par type, dans cet ordre, au format « - N libellé », avec accord singulier/pluriel :
   - ouvertures : « 1 nouveau cabinet ouvert » / « N nouveaux cabinets ouverts »
   - reprises : « 1 cabinet repris » / « N cabinets repris »
   - déménagements : « 1 déménagement ou nouveau lieu d'exercice » / « N déménagements ou nouveaux lieux d'exercice »
   - équipes : « 1 dentiste qui rejoint une équipe » / « N dentistes qui rejoignent une équipe »
   - départs : « 1 départ (retraite, fermeture ou changement de cabinet) » / « N départs (retraite, fermeture ou changement de cabinet) »
   - Compteur à 0 : supprime la ligne.
   - Compteur inconnu : garde la ligne avec le placeholder et la forme plurielle, ex. « - {nb_reprises} cabinets repris ».
6. N'ajoute jamais de nom de dentiste, de ville précise ou de date d'événement.
7. Accord de l'objet : si total_proche vaut 1 (cas impossible avec la règle 4, mais à prévoir si la règle change), écris « 1 cabinet dentaire a bougé ».

## Exemple

Entrée :
{
  "prenom": "Sophie",
  "code_postal": "31000",
  "date_debut": "2026-11-19",
  "date_fin": "2026-12-17",
  "rayon_zone": 40,
  "nb_ouvertures": 2,
  "nb_reprises": 1,
  "nb_demenagements": 4,
  "nb_equipes": 3,
  "nb_departs": 1,
  "distances_km": [1.2, 2.5, 3.1, 3.8, 4.0, 4.4, 4.9, 12.0, 18.5, 27.3, 36.0],
  "source_adresse": null
}

Sortie attendue :

Objet : 7 cabinets dentaires ont bougé à moins de 5 km de votre labo

Bonjour Sophie,

Du 19/11 au 17/12, le registre public des dentistes (RPPS) montre 11 changements dans un rayon de 40 km autour de 31000, dont 7 à moins de 5 km de votre labo :

- 2 nouveaux cabinets ouverts
- 1 cabinet repris
- 4 déménagements ou nouveaux lieux d'exercice
- 3 dentistes qui rejoignent une équipe
- 1 départ (retraite, fermeture ou changement de cabinet)

C'est souvent à ces moments-là qu'un dentiste choisit ou change de labo.

Je prépare un service qui repère ces changements chaque mois pour les labos de prothèse. Avant de le lancer, je cherche 3 labos dans votre zone pour le tester.

Si ça vous intéresse, répondez simplement « exemple » : je vous envoie le détail de ces 11 changements (cabinet, type de changement, téléphone quand il existe). C'est gratuit. En échange, j'aimerais votre avis franc, y compris sur le prix. Les labos testeurs auront ensuite 50 % de réduction.

Cordialement,

[Prénom Nom]
[Fonction]
[Courriel] · [Téléphone]
[Profil LinkedIn]

J'ai trouvé votre adresse sur {source_adresse}. Pour ne plus recevoir de message, répondez « STOP ».

## Tests à écrire

- L'exemple ci-dessus, qui doit donner exactement la sortie attendue.
- Un compteur à 0 : sa ligne disparaît.
- Un compteur à 1 : la ligne est au singulier.
- Un compteur inconnu : la ligne garde le placeholder, et {total_zone} reste un placeholder.
- distances_km inconnu : {rayon_proche} et {total_proche} restent des placeholders.
- Aucun rayon jusqu'à 15 km avec 2 changements : objet de repli et segment « dont… » supprimé.
- prenom inconnu : « Bonjour {prenom}, ».

Lance les tests et montre-moi la sortie de l'exemple.