# Synthèse

Ce rapport technique accompagne le rapport de 5 pages (`rapport_projet5.pdf`). Il décrit en détail chaque
composant du dépôt `djib-express-mlops`, les choix effectués et les résultats obtenus, pour qu'un lecteur puisse
reprendre, vérifier ou prolonger le travail. Les chapitres 2 à 7 reprennent la documentation du dépôt (`docs/`). Le
chapitre 8 décrit l'application mobile. L'application Streamlit d'origine est décrite à la fin de cette synthèse.

## Ce qui a été livré

| Composant | Emplacement | État |
|---|---|---|
| Audit de l'existant, lien cours ↔ projet, plan de refonte | `docs/01` à `docs/03` | terminé |
| Package ML `fraudml` (données, validation, features, règles, entraînement, registre, monitoring, ONNX) | `ml/` | terminé, 38 tests |
| 3 notebooks exécutés et commentés | `ml/notebooks/` | terminé |
| Site Django **Djib Expresse d'origine** conservé et modernisé (espace client, Centre de Contrôle étendu, API REST v1) | `backend/` | terminé, 24 tests |
| Application Streamlit d'origine, protocole corrigé + One-Class SVM | `streamlit/` | terminé, vérifiée avec `creditcard.csv` |
| Service de scoring FastAPI | `serving/` | terminé, 4 tests |
| Agent IA de veille | `agent/` | terminé, 5 tests |
| Application Flutter | `mobile/` | écrite, **non compilée** (SDK absent sur le poste) |
| Docker, docker-compose, GitHub Actions (CI, CT, agent) | `infra/`, `.github/` | écrits, images **non construites localement** |
| Rapport PDF, rapport technique, présentation | `reports/` | terminé |

## Résultats principaux

| Expérience | Résultat |
|---|---|
| Isolation Forest, Kaggle, split stratifié | ROC-AUC 0,960 · PR-AUC 0,279 · rappel 38 % à 0,2 % d'alertes, 64 % à 1 % |
| One-Class SVM (Nystroem) | ROC-AUC 0,929 · PR-AUC 0,100 |
| LOF *novelty* | ROC-AUC 0,879 · PR-AUC 0,036 |
| XGBoost supervisé (plafond) | PR-AUC 0,762 |
| Robustesse IF (bruit 1 %) | Spearman 0,999 · perte de PR-AUC 0,002 |
| IF en split chronologique | PR-AUC 0,033 (dérive de concept) |
| Djib, hybride règles + ML | rappel 0,86 · précision 0,41 · PR-AUC 0,824 · 0,4 % de clients légitimes gelés |
| Parité ONNX | écart maximal 3·10⁻⁷ |
| Latence du scoring (production simulée) | p50 ≈ 30 ms · p95 ≈ 48 ms |

![Courbes précision-rappel et ROC des modèles non supervisés et du plafond supervisé](../../ml/reports/figures/kaggle_pr_roc.png)

