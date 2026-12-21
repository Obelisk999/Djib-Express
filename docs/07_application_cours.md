# Application du cours au projet Djib Express

*Binôme : Kenedid Yacin Boulaleh & Abdoulrazak Houssein Mahamoud · Encadrement : Pr. Mephu*

Ce document reprend chaque partie du cours (séances 1 à 4, « Principes, méthodes et architectures »,
Lones « Éviter les pièges du ML », PMML, TD01 à TD04, TP01 à TP04). Pour chaque point, il indique où le
projet l'applique : fichier, commande et chiffre obtenu. Les chiffres proviennent du dernier
entraînement, dont le manifeste est dans `ml/reports/runs/`.

---

## 1. Séance 1 : fondements du MLOps

### 1.1 Problème défini de façon testable

| Élément | Djib Express |
|---|---|
| Objectif métier | Empêcher le vol d'argent sur les portefeuilles mobile money sans bloquer les clients honnêtes |
| Tâche ML | Score d'anomalie non supervisé (Isolation Forest) fusionné avec un moteur de 21 règles explicables |
| Critère ML | PR-AUC hybride sur un test temporel ≥ celle des règles seules ; rappel au budget ≥ 0,60 |
| Critère métier | Moins de 1 % de clients légitimes gelés (`max_normal_hold_rate`) |
| Critère de service | Latence p95 du scoring < 150 ms (Monitoring) |
| Contraintes | IA « à haut risque » : aucun blocage de compte sans humain, explication de chaque alerte, traçabilité |

Tous les seuils sont fixés **avant** l'entraînement, dans `ml/params.yaml` (`quality_gates`).

### 1.2 Cycle de vie et architecture

`cadrage → données → entraînement → validation → déploiement → exploitation`, implémenté ainsi :

- **données** : `fraudml/data.py`, `synthetic.py` et `validation.py`, avec un contrat bloquant ;
- **entraînement et validation** : `fraudml/train.py`, `evaluate.py` et `gates.py` ;
- **registre**, entre le pipeline et le service : `fraudml/registry.py` et le Model Registry MLflow ;
- **déploiement** : Django en appel interne et FastAPI (`serving/app.py`) en model-as-a-service ;
- **exploitation** : `backend/fraud/monitoring.py` et la page Monitoring.

Le mode d'inférence est **en ligne** : chaque transfert est noté avant d'être débité. L'évaluation hors ligne
est en **lot** (`score_frame`).

### 1.3 Surveillance à quatre niveaux

Ces quatre niveaux correspondent aux lignes du tableau « Diagnostic d'incident » de la page Monitoring.

| Niveau | Indicateur dans le projet |
|---|---|
| Service | latence p50/p95, volume |
| Données | PSI de chaque feature contre `reference_features.parquet` du champion ; intégrité des entrées |
| Modèle | PSI de la distribution des scores ; précision des alertes sur les étiquettes des analystes |
| Métier | taux d'alerte (charge des analystes) ; taux de gel des clients légitimes |

### 1.4 CI / CD / CT / CM et niveau de maturité

| Pratique | Où |
|---|---|
| CI | `.github/workflows/ci.yml` : ruff, tests ML / site / service / agent, contrôle des métriques du modèle en production, build Docker |
| CT | `.github/workflows/ct.yml` : ré-entraînement planifié ou déclenché, qui produit une version candidate |
| CD | images Docker et `docker-compose.yml` (non construites sur le poste de développement) |
| CM | page Monitoring, diagnostic d'incident, `docs/08_runbook_incident.md` |

**Niveau de maturité visé : 1** (pipeline ML automatisé). L'entraînement, la validation, la porte de qualité, le
registre et le suivi sont automatiques et rejouables (`dvc repro`). La mise en production reste une
**décision humaine approuvée**, ce qui est voulu pour un système à haut risque. Le niveau 2 demanderait que
la CI construise et déploie le pipeline lui-même.

---

## 2. Séance 2 : données et reproductibilité

