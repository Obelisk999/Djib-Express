# Raccourcis du projet (Git Bash / Linux / macOS).  make help
PY ?= python
export PYTHONPATH := $(CURDIR)/ml:$(CURDIR)

help:            ## Liste des commandes
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install:         ## Installe tout (ML + web + scoring + agent + dev)
	$(PY) -m pip install -e "ml[train,dev,tracking]" -r backend/requirements.txt -r serving/requirements.txt -r agent/requirements.txt

data:            ## Valide et prépare Kaggle + génère les données Djib synthétiques
	cd ml && $(PY) -m fraudml.data && $(PY) -m fraudml.synthetic

train:           ## Entraîne, évalue, porte de qualité, manifeste + MLflow, version candidate
	cd ml && $(PY) -m fraudml.train all

test:            ## Tous les tests (ML, backend, scoring, agent)
	cd ml && $(PY) -m pytest -q
	cd backend && $(PY) manage.py test webtests
	$(PY) -m pytest -q serving/tests agent/tests

lint:            ## Analyse statique
	ruff check ml agent serving backend --exclude "*/migrations/*"

demo:            ## Base de démonstration + serveur sur http://127.0.0.1:8000
	cd backend && $(PY) manage.py migrate && $(PY) manage.py seed_demo --reset && $(PY) manage.py runserver

serve:           ## Service de scoring sur http://127.0.0.1:8001/docs
	uvicorn serving.app:app --port 8001

agent:           ## Une passe de l'agent de veille (flux hors-ligne de démonstration)
	$(PY) -m agent run --offline

up:              ## Pile complète Docker (Postgres, web, scoring, agent)
	docker compose up --build

.PHONY: help install data train test lint demo serve agent up repro mlflow-ui
repro:           ## Rejoue le pipeline DVC (seules les étapes modifiées)
	cd ml && dvc repro

mlflow-ui:       ## Interface MLflow (runs, registre, alias)
	$(PY) -m mlflow ui --backend-store-uri sqlite:///ml/mlflow.db

