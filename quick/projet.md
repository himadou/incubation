

--------------

Does sympy, pint or numpy-financial 

 
---
I hear from many youtube videos that an easy way to make money with Claude code is to build a website for small business that don't have a website using the information publicly available. That is easy to implement and seems to be successfull.

What do you think about this approach? 


-----
Can you write a PRD document to implement this project. Include the opensources library and the API that you think will be helpful to get fresh data or specialized free data. Use the architecture we discuss earlier: The Grails 3.0, the docker micro service and the Ollama server in the remore Ubuntu server. The server is behind apache so the url is available without any authentication. Include the one function per library or API for the tool caling. The micro service will run in Docker. The implement will be done by an AI coding agent so can left the implementation detail to the AI coding agent to have a lighweight PRD documents.





Do you know Alfram Alpha ?

I have an application calling Wolfram|Alpha API now I want to replace the Wolfram|Alpha API by someting that can work with the application. The application is a Grails 3.0 application with AngularJS as frontend. The replacement can be a Java library, an LLM model that works with ollama, a micro service or any other options. 

-------
# Dossier d'indexation 2027 — Final Stress Test and French Implementation Guide

**Verdict: GO WITH CHANGES.** No pre-registered kill finding is fully triggered, but two attacks come close. First, a French self-serve SaaS (Reevalo) already reads contract clauses, calculates revisions and generates letters from €39 excl. VAT/month, with a free 3-contract plan. Second, the Doubs pool of employer firms is probably smaller than assumed (about 50–125, inferred). The idea survives only as a **done-for-you, cleaning-specific, forward-looking** service, sold mainly by phone across Doubs plus its neighbouring départements, and timed on the 1 December 2026 SMIC increase.

## TL;DR
- **Survives, but narrowly:** the Index Propreté rose from 106.6 (Q2 2023) and 108.6 (Q3 2023) to 116.0 (Q2 2026, +2.5% year on year). A €60k contract book therefore has €790–€5,290/year at stake, depending on the date of the last revision. That is far above the €190 fee, so the Money criterion is met.
- **Biggest threats:** Reevalo (from €39/month, AI clause extraction, revision letters, retroactive audit) sets a low DIY price anchor, and the free simulator on index-proprete.fr already does the arithmetic. What still sells is reading the clause, applying the cleaning context (CCN grid, SMIC) and producing ready-to-send drafts plus an anniversary calendar, done for the owner in 48 hours.
- **Act now:** on 9 November 2026, after the conférence sociale at Matignon, Labour Minister Jean-Pierre Farandou announced a SMIC rise of +1.6% from 1 December 2026 ("nous décidons d'anticiper […] la hausse au 1er décembre"). It replaces the January 2027 revaluation. Most January anniversaries fall within 7 weeks. Run phone-first B2B outreach (information + opt-out; CNIL rules), keep a hard kill rule, and drop retroactive back-billing from the core promise.

## Key Findings — attack table

Labels: **V** = verified from a source, **I** = inferred, **A** = assumption, **U** = unverified.