| Exigence du cours | Application | Preuve |
|---|---|---|
| Qualité : complétude, validité, cohérence | `validate_kaggle` (12 attentes), `validate_djib` (8 attentes) | `data/processed/manifest.json`, `metrics_djib.json → data_contract` |
| **Contrat de données qui bloque le pipeline** | `build_kaggle_dataset` et `load_djib_features` lèvent une erreur si une attente critique échoue | tests `test_validation_catches_corruption`, `test_validation_catches_wrong_file` |
| Partitions adaptées | Kaggle : stratifiée 70/20/10 ; Djib : **temporelle** 70/30, car on prédit le futur | `split` dans les manifestes |
| Pas de fuite | `RobustScaler` ajusté sur le train seul ; features calculées sans regarder le futur | test `test_future_events_are_ignored` ; parité hors ligne / en ligne `test_offline_equals_online` |
| Empreinte SHA-256 des données | CSV brut, Parquet traité, jeu synthétique | `manifest_*.json → data.sha256` |
| **Git + DVC** | `dvc init`, remote local `../djib-dvc-remote`, `dvc add data/raw/creditcard.csv`, pipeline `ml/dvc.yaml` figé dans `ml/dvc.lock` | `dvc status`, puis `dvc checkout` qui a restauré le Parquet avec un SHA-256 identique |
| Capture de l'environnement | `ml/requirements.lock.txt` (versions exactes) ; versions relevées à chaque run | `manifest → environment` |
| **Manifeste de run** | `fraudml/tracking.py::write_manifest` : run_id, commit complet + état modifié ou non, chemin et SHA-256 des données, partitions, graine, paramètres, métrique principale, environnement, moyenne ± écart-type, porte de qualité | `ml/reports/runs/<run_id>.json` |
| Répétabilité vs reproductibilité | Ré-entraînement à l'identique : djib v3 = v2 (PR-AUC 0,8242) et kaggle v2 = v1 (0,2789), à la 4ᵉ décimale | `python -m fraudml.registry list` |
| Limites d'une graine | 5 graines : PR-AUC hybride **0,8225 ± 0,0031** ; Isolation Forest Kaggle **0,2636 ± 0,0189** | `variability` |

Commandes DVC du TP02, appliquées au projet :

```bash
dvc status                  # pipeline à jour ?
dvc repro                   # rejoue uniquement les étapes dont une dépendance a changé (depuis ml/)
dvc push / dvc pull         # synchronise le cache avec le remote
git checkout <tag> && dvc checkout   # revient aux données d'une version
```

**Limite.** Le remote DVC est local. En équipe, il faudrait un stockage partagé (S3, SSH, Google Drive).

---

## 3. Séance 3 : pipelines, tests, évaluation

### 3.1 Du notebook au pipeline

Le pipeline suit les étapes `validation → préparation → entraînement → évaluation → porte de qualité → artefact`.
Chaque étape échoue de façon bloquante. Les étapes sont déclarées dans `ml/dvc.yaml` : c'est un DAG
d'orchestration, distinct du `Pipeline` scikit-learn (scaler + modèle) qui protège le protocole.

### 3.2 Métriques adaptées au déséquilibre

Avec 0,17 % de fraudes, l'accuracy trompe. Point de fonctionnement Isolation Forest Kaggle (0,2 % des
transactions revues) :

| Métrique | Valeur | Lecture |
|---|---|---|
| Accuracy | 0,9971 | trompeuse : « jamais fraude » ferait 0,9983 |
| Exactitude équilibrée | 0,691 | moyenne du rappel des deux classes |
| MCC | 0,310 | corrélation réelle entre alerte et fraude |
| Précision / rappel | 0,254 / 0,383 | 18 fraudes trouvées sur 47, 53 fausses alertes |
| PR-AUC | 0,279 | métrique principale |

Le test `test_mcc_exposes_a_useless_always_normal_model` vérifie que le MCC et l'exactitude équilibrée
démasquent un modèle qui ne détecte rien.

### 3.3 Ligne de base sur le même test

| Jeu | Ligne de base | PR-AUC | Modèle | PR-AUC |
|---|---|---|---|---|
| Kaggle | hasard | 0,0019 | Isolation Forest | **0,2789** |
| Kaggle | heuristique « montant élevé » | 0,0026 | | |
| Djib | hasard | 0,0144 | hybride règles + ML | **0,8242** |
| Djib | **règles seules** (système actuel) | 0,7562 | | |

### 3.4 Porte de qualité

Elle est implémentée dans `fraudml/gates.py` et appliquée à chaque entraînement. Toutes les conditions sont bloquantes.

| Condition | Kaggle (v2) | Djib (v3) |
|---|---|---|
| Contrat de données respecté | ✔ | ✔ |
| Métrique ≥ seuil | PR-AUC 0,279 ≥ 0,25 et ROC-AUC 0,960 ≥ 0,90 | rappel 0,858 ≥ 0,60 |
| Strictement meilleure que la ligne de base | 0,279 > 0,0026 | 0,824 > 0,756 |
| Non-régression Δ ≥ −0,02 vs champion | Δ = 0,000 | Δ = 0,000 |
| Robustesse au bruit | chute 0,0025 ≤ 0,05 | — |
| Garde-fou métier | — | 0,40 % de clients gelés < 1 % |

