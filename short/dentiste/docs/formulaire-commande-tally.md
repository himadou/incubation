# Formulaire de commande (Tally) — Phase A

Rédigé le 22/11/2026 pour le dossier v4.2 (§3.3 configurateur, §3.8 prix, §6 J3–5 « formulaire simple de configuration, lien de paiement »). Ce document est la spécification à recopier dans Tally ; le formulaire lui-même est créé à la main sur tally.so.

**Principe Phase A.** Le formulaire **recueille la spécification** de la commande, il ne calcule pas le prix et n'encaisse rien. Le prix dépend du nombre de **sites distincts** de la zone, connu seulement après calcul. Déroulé :

1. le client remplit le formulaire (commande ou extrait gratuit) ;
2. vous lancez la commande correspondante (tableau « De la réponse à la commande », en fin de document) ;
3. vous envoyez le devis PDF (`devis-fichier`) et un **lien de paiement Stripe** du montant exact (paiement par carte : 2,8 % + 0,25 € sur cartes d'entreprise, hypothèse prudente du dossier) ;
4. après paiement, vous produisez le fichier (`fichier --commande <ID>`) et l'envoyez.

Délai annoncé : devis sous 1 jour ouvré, fichier sous 1 jour ouvré après paiement (**hypothèse** à tenir à la main en Phase A).

Les réponses servent aussi le **test de demande** (§3.15, hypothèses 1, 4 et 6) : quels segments, quelles zones, quelles périodes, quels filtres sont vraiment demandés.

---

## Réglages du formulaire

| Réglage | Valeur |
|---|---|
| Titre | Commander le fichier des cabinets dentaires de votre zone |
| Langue | Français |
| Identifiant de réponse | Activer l'identifiant de réponse Tally ; il sert d'**ID de commande** (`--commande`) |
| Notifications | Courriel à vous à chaque réponse ; courriel de confirmation au répondant (texte en fin de document) |
| Intégrations | Aucune en Phase A (export CSV ou Google Sheets si besoin) ; pas de pixel ni d'outil d'analyse |
| Paiement Tally | **Désactivé** en Phase A : le montant n'est connu qu'après calcul des sites |

---

## Page 1 — Votre demande

**Texte d'introduction :**
> Recevez la liste à jour des cabinets dentaires de votre zone : cabinets individuels, cabinets de groupe, sociétés d'exercice et centres de santé, avec la date d'apparition dans nos données, les contacts quand ils existent et leur source. Données publiques officielles (RPPS – Annuaire Santé, FINESS, Sirene), mises à jour chaque jour.
> Vous recevez un devis sous 1 jour ouvré. Rien n'est facturé avant votre accord.

| # | Question | Type | Obligatoire | Options / remarques |
|---|---|---|---|---|
| 1 | Que souhaitez-vous ? | Choix unique | Oui | **Un extrait gratuit de 20 lignes** · **Commander un fichier** · **Une alerte ou un abonnement** · **Une licence multi-clients (agences, prestataires)** |
| 2 | Vous êtes… | Choix unique | Oui | Laboratoire de prothèse dentaire · Agent ou commercial indépendant · Freelance (prospection, prise de rendez-vous) · Prestataire de prise de rendez-vous · Agence ou groupement · Autre (préciser) |
| 3 | Que proposez-vous aux cabinets dentaires ? | Texte court | Oui | Ex. « prothèse fixe et implantaire ». Sert à vérifier la finalité (offre en rapport avec la profession du dentiste) |

**Logique :** si 1 = « licence multi-clients » → aller à la page 4 (coordonnées) avec le texte « Nous vous recontactons pour un devis sur mesure » ; la licence est sur devis (100–200 €/mois, hypothèse).

---

## Page 2 — Zone et période

| # | Question | Type | Obligatoire | Options / remarques |
|---|---|---|---|---|
| 4 | Comment définir votre zone ? | Choix unique | Oui | **Un ou plusieurs départements** · **Un rayon autour d'une adresse** |
| 5 | Départements | Liste déroulante, choix multiple | Si 4 = départements | 01 à 95, 2A, 2B, 971 à 976. Pour l'extrait gratuit : **un seul** département (limiter à 1 choix) |
| 6 | Code postal du centre du rayon | Texte court (5 chiffres) | Si 4 = rayon | Ex. 21000. Validation : 5 chiffres |
| 7 | Rayon | Choix unique | Si 4 = rayon | 20 km · 30 km · 40 km · 60 km · 80 km |
| 8 | Quels cabinets voulez-vous ? | Choix unique | Oui (sauf extrait) | **Tous les cabinets de la zone** (recommandé) · **Seulement ceux apparus dans nos données depuis une date** |
| 9 | Depuis le | Date | Si 8 = depuis une date | Texte d'aide : « Notre archive quotidienne commence le 19/11/2026. Avant cette date, tous les cabinets sont du "stock". » Date minimale : 19/11/2026 |

**Texte d'aide sous la question 4 :**
> Le prix dépend de la taille de la zone (nombre de cabinets distincts), pas des filtres. Fichier d'un département : 39 €, 59 € ou 79 € HT selon sa taille ; rayon : 59 à 89 € HT.

**Logique :** si 1 = « extrait gratuit » → masquer 8 et 9, aller à la page 4.

---

## Page 3 — Formule et préférences

| # | Question | Type | Obligatoire | Options / remarques |
|---|---|---|---|---|
| 10 | Formule | Choix unique | Oui | **Achat ponctuel** (le fichier du jour) · **Abonnement mensuel** : le fichier mis à jour chaque mois, 19 €/mois HT · **Alerte** : seulement les changements (nouveaux, déménagés), 19 €/mois HT en mensuel, 29 €/mois HT en quotidien ou hebdomadaire |
| 11 | Fréquence de l'alerte | Choix unique | Si 10 = alerte | Mensuelle · Hebdomadaire · Quotidienne |
| 12 | Les cabinets qui vous intéressent le plus | Cases à cocher | Non | Nouveaux installés · Cabinets de groupe · Centres de santé · Cabinets avec téléphone · Sociétés d'exercice · Tous. Texte d'aide : « Vous recevez toute la zone avec des colonnes pour filtrer vous-même ; cette réponse nous aide à améliorer le fichier. » |
| 13 | Format | Choix unique | Oui | Excel (avec feuille de remplissage) · CSV · Les deux |
| 14 | Combien de cabinets gagnez-vous par an, et comment les trouvez-vous aujourd'hui ? | Texte long | Non | Question de test (§6 : « comment avez-vous gagné vos cinq derniers cabinets ? ») |

**Logique :** si 1 = « alerte ou abonnement », présélectionner la question 10 sur « Abonnement mensuel ». En Phase A, abonnements et alertes sont **produits à la main** (la planification automatique est en Phase C).

---

## Page 4 — Vos coordonnées

| # | Question | Type | Obligatoire | Remarques |
|---|---|---|---|---|
| 15 | Nom de l'entreprise | Texte court | Oui | → `nom` du fichier client TOML |
| 16 | SIRET | Texte court (14 chiffres) | Non | → `siret` ; validation 14 chiffres |
| 17 | Adresse | Texte court | Oui (sauf extrait) | → `adresse` |
| 18 | Code postal | Texte court | Oui (sauf extrait) | → `code_postal` |
| 19 | Commune | Texte court | Oui (sauf extrait) | → `commune` |
| 20 | Prénom et nom | Texte court | Oui | Interlocuteur |
| 21 | Courriel | E-mail | Oui | Envoi du devis et du fichier |
| 22 | Téléphone | Téléphone | Non | |
| 23 | Comment nous avez-vous connus ? | Choix unique | Non | LinkedIn · Recommandation · Annuaire ou réseau de labos · Recherche web · Autre |

---

## Page 5 — Usage et confirmation

**Cases à cocher obligatoires** (toutes, pour une commande ; seulement la 2 et la 4 pour l'extrait gratuit) :

1. « J'utiliserai le fichier pour présenter à des chirurgiens-dentistes une offre **en rapport avec leur profession**, pour mon propre compte. Je ne le revendrai pas et ne le diffuserai pas. »
2. « J'informerai chaque cabinet contacté de l'origine de ses coordonnées et de son droit d'opposition, et je respecterai immédiatement toute demande de ne plus être contacté. Le kit d'information et d'opposition fourni avec le fichier m'y aide. »
3. « Je n'offrirai aucun cadeau ni avantage aux dentistes au-delà des seuils du dispositif anti-cadeaux (arrêté du 07/08/2020). »
4. « J'ai lu la mention d'information ci-dessous. »

**Texte avant validation :**
> Aucune garantie de résultat : nous fournissons des données et des modèles, nous n'appelons et n'écrivons à personne en votre nom. Les contacts sont fournis quand ils existent dans les sources officielles, avec leur source ; une case vide signifie qu'aucune valeur n'a été trouvée.

**Mention d'information (RGPD) en pied de formulaire** — *modèle à faire valider par un avocat* :
> [Votre nom], [forme, adresse], traite les informations de ce formulaire pour établir votre devis, livrer votre commande et la facturer (exécution de mesures précontractuelles et du contrat ; obligations comptables). Elles sont conservées le temps de la relation commerciale, puis 3 ans pour les demandes sans suite et 10 ans pour les pièces comptables. Le formulaire est hébergé par Tally (localisation des données : **à vérifier** dans les conditions de Tally). Vous pouvez accéder à vos données, les rectifier, les effacer ou vous opposer à leur traitement en écrivant à [courriel], et introduire une réclamation auprès de la CNIL (cnil.fr).

**Page de remerciement :**
> Merci. Vous recevez votre devis (ou votre extrait gratuit) sous 1 jour ouvré à l'adresse indiquée. Référence de votre demande : @[identifiant de réponse].

**Courriel de confirmation au répondant :** reprendre le texte de remerciement et le récapitulatif des réponses (option Tally).

---

## Ce que le formulaire ne propose pas (Phase A)

- **Export national** : seulement sur licence (§3.12), d'où l'absence d'une option « France entière ».
- **Région** : prévue au §3.3, mais la CLI ne la gère pas encore. Le client choisit les départements de la région.
- **Filtres qui réduisent le fichier** : toute la zone est livrée, avec des colonnes indicatrices ; la question 12 ne sert qu'à mesurer la demande.
- **Paiement dans le formulaire** : il arrive avec un prix calculé automatiquement (aperçu, Phase B).
- **Adresses MSSanté, données BODACC** : jamais livrées.

---

## De la réponse à la commande

Avec `<ID>` l'identifiant de réponse Tally, `<slug>` un nom court du client, et le fichier client créé à partir des questions 15 à 19 :

```toml
# data/clients/<slug>/client.toml
[client]
nom = "…"          # question 15
adresse = "…"      # 17
code_postal = "…"  # 18
commune = "…"      # 19
siret = ""         # 16
```

| Réponse | Commande |
|---|---|
| Extrait gratuit, département 21 | `uv run prospection gratuit --dept 21` |
| Extrait gratuit, rayon 40 km autour de 21000 | `uv run prospection gratuit --rayon 21000:40` |
| Devis, départements 21 et 71 | `uv run prospection devis-fichier data/clients/<slug>/client.toml --numero D2026-<n> --depts 21,71` |
| Devis, rayon | `… devis-fichier … --rayon 21000:40` |
| Devis avec abonnement ou alerte mensuelle | ajouter `--abonnement` |
| Devis avec alerte quotidienne ou hebdomadaire | ajouter `--alerte-rapide` |
| Fichier après paiement | `uv run prospection fichier --depts 21,71 --commande <ID>` |
| Fichier, seulement les apparus depuis une date (question 9) | ajouter `--periode <date>:<date du jour>` |
| Contenus à joindre au premier fichier | `uv run prospection contenus` |

Plusieurs départements : le devis applique **un palier au total des sites** de la zone. Le dossier prévoit des paliers **par département** (§3.8) ; pour une commande de plusieurs départements, comparer les deux calculs et retenir le plus favorable au client tant que la règle n'est pas tranchée (**non tranché**, à noter dans les retours de prix).

Abonnement et alerte en Phase A : relancer `fichier` (abonnement) ou `fichier --periode <date du dernier envoi>:<aujourd'hui>` (alerte) au rythme choisi, et envoyer le résultat. Facturation mensuelle par lien de paiement ou abonnement Stripe créé à la main.

---

## Annexe — Paliers par département (sites distincts, extraction du 20/11/2026)

Paliers §3.8 (hypothèses) : petit < 300 sites (39 € HT), moyen 300 à 800 (59 € HT), grand > 800 (79 € HT). `uv run prospection devis-fichier … --depts X` recalcule le nombre exact au jour du devis.

| Palier | Départements (sites distincts) |
|---|---|
| **Grand (79 €)** | 75 Paris (1 374), 13 Bouches-du-Rhône (988), 59 Nord (819) |
| **Moyen (59 €)** | 06 (707), 92 (669), 69 (660), 33 (639), 31 (637), 67 (576), 34 (542), 83 (517), 78 (493), 94 (468), 44 (425), 93 (404), 91 (387), 62 (380), 38 (368), 74 (362), 57 (359), 77 (352), 35 (350), 95 (336), 64 (328), 76 (311) |
| **Petit (39 €)** | Les 79 autres départements (de 4 à 296 sites) |
