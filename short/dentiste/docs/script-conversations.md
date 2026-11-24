# Script des 30 conversations — test de demande (Phase A)

Rédigé le 22/11/2026 pour le dossier v4.2 (§6 J5–14, §3.13 plan de première vente, §3.15 hypothèses). Ce test décide de la suite : **GO** si ≥ 3 préventes sur 30 conversations (Phase B), **AJUSTER** si 1 ou 2, **STOP** si 0.

**Une prévente** = un paiement par lien Stripe ou un devis signé. « Intéressé », « rappelez-moi » ou « envoyez-moi une doc » ne comptent pas.

**Discours recadré (v4.2).** Après correction, le téléphone n'est renseigné que sur 13 à 42 % des sites selon le département. On vend donc **la liste complète et fraîche des cabinets de la zone** : adresses, date d'apparition, SIRET, type de structure. Les contacts sont un **bonus quand ils existent**, avec leur source. Ne jamais promettre un téléphone pour chaque cabinet.

---

## 1. Qui contacter

| Segment | Objectif (hypothèse) | Où les trouver (§3.13) |
|---|---|---|
| Gérants de laboratoires de prothèse | 15 | Annuaires de labos (lesprothesistesdentairesfrancais.fr, protesia.net), LinkedIn, délégués régionaux UNPPD, réseaux ORT et Académie d'Art Dentaire |
| Agents et commerciaux indépendants du dentaire | 6 | LinkedIn, groupes de commerciaux dentaires |
| Freelances et prestataires de prise de rendez-vous | 6 | Plateformes de freelances, LinkedIn |
| Agences et groupements | 3 | LinkedIn ; premier contact pour un partenariat |

Pour éviter de ne voir qu'une seule région, viser au moins 3 tailles de départements (petit, moyen et grand palier, voir l'annexe de `docs/formulaire-commande-tally.md`).

## 2. Avant chaque conversation (10 minutes)

1. Trouver le département ou la commune du prospect.
2. Générer son extrait : `uv run prospection gratuit --dept <dép>`, ou `--rayon <CP>:40` pour un labo.
3. Relever trois chiffres dans le fichier Excel :
   - le nombre de sites distincts de sa zone, sur la page de garde ;
   - le taux de téléphone et d'e-mail, dans la feuille « Remplissage » ;
   - le nombre de « nouveau » et de « déménagé » depuis le début de l'archive.
4. En déduire le prix : palier du total des sites (39, 59 ou 79 € ; rayon 59 à 89 €).
5. Ouvrir une fiche de notes (section 7).

**Honnêteté sur l'archive.** Elle a commencé le 19/11/2026. Les premières semaines, le nombre de « nouveaux » est faible. Le dire, plutôt que de le gonfler.

## 3. Premier message : la valeur d'abord

Principe (v4.3) : **donner avant de demander**. Le premier message apporte au prospect un portrait chiffré de sa zone, qu'il peut juger sans rien accorder ; l'extrait vient sur une réponse d'un mot ; les 20 minutes d'échange viennent après l'extrait, quand le prospect peut juger si elles en valent la peine. Court, sans pièce jointe, avec un moyen simple de refuser. Un seul rappel au plus, une semaine après.

1. **Invitation LinkedIn** (300 caractères au plus) : un chiffre concret de sa zone et une question.
2. **Après acceptation : le portrait de sa zone**, calculé sur l'extraction RPPS du jour. Uniquement des comptes et des noms de communes, **aucune donnée personnelle** : cabinets distincts et chirurgiens-dentistes, répartition par département (pour un rayon qui déborde), cabinets à plusieurs praticiens et centres de santé, cabinets apparus depuis le début de l'archive, communes les plus denses. Le taux de téléphone n'est pas annoncé.
3. **« Répondez « extrait » »** : sur cette réponse, et seulement alors, envoyer l'extrait de 20 lignes (`uv run prospection gratuit` sur sa zone) et noter `prochaine_action` = envoyer extrait. L'extrait contient des noms de praticiens et des coordonnées de cabinets : il n'est **jamais envoyé à froid** ni joint au premier message (prudence ; question posée à l'avocat).
4. **Ensuite seulement**, proposer les 20 minutes d'échange (section 4).