Le rapport détaillé (valeur, seuil, verdict) est dans `metrics_*.json → quality_gate`. Il est aussi
journalisé comme artefact MLflow `quality_gate.json`. Comme le demande le TP03, on a vérifié que la porte
échoue vraiment : `test_gate_passes_then_fails_with_impossible_threshold` la rejoue avec un seuil de 1,01.

### 3.5 Tests

| Type (cours) | Exemples dans le projet |
|---|---|
| Unitaires | règles une à une (`test_rules.py`), PSI, features |
| Données | contrat Kaggle et Djib, données cassées détectées |
| Modèle | porte de qualité, non-régression, bat la ligne de base, rechargement de l'artefact (forme et bornes 0-1, déterminisme), robustesse, tranches |
| Intégration | parité hors ligne / en ligne des features (train–serving), **parité ONNX ↔ scikit-learn < 10⁻³**, API FastAPI, 24 tests du site Django |

Au total : **64 tests** pour ML, service et agent, plus **24 tests** pour le site.

---

## 4. Séance 4 : suivi des expériences et registre

| Concept | Application |
|---|---|
| Expérience / run | Expérience MLflow `djib-express-fraude` ; un run par entraînement, nommé par le `run_id` du manifeste |
| Ce que l'on journalise | paramètres (aplatis), métriques, PR-AUC par graine (une valeur par `step`), tags (commit, état modifié ou non, SHA-256, verdict de la porte), `log_input` du jeu d'entraînement, `log_dict` du manifeste et de la porte |
| Stockage | serveur local SQLite `ml/mlflow.db`, artefacts dans `ml/mlartifacts/` (non versionnés) |
| Modèle enregistré | `mlflow.sklearn.log_model` avec **signature** et **input example** ; sérialisation skops, avec le seul type de confiance déclaré explicitement plutôt que pickle |
| Model Registry | `KaggleIsolationForest` et `DjibBehaviorModel` |
| Alias | `candidate` posé automatiquement si la porte passe ; `champion` posé **uniquement** par une promotion approuvée ou un rollback |
| Tags de version | `validation_status = pending` → `approved` ; `approved_by`, `approval_note`, `registry_internal_version`, `data_sha256` |
| Chargement par alias | `mlflow.sklearn.load_model("models:/DjibBehaviorModel@candidate")` : test de fumée exécuté |

Pour ouvrir l'interface : `python -m mlflow ui --backend-store-uri sqlite:///ml/mlflow.db`.

### 4.1 Politique de promotion : « changer un alias ne déploie pas »

`params.yaml → registry.auto_promote: false`. Le cycle d'une version est le suivant :

1. **Candidate.** Après le passage de la porte, la version passe en `staging`. Elle est servie en *shadow* : elle
   note chaque opération sans rien décider.
2. **Validation.** On observe l'accord champion / challenger sur la page Registre.
3. **Approbation documentée.**
   - Bouton « Promouvoir » de la console, avec une justification obligatoire. L'approbateur est l'administrateur
     connecté.
   - En ligne de commande :
     `python -m fraudml.registry promote djib-behavior v3 --approver "…" --note "…"`.
   - Une version rejetée par la porte ne peut pas être promue (test dédié).
4. **Déploiement.** Le service recharge le champion (`POST /admin/reload`).

**Rollback** : même bouton ou `registry rollback`, avec le motif de l'incident. L'alias `champion` est
réassigné.

**État actuel.** `djib-behavior v3` et `kaggle-isoforest v2` attendent une approbation. Nous ne les avons pas
promues nous-mêmes : la promotion est une décision humaine.

### 4.2 Sélection de run (TD04)

On ne compare que des runs **comparables** : même jeu de données (SHA-256), même partition, même porte. Le
manifeste porte ces trois éléments. Une version n'est candidate que si tous les tests et toutes les
conditions de la porte passent.

---

## 5. « Principes, méthodes et architectures »

### 5.1 ML Canvas

