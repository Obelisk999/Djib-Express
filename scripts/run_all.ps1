# Tout en une fois : vérification, pile Docker, application Flutter (analyse + tests),
# puis lancement de l'app en version web.
#
#   .\scripts\run_all.ps1                  Docker + Flutter + app web
#   .\scripts\run_all.ps1 -WithPython      + tests Python hors Docker
#   .\scripts\run_all.ps1 -Target emulator lance l'app sur l'émulateur Android
param([ValidateSet("web", "emulator", "device", "apk", "none")][string]$Target = "web", [switch]$WithPython)
$ErrorActionPreference = "Stop"
$S = $PSScriptRoot

& "$S\check_env.ps1";  if ($LASTEXITCODE -ne 0) { exit 1 }
& "$S\docker_up.ps1";  if ($LASTEXITCODE -ne 0) { Write-Host "La pile Docker a des erreurs (voir ci-dessus)." -ForegroundColor Red; exit 1 }
if ($WithPython) { & "$S\python_check.ps1" }
if (Get-Command flutter -ErrorAction SilentlyContinue) {
    & "$S\flutter_setup.ps1"
    if ($Target -ne "none") { & "$S\flutter_run.ps1" $Target }
} else {
    Write-Host "Flutter absent : seule la partie web/Docker a été lancée." -ForegroundColor Yellow
}
