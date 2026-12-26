<p align="center">
  <img src="reports/assets/logo_mark.png" alt="Logo Djib Express" width="110">
</p>
<h1 align="center">Djib Express</h1>
<p align="center">Détection de fraude mobile money, de bout en bout</p>
<p align="center">
  <a href="https://github.com/Obelisk999/Djib-Express/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Obelisk999/Djib-Express/actions/workflows/ci.yml/badge.svg?branch=main"></a>
</p>
<p align="center">
  <img src="docs/images/logos/python.svg" alt="Python" width="88">
  <img src="docs/images/logos/scikitlearn.svg" alt="scikit-learn" width="88">
  <img src="docs/images/logos/django.svg" alt="Django" width="88">
  <img src="docs/images/logos/fastapi.svg" alt="FastAPI" width="88">
  <img src="docs/images/logos/flutter.svg" alt="Flutter" width="88">
  <img src="docs/images/logos/streamlit.svg" alt="Streamlit" width="88">
  <img src="docs/images/logos/postgresql.svg" alt="PostgreSQL" width="88">
  <img src="docs/images/logos/docker.svg" alt="Docker" width="88">
  <img src="docs/images/logos/githubactions.svg" alt="GitHub Actions" width="88">
  <img src="docs/images/logos/mlflow.svg" alt="MLflow" width="88">
  <img src="docs/images/logos/dvc.svg" alt="DVC" width="88">
  <img src="docs/images/logos/onnx.svg" alt="ONNX" width="88">
</p>

<p align="center">
  <a href="https://djib-express.onrender.com"><img src="reports/assets/site_landing.png" alt="Page d'accueil de Djib Express" width="880"></a>
</p>

Projet du M2, cours *Déploiement des modèles d'IA (MLOps)*. Sujet : **Projet 5, détection d'anomalies bancaires
par apprentissage non supervisé**.
Binôme : **Kenedid Yacin Boulaleh** & **Abdoulrazak Houssein Mahamoud** · Encadrement : Pr. Mephu.

## Livrables

| Document | Fichier |
|---|---|
| **Rapport** | [PDF](reports/Rapport_Detection_Fraude_Bancaire_MLOps.pdf) · [Word](reports/Rapport_Detection_Fraude_Bancaire_MLOps.docx) |
| **Présentation de soutenance** | [PowerPoint](reports/Presentation_Soutenance_Djib_Express_MLOps.pptx) |
| **Notebooks** | [01 Données](ml/notebooks/01_donnees_exploration.ipynb) · [02 Modèles](ml/notebooks/02_modeles_non_supervises.ipynb) · [03 Pipeline MLOps](ml/notebooks/03_pipeline_mlops.ipynb) |
| **Site en ligne** | <https://djib-express.onrender.com> (offre gratuite : la première page peut prendre une trentaine de secondes) |

## Captures de l'application

### Espace client

<table>
  <tr>
    <td width="50%" align="center"><img src="reports/assets/site_dashboard.png" alt="Tableau de bord : solde et opérations récentes"><br><sub>Tableau de bord : solde et opérations récentes</sub></td>
    <td width="50%" align="center"><img src="reports/assets/site_transfer.png" alt="Transfert avec récapitulatif"><br><sub>Transfert avec récapitulatif</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="reports/assets/site_deposit.png" alt="Dépôt depuis un wallet"><br><sub>Dépôt depuis un wallet</sub></td>
    <td width="50%" align="center"><img src="reports/assets/site_history.png" alt="Historique des opérations"><br><sub>Historique des opérations</sub></td>
  </tr>
</table>

Dépôts et retraits avec les wallets de Djibouti :

<p>
  <img src="mobile/assets/images/wallet_waafi.webp" alt="Waafi" height="56">&nbsp;&nbsp;
  <img src="mobile/assets/images/wallet_saba.webp" alt="Saba Money" height="56">&nbsp;&nbsp;
  <img src="mobile/assets/images/wallet_cac.webp" alt="CAC Bank" height="56">&nbsp;&nbsp;
  <img src="mobile/assets/images/wallet_dmoney.webp" alt="D-Money" height="56">&nbsp;&nbsp;