![Rappel selon le budget d'alertes](../../ml/reports/figures/kaggle_budget_recall.png)

![Projection ACP : fraudes et scores d'anomalie](../../ml/reports/figures/kaggle_pca.png)

![Rappel par scénario de fraude sur les données Djib Express](../../ml/reports/figures/djib_recall_by_scenario.png)

![Répartition des décisions du moteur hybride](../../ml/reports/figures/djib_decisions.png)

## Reproduire les résultats

```
make install        # dépendances Python
make data           # validation + Parquet Kaggle, génération des données Djib
make train          # entraînement, évaluation, registre (champion / challenger)
python ml/notebooks/build_notebooks.py   # régénère et exécute les 3 notebooks
make test           # 71 tests
make demo           # site sur http://127.0.0.1:8000
```

Toutes les graines aléatoires viennent de `ml/params.yaml` (`seed: 42`). Les empreintes des données et les commits
sont enregistrés avec chaque version de modèle.

## Les notebooks

| Notebook | Contenu |
|---|---|
| `01_donnees_exploration` | chargement robuste, 12 tests de données, déséquilibre, variables discriminantes, manifeste de version, jeu Djib et ses 12 scénarios |
| `02_modeles_non_supervises` | IF, OCSVM approché, LOF *novelty*, plafond XGBoost, métriques à budget d'alertes, ACP, robustesse, dérive temporelle |
| `03_pipeline_mlops` | moteur de règles, score hybride, rappel par scénario, registre, parité ONNX, PSI, agent de veille et backtest |

Les notebooks sont générés par `ml/notebooks/build_notebooks.py`. Leur source est donc relisible en revue de code.
Ils n'écrivent rien dans le registre : seule la commande `fraudml.train`, lancée par le pipeline CT, peut promouvoir
un modèle.

## Le site Djib Expresse et son Centre de Contrôle

![Page d'accueil d'origine, modernisée](../assets/site_landing.png)

![Tableau de bord client](../assets/site_dashboard.png)

![Espace client : transfert avec jauge de risque en direct](../assets/site_transfer.png)

![Centre de Contrôle : tableau de bord](../assets/risk_overview.png)

![Centre de Contrôle : alerte IA et décision de l'administrateur](../assets/risk_case.png)

![Centre de Contrôle, MLOps : surveillance de la dérive (PSI) et du service](../assets/risk_monitoring.png)

![Centre de Contrôle, MLOps : propositions de l'agent de veille avec backtest](../assets/risk_intel.png)

Le site n'a pas été réécrit : c'est celui de l'archive `PROJET TP.zip`. Ses applications (`accounts`, `transactions`,
`admin_panel`), ses URL, ses pages, ses textes, ses images et ses wallets (Waafi, Saba, CAC Bank, D-Money) sont
conservés. Une migration de données met à niveau une base existante sans perte ; elle a été testée sur la base
d'origine.

L'identité visuelle d'origine est gardée et modernisée : fond noir chaud (`#0F0A05`), or beige (`#D4A76A`) et bruns.
Les titres sont en Playfair Display, l'interface en Montserrat, les identifiants Djib et les références en Share Tech
Mono, qu'on recopie caractère par caractère. Les cartes sont plates, le focus clavier est visible et les animations
respectent la préférence « réduire les animations ». L'élément signature est la jauge de risque : elle montre au client,
avant qu'il confirme, ce que le moteur décidera et pourquoi.

Le Centre de Contrôle d'origine (dépôts, retraits, utilisateurs, alertes) gagne un menu MLOps : règles versionnées,
registre de modèles (promotion, retour arrière), monitoring, veille IA et simulateur de scénarios de fraude. Une alerte
se tranche en trois issues : fraude confirmée (l'émetteur est remboursé, le destinataire mis sous surveillance), faux
positif (le transfert est libéré) ou escalade (les fonds restent réservés).

## Tests et qualité

| Suite | Nombre | Ce qui est vérifié |
|---|---|---|
| `ml/tests` | 38 | validation des données, features sans fuite (événements futurs ignorés, calcul hors ligne = en ligne), chaque règle, OU bruité, score hybride et garde-fou ML, PSI, cycle de vie du registre, quality gates du modèle en production |
| `backend/webtests` | 24 | pré-autorisation (allow / hold / block), idempotence des libérations, aperçu sans mouvement d'argent, droits administrateur, Centre de Contrôle (dépôt crédité une seule fois, retrait réservé puis remboursé, blocage, alerte confirmée), API mobile, agent (jeton, déduplication) |
| `serving/tests` | 4 | santé et scoring, SIM-swap mis en attente, endpoint ONNX Kaggle, validation des entrées et rechargement protégé par jeton |
| `agent/tests` | 5 | nettoyage de la sortie de Claude (aucune action `block`, poids borné, feature injectée retirée), refus, filtre de pertinence, garde-fou de faux positifs, boucle complète |

L'analyse statique (ruff) ne signale aucune erreur sur tout le dépôt. Le workflow CI rejoue l'ensemble à chaque push.

## L'application Streamlit d'origine

`streamlit/app.py` est l'application d'analyse du projet d'origine, avec ses six onglets (Exploration, Modèles,
Résultats, Analyse, Comparaison, Guide) et son thème brun et or. Son protocole a été corrigé pour suivre le cours :

| Avant | Maintenant |
|---|---|
| Scaler ajusté sur tout le jeu, puis découpage | découpage d'abord, scaler ajusté sur le train |
| Contamination de l'Isolation Forest calculée avec les étiquettes | contamination = valeur du curseur |
| Métriques calculées sur tout le jeu, train compris | métriques sur le jeu de test seulement |
| LOF sur un échantillon, IF sur tout le jeu | les deux évalués sur le même test (LOF `novelty=True`) |
| ROC-AUC sur la prédiction 0/1 | ROC-AUC sur le score continu |
| Étiquettes décalées après suppression des lignes vides | masque commun à X et y |

Le One-Class SVM a été ajouté en option.

![Application Streamlit : résultats sur le jeu de test](../assets/streamlit_resultats.png)
