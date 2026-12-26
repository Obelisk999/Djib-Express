# Model card — `djib-behavior` v3

*Générée automatiquement le 2026-12-21T09:18:12+00:00 (Continuous Documentation).*

| Champ | Valeur |
|---|---|
| Stage | **staging** |
| Type | Isolation Forest comportemental Djib Express (26 features) + calibration percentile |
| Version des données | `dbca51248219` |
| Commit git | `38cac2d201` |
| Version des règles | `2026.12.20-1` |
| Empreinte paramètres | `8d01be580af4` |

## Métriques principales

| Métrique | Valeur |
|---|---|
| hybrid_recall_review | 0.8584 |
| hybrid_precision | 0.4054 |
| hybrid_pr_auc | 0.8242 |
| hybrid_mcc | 0.5821 |
| hybrid_balanced_accuracy | 0.9201 |
| hybrid_pr_auc_seed_std | 0.0031 |
| rules_recall | 0.8072 |
| rules_pr_auc | 0.7562 |
| ml_pr_auc | 0.7236 |
| normal_hold_rate | 0.0040 |
| alert_rate | 0.0302 |

## Usage prévu
Score ML temps réel des transferts/retraits, fusionné avec le moteur de règles.

## Limites connues
Entraîné sur données synthétiques : à ré-entraîner sur les transactions réelles étiquetées par les analystes dès qu'elles sont disponibles.

## Considérations éthiques
Système classé « à haut risque » (accès aux services essentiels) : aucune décision de blocage de compte sans revue humaine ; chaque décision est journalisée avec les versions de modèle et de règles.