| # | Attack (pre-registered kill finding) | What was found (source, date) | Rating |
|---|---|---|---|
| 1 | Existing free/low-cost tool for non-members (clause + dates → revised price + ready letter) | **Reevalo** (SAS Boudier, Nice): AI clause extraction, calculation on the anniversary date, "lettres de révision PDF", retroactive audit, free loss calculator. Prices: Free (3 contracts), Starter €39 excl. VAT/month (25 contracts), Pro €99 (V, reevalo.io, fetched 10 Nov 2026). Its index list has INSEE "IPPS nettoyage" and ICHT-N but **not** the FEP Index Propreté ("Un indice vous manque ? Nous l'ajoutons sous 48 h") (V). Clepsiidre advertises automated revisions (vendor, weak). Memsoft Gescom revises contract invoices automatically from an index (V, aides.memsoft.fr). The free simulator on index-proprete.fr only calculates (V). FEP clauses and client notes are members-only (V). No cleaning-sector software module or accountant offer was confirmed (U). | **Weakened (near-fatal)** — the tool exists for generic indices. It does not cover Index Propreté today, and it is not done-for-you. |
| 2 | Willingness to pay / refusal | No evidence of refusal found (U). FEP's Chiffres clés 2023: in 2022, "sept entreprises sur dix ont reporté moins de 10% de cette hausse des coûts dans leurs prix" (V, federation-proprete.com). The 2026 edition says the gap between costs and prices continues in 2025 and margins and cash are major worries (V, Services Propreté). A cleaning firm's blog says FEP membership costs "quelques milliers d'euros" for a PME (weak, I). | **Survives (pain V, WTP U)** |
| 3 | Gain size | Index Propreté: Q2 2023 = 106.6 (V, FEP); Q3 2023 = 108.6 (V, Services Propreté, 14 Feb 2024); Q1 2026 = 114.5 and Q2 2026 = 116.0, +1.3% q/q, +2.5% y/y (V-weak: LinkedIn relay of Monde de la Propreté, autumn 2026). Q2 2025 ≈ 113.2 (I, back-calculated). Values for 2024 and Q4 2023 not found (U). INSEE BtoB cleaning price index, Q1 2026 109.8 → Q2 2026 110.0, base 2021 (V, INSEE, 27 Aug 2026). ARC (a co-ownership association) reported cleaning contracts up 4–6% in 2024 because of the index (V). The Observatoire des Marchés Propreté / OpinionWay survey on price revision has been launched, but its results were not found (U). | **Survives** |
| 4 | Legal limits | B2B prescription is 5 years (art. L110-4 Code de commerce) (V, secondary law-firm source). On 28 May 2026 the Nanterre commercial court awarded €51,853 of revisions but held 2017–2019 time-barred (V, secondary, Kohen Avocats, 23 Sep 2026). Lyon CA, 15 Jan 2026: no revision on an accepted firm price; Dijon CA, 7 Jul 2026: a precise clause is valid (V, secondary). In public contracts, revision is described as not retroactive (ANFH Q&A, 2023). According to index-proprete.fr, the index was positively evaluated by the DGCCRF and INSEE (self-reported). It was built by the independent firm Xerfi Spécific from "un échantillon de 1 500 entreprises issues du code NAF 8121Z" and combines 7 official indices (IPPE, SHBOE, ICHTR, IPPRI, SYNTEC, ILC, GAZO), so it plausibly meets L112-2 (I). Reevalo itself states "pas un conseil juridique" (V). | **Survives with change** (forward revisions only; arrears are a lawyer's call) |
| 5 | Changes within 12 months | SMIC +1.6% from **1 Dec 2026**, announced on 9 Nov 2026 by Labour Minister Jean-Pierre Farandou after the conférence sociale at Matignon. It anticipates the 1 Jan 2027 revaluation and includes the first coup de pouce since 2012. The decree is pending. Net pay will be about €1,502/month (AFP); gross is estimated at about €12.51/h, or about €1,897/month (le-smic.fr, estimate). 64 branches will have entry grid levels below the SMIC (V, economiematin). The propreté entry level of €12.63 should stay above €12.51 (I). The index does not directly capture employer-contribution changes: its main wage input, SHBOE (weight 0.65), "suit le salaire brut de base" (V, index-proprete.fr methodology note). Q3 2026 index due end Q4 2026 at the earliest (V). | **Survives (expands)** |
| 6 | DIY with AI | No free French GPT or page found that produces an Index Propreté calculation **and** a letter (U). The building pieces are free: simulator, clause on achat-proprete.com, Reevalo free calculator, generic AI. | **Weakened** |
| 7 | Access & prospect count | Societe.com caps its 81.21Z Doubs list at 1,000 firms; La Gazette annuaire lists 793 firms (V). Only about 6% of 81.21Z firms nationally are employers (15,300 of 245,708, fichesociete.fr, 1 Nov 2026). This matches FEP's own figure of "près de 15 000 entreprises d'au moins un salarié" (26 Sep 2024) (V). That gives **≈ 50–125 employer firms in Doubs** (I; the official count via the Annuaire des Entreprises was not run, U). CNIL: B2B email is allowed on legitimate interest with information and opt-out. B2B phone needs information + opposition; consumer phone needs prior consent since 11 Aug 2026 (V, CNIL). Reconstructed professional emails are allowed case by case; keep them only if contact is made; exclude objectors immediately (V, CNIL, 16 Oct 2026). | **Weakened** |
| 8 | Competitors / hosts | Doubs is covered by FEP Grand Est (Dijon), which gives members access to reserved Monde de la Propreté tools (V). FEP members employ "80% des effectifs de la branche" (FEP, 26 Sep 2024). No accountant or CPME/CCI Doubs offer was found (U). Reevalo could serve as the back-end tool rather than a rival (I). | **Weakened** (FEP members are a weaker target) |

## Updated gain calculation

Formula: P1 = P0 × I1/I0, with I1 = Q2 2026 = 116.0 (to be re-checked on index-proprete.fr). Annual contract book = €60,000 excl. VAT (A, user scenario).

| Last revision used index of… | I0 | Drift to Q2 2026 | €/year on €60k | €/year on €20k |
|---|---|---|---|---|
| Never revised (base Q1 2022) | 100 (V) | +16.0% | €9,600 | €3,200 |
| Q2 2023 | 106.6 (V) | +8.8% | €5,290 | €1,760 |
| Q3 2023 | 108.6 (V) | +6.8% | €4,090 | €1,360 |
| 2024 quarters | U | ≈ +3–6% (I, interpolation) | ≈ €1,800–3,600 | ≈ €600–1,200 |
| Q2 2025 | ≈113.2 (I) | +2.5% | €1,500 | €500 |
| Q1 2026 | 114.5 (V-weak) | +1.3% | €790 | €260 |

**Reading:** the low end (about 1% on €60k, about €600/year) holds, because even a revision made in early 2026 leaves at least +1.3%. The €190 guarantee only triggers when indexed contracts total below about €14,600/year at +1.3%, or below €7,600/year at +2.5%. Honest counterfactual: the real gain is the revision the owner would otherwise have **skipped or delayed**. If they already apply clauses on time, the value is only time saved. Labour cost: the FEP Livre Bleu 2017 states that "le coût de revient est constitué à 80 % de la masse salariale", and FEP describes the sector as "structurellement à faibles marges (3% en moyenne)" (26 Sep 2024). A +1.6% SMIC rise, if passed through the grid, therefore adds about +1.3% to cost (I).

## Hard criteria

| Criterion | Status | Why |
|---|---|---|
| Money | **Met** (I) | €790–€5,290/year at stake on €60k vs a €190 fee |
| Recurrence | **Unverified** | Anniversaries recur every year; a €29/month re-run competes with Reevalo at €39 |
| Reason to act now | **Met** (V) | SMIC +1.6% on 1 Dec 2026; January anniversaries; index +2.5% y/y |
| Access | **Unverified / weakened** | About 50–125 employers in Doubs (I); cold-email replies uncertain; B2B phone allowed |
| Build within 20 h | **Met** (I) | Spreadsheet + 4 templates + one-page PDF |
| Developer fit | **Met** | Data, documents, no regulated act |
| Market | **Unverified** | No published share of unapplied clauses; Observatoire results pending |

## Biggest remaining risks
1. Many small firms have **no clause**: they sell on a quote with a firm price. Then only renegotiation is possible (V), and the product shrinks to a letter of request.
2. Owners may do it themselves in 10 minutes with the free simulator or Reevalo once they are reminded. The free proof can cannibalise the sale.
3. Pool too small. With about 50–125 employers and unknown reply rates, 10 conversations in 14 days needs about 40–60 contacts, so start with neighbouring départements.
4. The Q2 2026 value of 116.0 comes from a secondary relay. Check it on the source site before any outreach.
5. Client pushback or termination risk on open-ended contracts. The owner must weigh this risk; the developer does not decide.

## Required changes (the "WITH CHANGES")
1. **Promise forward revisions**, not back-billing. Arrears go in an optional appendix, "à valider par votre avocat ou expert-comptable".
2. **Phone-first outreach** to employer firms in Doubs **plus Jura, Haute-Saône and Territoire de Belfort from day 1**. Email only to published generic addresses; no reconstructed addresses.
3. **Position explicitly against DIY**: "Vous pouvez le faire vous-même sur index-proprete.fr ; nous le faisons pour vous en 48 h, clause par clause, avec les courriers prêts et le calendrier."
4. **Screen first**: sell only if at least one clause exists and at least one anniversary was missed or delayed.
5. Replace the €29/month re-run with an **annual "pack anniversaires" at €90 excl. VAT/year**, or €29/month only for firms with more than 10 contracts. Do not try to undercut Reevalo on software.

---

# Guide de mise en œuvre (en français)

## Nom du projet : « Dossier d'indexation 2027 — révision clé en main pour entreprises de propreté »

### 1. Objectif et promesse en une phrase
**Promesse :** « En 48 h, nous lisons vos clauses de prix, calculons le prix révisé dû avec l'Index Propreté et préparons vos courriers prêts à envoyer : si l'écart récupérable est inférieur à 190 €/an, vous ne payez rien. »

**Objectif à 14 jours :** 1 devis signé à 190 € HT, avec une date de paiement.

### 2. Pour qui, et comment lister les prospects

**Cible :**
- Dirigeants d'entreprises de propreté de 1 à 50 salariés.
- Code NAF 81.21Z (en option 81.22Z).
- Doubs (25) d'abord, puis Jura (39), Haute-Saône (70), Territoire de Belfort (90).
- Franchisés et affiliés inclus, s'ils sont des sociétés distinctes.
- Priorité aux entreprises **non adhérentes FEP** : les adhérents ont déjà des outils.

**Construire la liste (2 h) :**
1. Ouvrir l'Annuaire des Entreprises (annuaire-entreprises.data.gouv.fr).
2. Filtres : activité 81.21Z ; département 25 ; état « en activité » ; tranche d'effectif de 1 à 49 salariés.
3. Noter le total affiché. C'est votre **compte officiel** : écrire la date et les filtres utilisés.
4. Garder uniquement les sociétés dont le **siège** est dans le département.
5. Retirer : les entreprises individuelles sans salarié, les doublons d'établissements et les filiales de grands groupes.
6. Recommencer pour 39, 70 et 90.
7. Pour chaque ligne, chercher le site web et noter le **téléphone standard** et l'**adresse générique publiée** (contact@, info@).
8. Colonnes du tableur : SIREN | Nom | Ville | Effectif | Site | Téléphone | Email générique | Source | Date | Statut | Opposition (O/N).

**Règles RGPD / prospection B2B (à respecter à la lettre) :**
- Email : autorisé sans consentement préalable si le message concerne le métier du destinataire. Chaque email doit dire **qui vous êtes**, **d'où viennent les coordonnées** et offrir **un moyen simple de s'opposer**.
- Téléphone vers un professionnel : information + droit d'opposition. Ne pas appeler le portable personnel d'un entrepreneur individuel : depuis le 11 août 2026, démarcher un consommateur par téléphone exige son consentement préalable.
- Adresses reconstituées (prenom.nom@) : à éviter. Si vous en utilisez, ne les gardez que si un contact a eu lieu, et excluez immédiatement toute personne qui s'oppose (CNIL, 16 octobre 2026).
- Toute opposition : la noter, ne plus jamais contacter, supprimer les données.
- Supprimer les prospects sans réponse au bout de 3 mois.

### 3. L'offre

**Livré :**
1. Un tableau par contrat (jusqu'à 10) : prix actuel, clause, indice, I0, I1, prix révisé, écart €/an.
2. Une synthèse d'une page : total récupérable €/an et contrats prioritaires.
3. Un projet de courrier de notification par contrat.
4. Un calendrier des dates anniversaires et des préavis (fichier .ics + tableau).
5. En option : une note « rappels éventuels », signalée **à faire valider par un avocat ou un expert-comptable**.

**Prix :** 190 € HT pour 10 contrats maximum. 15 € HT par contrat supplémentaire.

**Paiement :** facture émise à la livraison, payable à 30 jours.

**Garantie (texte exact) :** « Si le montant annuel récupérable, calculé à partir de vos propres clauses et des valeurs publiées de l'indice prévu au contrat, est inférieur à 190 € HT par an, la facture est annulée ou intégralement remboursée. Le calcul figure dans le dossier remis. »

**Suivi en option :** pack anniversaires annuel à 90 € HT par an (mise à jour à chaque nouvelle valeur d'indice et courriers de l'année).

**Validé par le client ou son expert :** le choix d'envoyer ou non, le ton des courriers, l'interprétation de la clause en cas de doute, tout rappel sur le passé.

**Ce que le développeur ne fait jamais :**
- Donner un avis juridique.
- Signer ou envoyer un courrier au nom du client.
- Contacter le client final.
- Garantir que le client final acceptera.

### 4. La preuve gratuite (PDF d'une page, sans aucune donnée demandée)

**Titre :** « Où en est votre prix ? Index Propreté 2022–2026 »

**Sections :**
1. **Série de l'Index Propreté** (base 100 au T1 2022). Valeurs sourcées : T2 2023 = 106,6 ; T3 2023 = 108,6 ; T1 2026 = 114,5 ; T2 2026 = 116,0 (+1,3 % sur le trimestre, +2,5 % sur un an). Recopier les autres trimestres à la main depuis le graphique d'index-proprete.fr (Jour 1) et vérifier 116,0. Mentionner que certaines valeurs peuvent être révisées (r).
2. **Coûts salariaux, avec dates :** SMIC 11,88 € → 12,02 € (1er janvier 2026) → 12,31 € (1er juin 2026) → hausse de +1,6 % annoncée pour le 1er décembre 2026 (environ 12,51 €/h, décret attendu). Premier niveau de la grille CCN propreté : 12,63 € depuis le 1er avril 2026.
3. **Table de dérive** : « Votre dernière révision utilisait l'indice de… → hausse due aujourd'hui » (T2 2023 : +8,8 % ; T3 2023 : +6,8 % ; T2 2025 : environ +2,5 % ; T1 2026 : +1,3 %).
4. **Exemple chiffré** : 5 000 € HT par mois de contrats, révision au T3 2023 → environ 4 090 € par an non facturés.
5. **Formule** : P1 = P0 × I1 / I0, avec un exemple pas à pas.
6. **Squelette de courrier** de 6 lignes.
7. **Encadré** : « Calcul indicatif. Votre clause prime. Ce document n'est pas un conseil juridique. »

### 5. Outils et modèles à construire (budget : 20 h)

| Tâche | Heures |
|---|---|
| Liste de prospects (4 départements) | 2,0 |
| Calculateur tableur | 4,0 |
| 3 modèles de courrier + calendrier | 3,0 |
| PDF de preuve gratuite | 2,0 |
| Emails, script, devis, facture | 1,5 |
| Prospection (emails, appels) | 5,0 |
| Appels découverte + livraison du 1er client | 2,5 |
| **Total** | **20,0** |

**Calculateur — champs d'entrée par contrat :**
- Client final (nom, type : privé, public, syndic).
- Montant HT mensuel et annuel actuel.
- Date de signature, date anniversaire, préavis de notification.
- Clause : texte copié, indice nommé, formule (simple ou part fixe + parts indexées), plafond ou plancher éventuel.
- I0 : trimestre et valeur. Date de la dernière révision appliquée.
- Contrat à durée déterminée ou indéterminée.

**Feuille « Indices » :** Index Propreté par trimestre, SMIC, grille CCN, source et date de chaque valeur.

**Sorties :** coefficient I1/I0 ; prix révisé ; écart €/mois et €/an ; total du portefeuille ; contrôle de la garantie (total < 190 € ?) ; prochaine date d'envoi = anniversaire − préavis.

**Données à demander au client :**
- La liste de ses contrats récurrents avec leur montant.
- La copie des clauses de prix (pas le contrat entier si possible).
- La date et la valeur de la dernière révision appliquée.
- Si la clause est absente, la date du dernier prix accepté.

**Modèle A — notification de révision (clause existante) :**
> Objet : Révision annuelle du prix — contrat [RÉFÉRENCE]
> Madame, Monsieur,
> Conformément à l'article [N°] de notre contrat du [DATE_SIGNATURE], le prix est révisé chaque année au [DATE_ANNIVERSAIRE] selon la formule P1 = P0 × [INDICE] I1 / I0.
> Indice de référence (I0) : [INDICE] [TRIMESTRE_0] = [VALEUR_0]. Dernier indice publié (I1) : [TRIMESTRE_1] = [VALEUR_1].
> Le prix mensuel HT passe donc de [P0] € à [P1] € à compter du [DATE_EFFET].
> Le détail du calcul est joint. Nous restons à votre disposition.
> [SIGNATURE DU DIRIGEANT]

**Modèle B — demande de renégociation (pas de clause) :**
> Objet : Proposition d'actualisation du prix — contrat [RÉFÉRENCE]
> Depuis notre dernier prix du [DATE], le salaire minimum est passé de [X] € à [Y] € de l'heure et l'Index Propreté de la branche de [I0] à [I1]. Nous vous proposons un nouveau prix de [P1] € HT par mois à compter du [DATE], et nous vous proposons d'ajouter une clause de révision annuelle. Pouvons-nous en parler avant le [DATE] ?

**Modèle C — note de calcul** (annexe à chaque courrier) : tableau I0, I1, coefficient, P0, P1, sources et dates.

**Calendrier :** un événement par contrat à « anniversaire − préavis − 15 jours », intitulé « Envoyer révision [CLIENT] » ; export .ics.

### 6. Plan jour par jour (Jour 1 = mardi 10 novembre 2026)

**Jour 1 (1,5 h)**
- [ ] Vérifier sur index-proprete.fr la valeur du T2 2026 et recopier toute la série.
- [ ] Créer la feuille « Indices » avec les sources.

**Jour 2 (2 h)**
- [ ] Construire la liste du 25 : filtres, compte, nettoyage.
- [ ] Construire les listes 39, 70, 90.

**Jour 3 (2 h)**
- [ ] Construire le calculateur et le tester sur 3 cas fictifs.

**Jour 4 (2 h)**
- [ ] Rédiger les modèles A, B et C, puis le calendrier .ics.

**Jour 5 (2 h)**
- [ ] Créer le PDF de preuve gratuite.
- [ ] Préparer l'email, le script, le devis et la facture.

**Jour 6 (samedi, 1 h)**
- [ ] Envoyer 20 emails (Doubs en priorité), en un seul envoi personnalisé.

**Jour 7 (dimanche)**
- [ ] Repos. Relire le script.

**Jour 8 (lundi, 1,5 h)**
- [ ] Appeler 15 entreprises entre 8 h et 9 h 30 ou entre 17 h et 18 h 30.
- [ ] Noter les réponses et les oppositions.

**Jour 9 (1 h)**
- [ ] Envoyer 20 emails (39, 70, 90).
- [ ] Rappeler les absents de la veille.

**Jour 10 (1 h)**
- [ ] Faire 2 à 3 appels découverte de 15 min.
- [ ] Envoyer le devis dans l'heure qui suit chaque appel positif.

**Jour 11 (1 h)**
- [ ] Relancer par email les contacts du Jour 6 sans réponse.
- [ ] Faire 10 appels.

**Jour 12 (1,5 h)**
- [ ] Faire les appels découverte restants.
- [ ] Commencer le premier dossier dès réception des clauses.

**Jour 13 (1,5 h)**
- [ ] Relancer les devis envoyés.
- [ ] Livrer le premier dossier si les clauses ont été reçues.

**Jour 14 (1 h)**
- [ ] Faire le bilan des indicateurs.
- [ ] Décider : continuer, ajuster ou arrêter.

### 7. Textes prêts à l'emploi

**Email de premier contact**
> Objet : SMIC +1,6 % au 1er décembre : vos prix de contrats suivent-ils ?
> Bonjour,
> Je m'appelle [PRÉNOM NOM], [ville]. J'aide les entreprises de propreté à appliquer leurs clauses de révision de prix.
> L'Index Propreté est passé de 108,6 (T3 2023) à 116,0 (T2 2026), et le SMIC augmente de 1,6 % le 1er décembre. Un contrat révisé pour la dernière fois en 2023 peut avoir près de 7 % de retard.
> Je vous offre une fiche d'une page (indices, SMIC, table de rattrapage, formule). Aucune donnée n'est demandée. Répondez simplement « fiche ».
> Si vous le souhaitez, je fais ensuite le calcul pour vos contrats : 190 € HT pour 10 contrats, et rien à payer si l'écart est inférieur à 190 € par an.
> Bien cordialement, [PRÉNOM NOM] — [SIRET] — [téléphone]
> *Vos coordonnées professionnelles proviennent de [votre site / l'Annuaire des Entreprises]. Elles servent uniquement à vous proposer ce service. Pour ne plus recevoir de message, répondez « STOP » : vous serez retiré immédiatement. Vous pouvez exercer vos droits (accès, effacement) à [email].*

**Relance (J+5)**
> Objet : Re : vos prix de contrats
> Bonjour, je me permets une seule relance. La fiche « Où en est votre prix ? » est prête et gratuite. Dois-je vous l'envoyer ? Pour ne plus être contacté : « STOP ».

**Script téléphonique (90 secondes)**
1. « Bonjour, [prénom], je ne vends pas de produits d'entretien. Pouvez-vous me passer le dirigeant ou la personne qui fait les devis ? »
2. « J'aide les entreprises de propreté à vérifier si leurs contrats ont bien été révisés. Avec la hausse du SMIC au 1er décembre, c'est le bon moment. Avez-vous 2 minutes ? »
3. Poser les questions de tri (ci-dessous).
4. Si oui à Q1 et à Q2 : « Je vous envoie une fiche gratuite et on prend 15 minutes cette semaine ? »
5. Si refus : « Je note de ne plus vous appeler. Bonne journée. »

**Questions de tri**
1. Vos contrats récurrents ont-ils une clause de révision de prix ? (oui / non / ne sait pas)
2. L'avez-vous appliquée sur tous vos contrats depuis janvier 2026 ?
3. Quel indice : Index Propreté, ICHT, autre, aucun ?
4. Combien de contrats récurrents, et quel montant mensuel total environ ?
5. Êtes-vous adhérent à la FEP ?

**Appel découverte de 15 minutes**
- 0–2 min : objectif de l'appel et rappel « pas de conseil juridique ».
- 2–7 min : contrats, clauses, dernières révisions, prochains anniversaires.
- 7–10 min : calcul en direct sur un contrat avec la table de dérive.
- 10–13 min : offre, prix, garantie, délai de 48 h.
- 13–15 min : envoi du devis et liste des documents à fournir.

**Devis**
> DEVIS n° [AAAA-001] — Date : [JJ/MM/2026] — Valable 15 jours
> Prestataire : [NOM], [ADRESSE], SIRET [X].
> Client : [RAISON SOCIALE], SIREN [X].
> Prestation : « Dossier d'indexation 2027 » — analyse des clauses de prix de 10 contrats maximum, calcul des prix révisés selon l'indice contractuel, projets de courriers de notification, calendrier des dates anniversaires. Livraison sous 48 h ouvrées après réception des clauses.
> Prix : 190,00 € HT [TVA 20 % : 38,00 € — TTC 228,00 €] ou [TVA non applicable, art. 293 B du CGI].
> Facture émise à la livraison. **Paiement à 30 jours date de facture, soit au plus tard le [DATE].** Virement : [IBAN].
> Garantie : si le montant annuel récupérable calculé selon vos clauses et les indices publiés est inférieur à 190 € HT, la facture est annulée ou remboursée.
> Limites : les documents sont des projets. Le client décide de leur envoi et les fait valider si besoin par son conseil. Aucune prestation de conseil juridique.
> Bon pour accord, date et signature : ____________

**Email de livraison**
> Objet : Votre Dossier d'indexation 2027 — [ENTREPRISE]
> Bonjour [Prénom], voici votre dossier :
> 1) la synthèse : [X] € HT par an récupérables ;
> 2) le tableau par contrat ;
> 3) les [N] projets de courriers ;
> 4) le calendrier à importer.
> Prochaine action : relire les courriers et les faire valider si vous le souhaitez, puis envoyer avant le [DATE] pour [CLIENT]. La facture de 190 € HT est jointe, payable au [DATE]. Je reste disponible 15 minutes pour toute question.

