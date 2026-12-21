#!/usr/bin/env bash
# Tout en une fois : vérification, pile Docker, Flutter (analyse + tests), app web.
#
#   ./scripts/run_all.sh               Docker + Flutter + app web
#   ./scripts/run_all.sh emulator      app sur l'émulateur Android
#   ./scripts/run_all.sh none          sans lancer l'app
#   WITH_PYTHON=1 ./scripts/run_all.sh  + tests Python hors Docker
set -uo pipefail
S=$(dirname "$0")
target=${1:-web}
"$S/check_env.sh" || exit 1
"$S/docker_up.sh" || { echo "La pile Docker a des erreurs (voir ci-dessus)."; exit 1; }
[ "${WITH_PYTHON:-0}" = 1 ] && "$S/python_check.sh"
if command -v flutter >/dev/null 2>&1; then
  "$S/flutter_setup.sh"
  [ "$target" != none ] && "$S/flutter_run.sh" "$target"
else
  echo "Flutter absent : seule la partie web/Docker a été lancée."
fi
