# 05 — Architecture et déploiement

## Vue d'ensemble

```
                ┌───────────────────────── Clients ─────────────────────────┐
                │  Navigateur (site Django)          App Flutter (mobile)    │
                └───────────────┬───────────────────────────┬───────────────┘
                                │ HTML + /api/v1 (session)  │ /api/v1 (jeton, X-Device-Id)
                                ▼                           ▼
┌──────────────────────────── backend/ (Django 6 + DRF) ─────────────────────────────┐
│ accounts  transactions  admin_panel   (applis d'origine)  + fraud  intel  api       │
│                                                                                      │
│  transfert ──► fraud.services.score_operation ──► décision AVANT le débit            │
│                    │ features (historique client en base)                            │
│                    ├─ mode « local »  : FraudScorer en mémoire (model-in-service)     │
│                    └─ mode « remote » : POST serving:/v1/score (model-as-a-service)   │
│                                                                                      │
│  RuleSetVersion (règles versionnées)   RiskAssessment   AnomalyAlert   ThreatIntel   │
└──────────────┬──────────────────────────────────────────────▲────────────────────────┘
               │ GET /api/v1/agent/… (X-Agent-Token)           │ POST propositions + backtest
               ▼                                               │
┌──── serving/ (FastAPI) ────┐                       ┌──── agent/ (veille IA) ────┐
│ /v1/score  /v1/lab/kaggle  │                       │ RSS ─► Claude / heuristique │
│ ONNX + registre de modèles │                       │ ─► règle DSL ─► backtest    │
│ rafraîchit les règles 30 s │                       │ ─► demande de CT            │
└────────────▲───────────────┘                       └─────────────┬──────────────┘
             │ charge la version « production »                    │ ct_request.json
┌────────────┴──────────── ml/ (fraudml) ──────────────────────────▼────────────────┐
│ data → validation → features → train (IF / OCSVM / LOF) → evaluate → quality gates │
│ → registry (staging / production / archived) → export ONNX → monitoring (PSI)      │
└────────────────────────────────────────────────────────────────────────────────────┘
```

## Le site d'origine et ce qui s'y branche

| Application Django | Origine | Rôle |
|---|---|---|
| `accounts` | projet d'origine | utilisateurs à identifiant `DjibXXXXX`, inscription, connexion, profil ; ajout : appareils et journal de connexions |
| `transactions` | projet d'origine | transferts, dépôts (capture du paiement), retraits, historique, `AnomalyAlert` ; ajout : référence `DX…`, statut, fonds réservés |
| `admin_panel` | projet d'origine | Centre de Contrôle : dépôts, retraits, utilisateurs, alertes ; ajout : règles, modèles, monitoring, veille, simulateur |
| `fraud` | ajoutée | moteur : features, 21 règles versionnées, appel du modèle, décision, liste de surveillance |
| `intel` | ajoutée | menaces collectées et règles proposées par l'agent de veille |
| `api` | ajoutée | API REST v1 pour l'app Flutter et la jauge en direct du site |

`transactions/services.py` est le seul endroit où l'argent bouge. Toute opération y passe dans une transaction
SQL, avec un verrou sur les soldes (`select_for_update`) et un score calculé **avant** le débit.

## Les deux modes de service (cours : *model-in-service* et *model-as-a-service*)

| | `FRAUD_SERVING_MODE=local` | `FRAUD_SERVING_MODE=remote` |
|---|---|---|
| Où tourne le modèle | dans le processus Django | dans le conteneur `serving` |
| Latence | environ 20 ms (p50 mesurée) | plus un aller-retour HTTP |
| Mise à jour du modèle | redémarrage du web | `POST /admin/reload` sans couper le site |
| Mise à l'échelle | avec le site | indépendante (CPU dédié) |
| Usage | développement, démo | `docker-compose`, production |

Si le service distant ne répond pas, Django retombe automatiquement sur le scoring local. Une panne du modèle ne bloque pas les
paiements : les règles restent appliquées.

## Déploiements progressifs

