# 03 — Plan de refonte

## Vision
Passer d'un **notebook et d'un site qui ne se parlent pas** à une **plateforme de lutte anti-fraude** pour un portefeuille mobile djiboutien. Elle repose sur quatre briques :
1. Un **pipeline ML reproductible** qui répond au sujet (non supervisé, IF + OCSVM + LOF, comparaison, visualisation).
2. Un **moteur hybride règles + ML** qui score chaque transaction *avant* le débit.
3. Une **boucle MLOps complète** : registre, monitoring, *shadow*, ré-entraînement, rollback.
4. Un **agent IA de veille** qui lit les nouvelles méthodes de fraude et fait évoluer règles et modèles, sous contrôle humain.

## Architecture cible

```mermaid
flowchart LR
  subgraph Sources
    K[Kaggle creditcard.csv]
    S[Générateur synthétique Djib]
    W[Flux web / RSS fraude]
  end
  subgraph ML["ml/ — paquet fraudml"]
    V[validation.py<br/>tests de données]
    F[features.py<br/>feature store]
    T[train.py<br/>IF · OCSVM · LOF]
    E[evaluate.py<br/>slices · robustesse]
    R[(registry/<br/>model registry +<br/>metadata store)]
  end
  subgraph Agent["agent/ — veille IA"]
    C[collecte] --> X[extraction Claude] --> P[propositions de règles] --> B[backtest]
  end
  subgraph Prod
    D[Django backend<br/>web + API REST]
    FA[FastAPI serving<br/>model-as-a-service]
    M[Flutter mobile]
    MON[Monitoring<br/>PSI · alertes · shadow]
  end
  K --> V --> F --> T --> E --> R
  S --> V
  W --> C
  B -->|règles validées| D
  B -->|nouveau scénario| S
  R -->|modèle production| D
  R --> FA
  D <-->|REST + token| M
  D --> MON -->|drift → CT| T
```

## Sprints

| Sprint | Rôle principal | Livrables |
|---|---|---|
| **S0 — Audit** | Tous | Audit, lien avec le cours, ce plan, `TODO.md` |
| **S1 — Data** | Data Engineer | Ingestion, validation, Parquet, manifeste, générateur synthétique, features |
| **S2 — Modèles** | ML Engineer | IF, OCSVM, LOF (novelty), calibration des seuils, benchmark XGBoost, figures, tests de modèle |
| **S3 — Règles** | ML + métier | 20 règles YAML, moteur, score hybride, tests |
| **S4 — MLOps** | MLOps | Registre, model card, ONNX, drift, shadow, Docker, GitHub Actions, FastAPI |
| **S5 — Web** | Designer + backend | Modernisation du site d'origine (mêmes pages et textes), Centre de Contrôle étendu, API |
| **S6 — Mobile** | Mobile dev | Application Flutter en parité avec le site |
| **S7 — Agent** | AI Engineer | Veille, extraction, propositions, backtest, publication, CT |
| **S8 — Livrables** | Tous | Notebooks, rapport PDF (4 à 7 p.), rapport technique, présentation |

## Choix structurants (et pourquoi)

| Décision | Alternative écartée | Raison |
|---|---|---|
| Deux familles de modèles : **Kaggle** (V1 à V28, exigence académique) et **comportemental Djib** (features de l'appli) | Brancher le modèle Kaggle sur l'appli | Les features PCA V1 à V28 n'existent pas dans un portefeuille. Les brancher serait un *training/serving skew* garanti. |
| Seuil choisi par **budget d'alertes** sur la validation | `contamination` égal au vrai taux | Pas de fuite des labels dans l'entraînement, et le seuil correspond à la capacité de l'équipe de contrôle |
| OCSVM via **Nystroem + SGDOneClassSVM** | `OneClassSVM` à noyau RBF exact | Le RBF exact est en O(n²) et inutilisable sur 200 000 lignes |
| LOF `novelty=True` entraîné sur des données **normales** | LOF entraîné sur un échantillon enrichi en fraudes | Corrige la fuite et permet de scorer de nouvelles transactions |
| Décision `HOLD` (transaction gelée) | Blocage automatique du compte | IA à haut risque : un humain reste dans la boucle |
| SQLite en dev, PostgreSQL en Docker | — | Simplicité locale, robustesse en production |
| Registre maison compatible MLflow | MLflow serveur | Aucune infrastructure à maintenir pour un projet de Master, et les mêmes concepts |
