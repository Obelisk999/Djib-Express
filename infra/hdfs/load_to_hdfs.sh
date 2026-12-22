#!/usr/bin/env bash
# Dépose les données et les modèles de Djib Express dans HDFS, puis prouve que ce qui
# est relu depuis le cluster est identique, octet pour octet, à ce que les manifestes
# d'entraînement ont enregistré (empreintes SHA-256). Lancé par le service hdfs-load.
set -euo pipefail

W=/work
ROOT=/djib
ok=0; ko=0

echo "== Attente du cluster (NameNode hors safe mode, 2 DataNodes vivants)"
for i in $(seq 1 60); do
  live=$(hdfs dfsadmin -report 2>/dev/null | sed -n 's/^Live datanodes (\([0-9]*\)).*/\1/p')
  if [ "${live:-0}" -ge 2 ] && hdfs dfsadmin -safemode get 2>/dev/null | grep -q OFF; then break; fi
  sleep 2
done
hdfs dfsadmin -report | grep -E "^Live datanodes|^Name:|^DFS Remaining:" || true

echo "== Arborescence du lac de données"
hdfs dfs -mkdir -p $ROOT/raw $ROOT/processed $ROOT/synthetic $ROOT/models $ROOT/reports

manifest_sha() {   # manifest_sha fichier.json clé  -> valeur hexadécimale de la clé
  grep -o "\"$2\": *\"[0-9a-f]\{64\}\"" "$1" | head -1 | grep -o "[0-9a-f]\{64\}"
}

put_and_check() {  # put_and_check local hdfs [sha_attendu]
  local src=$1 dst=$2 expected=${3:-}
  hdfs dfs -put -f "$src" "$dst"
  local local_sha remote_sha
  local_sha=$(sha256sum "$src" | cut -d' ' -f1)
  remote_sha=$(hdfs dfs -cat "$dst" | sha256sum | cut -d' ' -f1)
  local verdict="OK"
  if [ "$local_sha" != "$remote_sha" ]; then verdict="ÉCHEC (copie HDFS différente)"; fi
  if [ -n "$expected" ] && [ "$expected" != "$remote_sha" ]; then verdict="ÉCHEC (différent du manifeste)"; fi
  if [ "$verdict" = "OK" ]; then ok=$((ok+1)); else ko=$((ko+1)); fi
  printf "  %-58s %s  %s%s\n" "$dst" "${remote_sha:0:16}" "$verdict" "${expected:+  (= manifeste)}"
}

echo "== Données (empreintes comparées aux manifestes d'entraînement)"
MK=$W/ml/reports/manifest_kaggle.json
MD=$W/ml/reports/manifest_djib.json
put_and_check $W/data/raw/creditcard.csv               $ROOT/raw/creditcard.csv               "$(manifest_sha $MK sha256)"
put_and_check $W/data/processed/creditcard.parquet     $ROOT/processed/creditcard.parquet     "$(manifest_sha $MK processed_sha256)"
put_and_check $W/data/synthetic/djib_transactions.parquet $ROOT/synthetic/djib_transactions.parquet "$(manifest_sha $MD sha256)"

echo "== Modèles du registre (v1, v2, v3) et rapports"
for d in $W/ml/registry/*/v*; do
  [ -d "$d" ] || continue
  rel=${d#$W/ml/registry/}
  hdfs dfs -mkdir -p "$ROOT/models/$rel"
  for f in "$d"/*; do put_and_check "$f" "$ROOT/models/$rel/$(basename "$f")"; done
done
put_and_check $W/ml/registry/registry.json $ROOT/models/registry.json
for f in $W/ml/reports/*.json; do put_and_check "$f" "$ROOT/reports/$(basename "$f")"; done

echo "== Contenu et santé du système de fichiers"
hdfs dfs -du -s -h $ROOT/* || true
hdfs fsck $ROOT -files -blocks -locations 2>/dev/null | grep -E "creditcard.csv|Total blocks|Average block replication|Under-replicated|Corrupt blocks|Status:" | head -12

echo "== Bilan : $ok fichiers identiques, $ko en échec"
[ "$ko" -eq 0 ]
