# Audit du projet face au cours, étape par étape du cycle MLOps

*Binôme : Kenedid Yacin Boulaleh & Abdoulrazak Houssein Mahamoud · Encadrement : Pr. Mephu · 22/12/2026*

Ce document relit les six séances, les TD et les TP du cours. Pour chaque étape du cycle MLOps, il liste ce que le
cours demande et ce que le projet a mis en place, avec un statut honnête :

- ✅ fait et vérifié sur le poste ;
- 🟡 fait mais vérifié seulement en partie ;
- ❌ non fait.

Le détail des chiffres est dans [07_application_cours.md](07_application_cours.md).

---

## Étape 0 : contexte et besoin métier (séance 1)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| Un problème défini de façon testable : objectif, critère ML, critère métier, contraintes | Arrêter le vol sur les portefeuilles mobile money avant le débit, sans geler les clients honnêtes. Critères fixés **avant** l'entraînement dans `ml/params.yaml` : PR-AUC Kaggle ≥ 0,25, rappel Djib ≥ 0,60, gel légitime < 1 % | ✅ |
| Le cycle cadrage → données → entraînement → validation → déploiement → exploitation | Un module par étape dans `ml/fraudml/`, du site Django jusqu'au monitoring | ✅ |
| Un niveau de maturité justifié (0, 1 ou 2) | Niveau 1 : pipeline automatisé, mise en production approuvée par un humain (système à haut risque) | ✅ |
| ML Canvas, CRISP-ML(Q) | Tableaux dans `07_application_cours.md` §5 | ✅ |

## Étape 1 : données et analyse exploratoire (séances 1 et 2)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| Source et description des données | Kaggle Credit Card Fraud (284 807 lignes, 0,17 % de fraudes) ; jeu Djib synthétique (77 629 opérations, 7 scénarios de fraude) | ✅ |
| Analyse exploratoire | `kaggle_eda.png` (déséquilibre, montants, heures), `fig_correlation.png`, `kaggle_pca.png` | ✅ |
| Contrat de données bloquant | `fraudml/validation.py` : 12 attentes Kaggle, 8 attentes Djib ; le pipeline s'arrête si une attente critique échoue | ✅ |
| Qualité : complétude, validité, cohérence, doublons | Couverte par le contrat, testée avec des données volontairement cassées | ✅ |

## Étape 2 : préparation, partitions et versionnement (séance 2, TP02)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| Partitions adaptées, pas de fuite | Kaggle stratifiée 70/20/10 ; Djib **temporelle** 70/30 ; scaler ajusté sur le train seul ; features sans regarder le futur (testé) | ✅ |
| Empreinte SHA-256 des données | Dans chaque manifeste ; recalculée et comparée lors du chargement dans HDFS | ✅ |
| Git + DVC, remote, `dvc.lock` | `ml/dvc.yaml` (prepare, synthesize, train_kaggle, train_djib), `dvc.lock`, remote local | ✅ |
| Manifeste de run, environnement figé | `tracking.write_manifest`, `ml/requirements.lock.txt` | ✅ |
| Répétabilité, plusieurs graines | 5 graines : PR-AUC hybride 0,8225 ± 0,0031 ; ré-entraînement : `model.joblib` identique en v1, v2 et v3 | ✅ |
| Stockage partagé des données | Remote DVC **local**. Ajout : cluster **HDFS** (1 NameNode, 2 DataNodes, réplication 2) dans Docker | 🟡 HDFS vérifié ; remote DVC partagé non fait |

## Étape 3 : modélisation et pipeline (séance 3, TP03)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| Pipeline scikit-learn (prétraitement + modèle) | `make_pipeline(RobustScaler, …)` pour chaque modèle | ✅ |
| DAG d'orchestration | `dvc.yaml`, rejoué par `dvc repro` | ✅ |
| Plusieurs modèles comparés | Isolation Forest, One-Class SVM (Nystroem), LOF, ensemble ; XGBoost supervisé comme plafond | ✅ |
| Ligne de base | Hasard (PR-AUC 0,0019), heuristique « montant élevé » (0,0026), règles seules pour Djib (0,756) | ✅ |
| Sélection sur la validation, pas sur le test | Corrigée pendant le projet : Isolation Forest choisi sur la PR-AUC de validation | ✅ |
| Recherche d'hyperparamètres (GridSearchCV) | Paramètres fixés dans `params.yaml`. Pas de recherche systématique, car les modèles sont non supervisés, sans étiquette pour la guider | ❌ |

