#!/usr/bin/env bash
# Lance l'application Flutter en la branchant sur l'API Docker.
#
#   ./scripts/flutter_run.sh web        Chrome, http://localhost:5000   (API : localhost)
#   ./scripts/flutter_run.sh emulator   émulateur Android               (API : 10.0.2.2)
#   ./scripts/flutter_run.sh device     téléphone branché en USB        (API : IP du PC sur le wifi)
#   ./scripts/flutter_run.sh apk        construit un APK                (API : IP du PC sur le wifi)
#   IP=192.168.1.20 ./scripts/flutter_run.sh device    IP imposée
set -euo pipefail
cd "$(dirname "$0")/../mobile"
[ -d android ] || { echo "Lancez d'abord ./scripts/flutter_setup.sh"; exit 1; }
target=${1:-web}

ip=${IP:-}
if [ -z "$ip" ] && { [ "$target" = device ] || [ "$target" = apk ]; }; then
  ip=$(hostname -I 2>/dev/null | awk '{print $1}' || true)
  [ -z "$ip" ] && ip=$(ipconfig getifaddr en0 2>/dev/null || true)
  [ -z "$ip" ] && { echo "IP du PC introuvable : IP=192.168.x.y $0 $target"; exit 1; }
fi
case "$target" in
  web) api=http://localhost:8000/api/v1 ;;
  emulator) api=http://10.0.2.2:8000/api/v1 ;;
  device|apk) api=http://$ip:8000/api/v1 ;;
  *) echo "Cible inconnue : $target (web, emulator, device, apk)"; exit 1 ;;
esac
if [ "$target" != emulator ] && ! curl -fs -o /dev/null "$api/rules/version/"; then
  echo "Attention : $api ne répond pas (pile Docker lancée ? pare-feu ?)"
fi
echo "API utilisée par l'app : $api"
case "$target" in
  web) flutter run -d chrome --web-port 5000 --dart-define=API_BASE="$api" ;;
  emulator|device) flutter run --dart-define=API_BASE="$api" ;;
  apk) flutter build apk --release --dart-define=API_BASE="$api" && echo "APK : mobile/build/app/outputs/flutter-apk/app-release.apk" ;;
esac
