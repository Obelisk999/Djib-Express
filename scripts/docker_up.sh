#!/usr/bin/env bash
# Lance la pile Docker complète (Postgres, site Django, service de scoring, agent),
# remplit la démo et vérifie que tout répond.
#
#   ./scripts/docker_up.sh           construit et démarre
#   ./scripts/docker_up.sh --reset   repart d'une base de démo neuve
#   ./scripts/docker_up.sh --down    arrête la pile (les données restent)
#   ./scripts/docker_up.sh --logs    suit les journaux
set -euo pipefail
cd "$(dirname "$0")/.."

case "${1:-}" in
  --down) exec docker compose down ;;
  --logs) exec docker compose logs -f --tail 80 ;;
esac

lan_ip() {
  local ip=""
  if command -v hostname >/dev/null 2>&1; then ip=$(hostname -I 2>/dev/null | awk '{print $1}') || true; fi
  if [ -z "$ip" ] && command -v ipconfig >/dev/null 2>&1; then ip=$(ipconfig getifaddr en0 2>/dev/null || true); fi
  echo "$ip"
}
secret() { LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c "${1:-40}"; }
setenv() { # clé valeur : remplace la ligne ou l'ajoute
  if grep -q "^$1=" .env; then
    python3 - "$1" "$2" <<'PY'
import sys, re, pathlib
k, v = sys.argv[1], sys.argv[2]
p = pathlib.Path(".env")
p.write_text(re.sub(rf"(?m)^{re.escape(k)}=.*$", lambda m: f"{k}={v}", p.read_text(encoding="utf-8")), encoding="utf-8")
PY
  else
    printf '%s=%s\n' "$1" "$2" >> .env
  fi
}

LAN=$(lan_ip)
if [ ! -f .env ]; then
  echo "Création de .env (secrets aléatoires, réglages de démo locale)..."
  cp .env.example .env
  setenv DJANGO_SECRET_KEY "$(secret 50)"
  setenv POSTGRES_PASSWORD "$(secret 24)"
  setenv FRAUD_AGENT_TOKEN "$(secret 32)"
  hosts="localhost,127.0.0.1,10.0.2.2,web"; csrf="http://localhost:8000,http://127.0.0.1:8000"
  if [ -n "$LAN" ]; then hosts="$hosts,$LAN"; csrf="$csrf,http://$LAN:8000"; fi
  setenv DJANGO_ALLOWED_HOSTS "$hosts"
  setenv DJANGO_CSRF_TRUSTED "$csrf"
  setenv CORS_ALLOWED_ORIGINS "http://localhost:8000,http://localhost:5000,http://127.0.0.1:5000"
  setenv DJANGO_SECURE_COOKIES false
  setenv FRAUD_SERVING_MODE remote
else
  echo ".env existe déjà : conservé tel quel."
fi

echo; echo "Construction et démarrage des conteneurs (premier lancement : plusieurs minutes)..."
docker compose up --build -d

wait_url() { # url délai
  local t=0
  until curl -fs -o /dev/null "$1"; do
    sleep 3; t=$((t + 3)); [ "$t" -ge "${2:-240}" ] && return 1
  done
}
printf "Attente du service de scoring (8001)..."
if wait_url http://localhost:8001/health; then echo " ok"; else echo " pas de réponse"; docker compose logs --tail 40 serving; exit 1; fi
printf "Attente du site (8000)..."
if wait_url http://localhost:8000/api/v1/rules/version/; then echo " ok"; else echo " pas de réponse"; docker compose logs --tail 60 web; exit 1; fi

echo; echo "Remplissage de la démo..."
if [ "${1:-}" = "--reset" ]; then docker compose exec -T web python manage.py seed_demo --reset
else docker compose exec -T web python manage.py seed_demo; fi

echo; echo "Vérifications :"
fail=0
for pair in "Page d'accueil|http://localhost:8000/" "API règles (app Flutter)|http://localhost:8000/api/v1/rules/version/" \
            "Scoring /health|http://localhost:8001/health" "Scoring /docs (OpenAPI)|http://localhost:8001/docs"; do
  name=${pair%%|*}; url=${pair#*|}
  code=$(curl -s -o /dev/null -w '%{http_code}' "$url" || echo 000)
  if [ "$code" -lt 400 ] && [ "$code" != 000 ]; then printf "  [ok] %-26s %s\n" "$name" "$code"; else printf "  [!!] %-26s %s\n" "$name" "$code"; fail=$((fail + 1)); fi
done
docker compose ps

cat <<EOF

Djib Express tourne.
  Site            http://localhost:8000
  Scoring (docs)  http://localhost:8001/docs
EOF
[ -n "$LAN" ] && echo "  Sur le wifi     http://$LAN:8000   (ouvrez le port 8000 du pare-feu si besoin)"
cat <<'EOF'

Comptes de démonstration
  client   demo@djibexpress.dj   /  Demo-Djib-2026
  admin    admin@djibexpress.dj  /  Admin2024!

Arrêter :  ./scripts/docker_up.sh --down      Journaux :  ./scripts/docker_up.sh --logs
EOF
exit "$fail"
