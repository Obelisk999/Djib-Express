# 🛡️ Djib Express — Fraud Intelligence Platform · TODO de refonte MLOps

> Équipe : **Data Engineer · ML Engineer · MLOps · Product Designer · Mobile Dev · AI Agent Engineer**
> Binôme projet : **Kenedid Yacin Boulaleh** & **Abdoulrazak Houssein Mahamoud** · Encadrement : Pr. Mephu
> Légende : `[x]` fait · `[~]` partiel/à valider manuellement · `[ ]` à faire · 🎓 = lien direct avec le cours MLOps

---

## Phase 0 — Audit & cadrage (CRISP-DM → MLOps) 🎓
- [x] Lire le sujet « Projet 5 — Détection d'anomalies » (IF + OCSVM/LOF, non supervisé, visualisation)
- [x] Lire le cours *Intro to MLOps* (34 slides), le cours HTML MLOps & déploiement, le comparatif des 15 logiciels de data mining, la fiche de révision
- [x] Auditer l'existant : notebook, Streamlit, site Django « Djib Express », rapport, présentation
- [x] Lister les défauts critiques de l'existant (scoring **après** le débit, LOF évalué en fuite, secrets en clair, pas de tests, pas de versionnement) → `docs/01_audit_existant.md`
- [x] Matrice « notion du cours → implémentation dans le projet » → `docs/02_lien_cours_projet.md`
- [x] Plan de refonte détaillé en sprints → `docs/03_plan_refonte.md`

## Phase 1 — Data Engineering (pipeline de données) 🎓 *slide 12, 28*
- [x] Ingestion robuste du CSV Kaggle (séparateur `;`, `Time` mal typé, contrôle du schéma)
- [x] **Tests de données** façon Great Expectations (schéma, plages, nulls, doublons, taux de fraude) → `fraudml/validation.py`
- [x] Conversion en **Parquet** + empreinte SHA-256 = **versionnement des données** (`data/processed/manifest.json`)
- [x] Générateur de **données synthétiques Djib Express** (mobile money, Fdj) avec 12 scénarios de fraude étiquetés
- [x] Feature engineering comportemental (vélocité, z-score robuste, fan-out, pass-through, device…) = mini **feature store**
- [x] Pipeline déclaratif `dvc.yaml` + `params.yaml` (reproductibilité)

