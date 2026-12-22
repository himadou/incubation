# Plan D18 — Cabinets individuels livrés avec leurs données élémentaires (22/12/2026, dossier v5.6)

## Décision

**D18 (auteur, 22/12/2026)** : les cabinets individuels et les cabinets de groupe sans société retrouvée sont livrés
un par un, avec leurs **données élémentaires** : nom d'exercice des praticiens, profession, dénomination, adresse et
téléphone fixe du cabinet, tels que publiés (RPPS, Ameli). Elle remplace, pour ces cabinets, la règle de la v5.3
(« indices par commune seulement, aucun nom de praticien »).

Restent interdits : numéro RPPS, e-mails, numéros mobiles, spécialités individuelles, parcours d'une personne
(ancien cabinet hors veille clients, dernière présence, statut détaché), textes libres du registre, avis, profils,
recoupements avec le web. Le nom n'est jamais donné pour un centre de santé (salariés ; le centre est le contact).

**Fondement (recherche du 22/12/2026, non validée juridiquement, risque accepté)** : CNIL, recommandations aux
réutilisateurs de données publiées sur Internet (juin 2024).
- Fiche « annuaires de professionnels », qui cite l'Annuaire Santé et le RPPS : un annuaire limité aux données
  élémentaires publiées en données ouvertes « peut se fonder sur la base légale de l'intérêt légitime », sans
  consentement, même avec une finalité commerciale. Le risque y est jugé « très limité ».
- Fiche « fichiers destinés à la prospection » : la prospection par courrier et par appel humain, et la prospection
  d'entreprise à entreprise, reposent sur l'intérêt légitime, transmission comprise. Exemple d'un démarchage attendu
  par les praticiens : « prospection par une entreprise pharmaceutique des médecins référencés dans l'Annuaire
  Santé ».
- Information : sans e-mail, art. 14.5.b avec une information publique complète, plus une déclaration sur le portail
  des données ouvertes.
- Limites tirées des sanctions : opposition à respecter quelle que soit la source (Juricom, 2014) ; information
  individuelle si l'annuaire est enrichi de façon intrusive (Conseil d'État, 12/03/2014, n° 353193) ; ne jamais
  prendre ce que la personne a masqué (KASPR, 2024). Voir `projet.md`, section 0, « Ce qui change par rapport à la
  v5.5 ».

**Risque résiduel principal** : les événements (installé, déménagé, nouveau titulaire) sont déduits en comparant les
extractions successives. La CNIL pourrait y voir un « enrichissement » qui imposerait une information individuelle.
Non tranché.

## Condition d'activation

`obligations.individuels_livres()` est vrai quand `data/vendeur.toml` `[bon_usage] url` est renseignée (page publiée)
**ou** quand `[bon_usage] cabinets_individuels = true`. **Décision de l'auteur du 22/12/2026, au soir** : tout reste en
local et sert de production locale « sans restriction » ; D18 est donc **activé dès maintenant** par
`cabinets_individuels = true`, sans attendre la page. Le contact d'opposition des livrables est alors le courriel du
vendeur (`obligations.contact`). La page et la déclaration data.gouv.fr restent produites par l'outil et à publier par
l'auteur : c'est l'information prévue par l'art. 14.5.b, qui manque tant qu'elles ne sont pas en ligne (risque
accepté, non validé juridiquement). Les tests gardent les règles v5.3 par défaut (`tests/conftest.py`).

## Lots

