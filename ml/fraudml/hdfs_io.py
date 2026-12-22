"""
Accès au cluster HDFS (infra/hdfs) et tâche de scoring par lot qui y lit et y écrit.

Le client parle WebHDFS (HTTP) avec la bibliothèque standard : aucune dépendance Java
ni libhdfs. Le NameNode répond aux métadonnées et redirige chaque lecture ou écriture
vers le DataNode qui porte le bloc ; depuis la machine hôte, on remplace le nom du
DataNode par localhost (chaque DataNode publie un port HTTP différent : 9864, 9865).

    python -m fraudml.hdfs_io ls /djib
    python -m fraudml.hdfs_io batch            # tâche de scoring sur les données du cluster

La tâche « batch » :
  1. lit djib_transactions.parquet DEPUIS HDFS et vérifie son SHA-256 contre le manifeste ;
  2. applique le contrat de données (bloquant), construit les features ;
  3. note la fenêtre de test (30 % les plus récents) avec le modèle en PRODUCTION du registre ;
  4. compare la PR-AUC obtenue à celle enregistrée à l'entraînement (reproductibilité) ;
  5. réécrit les scores (Parquet) et un résumé (JSON) dans /djib/scores/<run>/ sur HDFS.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

NAMENODE = os.environ.get("DJIB_HDFS_URL", "http://localhost:9870")
USER = os.environ.get("DJIB_HDFS_USER", "hadoop")
DATANODE_HOST = os.environ.get("DJIB_HDFS_DATANODE_HOST", "localhost")   # vide = garder le nom du DataNode


class HDFS:
    def __init__(self, namenode: str = NAMENODE, user: str = USER):
        self.base, self.user = namenode.rstrip("/") + "/webhdfs/v1", user

    def _url(self, path: str, op: str, **params) -> str:
        q = urllib.parse.urlencode({"op": op, "user.name": self.user, **params})
        return f"{self.base}{urllib.parse.quote(path)}?{q}"

    @staticmethod
    def _call(url: str, method: str = "GET", data: bytes | None = None) -> bytes:
        req = urllib.request.Request(url, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/octet-stream")
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()

    def _datanode(self, url: str, method: str) -> str:
        """Demande au NameNode où lire/écrire (noredirect) et rend l'URL joignable depuis l'hôte."""
        loc = json.loads(self._call(url + "&noredirect=true", method))["Location"]
        if DATANODE_HOST:
            u = urllib.parse.urlsplit(loc)
            loc = u._replace(netloc=f"{DATANODE_HOST}:{u.port}").geturl()
        return loc

    def ls(self, path: str) -> list[dict]:
        return json.loads(self._call(self._url(path, "LISTSTATUS")))["FileStatuses"]["FileStatus"]

    def read(self, path: str) -> bytes:
        return self._call(self._datanode(self._url(path, "OPEN"), "GET"))

    def write(self, path: str, data: bytes) -> None:
        self._call(self._datanode(self._url(path, "CREATE", overwrite="true"), "PUT"), "PUT", data)

    def mkdirs(self, path: str) -> None:
        self._call(self._url(path, "MKDIRS"), "PUT")

    def alive(self) -> bool:
        try:
            self.ls("/")
            return True
        except (urllib.error.URLError, OSError):
            return False


def batch_score(hdfs: HDFS, src: str = "/djib/synthetic/djib_transactions.parquet") -> dict:
    import pandas as pd
    from sklearn.metrics import average_precision_score

    from . import registry
    from .config import REPORTS_DIR, load_params
    from .features import build_feature_frame
    from .rules import RuleEngine
    from .scoring import FraudScorer
    from .validation import validate_djib

    t0 = time.time()
    raw = hdfs.read(src)
    sha = hashlib.sha256(raw).hexdigest()
    expected = json.loads((REPORTS_DIR / "manifest_djib.json").read_text(encoding="utf-8"))["data"]["sha256"]
    print(f"[hdfs] lu {src} : {len(raw) / 1e6:.1f} Mo, sha256 {sha[:16]}… "
          f"{'= manifeste' if sha == expected else '≠ MANIFESTE'}")
    if sha != expected:
        raise SystemExit("Les données du cluster ne sont pas celles de l'entraînement : tâche arrêtée.")

    df = pd.read_parquet(io.BytesIO(raw))
    report = validate_djib(df)
    if not report.success:
        raise SystemExit("Contrat de données non respecté : tâche arrêtée.")

    engine = RuleEngine.default()
    feats = build_feature_frame(df, engine.keyword_lists)
    feats = feats[feats.tx_type.isin(["transfer", "withdrawal"])].sort_values("timestamp").reset_index(drop=True)
    te = feats.iloc[int(len(feats) * 0.7):]                       # même fenêtre de test qu'à l'entraînement

    model = registry.load("djib-behavior", "production")
    meta = registry.describe("djib-behavior", "production")
    res = FraudScorer(engine, model, load_params()["decision"]).score_frame(te, use_ml=True)
    pr_auc = float(average_precision_score(te.label.values, res.score.values))
    ref = meta["metrics"].get("hybrid_pr_auc")

    run = time.strftime("%Y%m%dT%H%M%S")
    out = f"/djib/scores/{run}"
    hdfs.mkdirs(out)
    scores = pd.concat([te[["timestamp", "tx_type", "amount", "label"]].reset_index(drop=True),
                        res.reset_index(drop=True)], axis=1)
    buf = io.BytesIO()
    scores.to_parquet(buf, index=False)
    hdfs.write(f"{out}/scores.parquet", buf.getvalue())
    summary = {
        "run": run, "source": src, "source_sha256": sha, "rows_scored": len(te),
        "model": f"djib-behavior:{meta['version']}", "rules_version": engine.version,
        "decisions": res.decision.value_counts().to_dict(),
        "pr_auc": round(pr_auc, 4), "pr_auc_at_training": ref,
        "reproduced": ref is not None and abs(pr_auc - ref) < 1e-3,
        "duration_s": round(time.time() - t0, 1),
    }
    hdfs.write(f"{out}/summary.json", json.dumps(summary, indent=2, ensure_ascii=False).encode())
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"[hdfs] résultats écrits dans {out}/ (scores.parquet, summary.json)")
    return summary


def _cli() -> None:
    ap = argparse.ArgumentParser(description="Client HDFS de Djib Express")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ls").add_argument("path", nargs="?", default="/djib")
    sub.add_parser("batch")
    a = ap.parse_args()
    h = HDFS()
    if not h.alive():
        sys.exit(f"NameNode injoignable sur {NAMENODE} : docker compose -f infra/hdfs/docker-compose.hdfs.yml up -d")
    if a.cmd == "ls":
        for f in h.ls(a.path):
            kind = "d" if f["type"] == "DIRECTORY" else "-"
            print(f"{kind} r{f['replication']} {f['length']:>12,}  {a.path.rstrip('/')}/{f['pathSuffix']}")
    else:
        batch_score(h)


if __name__ == "__main__":
    _cli()
