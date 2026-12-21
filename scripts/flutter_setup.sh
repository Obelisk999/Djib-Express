#!/usr/bin/env bash
# Prépare l'application Flutter puis l'analyse et la teste.
# Le dépôt ne contient que le code (lib/, test/, assets/) : les dossiers android/
# et web/ sont générés ici par `flutter create`, sans toucher au code existant.
set -uo pipefail
cd "$(dirname "$0")/../mobile"
command -v flutter >/dev/null 2>&1 || { echo "Flutter introuvable dans le PATH."; exit 1; }

if [ ! -d android ] || [ ! -d web ]; then
  echo "Génération des dossiers android/ et web/..."
  had_widget_test=0; [ -f test/widget_test.dart ] && had_widget_test=1
  flutter create --project-name djib_express --org dj.djibexpress --platforms=android,web . || exit 1
  # flutter create ajoute un test d'exemple (compteur) qui ne correspond pas à l'app
  if [ "$had_widget_test" = 0 ] && [ -f test/widget_test.dart ]; then rm -f test/widget_test.dart; fi
fi

manifest=android/app/src/main/AndroidManifest.xml
if [ -f "$manifest" ]; then
  python3 - "$manifest" <<'PY'
import re, sys, pathlib
p = pathlib.Path(sys.argv[1]); m = p.read_text(encoding="utf-8"); before = m
if "android.permission.INTERNET" not in m:
    m = re.sub(r"(<manifest[^>]*>)", r'\1\n    <uses-permission android:name="android.permission.INTERNET"/>', m, count=1)
if "usesCleartextTraffic" not in m:
    m = m.replace("<application", '<application android:usesCleartextTraffic="true"', 1)
if m != before:
    p.write_text(m, encoding="utf-8"); print("AndroidManifest : INTERNET + http autorisés.")
PY
fi

echo; echo "flutter pub get"; flutter pub get || exit 1
echo; echo "flutter analyze"; flutter analyze; a=$?
echo; echo "flutter test"; flutter test; t=$?
echo
[ "$a" = 0 ] && echo "  [ok] flutter analyze" || echo "  [!!] flutter analyze : voir les messages ci-dessus"
[ "$t" = 0 ] && echo "  [ok] flutter test" || echo "  [!!] flutter test : voir les messages ci-dessus"
echo; echo "Étape suivante : ./scripts/flutter_run.sh web   (ou emulator, device, apk)"
exit $((a + t))