| Lot | Contenu | État |
|---|---|---|
| D18.1 | Décision dans ce plan, `plan-conformite-rgpd-v5.md` et `projet.md` (v5.6) | Fait le 22/12/2026 |
| D18.2 | `information.py` + `templates/page-information.html.j2` : page « Réglementation et bon usage des données » (un seul fichier HTML), déclaration data.gouv.fr, Lisez-moi ; CLI `page-information` ; sortie `page_information` dans `conformite.SORTIES` | Fait ; **publication par l'auteur à faire** |
| D18.3 | Signaux : `signaux.natures()` → `TOUT_LIVRABLE` ; champ `praticiens` (noms d'exercice, `infos_structures` / `noms_exercice`) pour les secteurs `SECTEURS_NOMMES` (individuels, groupes, sociétés) ; colonne « Praticiens du cabinet » (Terrain et Complet), guide et Lisez-moi adaptés | Fait |
| D18.4 | Fichier de zone (« vision totale ») : toutes les structures ; colonne `praticiens` (`conformite.AUTORISEES_D18`, `fichier.colonnes_client()`), vidée pour un centre de santé et sans page | Fait |
| D18.5 | Textes : offre (`d18`), Lisez-moi des signaux, guide du dossier de présentation | Fait |
| D18.6 | Dossier de démonstration : `7-fichier-de-zone.xlsx` (toutes les structures, sans réseau, `demo.fichier_de_zone`) et `8-tournees.xlsx`, inscrits au journal sous le nom du prospect ; total de la zone sur l'offre | Fait le 22/12/2026 (Cagnes-sur-Mer 40 km : 973 structures, 14 signaux, 7 alertes) |
| D18.7 | Audit du fichier clients (`sous_traitance.auditer`) : feuilles « Part par commune » (cabinets du registre, clients retrouvés, part en %) et « Cabinets non clients » (nom d'exercice, adresse, téléphone fixe ; aucun nom pour un centre, jamais de mobile) dans les codes postaux des clients (`sous_traitance.penetration`) | Fait le 22/12/2026 |
| D18.8 | Pro : `tournees.py` (CLI `tournees`) : cabinets de la zone (ceux qui ont un événement, ou tous) regroupés par commune, communes de proche en proche, tournées de N visites (8 par défaut, hypothèse), dans une commune par rue ; distance estimée entre centres de communes ; colonnes de suivi ; sortie `tournees`, export `tournees` au journal | Fait le 22/12/2026 (Dijon 15 km, tous : 147 visites en 16 tournées de 10) |
| D18.9 | Mesures après publication : oppositions reçues, plaintes, volume livré | Après la page |

## Ce que l'information change dans le produit (mesures du 22/12/2026)

1. **Vision totale de la zone** : le fichier de zone passe d'environ la moitié des cabinets à tous. Paris 20 km :
   4 156 structures, 3 411 sites, 79,7 % avec téléphone ; Cagnes-sur-Mer 40 km : 983 structures, 764 sites, 74,5 % ;
   Dijon 40 km : 200 structures, 150 sites, 66,0 % (portrait, téléphone livré en sites distincts).
2. **Signaux** : France, du 20/11 au 19/12/2026, 52 → **120** signaux encore valables (dont 47 avec téléphone).
   Par zone au 22/12/2026 : Paris 20 km 20 → 26 ; Marseille 30 km 5 → 8 ; Cagnes-sur-Mer 40 km 3 → 14 ;
   Toulouse 40 km 3 → 5 ; Lyon 30 km 2 → 2 ; Bordeaux 40 km 2 → 3 ; Dijon 40 km 1 → 2. Le gain est réel, mais les
   signaux restent limités par un historique d'un mois.
3. **Veille clients** : un client qui s'installe ailleurs, ou un successeur, peut être retrouvé et nommé dans la
   zone. La part du labo par commune (clients / cabinets) devient calculable (D18.7).
4. **Prospection** : le commercial sait qui appeler (« Dr X ») au lieu de « demander le titulaire » ; les fiches de
   visite et les tournées couvrent toute la zone (D18.8).
5. **Ce qui ne change pas** : rapport de zone, portrait, newsletter et alertes concurrents restent en chiffres ou sur
   des sociétés ; pas de mobiles, pas d'e-mails ; journal des livraisons et opposition propagée.

## Ce qui reste à faire

Publier la page (`prospection page-information`) et déclarer la réutilisation sur data.gouv.fr, puis renseigner
`[bon_usage] url` : l'opposition renverra alors à la page au lieu du courriel. Mesurer les oppositions reçues (D18.9).
