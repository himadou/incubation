# Phase 1 — Résultats du test des données

Généré le 19/11/2026 par `uv run prospection phase1`. Extraction RPPS du 2026-11-19 (**une seule extraction : pas encore de comparaison**).
BODACC archivé du 2024-11-02 au 2026-11-19. Fichiers détaillés : `data/out/phase1/2026-11-19/`.

## Stock qualifié (sites avec au moins un décideur libéral, plus les centres de santé)

| Dépt | Sites libéraux | Décideurs | Collaborateurs | Centres de santé | Cabinets individuels | Sites ODF |
|---|---|---|---|---|---|---|
| 21 | 211 | 251 | 55 | 5 | 56 | 7 |
| 23 | 29 | 30 | 3 | 1 | 22 | 0 |
| 69 | 873 | 1245 | 175 | 51 | 165 | 77 |

Décideur : libéral, activité standard de soin, titulaire de cabinet ou associé (remplaçants exclus).

## Flux mensuel estimé (24 derniers mois complets)

| Dépt | BODACC : créations, immatriculations, cessions / mois | BODACC : radiations / mois | Estimation taux national (**hypothèse**) / mois |
|---|---|---|---|
| 21 | 0.46 | 0.25 | 1.08 |
| 23 | 0.04 | 0.0 | 0.13 |
| 69 | 2.0 | 0.54 | 5.34 |

- **BODACC** ne voit que les sociétés (SEL, SPFPL, SCM) : c'est un **minimum**. Les praticiens en nom propre n'y figurent pas.
- **Estimation taux national** : décideurs × 2567 primo-inscriptions / 49913 praticiens / 12. **Hypothèse** : les primo-inscrits commencent souvent comme collaborateurs ou remplaçants, ce taux surestime donc les nouveaux décideurs.
- Classement des annonces BODACC (cabinet / labo / autre) par mots-clés : **hypothèse** à vérifier sur échantillon.

## Nouveaux sites (comparaison d'extractions)

Pas encore mesuré : une seule extraction archivée. Relancer après la prochaine extraction hebdomadaire.

## Règle d'arrêt J1–2 (§6)

STOP si < 1 décideur indépendant actionnable par mois hors métropoles, ou si le fichier Sirene couvre déjà ≥ 90 % de la liste qualifiée.

- **Volume** : provisoire tant que la comparaison d'extractions n'est pas faite (voir tableaux ci-dessus).
- **Couverture Sirene** : non mesurée. Nécessite l'achat d'un fichier easyfichiers « Période de Création » (79 €) sur un des départements.

Décision : **à compléter**.