## Étape 4 : évaluation, tests et porte de qualité (séance 3, TD03, TP03)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| Métriques adaptées au déséquilibre | PR-AUC (principale), rappel et précision au budget d'alertes, MCC, exactitude équilibrée, ROC-AUC ; les 17 métriques sont expliquées sur la page « Modèles et métriques » | ✅ |
| Porte de qualité bloquante | `fraudml/gates.py` : seuil, ligne de base, non-régression (Δ ≥ −0,02), robustesse au bruit, garde-fou métier (gel < 1 %) | ✅ |
| Vérifier que la porte échoue vraiment | Test avec un seuil impossible (1,01) | ✅ |
| Tests pytest : unitaires, données, modèle, intégration | 64 tests (ML, service, agent) + 28 tests du site, dont 4 nouveaux pour les pages de pilotage | ✅ |
| Incertitude et comparaison statistique | IC bootstrap 95 % (1 000 tirages) ; McNemar règles contre hybride (p ≈ 8·10⁻⁷¹) | ✅ |
| Contrôle temporel | Kaggle en split temporel : la PR-AUC tombe de 0,279 à 0,033. C'est rapporté comme une limite | ✅ |

## Étape 5 : suivi des expériences et registre (séance 4, TD04, TP04)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| MLflow : runs, paramètres, métriques, artefacts | Expérience `djib-express-fraude` ; signature et exemple d'entrée ; manifeste et porte journalisés | ✅ |
| Model Registry, versions, alias | MLflow : `KaggleIsolationForest` v1 et `DjibBehaviorModel` v1, alias `candidate`. Registre interne : djib-behavior v1 (archivée), **v2 (production)**, v3 (candidate) ; kaggle-isoforest **v1 (production)**, v2 (candidate) | ✅ |
| Politique de promotion, rollback | Promotion seulement avec un approbateur et une justification ; rollback en un clic avec motif ; `auto_promote: false` | ✅ |
| Gouvernance : accès, traçabilité, audit | Nouvelle page **Gouvernance** : politique, seuils, rôles, journal du registre, versions des règles, décisions sur les alertes, fiches modèles | ✅ |
| Serveur MLflow partagé (`mlflow server`) | Service `mlflow` dans `infra/hdfs/docker-compose.hdfs.yml` : démarré, un run envoyé depuis l'hôte y est enregistré puis relu. Les runs de référence restent dans `ml/mlflow.db` | ✅ |

## Étape 6 : serving et conteneurs (séance 5, TD05, TP05)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| API FastAPI avec contrat Pydantic, `/health`, erreurs 422 | `serving/app.py` : `/health`, `/v1/score`, `/v1/lab/kaggle` (ONNX). **Ajouté** : champs en trop refusés (`extra="forbid"`), testés | ✅ |
| Modèle chargé une seule fois, sans réentraînement au démarrage | Chargé au démarrage (`lifespan`) depuis le registre | ✅ |
| Dockerfile non-root, `.dockerignore`, HEALTHCHECK | Trois images (site, service, agent), utilisateur `djib`, sondes de santé | ✅ |
| Composition et volumes | `docker-compose.yml` : PostgreSQL, service de scoring, site, agent | 🟡 fichiers écrits ; la pile complète n'a pas été démarrée sur ce poste |
| Latence p95 | Mesurée à chaque décision ; visible sur les pages Monitoring et Temps réel | ✅ |
| Cluster de données (demandé en plus du cours) | HDFS NameNode + 2 DataNodes, chargement vérifié, tâche de scoring qui lit et écrit sur HDFS | ✅ |