| Bloc | Djib Express |
|---|---|
| Proposition de valeur | Arrêter la fraude avant le débit, sans geler les clients honnêtes |
| Sources de données | Transactions, appareils, connexions, SIM-swap ; décisions des analystes comme étiquettes |
| Tâche de prédiction | Score de risque 0-1 par opération, puis décision allow / review / hold / block |
| Features | 26 signaux comportementaux (vélocité, nouveauté du bénéficiaire, appareil, heure, montant relatif…) |
| Décisions | Seuils 0,50 / 0,70 / 0,90 ; le ML seul ne peut jamais dépasser « review » |
| Évaluation hors ligne | PR-AUC et rappel au budget sur test temporel, lignes de base, porte de qualité |
| Évaluation en ligne | Précision des alertes confirmées, taux d'alerte, shadow |
| Apprentissage | Ré-entraînement hebdomadaire (CT) ou sur alerte de dérive ou d'agent |

### 5.2 Modes de service

- **Model-as-a-Service** : le service FastAPI (`/score`, `/lab` avec ONNX).
- **Model-as-dependency** : le site Django importe `fraudml` et note chaque opération en ligne.
- **Lot** : `score_frame`, utilisé pour l'évaluation et le backtest des règles de l'agent.

### 5.3 Déploiement progressif

Le challenger tourne en **shadow**, qui est l'équivalent sans risque d'un canary. Le retour arrière se fait
en un clic.

### 5.4 Les quatre indicateurs de livraison

Ils sont calculés par `registry.delivery_metrics` à partir de l'historique du registre et affichés sur la page
Registre :

- fréquence de mise en production ;
- délai création → production ;
- taux d'échec des changements, mesuré par les rollbacks ;
- temps de restauration.

Aujourd'hui, Djib compte 2 mises en production et aucun rollback.

### 5.5 CRISP-ML(Q) : assurance qualité par phase

| Phase | Risque | Mesure de qualité dans le projet |
|---|---|---|
| Compréhension métier et données | objectif flou | critères testables fixés dans `params.yaml` avant l'expérience |
| Préparation des données | données invalides, fuite | contrat bloquant, scaler sur le train, split temporel |
| Modélisation | sur-apprentissage, mauvais choix | sélection sur la validation, 5 graines, lignes de base |
| Évaluation | conclusion fragile | IC bootstrap, McNemar, tranches, robustesse |
| Déploiement | écart entre entraînement et service | parité ONNX, parité des features hors ligne / en ligne, shadow |
| Monitoring et maintenance | dérive silencieuse | PSI, diagnostic d'incident, runbook, rollback |

### 5.6 MLOps Stack Canvas

| Brique | Outil |
|---|---|
| Versionnage du code | Git |
| Versionnage des données | DVC |
| Pipeline | `dvc.yaml` |
| Suivi des expériences | MLflow (SQLite) + manifestes JSON |
| Registre | registre interne (production / candidate / archivé) + MLflow Model Registry |
| Tests | pytest |
| CI/CD | GitHub Actions |
| Empaquetage | Docker, ONNX |
| Service | FastAPI + Django |
| Monitoring | page Monitoring (PSI, diagnostic) |
| Base de données | SQLite en développement, PostgreSQL en compose |

### 5.7 Gouvernance

| Moment | Mesures |
|---|---|
| Avant | critères et seuils fixés à l'avance ; limites écrites dans la model card ; données synthétiques sans données personnelles réelles |
| Pendant | droits séparés : seul un administrateur promeut, fait un rollback ou bloque un compte ; journal des versions de modèle et de règles à chaque décision ; aucun secret dans le code |
| Incident | `docs/08_runbook_incident.md` |

---

## 6. Lones : « Éviter les pièges du ML », audit du projet

| Piège | État | Ce que nous avons fait |
|---|---|---|
| Regarder le test pendant le développement | **Corrigé** | Le « meilleur modèle non supervisé » était choisi sur la PR-AUC **de test**. Il est maintenant choisi sur la **validation** (`results[k]["val"]`). Isolation Forest reste premier : PR-AUC validation 0,191 |
| Fuite d'information | OK | scaler sur le train seul ; features sans le futur, testées |
| Test non indépendant ou ordre du temps ignoré | OK pour Djib | split temporel. Sur Kaggle, le contrôle temporel montre une **chute forte** (PR-AUC 0,279 en split stratifié contre 0,033 en split temporel ; le taux de fraude passe de 0,18 % à 0,08 %) : nous le rapportons comme une limite |
| Un seul chiffre sans dispersion | Corrigé | 5 graines + IC 95 % bootstrap. Kaggle : PR-AUC test 0,279, **IC 95 % [0,170 ; 0,429]**, intervalle large car le test ne contient que 47 fraudes |
| Accuracy sur classes déséquilibrées | Corrigé | PR-AUC, MCC, exactitude équilibrée |
| Pas de ligne de base | Corrigé | hasard, heuristique, règles seules |
| Comparaison sans test statistique | Corrigé | McNemar règles contre hybride, voir ci-dessous |
| Tranches de population ignorées | OK | rapport par tranche de montant et jour / nuit ; rappel par scénario de fraude |
| Rapport non reproductible | Corrigé | manifeste, DVC, lockfile, MLflow |

