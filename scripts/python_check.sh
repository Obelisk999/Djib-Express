#!/usr/bin/env bash
# Partie Python hors Docker : environnement virtuel, installation, tests, lint,
# puis (facultatif) entraînement et interface MLflow.
#
#   ./scripts/python_check.sh            installe + tests + lint
#   ./scripts/python_check.sh --train    + données + entraînement (MLflow, porte de qualité)
#   ./scripts/python_check.sh --mlflow   interface MLflow sur http://127.0.0.1:5001
set -o pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
export PYTHONPATH="$ROOT/ml:$ROOT"
[ -d .venv ] || { echo "Création de .venv..."; python3 -m venv .venv; }
if [ -x .venv/bin/python ]; then PY=$ROOT/.venv/bin/python; else PY=$ROOT/.venv/Scripts/python.exe; fi

if [ "${1:-}" = --mlflow ]; then
  [ -f ml/mlflow.db ] || { echo "ml/mlflow.db absent : lancez d'abord --train."; exit 1; }
  exec "$PY" -m mlflow ui --backend-store-uri sqlite:///ml/mlflow.db --port 5001
fi

echo "Installation des dépendances..."
"$PY" -m pip install -q --upgrade pip
"$PY" -m pip install -q -e "ml[train,dev,tracking]" -r backend/requirements.txt -r serving/requirements.txt -r agent/requirements.txt || exit 1

fail=0
run() { echo; echo "$1"; shift; if "$@"; then ok+=("$label"); else fail=$((fail + 1)); bad+=("$label"); fi; }
ok=(); bad=()
label="pytest ml/serving/agent"; run "Tests ML + scoring + agent" "$PY" -m pytest ml serving agent -q
label="django webtests";         run "Tests du site Django" bash -c "cd backend && '$PY' manage.py test webtests"
label="ruff";                    run "Analyse statique (ruff)" "$PY" -m ruff check ml agent serving backend --exclude "*/migrations/*"

if [ "${1:-}" = --train ]; then
  if [ ! -f data/raw/creditcard.csv ]; then
    echo; echo "data/raw/creditcard.csv absent : téléchargez le jeu Kaggle « Credit Card Fraud Detection »"
    echo "et placez-le dans data/raw/ (voir data/raw/README.md). Entraînement ignoré."
  else
    label="entraînement"; run "Données + entraînement (MLflow : ml/mlflow.db)" bash -c "cd ml && '$PY' -m fraudml.data && '$PY' -m fraudml.synthetic && '$PY' -m fraudml.train all"
  fi
fi

echo; echo "Résumé :"
for x in "${ok[@]}"; do echo "  [ok] $x"; done
for x in "${bad[@]}"; do echo "  [!!] $x"; done
exit "$fail"
