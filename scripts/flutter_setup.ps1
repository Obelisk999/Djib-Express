# Prépare l'application Flutter puis l'analyse et la teste.
# Le dépôt ne contient que le code (lib/, test/, assets/) : les dossiers de
# plateforme android/ et web/ sont générés ici par `flutter create`, sans
# toucher au code existant.
#
#   .\scripts\flutter_setup.ps1
$ErrorActionPreference = "Stop"
$Mobile = Join-Path (Split-Path -Parent $PSScriptRoot) "mobile"
Set-Location $Mobile
if (-not (Get-Command flutter -ErrorAction SilentlyContinue)) { throw "Flutter introuvable dans le PATH." }

# 1. dossiers de plateforme
if (-not (Test-Path android) -or -not (Test-Path web)) {
    Write-Host "Génération des dossiers android/ et web/..." -ForegroundColor Cyan
    $hadWidgetTest = Test-Path test/widget_test.dart
    flutter create --project-name djib_express --org dj.djibexpress --platforms=android,web .
    if ($LASTEXITCODE -ne 0) { throw "flutter create a échoué" }
    # flutter create ajoute un test d'exemple (compteur) qui ne correspond pas à l'app
    if (-not $hadWidgetTest -and (Test-Path test/widget_test.dart)) { Remove-Item test/widget_test.dart }
}

# 2. Android : accès réseau + API en http (démo locale, pas de HTTPS)
$manifest = "android/app/src/main/AndroidManifest.xml"
if (Test-Path $manifest) {
    $m = Get-Content $manifest -Raw
    $changed = $false
    if ($m -notmatch 'android.permission.INTERNET') {
        $m = $m -replace '(<manifest[^>]*>)', "`$1`n    <uses-permission android:name=`"android.permission.INTERNET`"/>"
        $changed = $true
    }
    if ($m -notmatch 'usesCleartextTraffic') {
        $m = $m -replace '<application', '<application android:usesCleartextTraffic="true"'
        $changed = $true
    }
    if ($changed) { [IO.File]::WriteAllText((Join-Path $Mobile $manifest), $m, (New-Object Text.UTF8Encoding $false)); Write-Host "AndroidManifest : INTERNET + http autorisés." -ForegroundColor Cyan }
}

# 3. dépendances, analyse, tests
Write-Host "`nflutter pub get" -ForegroundColor Cyan;  flutter pub get;  if ($LASTEXITCODE -ne 0) { throw "pub get a échoué" }
Write-Host "`nflutter analyze" -ForegroundColor Cyan;  flutter analyze; $analyze = $LASTEXITCODE
Write-Host "`nflutter test" -ForegroundColor Cyan;     flutter test;    $test = $LASTEXITCODE

Write-Host ""
if ($analyze -eq 0) { Write-Host "  [ok] flutter analyze" -ForegroundColor Green } else { Write-Host "  [!!] flutter analyze : voir les messages ci-dessus" -ForegroundColor Red }
if ($test -eq 0)    { Write-Host "  [ok] flutter test" -ForegroundColor Green }    else { Write-Host "  [!!] flutter test : voir les messages ci-dessus" -ForegroundColor Red }
Write-Host "`nÉtape suivante : .\scripts\flutter_run.ps1 web   (ou emulator, device, apk)`n"
exit ($analyze + $test)
