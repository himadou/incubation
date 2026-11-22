# Liens de paiement Stripe — Phase A

Rédigé le 22/11/2026 (dossier v4.2, §3.8 prix, §6 J3–5 « lien de paiement »). Un lien par montant ; le devis (`devis-fichier`) dit lequel envoyer. Les liens ne fixent pas la zone : la **référence de commande** saisie au paiement relie le paiement au devis et à la réponse Tally (`docs/formulaire-commande-tally.md`).

Création : à la main dans le tableau de bord Stripe (Liens de paiement → Nouveau), ou avec `scripts/stripe-liens.sh` (mode test par défaut, voir en fin de document).

## Les 9 liens

Prix HT ; avec la franchise de TVA (art. 293 B du CGI), HT = TTC et aucune taxe n'est collectée. Net = après frais Stripe au taux prudent du dossier (2,8 % + 0,25 €, cartes d'entreprise ou premium).

| Clé | Produit (nom affiché) | Prix | Type | Net après frais | Quand l'envoyer |
|---|---|---|---|---|---|
| `fichier-petit` | Fichier des cabinets dentaires – palier petit (moins de 300 sites) | 39 € | Paiement unique | 37,66 € | Devis palier petit |
| `fichier-moyen` | Fichier des cabinets dentaires – palier moyen (300 à 800 sites) | 59 € | Paiement unique | 57,10 € | Devis palier moyen |
| `fichier-grand` | Fichier des cabinets dentaires – palier grand (plus de 800 sites) | 79 € | Paiement unique | 76,54 € | Devis palier grand ; toute commande de plusieurs départements en est au plus là (§3.8) |
| `rayon-petit` | Fichier des cabinets dentaires – rayon, palier petit | 59 € | Paiement unique | 57,10 € | Devis rayon, < 300 sites |
| `rayon-moyen` | Fichier des cabinets dentaires – rayon, palier moyen | 74 € | Paiement unique | 71,68 € | Devis rayon, 300 à 800 sites |
| `rayon-grand` | Fichier des cabinets dentaires – rayon, palier grand | 89 € | Paiement unique | 86,26 € | Devis rayon, > 800 sites |
| `abonnement` | Abonnement ou alerte mensuelle – une zone | 19 €/mois | Abonnement mensuel | 18,22 €/mois | Option « abonnement » ou « alerte mensuelle » |
| `alerte-rapide` | Alerte quotidienne ou hebdomadaire – une zone | 29 €/mois | Abonnement mensuel | 27,94 €/mois | Option « alerte rapide » |
| `licence` | — | sur devis | — | — | Pas de lien : facture ou lien créé au cas par cas (100–200 €/mois, hypothèse) |

Le prix du rayon (59 / 74 / 89 €) suit `vente.prix_fichier` : le dossier donne une fourchette de 59 à 89 € (hypothèse) ; 74 € est le milieu retenu pour le palier moyen.

Un fichier + un abonnement = deux liens (le fichier en paiement unique, puis l'abonnement), ou un seul lien créé à la main avec les deux lignes si le client préfère un seul paiement.

## Réglages communs à chaque lien

| Réglage | Valeur |
|---|---|
| Quantité | Fixe (1), non modifiable |
| Devise | EUR |
| Champ personnalisé | « Référence de commande (voir votre devis) », texte, **obligatoire** : le numéro de devis (ex. D2026-001) |
| Adresse de facturation | Obligatoire |
| Nom de l'entreprise | Obligatoire (option « Collecter le nom de l'entreprise » si proposée ; sinon dans le champ adresse) |
| Codes promotionnels | Autorisés (pour l'offre d'ouverture, ci-dessous) |
| Taxes | Aucune (franchise de TVA) ; ne pas activer Stripe Tax |
| Après paiement | Message de confirmation : « Merci. Votre fichier vous est envoyé sous 1 jour ouvré à l'adresse de ce paiement. Référence : celle de votre devis. » |
| Reçu | Reçu Stripe envoyé au client |
| Facture | Voir « Facture » ci-dessous |
| Méthodes de paiement | Carte ; virement SEPA possible pour les abonnements, à décider |

## Facture

Le reçu Stripe **n'est pas** une facture conforme. Une facture doit porter, entre autres, votre SIRET, un numéro unique et continu, la date, la désignation, le prix HT et la mention « TVA non applicable, art. 293 B du CGI ». Deux options :

1. activer la création de facture sur les liens à paiement unique, après avoir rempli dans Stripe vos informations légales et le texte de pied de facture (option et frais éventuels **à vérifier** dans votre compte) ;
2. ou émettre vous-même la facture après paiement (tableur ou outil de facturation).

L'obligation de facturation électronique (§3.7 C5) s'applique aussi : vérifier l'outil retenu avant la première vente.

## Offre d'ouverture (§3.13)

Le dossier prévoit le premier fichier « à prix réduit pour les 10 premiers clients », en échange d'un retour à 60 jours sur le taux de numéros faux. **Montant de la réduction non fixé** dans le dossier. Dans Stripe : un coupon (pourcentage ou montant) et un code promotionnel limité à 10 utilisations, sur les produits `fichier-*` et `rayon-*` seulement. Le script ne le crée pas tant que le montant n'est pas décidé.

## Script de création (`scripts/stripe-liens.sh`)

```bash
export STRIPE_SECRET_KEY=sk_test_…      # clé de TEST d'abord
scripts/stripe-liens.sh                  # crée 8 produits, 8 prix, 8 liens
scripts/stripe-liens.sh --live           # en production, seulement avec une clé sk_live_ et après relecture
```

- Refuse une clé `sk_live_` sans `--live`, et une clé de test avec `--live`.
- Écrit les liens dans `data/stripe-liens-<test|live>.tsv` (clé, montant, URL) ; `data/` n'est pas versionné.
- N'est **pas idempotent** : le relancer crée de nouveaux produits et liens. Désactiver les anciens liens dans le tableau de bord si besoin.
- La clé n'est jamais écrite sur disque ; la mettre dans `.env` (non versionné) est possible, pas dans le dépôt.

Test : payer un lien de test avec la carte 4242 4242 4242 4242, vérifier le champ « Référence de commande » dans le paiement, le reçu et la facture.

## Après paiement (Phase A, à la main)

1. Retrouver le paiement dans Stripe, lire la référence de commande.
2. `uv run prospection fichier --depts … --commande <ID Tally>` (ou `--rayon`, `--periode`), puis `uv run prospection contenus` pour un premier achat.
3. Envoyer le fichier et les contenus au courriel du formulaire.
4. Abonnement ou alerte : noter la date du dernier envoi ; relancer au rythme choisi (voir le formulaire, « De la réponse à la commande »).
