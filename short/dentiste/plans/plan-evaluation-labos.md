# Plan : une évaluation en une réponse de courriel (19/12/2026)

**Suspendu le 21/12/2026 (v5.3, `plans/plan-conformite-rgpd-v5.md`, R0.2 et D10)** : les 5 changements à juger
nomment des praticiens, et aucun nom ne sort plus de l'outil. Le code des courriels 2 à 6 est retiré de
`presentation.py` (historique git, commit b99da2d). L'évaluation par les labos devient l'audit de leur fichier clients
(R3 du plan v5.3).

**E2 fait le 19/12/2026** (`presentation.py`). Ce plan simplifie `docs/evaluation-labos.md` (18/12/2026) et part du premier courriel déjà prêt (`src/prospection/courriel.py`).

## 1. Le principe

**Le labo lit 5 changements dans le courriel et répond avec leurs numéros.** Il n'a rien à ouvrir, à remplir ni à renvoyer. Tout se passe par courriel, sans formulaire.

Durée visée pour le labo : 3 minutes (**hypothèse**, à vérifier à l'essai à blanc). Le fichier Excel complet est joint parce que le premier courriel le promet, mais l'évaluation n'en dépend pas.

## 2. Le parcours

| Courriel | Ce que vous envoyez | Ce que fait le labo |
|---|---|---|
| 1. Les chiffres de sa zone (prêt) | Des comptes, aucun nom | Répond « exemple » |
| 2. Les 5 lignes à juger | 5 changements dans le texte, fichier joint | Répond avec des numéros, et une remarque sur le fichier s'il le veut |
| 3. Le merci | Ce que vous avez vérifié, une question | Dit s'il veut un envoi chaque mois |
| 4. L'appel, s'il est intéressé | 10 minutes, avec le prix | Oui, non, ou « oui si… » |

Sans réponse au courriel 2 : une seule relance, 7 jours après, puis on s'arrête. « STOP » : ajouter à la liste d'opposition le jour même.

## 3. Courriel 2 : les 5 lignes à juger

Il remplacerait `4-message-envoi.txt`. Noms et adresses inventés.

> **Objet : votre zone : 5 changements, votre avis en 3 minutes**
>
> Bonjour Sophie,
>
> Merci de votre réponse. Voici 5 changements repérés près de votre labo :
>
> **1.** Dr Martin, Antibes (6 km) : s'installe à son compte, 10 rue des Oliviers (vu le 08/12)
>
> **2.** Dr Petit, Cannes (12 km) : reprend le cabinet comme titulaire, 8 rue du Port (vu le 02/12)
>
> **3.** Dr Durand, Nice (3 km) : déménage du 12 rue des Lilas au 45 avenue des Pins (vu le 03/12)
>
> **4.** Dr Robert, Grasse (17 km) : ouvre un deuxième cabinet, 3 place du Marché (vu le 28/11)
>
> **5.** Dr Moreau, Nice (4 km) : le cabinet du 20 rue de la Gare a quitté le registre (vu le 08/12)
>
> Répondez à ce courriel avec les numéros, sur trois lignes :
>
> **À contacter :** ceux qui vous donnent envie d'appeler le cabinet
> **Déjà connu :** ceux que vous saviez déjà
> **Faux :** ceux qui ne correspondent pas à ce que vous savez
>
> Par exemple :
>
> À contacter : 1, 2, 4
> Déjà connu : 4
> Faux : 5
>
> Dans cet exemple, le gérant veut appeler les cabinets 1, 2 et 4, il connaissait déjà le 4, et il pense que le 5 est une erreur. Il n'a pas d'avis sur le 3 : il ne le cite pas.
>
> Un même numéro peut aller sur deux lignes. Si vous ne savez pas, ne citez pas le numéro. Le registre public se trompe parfois : me signaler une erreur m'aide beaucoup.
>
> Le fichier complet de votre zone est joint, si vous voulez voir les autres changements.
>
> Avez-vous une remarque sur le fichier ? (facultatif)
>
> [Conditions d'usage du fichier et « STOP », textes actuels]
>
> [Signature]

**Relance (J+7)**, à la place de `5-relance.txt` :

> Bonjour Sophie, avez-vous 3 minutes pour les 5 changements de votre zone ? Je les remets ci-dessous. Même un seul numéro m'est utile. [les 5 lignes, les trois réponses, l'exemple, STOP, signature]

### Pourquoi ces trois réponses

| Réponse | Ce qu'elle dit | Ce que vous en faites |
|---|---|---|
| **À contacter** | Le changement vaut un appel | Proposer la suite |
| **Déjà connu** | Vous ne lui apprenez rien | S'il y en a beaucoup, la nouveauté seule ne se vendra pas |
| **Faux** | La ligne est peut-être une erreur | La vérifier, puis corriger l'outil si c'est confirmé |

Un numéro non cité se note **« sans avis »**, jamais « inutile » ni « juste ». Si 3 lignes ou plus ne sont pas citées, demander dans le courriel 3 : « Et les lignes 1, 3 et 5, elles ne vous parlent pas ? »

Toute réponse compréhensible est acceptée, même dans un autre format (« 2 et 4 oui, 5 c'est faux »).

## 4. Choisir et écrire les 5 lignes

La règle est la même pour tous les labos, sinon les réponses ne se comparent pas :

1. 3 lignes « sûr » et 2 « probable », jamais « à vérifier ». S'il manque des « probable », compléter avec des « sûr », et inversement.
2. Deux lignes au plus du même type de changement.
3. À égalité, la plus proche du labo.
4. Moins de 5 lignes possibles : élargir le rayon, ou ne pas contacter ce labo.

Chaque ligne contient le praticien, la commune, la distance, le changement, **l'adresse** et la date où il a été vu. La colonne « Événement » ne suffit pas : pour une installation, par exemple, elle ne donne pas l'adresse. Il faut la prendre dans la feuille « Détail ».

La fiabilité (« sûr », « probable ») n'est pas écrite dans le courriel, pour ne pas influencer la réponse. Vous la gardez pour le bilan. Téléphone et « Que faire » restent dans le fichier.

Dans le code (`presentation.choisir_lignes`) : le « type » est la catégorie d'événement (installation, reprise, nouveau lieu, équipe, départ) ; une ligne sans praticien, sans adresse ou hors zone n'est pas proposée ; un praticien ou une adresse n'est cité qu'une fois. À moins de 5 lignes, les courriels d'évaluation ne sont pas écrits. La fiche PDF porte les prix : elle part avec l'offre, pas avec le courriel 2.

Vérifié sur les deux derniers dossiers générés : Nanterre a assez de lignes (19 « sûr », 6 « probable », 14 « à vérifier »). L'autre (commune 21231, Côte-d'Or) n'a **qu'une ligne** : zone à écarter pour l'instant.

## 5. Courriel 3 : le merci

À envoyer sous 2 jours, après avoir vérifié les lignes « Faux ».

> Bonjour Sophie,
>
> Merci, c'est très utile. Pour la ligne 5 : [ce que vous avez vérifié].
>
> Une seule question pour finir : aimeriez-vous recevoir ces changements chaque mois ? Oui, non, ou « oui si… »
>
> [STOP, signature]

## 6. L'appel de 10 minutes

Seulement si la réponse est « oui » ou « oui si… ». Trois questions :

1. « Avez-vous appelé un de ces cabinets ? Que s'est-il passé ? »
2. « Sans ce fichier, comment l'auriez-vous appris ? »
3. « On démarre à [prix testeur] par mois ? »

En cas d'accord : devis à signer, ou confirmation écrite et datée. Sinon, noter la condition mot pour mot. Si la réponse au courriel 3 est « non », on s'arrête là, en notant la raison si elle est donnée.

## 7. Ce qu'on mesure

| Mesure | Ce qu'elle dit | Seuil d'alerte sur 10 labos (**hypothèses**) |
|---|---|---|
| Réponses « exemple » / courriels 1 envoyés | L'accroche | À observer |
| Réponses avec numéros / courriels 2 envoyés | La facilité de l'évaluation | Moins de la moitié : passer à 3 lignes |
| Lignes « À contacter » et pas « Déjà connu » | **La valeur nouvelle**, chiffre principal | Moins de 1 sur 3 : revoir l'offre |
| Lignes « Déjà connu » | Le labo est déjà informé | Plus de la moitié : creuser le suivi de ses clients |
| Lignes « Faux », par fiabilité | Les erreurs signalées | Plus de 1 « sûr » sur 5 : corriger avant de continuer |
| Lignes sans avis | Un changement peu parlant, ou une consigne mal comprise | Plus de la moitié : revoir le message |
| Accords écrits | Le consentement à payer | Critère du dossier : 3 préventes sur 30 conversations |

Les parts se calculent sur les lignes envoyées aux labos qui ont répondu. Un « Faux » est un signalement à vérifier, pas une preuve. 10 labos donnent au plus 50 lignes jugées : des ordres de grandeur, pas des statistiques.

Saisie : page **Conversations**. Dans `notes`, les réponses (« à contacter 2, 4 ; connu 4 ; faux 5 ») ; dans `manque`, ce qui a manqué ou gêné et la condition ; dans `reaction_prix`, la réaction au prix. Garder le courriel 2 envoyé : il dit à quels changements correspondent les numéros.

## 8. Étapes

| | Quoi | Fini quand |
|---|---|---|
| E1 | Vos décisions (section 9) et l'avis de l'avocat sur l'envoi du fichier (question 27 bis) | Réponses notées |
| E2 (**fait**) | `presentation.py` : choix et rédaction des 5 lignes, courriels 2 et 3, relance, tests ; mise à jour de `docs/evaluation-labos.md` | Le dossier Nanterre sort des messages prêts à copier |
| E3 | Essai à blanc avec une personne hors projet, sur son téléphone, sans explication | Elle répond seule en moins de 5 minutes, sans erreur de compréhension |
| E4 | 10 labos, à partir du 05/01/2027 (éviter les fêtes) ; dossier régénéré le jour de chaque envoi | 10 courriels 2 envoyés, relances faites |
| E5 | Bilan avec le tableau de la section 7 | Continuer vers 30 conversations, ou ajuster |

E2 est le seul développement. Le premier courriel ne change pas.

## 9. À décider

| | Question | Proposition |
|---|---|---|
| V1 | Envoyer des noms de praticiens avant l'avis de l'avocat ? | Non. Le premier courriel ne contient que des comptes, mais il promet le fichier : attendre aussi pour l'envoyer |
| V2 | Les « 50 % de réduction » : sur quel prix, combien de temps ? | 9,50 € HT au lieu de 19 € par mois, pendant 6 mois |
| V3 | Un accord à prix réduit compte-t-il comme prévente ? | Oui s'il est écrit et daté, mais compté à part : il ne prouve pas le prix de 19 € |
| V4 | « 3 labos dans votre zone » recevront le même fichier : le dire ? | Oui, si on le demande. Un concurrent averti en même temps peut être une objection : la noter |

## 10. Options écartées

- **Faire remplir et renvoyer l'Excel** : trop long, peu lisible sur un téléphone.
- **Google Forms**, même en option : un lien de plus, et des allers-retours entre le courriel et le formulaire. À revoir si le nombre de labos rend la saisie pénible.
- **Lettres A, B, C, D** : une légende à relire, des confusions possibles.
- **Avis global sur le fichier à la place des 5 lignes** : réponses vagues ou polies. Une remarque libre et facultative est demandée à la fin du courriel 2.
