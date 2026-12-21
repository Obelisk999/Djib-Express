# Runbook : baisse de performance du modèle de fraude

*Application du TD01 (incident « le F1 passe de 0,95 à 0,81 ») au cas Djib Express.*

Ce document dit quoi faire quand les alertes deviennent moins fiables : la précision des alertes chute, le taux
d'alerte explose ou des fraudes confirmées passent sans alerte. On l'applique dans l'ordre et on note chaque
étape dans le ticket d'incident.

## 1. Constater : quels indicateurs, à quel niveau

La page **Console admin → Monitoring** regroupe le tableau « Diagnostic d'incident »
(`backend/fraud/monitoring.py::incident_checks`). Chaque ligne couvre l'un des quatre niveaux de
surveillance du cours.

| Niveau | Indicateur | Où | Seuil |
|---|---|---|---|
| Service | Latence p95 du scoring | `RiskAssessment.latency_ms` | < 150 ms normal, > 500 ms alerte |
| Données | Intégrité des entrées (features manquantes ou non numériques) | features stockées avec chaque décision | < 1 % |
| Données | Dérive de P(X) : PSI de chaque feature contre la référence d'entraînement | `data_drift()`, `reference_features.parquet` du registre | 0,10 à surveiller, 0,25 dérive |
| Modèle | Dérive des prédictions : PSI de la distribution des scores contre la semaine précédente | `incident_checks()` | mêmes seuils |
| Modèle | Précision des alertes sur les étiquettes fraîches des analystes | alertes closes « fraude confirmée » ou « faux positif » | ≥ 30 % |
| Métier | Taux d'alerte (charge des analystes) contre la période précédente | répartition des décisions | ×0,67 à ×1,5 normal |

**Dérive de données ou dérive de concept ?**
- Si les PSI des features montent et que la précision tient, la distribution de P(X) a bougé, par exemple un
  nouveau public ou une campagne marketing. On investigue ; on ne ré-entraîne pas forcément.
- Si les PSI sont stables mais que la précision chute, c'est P(Y|X) qui a changé : les fraudeurs ont changé de
  méthode. C'est une dérive de concept, et elle exige de nouvelles étiquettes.

## 2. Action immédiate (limiter les dégâts)

1. **Rollback** vers le champion précédent :
   - Console admin → Registre des modèles → « Rollback vers la version précédente », avec le motif de l'incident ;
   - ou en ligne de commande : `python -m fraudml.registry rollback djib-behavior --approver "…" --note "incident …"`.
2. Le rollback déplace aussi l'alias MLflow `champion`. Le service recharge le modèle sans redémarrer
   (`POST /admin/reload`).
3. Les **règles explicites restent actives** : le moteur hybride garde son plancher de détection, même si le ML
   est en cause.
4. Si une règle publiée récemment est en cause, on désactive cette règle (Console → Règles) au lieu de toucher
   au modèle.

## 3. Action corrective

1. Récupérer les étiquettes des analystes depuis l'incident (alertes closes).
2. Ré-entraîner : `make train`, ou le workflow `ct.yml`. Le pipeline rejoue automatiquement :
   - le **contrat de données** (bloquant) ;
   - les **métriques sur test temporel** ;
   - la **porte de qualité** (seuils, ligne de base, non-régression Δ ≥ −0,02) ;
   - le **manifeste de run** et le **run MLflow**.
3. La nouvelle version devient **candidate**, servie en *shadow* : elle note chaque opération sans rien décider.
   On observe l'accord champion/challenger sur la page Registre.

## 4. Conditions de remise en production

Toutes ces conditions sont obligatoires :

- la porte de qualité est passée (`quality_gate.passed = true` dans `ml/reports/metrics_djib.json`) ;
- le rappel hybride au budget atteint au moins 0,60 et le taux de gel des clients légitimes reste sous 1 % ;
- le shadow tourne depuis au moins 7 jours sans écart anormal avec le champion ;
- la promotion est **approuvée et justifiée** (bouton « Promouvoir » avec justification, ou
  `python -m fraudml.registry promote … --approver … --note …`). L'approbateur et la note sont enregistrés
  dans l'historique de la version.

## 5. Preuves à conserver

| Preuve | Emplacement |
|---|---|
| Manifeste du run qui a produit chaque version : commit, SHA-256 des données, graine, environnement | `ml/reports/runs/<run_id>.json` |
| Rapport de la porte de qualité (valeur, seuil et verdict de chaque condition) | `metrics_*.json` → `quality_gate`, artefact MLflow `quality_gate.json` |
| Historique des étapes : qui a promu ou fait le rollback, quand et pourquoi | `ml/registry/registry.json` → `history` |
| Run, modèle signé et alias | MLflow : `python -m mlflow ui --backend-store-uri sqlite:///ml/mlflow.db` |
| Version du modèle et des règles derrière chaque décision | table `RiskAssessment` (journal d'audit) |
| Rapport de dérive au moment de l'incident | capture de la page Monitoring |

## 6. Après l'incident

- Rédiger une revue sans recherche de coupable : chronologie, cause, détection, temps de restauration.
- Mettre à jour les indicateurs de livraison, que la page Registre recalcule seule : taux d'échec des
  changements et temps de restauration.
- Si un signal manquait pour détecter l'incident plus tôt, l'ajouter à `incident_checks`.
