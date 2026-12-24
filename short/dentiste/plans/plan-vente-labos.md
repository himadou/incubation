# Plan de vente : une liste gratuite, un abonnement (24/12/2026)

**But.** Savoir si des labos **paient chaque mois** pour suivre les changements de leur zone, après avoir reçu gratuitement la liste des cabinets.

**Quand.** Après la phase de test (`plans/plan-prospection-labos.md`), si ses objectifs de données et de format sont atteints. **Avant l'envoi de la première liste nominative** : page d'information en ligne et avis d'un avocat (section 6).

**Idée centrale.** La liste gratuite est utile, mais **elle vieillit**. À Cagnes-sur-Mer (40 km), 24 changements ont touché des cabinets déjà installés en un mois, pour 983 structures. C'est ce que l'abonnement suit.

Les seuils, les prix et les durées sont des **hypothèses**. La mesure ci-dessus ne porte que sur un seul mois (décembre 2026, dossier v5.5) ; la moyenne France est de 2,1 pour 100 structures, et Dijon n'en a eu que 0,5.

## 1. Les deux offres

| | **Aperçu** (sans inscription) | **Liste gratuite** (avec inscription) | **Abonnement** |
|---|---|---|---|
| Contenu | 20 lignes, une partie **masquée** | Tous les cabinets de la zone | Liste **à jour** + changements |
| Noms des praticiens, téléphone fixe, adresse | Masqués, et c'est écrit | Oui | Oui |
| Changements | Aucun | Aucun dans la liste. Résumé **en nombres** par mail, une fois par mois | Le détail : qui, où, quand, que faire |
| Mise à jour | Non | Non : une seule fois, datée | Chaque mois |
| Zone | Celle choisie | Une commune et 40 km | Une commune et 40 km |
| Retraits de dentistes | Sans objet | **Transmis gratuitement** | Transmis |
| Prix | 0 € | 0 € | **29 € HT par mois**, à confirmer avec les avis de la phase 1 |

**Jamais livrés, dans aucune offre** : numéro RPPS, e-mail, téléphone mobile, centre de santé avec noms de praticiens.

**Règles de la liste gratuite**

- **Une seule liste par labo.** S'il pouvait la reprendre chaque mois, il lui suffirait de comparer deux versions pour trouver les changements.
- **Aucun signal dedans** : ni « nouveau », ni date d'arrivée, ni statut, ni « que faire ».
- **Datée** : « Liste arrêtée au 01/03/2027 ».
- Réservée aux labos de prothèse : vérifier l'entreprise dans la page Recrutement.

**Un seul abonnement, un seul prix** pour ce test. L'offre Pro (tournées, marchés publics) reste de côté : deux prix brouilleraient la réponse.

## 2. L'aperçu : dire clairement ce qui est masqué

Le visiteur ne doit pas croire que la liste est incomplète. Trois règles :

1. **Annoncer le masquage au-dessus du tableau**, pas en bas de page.
2. **Ne jamais laisser une case vide.** Une donnée cachée et une donnée absente s'écrivent différemment.
3. **Donner les vrais chiffres** de la liste complète, y compris ce qui manque.

| Ce que montre la case | Ce que cela veut dire |
|---|---|
| `🔒 Visible après inscription` | La donnée existe, elle est dans la liste gratuite |
| `Non publié` | Aucune source publique ne donne ce numéro : il manquera aussi dans la liste gratuite |

**Texte et exemple** (chiffres réels du 24/12/2026, lignes inventées) :

```text
Cabinets dentaires à 40 km de Cagnes-sur-Mer : aperçu de 20 lignes sur 984

Dans cet aperçu, nous masquons volontairement les noms, les adresses et les téléphones, pour
protéger les praticiens. Ces données sont bien dans la liste complète, gratuite après inscription.
```

| Type | Commune | Distance | Praticiens | Adresse | Téléphone fixe |
|---|---|---|---|---|---|
| Cabinet individuel | Antibes | 6 km | 🔒 Visible après inscription | 🔒 Visible après inscription | 🔒 Visible après inscription |
| Société d'exercice | Nice | 9 km | 🔒 Visible après inscription | 🔒 Visible après inscription | Non publié |

```text
Dans la liste complète : 984 structures. Un téléphone fixe est publié pour 568 des 763 lieux
d'exercice (74 %). Les autres sont marqués « Non publié ».

[ Recevoir la liste complète gratuitement ]
```