### 8. Règle d'arrêt et indicateurs

**Objectifs à 14 jours :** 60 contacts (40 emails + 20 à 30 appels) → 10 conversations → 4 appels découverte → 2 devis → 1 signature.

**Arrêter si :**
- Moins de 3 des 10 premières conversations révèlent une clause non appliquée ou appliquée en retard.
- 0 devis signé après 15 conversations.
- Plus de la moitié des entreprises n'ont aucune clause (le produit devient une simple lettre de renégociation : à repenser).

**Ajuster si :** les prospects répondent « je le fais avec le simulateur ». Proposer alors seulement le pack calendrier et courriers à 90 €.

### 9. Après la première vente
1. Proposer le pack anniversaires annuel (90 € HT) au moment de la livraison.
2. Mettre à jour le calculateur à chaque nouvel Index Propreté (le T3 2026 est attendu fin du T4 2026 au plus tôt).
3. Demander une recommandation et un témoignage chiffré (« X € par an récupérés »).
4. Étendre au Jura, à la Haute-Saône et au Territoire de Belfort, puis au code 81.22Z.
5. Tester les syndics de copropriété et les donneurs d'ordre comme canal (B2B2C), sans démarcher de particuliers.
6. Envisager de vous appuyer sur un outil comme Reevalo pour le suivi, si le volume dépasse 10 clients.

