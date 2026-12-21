# Vérifie les outils nécessaires sur ce PC.  Usage :  .\scripts\check_env.ps1
$ErrorActionPreference = "Continue"
$ok = $true

function Test-Tool($name, $cmd, $versionArgs, $required) {
    $c = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($c) {
        $v = (& $cmd @versionArgs 2>&1 | Select-Object -First 1)
        Write-Host ("  [ok]  {0,-16} {1}" -f $name, $v) -ForegroundColor Green
    } elseif ($required) {
        Write-Host ("  [!!]  {0,-16} introuvable (obligatoire)" -f $name) -ForegroundColor Red
        $script:ok = $false
    } else {
        Write-Host ("  [--]  {0,-16} introuvable (facultatif)" -f $name) -ForegroundColor Yellow
    }
}

Write-Host "`nDjib Express : vérification de l'environnement`n" -ForegroundColor Cyan
Test-Tool "Git" "git" @("--version") $true
Test-Tool "Docker" "docker" @("--version") $true
Test-Tool "Python" "python" @("--version") $false
Test-Tool "Flutter" "flutter" @("--version") $false

if (Get-Command docker -ErrorAction SilentlyContinue) {
    docker compose version *> $null
    if ($LASTEXITCODE -eq 0) { Write-Host "  [ok]  docker compose   $(docker compose version --short)" -ForegroundColor Green }
    else { Write-Host "  [!!]  docker compose   plugin absent" -ForegroundColor Red; $ok = $false }
    docker info *> $null
    if ($LASTEXITCODE -eq 0) { Write-Host "  [ok]  moteur Docker    démarré" -ForegroundColor Green }
    else { Write-Host "  [!!]  moteur Docker    arrêté : lancez Docker Desktop puis relancez ce script" -ForegroundColor Red; $ok = $false }
}

if (Get-Command flutter -ErrorAction SilentlyContinue) {
    Write-Host "`nflutter doctor (résumé) :" -ForegroundColor Cyan
    flutter doctor 2>&1 | Select-String -Pattern "^\[" | ForEach-Object { Write-Host "  $_" }
    Write-Host "`nAppareils Flutter disponibles :" -ForegroundColor Cyan
    flutter devices 2>&1 | Select-Object -Skip 1 | ForEach-Object { Write-Host "  $_" }
}

foreach ($p in 8000, 8001) {
    $busy = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
    if ($busy) { Write-Host "  [!!]  port $p déjà utilisé (processus $($busy[0].OwningProcess))" -ForegroundColor Yellow }
}

if ($ok) { Write-Host "`nTout est prêt. Étape suivante : .\scripts\docker_up.ps1`n" -ForegroundColor Green; exit 0 }
Write-Host "`nIl manque des éléments obligatoires (voir ci-dessus).`n" -ForegroundColor Red; exit 1
