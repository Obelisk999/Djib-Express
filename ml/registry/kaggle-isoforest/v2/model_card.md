# Model card — `kaggle-isoforest` v2

*Générée automatiquement le 2026-12-21T09:20:53+00:00 (Continuous Documentation).*

| Champ | Valeur |
|---|---|
| Stage | **staging** |
| Type | Isolation Forest non supervisé (dataset Kaggle Credit Card Fraud) |
| Version des données | `4980ddff9b69` |
| Commit git | `5a3af77437` |
| Version des règles | `` |
| Empreinte paramètres | `0d5d37370b59` |

## Métriques principales

| Métrique | Valeur |
|---|---|
| roc_auc | 0.9598 |
| pr_auc | 0.2789 |
| pr_auc_val | 0.1912 |
| pr_auc_seed_mean | 0.2636 |
| pr_auc_seed_std | 0.0189 |
| precision_at_budget | 0.2535 |
| recall_at_budget | 0.3830 |
| mcc_at_budget | 0.3102 |
| robust_spearman | 0.9993 |

## Usage prévu
Benchmark académique et endpoint /lab du service de scoring (format V1..V28).

## Limites connues
Variables PCA anonymisées : non transposable aux transactions mobile money.

## Considérations éthiques
Système classé « à haut risque » (accès aux services essentiels) : aucune décision de blocage de compte sans revue humaine ; chaque décision est journalisée avec les versions de modèle et de règles.