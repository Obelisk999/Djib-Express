# Lance la pile Docker complète (Postgres, site Django, service de scoring, agent),
# remplit la démo et vérifie que tout répond.
#
#   .\scripts\docker_up.ps1            construit et démarre
#   .\scripts\docker_up.ps1 -Reset     repart d'une base de démo neuve
#   .\scripts\docker_up.ps1 -Down      arrête la pile (les données restent)
#   .\scripts\docker_up.ps1 -Logs      suit les journaux
param([switch]$Reset, [switch]$Down, [switch]$Logs)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if ($Down) { docker compose down; exit $LASTEXITCODE }
if ($Logs) { docker compose logs -f --tail 80; exit 0 }

function Get-LanIp {
    # carte réseau active qui a une passerelle (wifi ou ethernet)
    $cfg = Get-NetIPConfiguration -ErrorAction SilentlyContinue |
        Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } | Select-Object -First 1
    if ($cfg) { return @($cfg.IPv4Address)[0].IPAddress } else { return "" }
}
function New-Secret([int]$n = 48) {
    $bytes = New-Object byte[] $n
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return ([Convert]::ToBase64String($bytes) -replace '[+/=]', '').Substring(0, [Math]::Min($n, 40))
}
function Set-EnvLine([string]$text, [string]$key, [string]$value) {
    if ($text -match "(?m)^$key=") { return ($text -replace "(?m)^$key=.*$", "$key=$value") }
    return ($text.TrimEnd() + "`n$key=$value`n")
}

# 1. .env : créé à partir de .env.example, avec des secrets aléatoires
$lan = Get-LanIp
if (-not (Test-Path .env)) {
    Write-Host "Création de .env (secrets aléatoires, réglages de démo locale)..." -ForegroundColor Cyan
    $e = Get-Content .env.example -Raw
    $e = Set-EnvLine $e "DJANGO_SECRET_KEY" (New-Secret 50)
    $e = Set-EnvLine $e "POSTGRES_PASSWORD" (New-Secret 24)
    $e = Set-EnvLine $e "FRAUD_AGENT_TOKEN" (New-Secret 32)
    $hosts = "localhost,127.0.0.1,10.0.2.2,web"; if ($lan) { $hosts += ",$lan" }
    $csrf = "http://localhost:8000,http://127.0.0.1:8000"; if ($lan) { $csrf += ",http://${lan}:8000" }
    $e = Set-EnvLine $e "DJANGO_ALLOWED_HOSTS" $hosts
    $e = Set-EnvLine $e "DJANGO_CSRF_TRUSTED" $csrf
    # l'app Flutter en version web tourne sur http://localhost:5000 (voir flutter_run)
    $e = Set-EnvLine $e "CORS_ALLOWED_ORIGINS" "http://localhost:8000,http://localhost:5000,http://127.0.0.1:5000"
    # démo en http sur le réseau local : cookies non « Secure » (à remettre à true derrière HTTPS)
    $e = Set-EnvLine $e "DJANGO_SECURE_COOKIES" "false"
    $e = Set-EnvLine $e "FRAUD_SERVING_MODE" "remote"
    [IO.File]::WriteAllText((Join-Path $Root ".env"), $e, (New-Object Text.UTF8Encoding $false))
} else {
    Write-Host ".env existe déjà : conservé tel quel." -ForegroundColor DarkGray
}

# 2. construction + démarrage
Write-Host "`nConstruction et démarrage des conteneurs (premier lancement : plusieurs minutes)..." -ForegroundColor Cyan
docker compose up --build -d
if ($LASTEXITCODE -ne 0) { throw "docker compose up a échoué" }

# 3. attente des services
function Wait-Url([string]$url, [int]$timeout = 240) {
    $t0 = Get-Date
    while (((Get-Date) - $t0).TotalSeconds -lt $timeout) {
        try { $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5; if ($r.StatusCode -lt 500) { return $true } } catch { }
        Start-Sleep -Seconds 3
    }
    return $false
}
Write-Host "Attente du service de scoring (8001)..." -NoNewline
if (Wait-Url "http://localhost:8001/health") { Write-Host " ok" -ForegroundColor Green } else { Write-Host " pas de réponse" -ForegroundColor Red; docker compose logs --tail 40 serving; exit 1 }
Write-Host "Attente du site (8000)..." -NoNewline
if (Wait-Url "http://localhost:8000/api/v1/rules/version/") { Write-Host " ok" -ForegroundColor Green } else { Write-Host " pas de réponse" -ForegroundColor Red; docker compose logs --tail 60 web; exit 1 }

# 4. données de démonstration
Write-Host "`nRemplissage de la démo..." -ForegroundColor Cyan
if ($Reset) { docker compose exec -T web python manage.py seed_demo --reset }
else { docker compose exec -T web python manage.py seed_demo }

# 5. vérifications de fumée
Write-Host "`nVérifications :" -ForegroundColor Cyan
$checks = @(
    @{ n = "Page d'accueil";           u = "http://localhost:8000/" },
    @{ n = "API règles (app Flutter)"; u = "http://localhost:8000/api/v1/rules/version/" },
    @{ n = "Scoring /health";          u = "http://localhost:8001/health" },
    @{ n = "Scoring /docs (OpenAPI)";  u = "http://localhost:8001/docs" }
)
$fail = 0
foreach ($c in $checks) {
    try { $r = Invoke-WebRequest -Uri $c.u -UseBasicParsing -TimeoutSec 10; Write-Host ("  [ok] {0,-26} {1}" -f $c.n, $r.StatusCode) -ForegroundColor Green }
    catch { Write-Host ("  [!!] {0,-26} {1}" -f $c.n, $_.Exception.Message) -ForegroundColor Red; $fail++ }
}
docker compose ps

Write-Host @"

Djib Express tourne.
  Site            http://localhost:8000
  Scoring (docs)  http://localhost:8001/docs
"@ -ForegroundColor Green
if ($lan) { Write-Host "  Sur le wifi     http://${lan}:8000   (autorisez le port 8000 dans le pare-feu si besoin)" -ForegroundColor Green }
Write-Host @"

Comptes de démonstration
  client   demo@djibexpress.dj   /  Demo-Djib-2026
  admin    admin@djibexpress.dj  /  Admin2024!

Arrêter :  .\scripts\docker_up.ps1 -Down      Journaux :  .\scripts\docker_up.ps1 -Logs
"@
exit $fail
