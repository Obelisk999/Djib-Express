# Partie Python hors Docker : environnement virtuel, installation, tests,
# analyse statique, puis (facultatif) entraînement et interface MLflow.
#
#   .\scripts\python_check.ps1            installe + tests + lint
#   .\scripts\python_check.ps1 -Train     + données + entraînement (MLflow, porte de qualité)
#   .\scripts\python_check.ps1 -MlflowUi  ouvre l'interface MLflow sur http://127.0.0.1:5001
param([switch]$Train, [switch]$MlflowUi)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:PYTHONPATH = "$Root\ml;$Root"

if (-not (Test-Path .venv)) { Write-Host "Création de .venv..." -ForegroundColor Cyan; python -m venv .venv }
$py = Join-Path $Root ".venv\Scripts\python.exe"

if ($MlflowUi) {
    if (-not (Test-Path ml/mlflow.db)) { Write-Host "ml/mlflow.db absent : lancez d'abord -Train." -ForegroundColor Yellow; exit 1 }
    & $py -m mlflow ui --backend-store-uri sqlite:///ml/mlflow.db --port 5001; exit 0
}

Write-Host "Installation des dépendances..." -ForegroundColor Cyan
& $py -m pip install --upgrade pip -q
& $py -m pip install -q -e "ml[train,dev,tracking]" -r backend/requirements.txt -r serving/requirements.txt -r agent/requirements.txt
if ($LASTEXITCODE -ne 0) { throw "pip install a échoué" }

$res = @{}
Write-Host "`nTests ML + scoring + agent" -ForegroundColor Cyan
& $py -m pytest ml serving agent -q; $res["pytest ml/serving/agent"] = $LASTEXITCODE
Write-Host "`nTests du site Django" -ForegroundColor Cyan
Push-Location backend; & $py manage.py test webtests; $res["django webtests"] = $LASTEXITCODE; Pop-Location
Write-Host "`nAnalyse statique (ruff)" -ForegroundColor Cyan
& $py -m ruff check ml agent serving backend --exclude "*/migrations/*"; $res["ruff"] = $LASTEXITCODE

if ($Train) {
    if (-not (Test-Path data/raw/creditcard.csv)) {
        Write-Host "`ndata/raw/creditcard.csv absent : téléchargez le jeu Kaggle « Credit Card Fraud Detection »" -ForegroundColor Yellow
        Write-Host "et placez-le dans data/raw/ (voir data/raw/README.md). Entraînement ignoré." -ForegroundColor Yellow
    } else {
        Write-Host "`nDonnées + entraînement (MLflow : ml/mlflow.db)" -ForegroundColor Cyan
        Push-Location ml
        & $py -m fraudml.data; & $py -m fraudml.synthetic; & $py -m fraudml.train all; $res["entraînement"] = $LASTEXITCODE
        Pop-Location
    }
}

Write-Host "`nRésumé :" -ForegroundColor Cyan
$fail = 0
foreach ($k in $res.Keys) {
    if ($res[$k] -eq 0) { Write-Host "  [ok] $k" -ForegroundColor Green } else { Write-Host "  [!!] $k" -ForegroundColor Red; $fail++ }
}
exit $fail