</p>

### Centre de Contrôle (administrateur)

<table>
  <tr>
    <td width="50%" align="center"><img src="reports/assets/risk_overview.png" alt="Vue d'ensemble : alertes, volumes, indicateurs"><br><sub>Vue d'ensemble : alertes, volumes, indicateurs</sub></td>
    <td width="50%" align="center"><img src="reports/assets/risk_case.png" alt="Une alerte expliquée, et la décision à prendre"><br><sub>Une alerte expliquée, et la décision à prendre</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="reports/assets/admin_rules.png" alt="Les 21 règles anti-fraude"><br><sub>Les 21 règles anti-fraude</sub></td>
    <td width="50%" align="center"><img src="reports/assets/admin_models.png" alt="Registre des modèles"><br><sub>Registre des modèles</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="reports/assets/risk_monitoring.png" alt="Surveillance de la dérive"><br><sub>Surveillance de la dérive</sub></td>
    <td width="50%" align="center"><img src="reports/assets/admin_user_frozen.png" alt="Compte gelé après une fraude confirmée"><br><sub>Compte gelé après une fraude confirmée</sub></td>
  </tr>
</table>

### Application mobile (Flutter)

<table>
  <tr>
    <td align="center"><img src="reports/assets/soutenance/flutter/flutter_ph2.png" alt="Accueil du client" width="200"><br><sub>Accueil du client</sub></td>
    <td align="center"><img src="reports/assets/soutenance/flutter/flutter_ph3.png" alt="Transfert" width="200"><br><sub>Transfert</sub></td>
    <td align="center"><img src="reports/assets/soutenance/flutter/flutter_ph4.png" alt="Compte gelé, vu par le client" width="200"><br><sub>Compte gelé, vu par le client</sub></td>
    <td align="center"><img src="reports/assets/soutenance/flutter/flutter_ph5.png" alt="Compte gelé, vu par l'administrateur" width="200"><br><sub>Compte gelé, vu par l'administrateur</sub></td>
  </tr>
</table>

Écrans de l'application Flutter compilée pour le web et affichée au format téléphone. Toutes les données affichées sont fictives.

## Le projet

