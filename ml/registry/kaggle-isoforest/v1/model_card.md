# Model card — `kaggle-isoforest` v1

*Générée automatiquement le 2026-12-20T18:38:46+00:00 (Continuous Documentation).*

| Champ | Valeur |
|---|---|
| Stage | **production** |
| Type | Isolation Forest non supervisé (dataset Kaggle Credit Card Fraud) |
| Version des données | `4980ddff9b69` |
| Commit git | `no-commit` |
| Version des règles | `` |
| Empreinte paramètres | `0d5d37370b59` |

## Métriques principales

| Métrique | Valeur |
|---|---|
| roc_auc | 0.9598 |
| pr_auc | 0.2789 |
| precision_at_budget | 0.2535 |
| recall_at_budget | 0.3830 |
| robust_spearman | 0.9993 |

## Usage prévu
Benchmark académique et endpoint /lab du service de scoring (format V1..V28).

## Limites connues
Variables PCA anonymisées : non transposable aux transactions mobile money.

## Considérations éthiques
Système classé « à haut risque » (accès aux services essentiels) : aucune décision de blocage de compte sans revue humaine ; chaque décision est journalisée avec les versions de modèle et de règles.