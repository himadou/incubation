# Classification des structures de chirurgiens-dentistes pour la prospection

Version 3, décembre 2026

## Principes

- Chaque ligne appartient à **une seule catégorie**, avec un **sous-type** éventuel.
- Les catégories 1 à 4 forment le **fichier de prospection**. La catégorie 5 est un **flux séparé**, qui sert de base au service d'alerte.
- Un événement unique (par exemple un titulaire qui part et un autre qui arrive) reçoit un **identifiant d'événement** commun, pour ne pas être compté deux fois.
- Les mises à jour de contact, rattachements, détachements, réapparitions et changements administratifs sont **exclus**.

## Catégories

| # | Catégorie | Définition | Sous-types | Priorité |
| --- | --- | --- | --- | --- |
| 1 | **Nouveau cabinet** | Un praticien s'installe comme titulaire à une adresse où aucun dentiste n'exerçait. | – | Forte |
| 2 | **Nouveau titulaire dans un cabinet existant** | Un praticien devient titulaire d'un cabinet déjà en activité, à la même adresse. | **Reprise** : un titulaire part, un autre arrive. **Passage au statut de titulaire** : un collaborateur ou salarié du cabinet devient titulaire, sans départ du précédent. | Moyenne |
| 3 | **Titulaire qui s'installe ailleurs** | Un praticien déjà titulaire apparaît à une nouvelle adresse. | **Deuxième site** : le cabinet d'origine continue. **Déménagement** : le cabinet d'origine disparaît. | Moyenne (deuxième site), faible (déménagement) |
| 4 | **Nouveau praticien dans une équipe** | Un dentiste rejoint une structure où exercent déjà d'autres praticiens (collaborateur, associé ou titulaire). | – | Faible, à filtrer selon le nom de la structure |
| 5 | **Cessation ou succession** (hors prospection) | Une structure ou un praticien disparaît du répertoire. | **Avec successeur identifié** (retraite, cession). **Sans successeur identifié** (fermeture). | Sans objet : alimente le service d'alerte |

## Intérêt de chaque catégorie

- **1. Nouveau cabinet** : le praticien n'a pas encore d'habitudes de laboratoire pour ce lieu. C'est le cas le plus favorable.
- **2. Nouveau titulaire** : le laboratoire habituel du cabinet est souvent conservé, mais le changement de titulaire est un moment où le choix peut être revu.
- **3. Titulaire qui s'installe ailleurs** : le praticien a déjà un laboratoire. Un deuxième site peut ouvrir une opportunité, un déménagement change rarement les habitudes.
- **4. Nouveau praticien dans une équipe** : le praticien suit en général le laboratoire du cabinet. La catégorie est utile surtout si le cabinet est déjà client ou s'il est important et proche, d'où l'obligation de fournir le nom de la structure.
- **5. Cessation ou succession** : permet de repérer rapidement la perte d'un client et les successions à suivre. Un départ avec successeur est un moment où le laboratoire peut changer.

## Règles de priorité en cas de chevauchement

1. Si le titulaire change à l'adresse, la ligne est en catégorie 2.
2. Si le praticien rejoint une structure occupée, sans changement de titulaire à l'adresse, la ligne est en catégorie 4.
3. Si le praticien s'installe dans une structure déjà occupée par d'autres dentistes, à une nouvelle adresse, la ligne est en catégorie 4 et non en catégorie 1. Ce choix reste à confirmer.

## Champs de chaque ligne

| Champ | Contenu |
| --- | --- |
| Identifiant de ligne et identifiant d'événement | Pour relier un départ et une arrivée |
| Catégorie et sous-type | Ex. : 2, Reprise |
| Priorité | Forte, moyenne ou faible |
| Date de première apparition | Première apparition dans le RPPS |
| Praticien | Nom et numéro RPPS |
| Structure | Nom, identifiant, adresse normalisée |
| Type de structure | Cabinet individuel, cabinet de groupe, centre de santé, maison de santé |
| Spécialité | Omnipratique, orthodontie, chirurgie orale, etc. |
| Ancien cabinet | Si l'information existe |
| Contexte d'exercice | Seul, ou dans une structure déjà présente |
| Téléphone | Numéro du praticien ou du cabinet, s'il existe |
| Téléphone secondaire | Numéro de la structure d'accueil, s'il existe |
| Fiabilité | **Certaine** (lue dans les données) ou **déduite** (reconstituée à partir du nom et de l'adresse) |
| Date de fin de validité | Au-delà, la ligne n'est plus proposée en prospection |

Pour la catégorie 5, un statut **« à confirmer »** s'applique tant qu'une disparition du répertoire n'est pas corroborée par une seconde source.

## Informations exclues

Mises à jour de contact, rattachements, détachements, réapparitions et changements administratifs. Ils n'ont pas d'intérêt commercial pour la prospection.

## Points à vérifier avant mise en œuvre

1. Le répertoire permet-il de lire le statut de titulaire, de collaborateur ou de salarié ? Sinon, les distinctions entre les catégories 2 et 4 sont déduites.
2. La reconnaissance d'une adresse (même immeuble, écriture différente) conditionne la distinction entre les catégories 1 et 2. Il faut une règle de normalisation et un taux d'erreur mesuré.
3. Un test sur l'échantillon de 30 lignes, avec la part de lignes « certaines » et « déduites » par catégorie, indiquera quelles catégories sont vendables telles quelles.
4. Le délai entre la première apparition dans le RPPS et l'ouverture réelle est inconnu. Il détermine le bon moment pour contacter.
5. Le nombre de lignes par mois dans un rayon de 40 à 50 km d'un laboratoire n'est pas mesuré. Il conditionne l'intérêt d'un abonnement, par rapport à un service d'alerte.