### 10. Risques et limites à retenir
- Pas de clause = pas de révision imposable : seulement une proposition de renégociation, et le client final peut résilier un contrat à durée indéterminée.
- Rappels sur le passé : prescription de 5 ans entre professionnels, mais une jurisprudence non uniforme. Ne jamais les promettre ; les renvoyer à un avocat.
- Valeurs d'indice : toujours citer la source et la date. Certaines valeurs peuvent être révisées.
- L'Index Propreté ne mesure pas directement les changements de cotisations patronales.
- Concurrence du « fait maison » (simulateur gratuit, Reevalo, IA) : votre valeur, c'est le temps gagné et les courriers prêts.
- Données clients : ne demander que les clauses ; supprimer les documents 3 mois après la livraison.

## Caveats
- The Q2 2026 Index Propreté value (116.0) comes from a LinkedIn relay of Monde de la Propreté. Q2 2025 is back-calculated. All 2024 values are unverified.
- The 1 December 2026 SMIC figure (+1.6%) is announced; the decree and exact hourly rate are pending.
- The Doubs employer count is inferred, not counted. Do the official Annuaire des Entreprises count on Day 2.
- Legal sources are mostly secondary (law-firm blogs). Nothing here is legal advice.

## Sources
- Index Propreté (méthodologie, base, calendrier) : https://index-proprete.fr/
- FEP — nouvel index (T2 2023 = 106,6 ; 7 entreprises sur 10) : https://www.federation-proprete.com/index-reviser-prix-contrats-proprete/
- Services Propreté — T3 2023 = 108,6 (14/02/2024) : https://services-proprete.fr/profession/23528/le-bon-demarrage-de-l-index-proprete
- LinkedIn (relais Monde de la Propreté, T1/T2 2026) : https://www.linkedin.com/in/nathalie-pollet-768179335/
- Services Propreté — Chiffres clés 2026 : https://services-proprete.fr/entreprises-marches/33063/chiffres-cles-sectoriels-la-croissance-flechit-dans-la-proprete
- INSEE — indice prix BtoB nettoyage : https://www.insee.fr/fr/statistiques/serie/010766397
- ARC copropriété — hausses 2024 : https://arc-copro.fr/documentation/attention-laugmentation-sensible-des-contrats-de-nettoyage-due-lindice-de-revision
- Reevalo (tarifs, fonctionnalités) : https://reevalo.io/
- Clepsiidre : https://www.clepsiidre.fr/blog/r%C3%A9visions-de-prix-automatis%C3%A9es-la-fonctionnalit%C3%A9-incontournable-des-contrats-longue-dur%C3%A9e
- Memsoft : https://aides.memsoft.fr/aide/gescom/contrat/indices_rev.htm
- Achat Propreté — clause : https://www.achat-proprete.com/clauses-et-articles-types/clause-revision-prix/
- Observatoire des Marchés Propreté : https://www.monde-proprete.com/observatoire-marche-enquete
- Kohen Avocats — Nanterre 28/05/2026 : https://kohenavocats.fr/2026/09/23/clause-revision-prix-indexation-activer-contester-calculer-2026/
- Kohen Avocats — Lyon/Dijon 2026 : https://kohenavocats.fr/2026/10/12/fournisseur-augmente-prix-contrat-contester-hausse-revision-resolution-2026/
- Prescription B2B 5 ans : https://kohenavocats.fr/2026/04/28/prescription-facture-impayee-b2b-delai-5-ans-point-depart-interruption/
- ANFH — rétroactivité : https://www.anfh.fr/sites/default/files/fichiers/compte_rendu_des_echanges_21.02.23_0.pdf
- SMIC +1,6 % au 1er décembre 2026 : https://www.ici.fr/infos/economie-social/le-smic-augmentera-d-1-6-en-decembre-pour-passer-a-1-502-euros-annonce-le-ministre-du-travail-5515726 ; https://www.economiematin.fr/smic-hausse-1-6-pourcent-cout-travail-secteurs ; https://www.compta-online.com/smic-horaire-montant-mensuel-brut-net-ao1021
- CNIL — reconstitution d'adresses (16/10/2026) : https://cnil.fr/fr/reconstitution-adresses-professionnelles-quel-cadre
- CNIL — démarchage téléphonique : https://cnil.fr/fr/webinaire-demarchage-telephonique
- Prospection B2B 2026 : https://hellotrame.io/blog/prospection-b2b-rgpd-cnil
- FEP Grand Est : https://www.fep-grandest.com/presentation-fep-grand-est/
- Comptes NAF 81.21Z : https://fichesociete.fr/code-naf-ape/8121z-nettoyage-courant-des-batiments ; https://entreprises.lagazettefrance.fr/entreprise/recherche/annuaire/doubs-25/81-21Z ; https://www.societe.com/entreprises/doubs-25/nettoyage-courant-des-batiments-8121Z