Le sujet demande un Isolation Forest et un OCSVM ou LOF sur le jeu Kaggle *Credit Card Fraud*. Ce dépôt les implémente
proprement (sans fuite de données, avec seuil par budget d'alertes et tests de modèle), puis les **met en production**
dans un portefeuille mobile money fictif, *Djib Express*, en appliquant le cycle MLOps du cours :

| | Ce que fait le dépôt |
|---|---|
| **Données** | validation automatique, Parquet versionné par empreinte, simulateur Djib à 12 scénarios de fraude |
| **Modèles** | Isolation Forest, One-Class SVM (Nystroem), LOF *novelty* ; XGBoost comme plafond supervisé |
| **Règles** | 21 règles YAML versionnées, combinées au ML : décision **avant** le débit, fonds réservés plutôt que perdus |
| **Registre** | versions, métriques, empreintes, fiche modèle, *quality gates*, champion / challenger, shadow, rollback, ONNX |
| **Service** | Django (*model-in-service*) ou FastAPI (*model-as-a-service*), avec repli automatique |
| **Surveillance** | PSI par feature, taux d'alerte, latence, précision des alertes, accord du shadow |
| **CI / CT** | GitHub Actions : lint, tests et *gates* à chaque push, ré-entraînement planifié avec PR |
| **Agent IA** | veille RSS, analyse par Claude, règle proposée, backtest, validation humaine, mise à jour à chaud |
| **Produits** | le site Django **Djib Expresse d'origine**, gardé (pages, textes, images) et modernisé, avec son Centre de Contrôle étendu (MLOps) ; l'app Flutter jumelle ; l'app Streamlit d'analyse d'origine, corrigée |

## Ce qui vient du projet d'origine, ce qui a été ajouté

Le dépôt part du site **Djib Expresse** de l'archive `PROJET TP.zip`, sans le réécrire. Ses applications
(`accounts`, `transactions`, `admin_panel`), ses URL, ses pages, ses textes et ses images sont conservés. Une migration de
données met à niveau une base existante sans perte (testée sur la base d'origine : les deux comptes sont conservés).

Ce qui a été ajouté par-dessus :
* **Anti-fraude avant le débit.** Le score est calculé avant que l'argent bouge. Un transfert suspect est mis en attente
  (fonds réservés), pas perdu. L'administrateur tranche depuis l'alerte : fraude confirmée (fonds bloqués, compte
  gelé), faux positif (libération) ou escalade.
* **21 règles versionnées**, combinées au modèle comportemental.
* **Centre de Contrôle étendu** : tableau de bord en graphiques, alertes IA, règles, modèles (promotion, retour arrière),
  monitoring, veille IA et simulateur de scénarios.
* **Gel des comptes.** Une fraude confirmée bloque les fonds et gèle le compte ; un administrateur peut lever le gel.
* **Interface modernisée** : identité violet nuit et turquoise, photos de Djibouti, thème clair et thème nuit, pages
  adaptées au mobile.
* **Mise en ligne** du site sur Render.

## Résultats clés

| Jeu | Modèle | PR-AUC | Rappel |
|---|---|---|---|
| Kaggle (test, 47 fraudes) | **Isolation Forest** | **0,279** | 38 % à 0,2 % d'alertes · 64 % à 1 % |
| | One-Class SVM | 0,100 | 26 % à 0,2 % |
| | LOF *novelty* | 0,036 | 13 % à 0,2 % |
| | XGBoost (supervisé, plafond) | 0,762 | 79 % à 0,2 % |
| Djib (test chronologique, 332 fraudes) | Règles seules | 0,756 | 81 % |
| | Isolation Forest seul | 0,724 | 77 % |
| | **Hybride règles + ML** | **0,824** | **86 %**, avec 0,4 % de clients légitimes gelés |

Constat de dérive : sur un split **chronologique** du jeu Kaggle, la PR-AUC de l'Isolation Forest tombe de 0,28 à 0,03.
Le taux de fraude est divisé par deux en 48 h. C'est la justification concrète de la surveillance et du ré-entraînement continu.

## Démarrer

```bash
make install                 # ou : pip install -e "ml[train,dev]" -r backend/requirements.txt -r serving/requirements.txt -r agent/requirements.txt
make demo                    # base de démonstration + http://127.0.0.1:8000
```

Comptes de démonstration, pour une installation locale :

| Rôle | E-mail | Mot de passe |
|---|---|---|
| Client | `demo@djibexpress.dj` | `Demo-Djib-2026` |
| Administrateur (Centre de Contrôle) | `admin@djibexpress.dj` | `Admin2024!` |

Autres commandes : `make data`, `make train`, `make test`, `make lint`, `make serve` (FastAPI sur :8001/docs),
`make agent` (une passe de veille hors ligne), `make up` (pile Docker complète).

Le CSV Kaggle n'est pas dans git : il est suivi par **DVC** (`data/raw/creditcard.csv.dvc`). Récupérez-le avec
`dvc pull` si vous avez accès au remote, sinon placez-le dans `data/raw/` (voir [data/raw/README.md](data/raw/README.md)).
Les modèles entraînés sont fournis dans `ml/registry/`. Le site fonctionne donc sans réentraîner.

**Sur un PC avec Docker et Flutter** : `scripts/run_all.ps1` (Windows) ou `scripts/run_all.sh` lance la pile Docker,
remplit la démo, prépare et teste l'app Flutter puis l'ouvre. Détails : [scripts/README.md](scripts/README.md).

### Cycle MLOps (application du cours)

```bash
python -m pip install -r ml/requirements.lock.txt      # environnement figé
cd ml && dvc repro                                      # pipeline : contrat de données → entraînement → porte de qualité
python -m mlflow ui --backend-store-uri sqlite:///ml/mlflow.db   # runs, modèles signés, alias candidate / champion
python -m fraudml.registry list                         # versions : production, candidate, archivées
python -m fraudml.registry promote djib-behavior v3 --approver "Nom" --note "justification"
python -m fraudml.registry rollback djib-behavior --note "motif de l'incident"
```

Chaque entraînement écrit un manifeste dans `ml/reports/runs/` : commit, SHA-256 des données, graine,
environnement, moyenne ± écart-type sur 5 graines et verdict de la porte de qualité. La version obtenue devient
**candidate** (shadow). Elle ne passe en production qu'après une approbation justifiée.

## Organisation

```
docs/        audit de l'existant, lien cours ↔ projet, plan, règles, architecture, agent, runbook
ml/          package fraudml (données, features, règles, entraînement, registre, monitoring)
  notebooks/ 01 données · 02 modèles non supervisés · 03 pipeline MLOps (exécutés, commentés)
  registry/  modèles versionnés (+ ONNX)
backend/     Django (site Djib Expresse d'origine) : espace client, Centre de Contrôle + MLOps, API REST v1
streamlit/   app Streamlit d'analyse d'origine (6 onglets), protocole corrigé + One-Class SVM
serving/     FastAPI : scoring en micro-service
agent/       agent de veille sur les fraudes
mobile/      application Flutter
infra/       Dockerfiles et cluster HDFS ; docker-compose.yml à la racine
scripts/     lancement sur un PC avec Docker et Flutter, test de l'image de scoring
reports/     rapport (PDF + Word) et présentation de soutenance ; reports/src/ contient leurs générateurs
.github/     CI, CT, agent de veille
```

## Documentation

1. [Audit du projet existant](docs/01_audit_existant.md)
2. [Notions du cours appliquées au projet (slides d'introduction)](docs/02_lien_cours_projet.md)
3. [Plan de refonte](docs/03_plan_refonte.md)
4. [Règles de détection des fraudes](docs/04_regles_fraude.md)
5. [Architecture et déploiement](docs/05_architecture.md)
6. [Agent IA de veille](docs/06_agent_veille.md)
7. [Application des séances, TD et TP au projet](docs/07_application_cours.md)
8. [Runbook d'incident (TD01)](docs/08_runbook_incident.md)
9. [Audit du cours, étape par étape](docs/09_audit_cours_etape_par_etape.md)
10. [Application mobile](mobile/README.md)

## Tests

94 tests automatisés : 55 ML (dont porte de qualité, non-régression, promotion approuvée, manifeste, parité ONNX), 30 backend (site, API, Centre de Contrôle, gel des comptes), 4 service de scoring, 5 agent (`make test`).
L'application Flutter a ses 8 tests à part (`flutter test`). Ruff ne signale aucune erreur (`make lint`).

## Limites connues

* Les données mobile money sont **synthétiques**. Les performances Djib mesurent la cohérence du système, pas une
  performance réelle. Il faudra réentraîner sur des transactions réelles étiquetées par les administrateurs.
* L'app Flutter est compilée et testée en version web, avec l'API du site ; elle n'a pas encore été installée sur un vrai téléphone
  Android ou iOS (voir [mobile/README.md](mobile/README.md)).
* L'export **PMML** du cours n'a pas été fait : `sklearn2pmml` exige Java, absent du poste. ONNX le remplace, avec un test de parité.
* Le remote DVC et le serveur MLflow sont locaux (pas de stockage partagé).
* La planification de l'agent sur GitHub est suspendue tant que les secrets `DJIB_BACKEND_URL` et `FRAUD_AGENT_TOKEN` ne sont pas
  définis (lancement manuel possible).
* L'image de scoring a été construite et testée (`scripts/smoke.sh`), et la CI construit les trois images. La pile
  `docker compose` complète n'a pas encore été démarrée de bout en bout.
* L'analyse par Claude demande des identifiants (`ant auth login` ou `ANTHROPIC_API_KEY`). Sans eux, l'agent
  utilise son analyseur heuristique.