**Exemple (laboratoire, rayon de 40 km) :**
> Merci [Prénom] d'avoir accepté. Je prépare un fichier des cabinets dentaires mis à jour chaque jour à partir des données officielles. Avant toute question, voici ce qu'elles montrent dans un rayon de 40 km autour de [commune] (RPPS – Annuaire Santé, extraction du [date]) :
> - [N] cabinets distincts et [P] chirurgiens-dentistes ;
> - [répartition par département, si la zone déborde] ;
> - [M] cabinets réunissent 2 praticiens ou plus, dont [C] centres de santé ;
> - les communes les plus denses : [A] ([n] cabinets), [B] ([n]), [C] ([n]).
>
> Si la liste vous intéresse, répondez simplement « extrait » : je vous envoie 20 lignes de votre zone (adresse, type de cabinet, praticiens, SIRET, téléphone et e-mail quand ils existent, avec leur source), sans engagement.
> Et si, après l'avoir regardée, 20 minutes d'échange vous semblent utiles, j'aimerais comprendre comment vous trouvez vos nouveaux cabinets.
> J'ai trouvé votre profil professionnel sur LinkedIn. Si vous ne souhaitez pas être recontacté(e), dites-le-moi simplement : je n'insisterai pas.

**Messages personnalisés (tous segments) :** `uv run prospection messages-linkedin data/linkedin/prospects.csv` produit, pour chaque prospect de votre liste (tenue à la main, modèle `templates/prospects-linkedin.example.csv` ; colonne `segment` : labo, agent, freelance, prestataire RDV, agence ; colonne `zone` : départements « 21,71 » ou rayon « 21000:40 »), l'invitation, le message après acceptation avec le portrait de sa zone, la demande adaptée au segment et une relance unique (« répondez « extrait » »). Copier les messages à la main : pas d'envoi automatique.

**Relances par courriel :** `uv run prospection relances-courriel` lit le tableur de suivi et prépare un brouillon `.eml` par prospect à relancer, selon l'état de la ligne : relance du premier contact (une seule : mettre `relance_envoyee` à « oui » après l'envoi, sur LinkedIn ou par courriel), suivi de la conversation avec l'extrait, envoi de la fiche d'offre, ou relance du devis. Rien n'est préparé pour une opposition, une prévente signée ou payée, ou `prochaine_action` = rien. Relire, joindre les pièces indiquées et envoyer à la main.

**Relances par téléphone :** `uv run prospection relances-telephone` prépare, avec les mêmes règles, une fiche d'appels : accroche, suite selon la réponse, message de répondeur (≈ 20 secondes, une seule fois) et ce qu'il faut noter. La relance du premier contact n'a lieu qu'une fois, **tous canaux confondus** : choisir le courriel ou le téléphone, pas les deux. Tout refus au téléphone est noté le jour même (`opposition` = oui).