- **Les données masquées ne doivent pas être dans la page.** Un simple flou se contourne en lisant le code : le serveur envoie seulement « masqué » ou « non publié ».
- **L'adresse est masquée aussi** : elle suffit souvent à retrouver le dentiste.
- **Choisir les 20 lignes au hasard**, pour que la part de « Non publié » soit honnête. Ne pas choisir les cabinets récents : ce serait donner un signal.

## 3. L'inscription

| Demander | Pourquoi |
|---|---|
| Nom du labo et SIREN | Vérifier que c'est un labo |
| E-mail professionnel | Envoyer la liste, puis **les retraits** |
| Commune | Définir la zone |
| Case « J'accepte les règles d'usage » | Usage interne, pas de revente, refus des dentistes respectés |

Texte à afficher sous le formulaire :

```text
Vous recevrez votre liste, puis un résumé mensuel des changements de votre zone, en nombres.
Vous pouvez arrêter ce résumé à tout moment. Nous vous écrirons aussi si un dentiste demande
à être retiré de votre liste : ces messages sont nécessaires et restent gratuits.
```

## 4. Les messages

### A. Envoi de la liste gratuite

```text
Objet : Votre liste : 984 structures dentaires autour de Cagnes-sur-Mer

Bonjour,

Voici la liste des cabinets dentaires à 40 km de Cagnes-sur-Mer, arrêtée au 01/03/2027 : praticiens,
adresse, et téléphone fixe quand il est publié.

Une liste comme celle-ci vieillit : en décembre, 24 changements ont touché des cabinets déjà installés
dans cette zone. Une fois par mois, je vous dirai combien ont changé depuis votre liste.

Au premier contact, dites d'où viennent les coordonnées. La phrase est prête dans « Lisez-moi ».

Cordialement,
```

### B. Résumé mensuel (liste gratuite)

```text
Objet : 21 changements depuis votre liste du 01/03

Bonjour,

Depuis votre liste du 01/03, autour de Cagnes-sur-Mer :

- 21 changements chez des cabinets de votre liste
- 8 nouveaux cabinets, qui n'y figurent pas

Avec l'abonnement (29 € HT par mois, sans engagement), vous savez lesquels, avec l'adresse, le téléphone
fixe quand il est publié et une action proposée. Répondez « oui » pour l'activer.

Pour arrêter ce résumé, répondez « STOP ».
```

- **Une fois par mois**, pas à chaque événement : peu de zones ont assez de changements pour plus.
- Un nombre de 1 ou 2 s'écrit « moins de 3 ». Aucun nom, aucune commune précise pour un petit nombre.
- **Aucun changement : pas de message.**

### C. Un dentiste demande son retrait (à tous, gratuits et abonnés)

```text
Objet : À retirer de votre liste

Bonjour,

Un cabinet de votre liste du 01/03 ne souhaite plus y figurer : [cabinet, adresse].
Merci de le supprimer de vos fichiers et de ne plus le contacter.
```

Ce message ne contient **aucune publicité** pour l'abonnement.

## 5. Le test de vente, à la main d'abord

Pas de site, pas de compte, pas de paiement automatique : le dossier les réserve à l'après-GO.

| Étape | Action | Durée |
|---|---|---|
| 1 | Proposer la liste gratuite à **30 labos** : d'abord les testeurs qui ont accepté d'être recontactés, puis de nouveaux labos de 3 ou 4 zones riches | 2 semaines |
| 2 | Envoyer l'aperçu, puis la liste à ceux qui donnent les informations de la section 3. **Chaque envoi est inscrit au journal** | Le jour même |
| 3 | Appeler 7 jours après : « L'avez-vous utilisée ? Que manque-t-il ? » | 10 minutes |
| 4 | Envoyer le résumé mensuel, avec l'offre | À 1 mois, puis à 2 mois |
| 5 | Appeler ceux qui n'ont pas répondu au premier résumé, **une seule fois** | 10 minutes |
| 6 | « Oui » : facture et paiement par lien ou virement, puis envoi du premier fichier d'abonné | Le jour même |

- Les labos testeurs ont 50 % de réduction. Les compter **à part** : leur « oui » prouve moins.
- Chaque labo a une fiche dans **Conversations**, avec cette fois la `date` remplie : ces échanges comptent dans les 30 conversations du dossier.

### Mesures et décision, après 2 résumés mensuels