## Phase 2 — Modélisation non supervisée (exigence du sujet) 🎓 *slide 29*
- [x] Split **stratifié et temporel** train/val/test sans fuite (fit du scaler sur train seulement)
- [x] Isolation Forest (obligatoire)
- [x] One-Class SVM (approximation Nystroem + SGD pour passer à l'échelle)
- [x] Local Outlier Factor en mode `novelty=True` (corrige la fuite de l'ancien notebook)
- [x] Seuils calibrés sur la validation (budget d'alertes / précision@k) au lieu de `contamination` fixe
- [x] Métriques adaptées au déséquilibre : PR-AUC, ROC-AUC, Recall@1 %, coût métier
- [x] Benchmark supervisé (XGBoost) **uniquement comme plafond de référence**
- [x] Visualisations : PCA 2D, distributions de scores, profils d'anomalies, courbes PR
- [x] Tests de modèle : **slices** (montant, heure), **robustesse** (bruit), comportement (invariance)

## Phase 3 — Moteur de règles anti-fraude robuste 🛡️
- [x] 20 règles déclaratives YAML versionnées (vélocité, structuring, mules, ATO, SIM-swap, APP scams…)
- [x] Score hybride **règles + ML** avec décision `ALLOW / REVIEW / HOLD / BLOCK`
- [x] Scoring **avant** le débit (pré-autorisation) + mise en attente au lieu d'un blocage aveugle
- [x] Explicabilité : chaque alerte liste les règles déclenchées et la contribution ML
- [x] Tests unitaires de chaque règle

## Phase 4 — MLOps : registre, CI/CD/CT/CM 🎓 *slides 14-18, 30-32*
- [x] **Model registry** + **metadata store** (version, hash données, params, métriques, stage `staging/production`)
- [x] Promotion automatique conditionnée par des « quality gates »
- [x] **Monitoring** : data drift (PSI), model drift, taux d'alertes, latence → page Admin « MLOps »
- [x] Déploiement **Shadow** du modèle challenger + comparaison champion/challenger
- [x] Model-as-a-service (FastAPI `serving/`) + model-in-service (Django) interchangeables
- [x] Export **ONNX** du modèle (empaquetage, slide 29)
- [~] Docker (backend, serving, agent) + `docker-compose` : écrits, images non construites localement (démon Docker arrêté), le CI les construit
- [x] GitHub Actions : CI (lint + tests), CT (ré-entraînement planifié), veille agent (cron)
- [x] Rollback de modèle en une commande

## Phase 5 — Site Djib Expresse d'origine, gardé et modernisé 🎨
- [x] Applications d'origine conservées (`accounts`, `transactions`, `admin_panel`), mêmes URL, pages, textes et images
- [x] Ajout de `fraud`, `intel`, `api` + settings via variables d'environnement
- [x] Migration de données testée sur la base d'origine (comptes conservés, références `DX…` attribuées)
- [x] Identité d'origine modernisée : noir chaud, or beige, bruns ; Playfair Display + Montserrat + Share Tech Mono
- [x] Landing d'origine, auth, dashboard client, transfert avec jauge de risque en temps réel
- [x] Centre de Contrôle étendu : graphiques, alertes IA (confirmer / faux positif / escalader), règles, modèles, monitoring, veille IA, simulateur
- [x] API REST (DRF + token) consommée par Flutter
- [x] Journal des connexions / appareils (ATO, multi-comptes)
- [x] Tests Django

## Phase 6 — Application Flutter (parité avec le site) 📱
- [x] Même identité que le site (noir et or, typographies, images et logos des wallets)
- [x] Écrans : onboarding, login, inscription, dashboard, transfert, dépôt, retrait, historique, alertes, profil
- [x] Centre de Contrôle : tableau de bord, alertes IA, dépôts et retraits, utilisateurs, veille IA
- [x] Client API + stockage sécurisé du token + gestion d'erreurs
- [~] Compilation : Flutter n'est pas installé sur cette machine → `flutter pub get && flutter run` à lancer

## Phase 7 — Agent IA de veille fraude 🤖
- [x] Collecte temps réel (flux RSS/Atom de sources de cybersécurité / régulateurs)
- [x] Extraction structurée des nouvelles méthodes de fraude via Claude (fallback heuristique sans clé)
- [x] Génération de **propositions de règles** + scénarios synthétiques
- [x] Backtest automatique (garde-fou faux positifs) avant publication
- [x] Publication vers le registre de règles → apps web & mobile mises à jour à chaud
- [x] Déclenchement du ré-entraînement (Continuous Training) quand un nouveau scénario est intégré
- [x] Humain dans la boucle : validation admin des règles à fort impact

## Phase 7 bis — App Streamlit d'origine 🧪
- [x] `streamlit/app.py` repris tel quel (6 onglets, thème brun et or)
- [x] Protocole corrigé : split avant normalisation, contamination sans étiquettes, évaluation sur le test, ROC-AUC sur le score
- [x] One-Class SVM ajouté (troisième méthode du cours)

## Phase 8 — Livrables académiques 📄
- [x] 3 notebooks commentés (EDA → modèles → pipeline MLOps)
- [x] Rapport Word + PDF de 55 pages au format du rapport d'origine : même page de garde, dédicaces, sommaire, parties I à VIII (`reports/Rapport_Detection_Fraude_Bancaire_MLOps.docx`), généré par `reports/src/build_rapport.py` à partir de notre `generate_rapport.py`
- [x] Présentation de 51 diapositives au style de la présentation d'origine (fond brun, or, séparateurs « PARTIE ») (`reports/Presentation_Detection_Fraude_Djib_Express_MLOps.pptx` + PDF), générée par `reports/src/generate_pptx.py`
- [x] README, guides d'installation, documentation de chaque module

## Phase 9 — Après livraison (pour aller plus loin)
- [ ] Pousser le dépôt sur GitHub (privé) et activer Actions
- [ ] Brancher MLflow / Evidently si l'enseignant l'exige explicitement
- [ ] Tester l'app Flutter sur un vrai téléphone Android
- [ ] Remplacer SQLite par PostgreSQL en production