**Relances par SMS :** `uv run prospection relances-sms` prépare des SMS courts (2 segments au plus, encodage vérifié) **seulement après une conversation** (extrait envoyé, fiche d'offre, devis) et **vers un mobile**, avec « Répondez STOP ». Aucun SMS à froid : la prospection par SMS est encadrée (art. L34-5 du code des postes et des communications électroniques) et le mobile d'un gérant est souvent personnel ; **à faire valider par un avocat**. Toute réponse « STOP » : `opposition` = oui le jour même.

**Information (RGPD) :** mettre en signature d'où vient le contact (annuaire, LinkedIn) et le droit d'opposition. Noter immédiatement tout refus dans la fiche, et ne plus recontacter la personne. La prospection B2B est possible sur l'intérêt légitime si l'objet est en rapport avec la profession (§3.14). Texte exact **à faire valider par un avocat**, comme le kit C3.

## 4. Déroulé de la conversation (20 minutes)

Règle principale : **parler de ce que le prospect fait déjà, pas de ce qu'il ferait**. Demander des faits passés (« la dernière fois… »), pas des intentions (« est-ce que vous achèteriez… »). Écouter plus que parler, et ne pas montrer le produit avant l'étape D.

### A. Ouverture (2 min)

> « Merci. Je ne vous vends rien aujourd'hui, j'ai surtout des questions. Vous avez vu l'extrait de votre zone : qu'en avez-vous pensé ? » (S'il ne l'a pas encore reçu : « À la fin, je vous montre la liste de votre zone. »)

### B. Sa situation actuelle (8 min) — le cœur du test

1. « Comment avez-vous gagné vos cinq derniers cabinets clients ? » Relancer sur chacun : par qui, comment, en combien de temps.
2. « Comment savez-vous qu'un dentiste vient de s'installer près de chez vous ? Combien de temps après l'apprenez-vous ? »
3. « Avez-vous déjà acheté ou loué un fichier de dentistes ? Lequel, à quel prix, et qu'en avez-vous pensé ? » Noter le nom (easyfichiers, ADNMK, autre) et le prix.
4. « Qui s'occupe de la prospection chez vous, et combien de temps y passez-vous par mois ? »
5. « Que vous rapporte un nouveau cabinet client sur un an (chiffre d'affaires, et ce qu'il vous reste après les coûts variables) ? » S'il ne veut pas répondre, passer.
6. Agents, freelances et prestataires : « Pour une mission, comment construisez-vous la liste des cabinets ? Combien de temps cela vous prend-il ? Qui la paie ? »

### C. Ses paramètres (3 min)

7. « Quelle zone couvrez-vous : un département, plusieurs, un rayon autour de vous ? »
8. « Qu'est-ce qui vous intéresse le plus : les nouveaux installés, les cabinets de groupe, les centres de santé, tout le monde ? »
9. « À quelle fréquence voudriez-vous savoir qu'un cabinet est apparu ou a déménagé : chaque jour, chaque semaine, chaque mois, jamais ? »
10. « Une alerte sur les reprises et cessions de cabinets vous servirait-elle ? » (Repère BODACC, plan A3 bis. Ne rien promettre : ce n'est pas dans l'offre.)
11. Prestataires et agences seulement : « Utiliseriez-vous le fichier pour plusieurs clients ? » (Hypothèse de licence multi-clients, 100 à 200 €/mois.)

### D. Démonstration (4 min)

Partager l'écran ou envoyer l'extrait de 20 lignes, puis montrer :
- le nombre de sites distincts de sa zone, et que tout le périmètre est livré (individuels, groupes, sociétés, centres) ;
- les colonnes `statut` et `apparu_le` ;
- la feuille « Remplissage ». **Dire le taux de téléphone tel qu'il est** : « Ici, environ [x] % des cabinets ont un téléphone dans les sources officielles. Je ne devine aucun numéro : chaque valeur a sa source. » ;
- le SIRET, l'adresse normalisée et la distance (rayon) ;
- les contenus : 3 courriers modèles, le tableau de suivi et le kit d'information et d'opposition.

Puis demander : « Qu'est-ce qui vous serait utile là-dedans ? Qu'est-ce qui manque ? » Se taire et noter.

### E. Prix et prévente (3 min)

12. Annoncer le prix exact de sa zone, sans s'excuser :
    > « Pour [zone], c'est [39/59/79] € HT le fichier, et 19 € par mois si vous voulez les mises à jour ou l'alerte. »
13. Observer la réaction et la noter mot pour mot.
14. Demander la prévente :
    > « Si cela vous convient, je vous envoie le devis et le lien de paiement aujourd'hui, et vous recevez le fichier sous un jour ouvré après le paiement. On fait comme ça ? »
15. Si oui : `devis-fichier` puis le lien Stripe du montant, avec la référence de commande (`docs/liens-paiement-stripe.md`).
16. Si non : « Qu'est-ce qui vous ferait dire oui ? » Noter : prix, téléphone, zone, confiance, timing ou autre.
17. Dans tous les cas : « Qui d'autre dans votre réseau devrais-je appeler ? »

**Offre d'ouverture (§3.13).** Elle est réservée aux 10 premiers clients : réduction sur le premier fichier contre un retour à 60 jours sur le taux de numéros faux. Le montant n'est **pas encore fixé** : ne pas l'annoncer avant de l'avoir décidé et créé dans Stripe.

## 5. Réponses aux objections

| Objection | Réponse (factuelle, sans promesse) |
|---|---|
| « Ces données sont gratuites sur data.gouv.fr. » | « Oui, c'est la source. Le fichier brut fait plusieurs centaines de Mo, sans date d'installation ni historique. Je l'archive chaque jour, je regroupe par cabinet, je retrouve les SIRET, je date les apparitions et je découpe votre zone. Vous pouvez aussi le faire vous-même. » |
| « easyfichiers vend la France entière à 79 €. » | « C'est vrai, ils sont moins chers au contact. Ce que je fais en plus : la mise à jour quotidienne, la date d'apparition dans les données, le rayon autour de vous et la source de chaque contact. Pour un seul département, c'est souvent moins cher. » Noter la réaction : c'est le risque identifié au §3.8. |
| « Il n'y a pas assez de téléphones. » | « C'est exact, et je le montre : les sources officielles ne publient pas tous les numéros. Je ne devine rien. L'adresse, le type de cabinet et la date d'apparition sont complets. » Noter : c'est la question du recadrage. |
| « Pouvez-vous appeler les cabinets pour moi ? » | « Non, je fournis les données et les modèles de courrier, pas la prospection elle-même. » Noter la demande : c'est un autre produit. |
| « Est-ce légal ? RGPD ? » | « Les données viennent d'un annuaire public sous Licence Ouverte. La prospection entre professionnels est possible si l'offre concerne leur métier, avec une information et un droit d'opposition : le kit fourni explique comment faire. » Ne pas donner de conseil juridique au-delà. |
| « Je n'ai pas besoin de nouveaux cabinets. » | Remercier, demander pourquoi et noter. C'est une information sur le marché, pas un échec. |
| « Envoyez-moi une documentation. » | Envoyer la fiche d'offre (`prospection fiche-offre`) et fixer une date de rappel. Ne pas compter comme prévente. |

## 6. À ne pas dire

- Aucune promesse de résultat, de nombre de rendez-vous ou de taux de téléphone.
- Ne pas dire « en temps réel » ni « immédiat » : dire « chaque jour, jusqu'à 24 à 48 h après la publication officielle » (hypothèse).
- Ne pas suggérer d'offrir quoi que ce soit aux dentistes (premier cas offert, scanner prêté…) : dispositif anti-cadeaux (§3.14).
- Ne pas annoncer de fonctionnalités de Phase B ou C (espace client, alertes automatiques, BODACC) comme disponibles.
- Ne pas dénigrer les concurrents.

## 7. Fiche de notes (une par conversation)

Depuis le 22/11/2026 (plan v5), la fiche se remplit dans l'interface locale, page **Conversations** (http://localhost:3000) ; la base locale `data/app.sqlite` est la seule source. `uv run prospection suivi-conversations` en produit un export XLSX daté (onglets Lisez-moi, Conversations, Synthèse) ; les modifications faites dans l'export ne sont pas relues. Données personnelles : non versionnées. Une ligne par conversation :

| Colonne | Contenu |
|---|---|
| n° | 1 à 30 |
| date | |
| segment | labo / agent / freelance / prestataire RDV / agence |
| zone | départements ou rayon |
| sites_zone, prix_annonce | d'après l'extrait |
| canal_origine | LinkedIn, annuaire, recommandation… |
| cinq_derniers_cabinets | résumé de la question 1 |
| delai_connaissance_installation | question 2 |
| fichier_deja_achete, prix_paye | question 3 |
| temps_prospection_mois | question 4 |
| valeur_cabinet_an | question 5 (CA ; marge) |
| zone_voulue, interets, frequence | questions 7 à 9 |
| interet_alerte_cessions | oui / non / neutre |
| interet_licence | prestataires et agences |
| utile, manque | après la démonstration |
| reaction_prix | mot pour mot |
| objection_principale | prix / téléphone / zone / confiance / timing / besoin / autre |
| prevente | non / devis envoyé / devis signé / payé |
| montant | € HT |
| recommandations | noms donnés |
| opposition | oui si la personne refuse d'être recontactée |

## 8. Synthèse et décision (J14)

L'onglet « Synthèse » du tableur calcule les premières lignes (conversations, préventes, décision, segments, objections).

| Indicateur | Résultat |
|---|---|
| Conversations tenues, par segment | |
| Préventes (payées + devis signés), par segment | **GO ≥ 3 · AJUSTER 1–2 · STOP 0** |
| Objection principale la plus fréquente | |
| Part des refus liés au téléphone | Confirme ou non le recadrage |
| Réactions au prix, et comparaisons avec les fichiers nationaux | Revoir les paliers ou le plafond multi-départements (§3.8) |
| Paramètres demandés (zone, période, fréquence, intérêts) | Hypothèse 4 du §3.15 |
| Intérêt pour l'alerte reprises et cessions | Décision A3 bis (option BODACC en Phase C ou non) |
| Intérêt pour la licence multi-clients | Hypothèse 6 du §3.15 |

Reporter la synthèse dans le dossier, sans données nominatives : nouvelle version, « Ce qui change par rapport à la v4.2 » et statut du point 9 (consentement à payer).
