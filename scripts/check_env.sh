#!/usr/bin/env bash
# Vérifie les outils nécessaires sur ce PC.  Usage :  ./scripts/check_env.sh
ok=1
tool() { # nom commande obligatoire(1/0)
  if command -v "$2" >/dev/null 2>&1; then
    printf "  [ok]  %-16s %s\n" "$1" "$("$2" --version 2>&1 | head -n1)"
  elif [ "$3" = 1 ]; then
    printf "  [!!]  %-16s introuvable (obligatoire)\n" "$1"; ok=0
  else
    printf "  [--]  %-16s introuvable (facultatif)\n" "$1"
  fi
}
echo; echo "Djib Express : vérification de l'environnement"; echo
tool Git git 1
tool Docker docker 1
tool Python python3 0
tool Flutter flutter 0
if command -v docker >/dev/null 2>&1; then
  if docker compose version >/dev/null 2>&1; then echo "  [ok]  docker compose   $(docker compose version --short)"; else echo "  [!!]  docker compose   plugin absent"; ok=0; fi
  if docker info >/dev/null 2>&1; then echo "  [ok]  moteur Docker    démarré"; else echo "  [!!]  moteur Docker    arrêté : démarrez Docker puis relancez"; ok=0; fi
fi
if command -v flutter >/dev/null 2>&1; then
  echo; echo "flutter doctor (résumé) :"; flutter doctor 2>&1 | grep '^\[' | sed 's/^/  /'
  echo; echo "Appareils Flutter :"; flutter devices 2>&1 | tail -n +2 | sed 's/^/  /'
fi
if [ "$ok" = 1 ]; then echo; echo "Tout est prêt. Étape suivante : ./scripts/docker_up.sh"; exit 0; fi
echo; echo "Il manque des éléments obligatoires (voir ci-dessus)."; exit 1