## Étape 7 : CI/CD et entraînement continu (séance 6, TD06, TP06)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| CI : lint, tests, contrôle des métriques du modèle | `.github/workflows/ci.yml` sur github.com/Obelisk999/Djib-Express | ✅ run vert sur main (lint, tests, porte modèle, 3 images) |
| Construire une fois, tester l'image (smoke test), livrer la même image | **Ajouté** : `scripts/smoke.sh`, job `serving-image` (build → smoke → `image.tar`), job `publish` (push sur main uniquement, tag par SHA Git sur GHCR, `GITHUB_TOKEN`) | ✅ smoke test réussi en local et sur GitHub (il a d'abord détecté un écart de version de scikit-learn, corrigé) ; image publiée : `ghcr.io/obelisk999/djib-serving:<sha>` |
| Éprouver le blocage (PR avec assertion fausse) | Non fait. Vu en vrai : un lint rouge a bloqué la publication de l'image (job `publish` sauté) | 🟡 |
| CT : réentraînement planifié | `ct.yml` (lundi 3 h UTC, ou déclenchement manuel) ; produit une candidate, jamais une mise en production | 🟡 le réentraînement tourne sur GitHub ; l'ouverture de la PR de la candidate est refusée tant que le réglage « Allow GitHub Actions to create and approve pull requests » est coupé |
| Blue-green / canary | Équivalent sans risque : le challenger tourne en **shadow** et le retour arrière se fait en un clic | ✅ |
| Indicateurs DORA | Calculés à partir de l'historique du registre (page Registre) | ✅ |

## Étape 8 : monitoring, exploitation, gouvernance et reproductibilité (séances 1, 4 et 6)

| Le cours demande | Dans le projet | Statut |
|---|---|---|
| Surveillance à 4 niveaux (service, données, modèle, métier) | Page Monitoring : latence, PSI des features et des scores, précision des alertes, taux de gel | ✅ |
| Dérive des données et du concept | PSI contre la référence du champion ; précision des alertes confirmées | ✅ |
| Incident et runbook | Diagnostic d'incident, `docs/08_runbook_incident.md`, rollback | ✅ |
| Surveiller l'application **en temps réel** | **Nouvelle page Temps réel**, rafraîchie toutes les 3 s : clients en ligne, opérations par minute, décisions du moteur, latence p95, connexions échouées, flux d'événements, clients actifs avec leur canal et leur page | ✅ |
| Reproductibilité visible | **Nouvelle page Reproductibilité** : données (SHA-256), commit, graine, environnement, 5 graines, IC bootstrap, artefacts, étapes `dvc.lock`, contrôle d'intégrité à la demande | ✅ |

---

## Ce qui reste à faire, par ordre d'importance

1. Activer « Allow GitHub Actions to create and approve pull requests » (Settings → Actions → General) pour que
   `ct.yml` ouvre la PR de la candidate, puis éprouver le blocage d'une PR avec une assertion fausse (TP06).
2. Démarrer la pile `docker compose up --build` complète et la tester de bout en bout.
3. Remplacer le remote DVC local par un stockage partagé, et donner des volumes persistants aux DataNodes HDFS.
4. Compiler et tester l'application Flutter (jamais compilée sur ce poste).
5. Exporter le modèle en PMML (demande Java 11, absent du poste ; ONNX est utilisé à la place).

## Note de vérification (22/12/2026)

- ✅ Cluster HDFS : démarré, 26 fichiers chargés et identiques, `fsck HEALTHY`, tâche de scoring sur HDFS qui
  retrouve la PR-AUC de l'entraînement (0,8242).
- ✅ Tests : 28 tests du site (24 existants et 4 nouveaux) et 4 tests du service de scoring passent.
- ✅ Image de scoring : construite, `scripts/smoke.sh` réussi (prête en 9 s, modèles v2 + v3 shadow + ONNX,
  requête nominale, 422 sur montant négatif). Le premier essai a échoué : l'image installait scikit-learn 1.10 et le
  modèle a été écrit avec 1.8.0. Les versions de l'entraînement sont maintenant figées dans les trois images.
- ✅ Serveur MLflow : démarré dans Docker, un run envoyé depuis l'hôte y est enregistré puis relu.
