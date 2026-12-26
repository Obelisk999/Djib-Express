# 02 — Lien entre le cours « MLOps et déploiement des modèles d'IA » et le projet

Chaque notion du cours (slides *Intro to MLOps* de B. Cergol, cours de synthèse, comparatif des 15 logiciels de data mining) est mise en correspondance avec **un fichier concret** du dépôt.

Les séances 1 à 4, le cours « Principes, méthodes et architectures », Lones, PMML, les TD et les TP sont traités dans [07_application_cours.md](07_application_cours.md).

## Partie 1 — Pourquoi le MLOps (slides 4 à 12)

| Notion du cours | Application au projet de détection de fraude | Où dans le dépôt |
|---|---|---|
| *Deployment gap* (slide 4) | L'ancien modèle Kaggle n'a jamais été branché sur l'application. Il l'est désormais via le service de scoring. | `backend/fraud/services.py`, `serving/` |
| Mauvaises pratiques (slide 5) | Corrigées une par une (voir l'audit) | `docs/01_audit_existant.md` |
| CRISP-DM et son « Deployment ????? » (slides 6-7) | Le notebook suit CRISP-DM et le dépôt ajoute ce qui vient après : registre, service, monitoring | `ml/notebooks/` puis `ml/fraudml/registry.py` |
| DevOps : CI/CD (slide 8) | GitHub Actions : lint, tests et build Docker à chaque push | `.github/workflows/ci.yml` |
| Définition du MLOps (slide 9) | Collaboration entre data engineer, data scientist et ops, matérialisée par les rôles du plan de refonte | `docs/03_plan_refonte.md` |
| **CACE**, *Changing Anything Changes Everything* (slide 11) | Changer une règle ou un seuil change les décisions. Chaque décision enregistre donc `rules_version` et `model_version`. | `backend/fraud/models.py` (`RiskAssessment`) |
| Trois pipelines : données, ML, code (slide 12) | `fraudml/data.py` → `fraudml/train.py` → `backend/` | `ml/dvc.yaml` |

## Partie 2 — Les principes (slides 14 à 20)

| Principe | Mise en œuvre |
|---|---|
| **Continuous Integration** | `ci.yml` : `ruff`, tests unitaires `ml/tests`, tests Django, build des images |
| **Continuous Delivery** | Images Docker reproductibles et `docker compose up`. Le modèle est promu `staging → production` seulement s'il passe les *quality gates*. |
| **Continuous Training** | `ct.yml` : ré-entraînement planifié chaque semaine, ou déclenché quand l'agent de veille ajoute un scénario |
| **Continuous Monitoring** | PSI (data drift), taux d'alertes, distribution des scores, latence : page Admin « MLOps » |
| **Continuous Documentation** | Une *model card* (`model_card.md`) est générée automatiquement à chaque entraînement |
| **Version everything** | Code (git), données (hash SHA-256 dans `manifest.json`), modèles (registre), règles (`rules/fraud_rules.yaml` versionné, et version stockée en base) |
| **Reproductibilité / traçabilité** | `params.yaml` et `random_state` fixés. Chaque modèle enregistre son hash de données, son commit git et ses hyperparamètres. |
| **Automate** | `make train`, `make report` et l'agent automatisent ce qui était fait à la main |
| **« If it isn't tested, it is broken »** | Tests de données, de règles, de modèle (slices, robustesse) et de l'application |
| **Réutilisabilité / modularité** | Le paquet `fraudml` est utilisé à la fois par Django, FastAPI, l'agent et les notebooks |
| **Collaboration** | README, docs, todo par rôle, *model cards* |

## Partie 3 — Les outils (slides 22 à 26)

| Catégorie d'outil (slide 24) | Choix du projet | Justification (*Technology Radar*, slide 26) |
|---|---|---|
| Dépôt de code | Git (+ GitHub) | *Adopt* |
| CI/CD | GitHub Actions | *Adopt* |
| Monitoring | Module `fraudml/monitoring.py` (PSI) et tableau de bord Django | Léger. Evidently serait *Trial*. |
| Analyse de données | Python, pandas, Jupyter | *Adopt* |
| Entraînement | scikit-learn (imposé par le sujet), XGBoost pour le plafond supervisé | *Adopt* |
| Déploiement / serving | Django (*model-in-service*) et FastAPI (*model-as-a-service*) | Les deux stratégies de la slide 30 |
| Versionnement des données | Hash et manifeste, avec un `dvc.yaml` compatible DVC | DVC : *Trial* |
| Feature store | `fraudml/features.py` : une seule définition des features, partagée entre l'entraînement et la production | Évite le *training/serving skew* |
| Metadata store | `ml/registry/registry.json` | Équivalent minimal de MLflow Tracking |
| Model registry | `ml/registry/<model>/<version>/` avec les stages | Équivalent minimal de MLflow Registry |
| Orchestration | `dvc.yaml` et GitHub Actions (cron) | Airflow serait surdimensionné ici (*Hold*) |

### Lien avec le comparatif des 15 logiciels de data mining
Le cours conclut qu'*« une stack courante combine plusieurs outils : collecte → préparation/modélisation → déploiement »*. C'est l'architecture retenue :

| Maillon | Outil du comparatif | Équivalent dans le projet |
|---|---|---|
| **Collecte** | Thunderbit (extraction web assistée par IA) | **L'agent de veille** collecte les pages web et flux RSS sur la fraude, puis les structure par IA |
| **Préparation / workflows** | KNIME, Alteryx, Orange | `fraudml/data.py` et `features.py` (workflow codé, versionné et testé) |
| **Modélisation / AutoML** | Weka, H2O.ai, Orange | scikit-learn. Les modèles comparés dans Weka et Orange (fournis en TP) servent de *baseline* pédagogique. |
| **Déploiement / gouvernance** | Azure ML, Dataiku, SPSS Modeler | Registre, *quality gates*, Docker, monitoring, revue humaine |
| **Traitement en flux** | Google Cloud Dataflow (batch + streaming) | Scoring *temps réel* à chaque transaction (flux) et ré-entraînement batch (CT) |

> Le TP Weka et Orange (fichiers `Iris.csv`, `.arff`) montre la limite soulignée par le cours : *« Weka n'est pas conçu pour le MLOps »*. Ces outils servent à prototyper. La production demande du code versionné, des tests et un service.

## Partie 4 — Les workflows (slides 28 à 32)

| Workflow | Implémentation |
|---|---|
| **Gestion des données** (slide 28) : ingestion → *central data store* → tests (Great Expectations) → feature store | `data.py` (ingestion CSV → Parquet), `validation.py` (≈ 15 *expectations*), `features.py` |
| **Développement du modèle** (slide 29) : split, entraînement, réglage des hyperparamètres, metadata store, tests de performance, comportement, robustesse et *slices & edges* | `train.py`, `evaluate.py`, `ml/tests/test_model_quality.py` |
| **Compression et empaquetage** (slide 29) : fichier sérialisé ONNX, image Docker | `export_onnx.py` et `infra/docker/*.Dockerfile` |
| **Choix de stratégie de déploiement** (slide 30) | Le score de fraude pendant un paiement doit être faible en latence et toujours disponible. **Model-in-service** par défaut, **model-as-a-service** (FastAPI) pour la scalabilité. Le cours cite justement *« Score de fraude pendant un paiement → model-as-service »*. |
| **Mise en production** (slide 31) : staging, **canary**, **shadow**, A/B | Le *challenger* tourne en **shadow** : il score chaque transaction sans décider, et les deux scores sont journalisés pour comparaison avant promotion |
| **Monitoring et boucles de retour** (slide 32) : *data drift*, *model drift*, alertes, **rollback**, ré-entraînement | `monitoring.py` (PSI par feature), décisions des administrateurs réinjectées comme labels, `python -m fraudml.registry rollback` |

### Piège d'examen appliqué
- **Data drift** : la distribution des montants change, par exemple à la Tabaski. Le PSI de `amount` dépasse alors 0,2.
- **Model drift** : la précision des alertes confirmées par les administrateurs baisse.
Le premier précède souvent le second. Les deux sont suivis sur la page *MLOps* de l'admin.

## Partie 5 — IA à haut risque (slide 34)
La détection de fraude touche à l'**accès aux services essentiels** (bloquer un portefeuille revient à priver quelqu'un de son argent). Le projet en tire quatre conséquences :
1. **Pas de blocage automatique définitif.** La décision `HOLD` met la *transaction* en attente, et seul un humain peut bloquer un *compte*.
2. **Explicabilité** : chaque alerte affiche les règles déclenchées et la contribution du ML.
3. **Équité** : test de *slices* (heure, montant, ancienneté du compte) pour vérifier qu'aucun segment n'est sur-alerté.
4. **Traçabilité** : chaque décision enregistre les versions de règles et de modèle.

## Partie 6 — Révision Data Mining appliquée au projet
| Étape (fiche de révision) | Projet |
|---|---|
| 1. Collecte | Kaggle, données synthétiques Djib et veille web par l'agent |
| 2. Prétraitement | Doublons, typage, normalisation robuste |
| 3. Exploration | Notebook 01 |
| 4. Modélisation | **Détection d'anomalies** (non supervisée) et classification (benchmark) |
| 5. Évaluation | PR-AUC, rappel au budget d'alertes, coût métier |
| 6. Déploiement | Django, FastAPI, Flutter, Docker |

Les techniques du cours mobilisées sont la **détection d'anomalies** (cœur du sujet), le **clustering** et la densité (LOF), la **classification** (XGBoost de référence) et des **règles** (moteur de règles métier).