**Ce que le test de McNemar nous apprend.** Sur les 23 289 opérations du test Djib, les deux systèmes
diffèrent de façon très significative (p ≈ 8·10⁻⁷¹). L'hybride intercepte 17 fraudes de plus que les règles
seules (285 contre 268). En contrepartie, il génère 310 fausses alertes de plus (418 contre 108).
- Le MCC des règles seules (0,755) est donc supérieur à celui de l'hybride (0,582).
- L'hybride l'emporte en PR-AUC (0,824 contre 0,756) et en rappel (0,858 contre 0,807).

Ces fausses alertes supplémentaires sont des **revues a posteriori**, pas des blocages : seuls 0,40 % des
clients légitimes voient une opération gelée. Le choix de l'hybride est donc un arbitrage assumé : plus de
fraudes stoppées, contre plus de travail pour les analystes. Le chiffrage complet de cet arbitrage reste à faire
(coût de revue et montant moyen sauvé).

---

## 7. PMML

Le cours présente PMML (XML : DataDictionary, MiningSchema, modèle) avec le circuit
`entraîner → exporter → valider (XSD + parité) → versionner → servir`.

- **Ce que nous appliquons.** Le même circuit avec **ONNX**, un autre format ouvert et indépendant de Python.
  - Export : `export_onnx.py`.
  - Test de **parité** à ε = 10⁻³ : écart mesuré 2,8·10⁻⁷ (`test_onnx_export_matches_sklearn`).
  - Versionnement dans le registre.
  - Service par onnxruntime (`/lab`).
- **Pourquoi pas PMML.** `sklearn2pmml` exige Java 11 ou plus, qui n'est pas installé sur le poste de
  développement. L'export PMML n'a donc **pas** été réalisé.
- **Comparaison.** PMML est lisible et normalisé, mais limité aux modèles classiques. ONNX couvre aussi le deep
  learning et s'exécute partout. joblib/pickle est simple mais lié à Python et dangereux à charger.

---

## 8. TD et TP

| Séance | Application dans le projet |
|---|---|
| **TD01** (incident F1 0,95 → 0,81) | Tableau « Diagnostic d'incident » de la page Monitoring + `docs/08_runbook_incident.md` : action immédiate (rollback), action corrective (ré-entraînement, candidate, shadow), conditions de remise en production, preuves à conserver |
| **TD02** (manifeste, comparaison contrôlée) | `write_manifest` (champs vérifiés par `test_manifest_has_required_fields`) ; runs comparés seulement à données, partition et graine identiques |
| **TD03** (métriques, gate rappel/accuracy) | métriques recalculées depuis les matrices de confusion (`tp/fp/fn/tn` dans les rapports) ; porte multi-conditions |
| **TD04** (sélection de run, alias, rollback) | candidate / champion, promotion approuvée, rollback avec motif |
| **TP01** (environnement, manifeste, rejouer) | `requirements.lock.txt`, manifeste, ré-entraînement à l'identique, 5 graines |
| **TP02** (DVC) | `dvc init`, remote local, `dvc add`, `dvc.lock`, `dvc push`, restauration vérifiée par SHA-256 |
| **TP03** (pytest, baseline, gate, seuil 1,01) | `test_model_quality.py` |
| **TP04** (MLflow, registre, alias, smoke test) | `tracking.py` : 2 modèles enregistrés, alias `candidate`, `validation_status=pending`, chargement par alias réussi |

---

## 9. Limites honnêtes

- PMML n'a pas été réalisé, faute de Java (voir §7).
- Le remote DVC et le serveur MLflow sont **locaux**. Le CT GitHub n'utilise pas MLflow s'il n'est pas installé :
  le suivi se désactive proprement et le manifeste JSON reste écrit.
- Le jeu Djib est **synthétique**. Les performances sur des transactions réelles restent à mesurer.
- Sur Kaggle, la performance chute fortement avec un split temporel (0,279 → 0,033). L'Isolation Forest seul
  ne suffirait pas en production sur ces données.
- Les deux candidates (djib v3, kaggle v2) attendent une approbation humaine.
