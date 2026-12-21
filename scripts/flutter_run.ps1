# Lance l'application Flutter en la branchant sur l'API Docker.
#
#   .\scripts\flutter_run.ps1 web          Chrome, http://localhost:5000   (API : localhost)
#   .\scripts\flutter_run.ps1 emulator     émulateur Android               (API : 10.0.2.2, l'hôte vu de l'émulateur)
#   .\scripts\flutter_run.ps1 device       téléphone branché en USB        (API : IP du PC sur le wifi)
#   .\scripts\flutter_run.ps1 apk          construit un APK à installer    (API : IP du PC sur le wifi)
#   .\scripts\flutter_run.ps1 device -Ip 192.168.1.20    IP imposée
param(
    [Parameter(Position = 0)][ValidateSet("web", "emulator", "device", "apk")][string]$Target = "web",
    [string]$Ip = ""
)
$ErrorActionPreference = "Stop"
$Mobile = Join-Path (Split-Path -Parent $PSScriptRoot) "mobile"
Set-Location $Mobile
if (-not (Test-Path android)) { throw "Lancez d'abord .\scripts\flutter_setup.ps1" }

if (-not $Ip -and $Target -in @("device", "apk")) {
    $cfg = Get-NetIPConfiguration -ErrorAction SilentlyContinue |
        Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } | Select-Object -First 1
    if ($cfg) { $Ip = @($cfg.IPv4Address)[0].IPAddress }
    if (-not $Ip) { throw "IP du PC introuvable : passez -Ip 192.168.x.y" }
}

switch ($Target) {
    "web"      { $api = "http://localhost:8000/api/v1" }
    "emulator" { $api = "http://10.0.2.2:8000/api/v1" }
    default    { $api = "http://${Ip}:8000/api/v1" }
}
try { Invoke-WebRequest -Uri ($api + "/rules/version/") -UseBasicParsing -TimeoutSec 5 | Out-Null }
catch { if ($Target -ne "emulator") { Write-Host "Attention : $api ne répond pas (pile Docker lancée ? pare-feu ?)" -ForegroundColor Yellow } }

Write-Host "API utilisée par l'app : $api" -ForegroundColor Cyan
switch ($Target) {
    "web"      { flutter run -d chrome --web-port 5000 --dart-define=API_BASE=$api }
    "emulator" { flutter run --dart-define=API_BASE=$api }
    "device"   { flutter run --dart-define=API_BASE=$api }
    "apk"      {
        flutter build apk --release --dart-define=API_BASE=$api
        if ($LASTEXITCODE -eq 0) { Write-Host "`nAPK : mobile\build\app\outputs\flutter-apk\app-release.apk" -ForegroundColor Green }
    }
}