| Mesure | Objectif | Sinon |
|---|---|---|
| Labos qui demandent la liste / labos contactés | 10 sur 30 ou plus | Revoir le message ou la zone |
| Labos qui ont utilisé la liste / listes envoyées | La moitié ou plus | La liste ne sert pas : demander pourquoi |
| **Abonnés payants / 30 labos contactés** (principale) | **3 ou plus : GO** | 1 ou 2 : ajuster. 0 : arrêter cette offre |
| Abonnés qui paient le 2e mois | 2 sur 3 ou plus | L'usage n'est pas mensuel : tester une vente à l'année ou à l'unité |

**Lire les échecs**

| Constat | Ce que cela veut dire | À essayer |
|---|---|---|
| Beaucoup de listes, aucun abonné | **La liste gratuite suffit** | Réduire la liste gratuite (20 km), ou la vendre une fois |
| Peu de demandes de liste | Le labo a déjà ses fichiers | Miser sur la surveillance de **ses** clients (section 7) |
| « Trop peu de changements » | Zone trop pauvre | Agrandir le rayon, ou viser les grands labos |
| « Je trouve ça ailleurs » | Les annuaires existent déjà (Ameli, Woxup) | Vérifier que l'abonnement, lui, n'a pas d'équivalent pour lui |

## 6. RGPD : ce qui change par rapport au test

Le test ne transmet **aucun nom**. La liste gratuite en transmet **des centaines par zone**. Rien de ce qui suit n'est validé juridiquement.

| Point | Lecture | À faire avant la première liste |
|---|---|---|
| Liste simple | Proche de l'annuaire pour lequel la CNIL admet plus facilement une page publique au lieu d'un message à chacun | Page en ligne, réutilisation déclarée sur data.gouv.fr |
| Usage | Ici, la liste sert à **prospecter** les dentistes, pas à informer le public | Faire vérifier ce point par un avocat |
| Changements nommés (abonnement) | Moins prévisible pour le dentiste : le point le plus fragile | Même question à l'avocat ; sinon, livrer les changements **sans nom**, comme dans le test |
| Dentistes avec un e-mail au RPPS (≈ 4 % des lignes) | La CNIL demande en général de les informer par e-mail | Décider avec l'avocat : les lire **uniquement** pour informer |
| Raisonnement écrit | Obligatoire pour se passer d'un message individuel | Rédiger la note, la garder au dossier |
| Texte de la page | Il ne parle pas encore de la liste gratuite | Le compléter avant l'ouverture |

### La page d'opposition en ligne

- **Pendant le test de vente** : la page d'information avec l'adresse mail suffit.
- **Avec le site** : un formulaire court.

| Champ | Obligatoire |
|---|---|
| Nom, et adresse du cabinet | Oui |
| E-mail, pour confirmer | Oui |
| Motif | **Non** : ne pas en demander |

Confirmer la réception, retirer sous 48 heures, puis envoyer le message C à tous les labos qui ont reçu la ligne. Ne pas demander de pièce d'identité sauf doute sérieux.

## 7. Ce qu'on ne fait pas maintenant

- **Surveiller le fichier clients du labo** : c'est un autre service. Le labo confie ses propres données, il faut un contrat de sous-traitance (article 28). À proposer ensuite aux abonnés.
- Une offre Pro, une remise annuelle, un paiement automatique.
- Un mail à chaque événement.

## 8. Ce qu'il faudra ajouter à l'outil

| Ordre | À construire | État aujourd'hui |
|---|---|---|
| 1 | **Liste simple** : tous les cabinets, sans aucun signal | Le fichier de zone existe, mais contient événements et statuts |
| 2 | **Aperçu de 20 lignes masquées**, avec « Visible après inscription » et « Non publié » | N'existe pas |
| 3 | **Résumé mensuel par labo**, calculé sur les cabinets de sa liste | Le journal garde déjà les cabinets reçus par chaque labo ; le calcul et le message sont à écrire |
| 4 | Limite d'une liste gratuite par labo | N'existe pas |
| 5 | Site : aperçu, inscription, formulaire d'opposition, paiement | **Après le GO seulement** |

Les points 1 à 4 suffisent pour le test de vente. Le retrait existe déjà : page Oppositions, « Clients concernés », brouillons de mails.

## 9. Ce que ce plan change dans le dossier (`projet.md`, v5.6)

À reporter **si** le plan est retenu ; non fait aujourd'hui.

- Le fichier de zone seul est aujourd'hui **vendu 39 à 79 €** : il deviendrait gratuit, une fois.
- Essentiel et Pro (29 et 49 €) deviennent **un seul abonnement** pendant le test.
- Le dossier écarte les petits labos comme segment prioritaire, faute de volume. La liste gratuite est une façon de le vérifier : la mesure « trop peu de changements » tranchera.