* **Shadow.** La version en *staging* du registre (le *challenger*) est chargée automatiquement à côté du
  champion. Elle score chaque opération sans décider. La page *Monitoring* affiche l'écart moyen et le taux d'accord.
* **Champion / candidate.** `registry.champion_challenger` archive une version qui échoue à la porte de qualité
  (`fraudml/gates.py`). Une version qui la franchit devient **candidate** (*staging*, `validation_status=pending`).
  La mise en production exige une approbation documentée : `registry.promote` (approbateur + justification) ou
  le bouton « Promouvoir ». L'alias MLflow `champion` suit (voir `docs/07_application_cours.md`).
* **Rollback.** Pour un modèle : `python -m fraudml.registry rollback djib-behavior`, ou le bouton de la page
  *Modèles*. Pour les règles : le bouton « Revenir à cette version » de la page *Règles*.

## Pipelines CI / CD / CT / CM (`.github/workflows/`)

| Workflow | Déclencheur | Ce qu'il fait |
|---|---|---|
| `ci.yml` | chaque push / PR | ruff, tests `ml` + `backend` + `serving` + `agent`, contrôle des métriques du registre (rappel hybride ≥ 0,60), build des 3 images Docker |
| `ct.yml` | hebdomadaire, changement des features / données / règles / params, ou demande de l'agent | régénère les données, réentraîne, applique les *quality gates*, ouvre une PR avec le modèle en *staging* |
| `agent.yml` | à la demande (planification horaire suspendue tant que les secrets ne sont pas définis) | exécute l'agent de veille ; s'il demande un ré-entraînement, déclenche `ct.yml` |

La surveillance continue (CM) est assurée par la page *MLOps → Monitoring* du Centre de Contrôle : PSI par feature,
taux d'alerte, latence p50 / p95, précision des alertes tranchées par les administrateurs, accord du modèle *shadow*.

## Conteneurs (`docker-compose.yml`)

| Service | Image | Rôle |
|---|---|---|
| `db` | `postgres:17` | base de production |
| `serving` | `infra/docker/Dockerfile.serving` | FastAPI + modèles du registre |
| `web` | `infra/docker/Dockerfile.backend` | Django + gunicorn + whitenoise, `FRAUD_SERVING_MODE=remote` |
| `agent` | `infra/docker/Dockerfile.agent` | veille en boucle (`--watch 60`) |

Les images partent de `python:3.13-slim` et tournent avec un utilisateur non root.
Les secrets sont lus uniquement depuis les variables d'environnement (`.env.example`).

> **État de vérification.** L'image de scoring a été construite et testée (`scripts/smoke.sh`), et le CI construit les trois
> images à chaque push. La pile `docker-compose.yml` complète n'a pas encore été démarrée de bout en bout.

## Versionnement des artefacts

* **Code** : git.
* **Données** : empreinte SHA-256 dans `data/processed/manifest.json`, et pipeline `ml/dvc.yaml`.
  Les données brutes ne sont pas dans git.
* **Modèles** : `ml/registry/` (index JSON, un dossier par version, fiche modèle). Pour ce projet académique, le
  registre (environ 18 Mo) est **commité dans git** pour que le dépôt fonctionne dès le clonage. En production, on
  le placerait sur un stockage distant DVC (S3 / MinIO) ou dans un registre MLflow, et git ne garderait que les pointeurs.
* **Règles** : table `RuleSetVersion` (historique complet, auteur, motif), exportable en YAML.

## Sécurité

* Les mots de passe sont hachés par Django (PBKDF2). Les jetons d'API sont gardés dans le stockage chiffré du téléphone.
* L'agent a son propre jeton de service (`X-Agent-Token`), sans compte utilisateur. Il ne peut que proposer.
* Le Centre de Contrôle est réservé aux administrateurs (`is_admin` d'origine ou `is_staff`). Toutes les décisions
  (alerte tranchée, dépôt validé, compte bloqué) sont horodatées avec leur auteur.
* Les règles proposées par une IA passent par un DSL sans exécution de code, sont filtrées puis rejouées.
