#!/usr/bin/env bash
# Test de fumée de l'image du service de scoring (TP 6) :
#   lance l'image, attend /health avec un délai borné, appelle /v1/lab/kaggle,
#   vérifie qu'un corps invalide est refusé (422), puis supprime le conteneur,
#   même en cas d'échec (trap).
#
#   bash scripts/smoke.sh djib-serving:candidate [port]
set -euo pipefail

IMAGE=${1:-djib-serving:candidate}
PORT=${2:-18001}
NAME=djib-smoke-$$
TIMEOUT=${SMOKE_TIMEOUT:-90}

cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; }
trap cleanup EXIT

echo "== Démarrage de $IMAGE sur 127.0.0.1:$PORT"
docker run -d --name "$NAME" -p "127.0.0.1:$PORT:8001" "$IMAGE" >/dev/null

echo "== Attente de /health (au plus ${TIMEOUT} s)"
for i in $(seq 1 "$TIMEOUT"); do
  if body=$(curl -sf "http://127.0.0.1:$PORT/health") && echo "$body" | grep -q '"status":"ok"'; then
    echo "   prêt en ${i} s : $body"; break
  fi
  if [ "$i" -eq "$TIMEOUT" ]; then echo "ÉCHEC : /health ne répond pas"; docker logs "$NAME" | tail -30; exit 1; fi
  sleep 1
done

V="[$(printf '0.0,%.0s' $(seq 1 27))0.0]"   # 28 composantes, sans dépendre de Python sur l'hôte
echo "== Requête nominale"
curl -sf -X POST "http://127.0.0.1:$PORT/v1/lab/kaggle" -H 'Content-Type: application/json' \
     -d "{\"Time\": 40000, \"Amount\": 20, \"V\": $V}" | tee /dev/stderr | grep -q '"runtime":"onnxruntime"'

echo; echo "== Corps invalide (montant négatif) : 422 attendu"
code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "http://127.0.0.1:$PORT/v1/lab/kaggle" \
       -H 'Content-Type: application/json' -d "{\"Time\": 1, \"Amount\": -5, \"V\": $V}")
[ "$code" = "422" ] || { echo "ÉCHEC : code $code"; exit 1; }
echo "   $code"

echo "== Test de fumée réussi pour $IMAGE ($(docker image inspect -f '{{.Id}}' "$IMAGE" | cut -c1-19))"
