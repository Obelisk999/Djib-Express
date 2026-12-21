"""
SUIVI DES EXPÉRIENCES — séances 2 (reproductibilité) et 4 (MLflow + registre).

Deux niveaux complémentaires :

1. MANIFESTE DE RUN (toujours écrit, versionné dans git) —
   `reports/runs/<run_id>.json` + `reports/manifest_<piste>.json` (dernier run).
   Champs exigés par le cours / TD02 : run_id, commit (complet + état « dirty »),
   chemin et SHA-256 des données, partitions, graine, paramètres, métrique
   principale, environnement (Python, bibliothèques, OS), résultats moyenne ±
   dispersion, verdict de la porte de qualité.

2. MLFLOW (si installé ; désactivable avec FRAUDML_MLFLOW=0) —
   serveur local SQLite `ml/mlflow.db`, artefacts dans `ml/mlartifacts/`.
   Pour chaque run : log_params / log_metrics / set_tags / log_input (jeu de
   données + empreinte) / log_dict (manifeste, porte de qualité) ; modèle
   enregistré avec SIGNATURE et INPUT EXAMPLE dans le Model Registry MLflow,
   alias `candidate` + tag `validation_status=pending` (TP04).
   L'alias `champion` n'est posé que lors d'une PROMOTION approuvée
   (`registry.promote`) : « changer un alias ne déploie pas, c'est la
   politique de promotion qui décide » (séance 4).

Interface :  python -m mlflow ui --backend-store-uri sqlite:///ml/mlflow.db
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

from .config import ML_DIR, REPO_ROOT, REPORTS_DIR

RUNS_DIR = REPORTS_DIR / "runs"
MLFLOW_DB = ML_DIR / "mlflow.db"
MLFLOW_ARTIFACTS = ML_DIR / "mlartifacts"
EXPERIMENT = "djib-express-fraude"
# Nom du modèle dans le registre MLflow pour chaque modèle du registre interne
MLFLOW_NAMES = {"kaggle-isoforest": "KaggleIsolationForest", "djib-behavior": "DjibBehaviorModel"}
SKOPS_TRUSTED = ["sklearn.tree._tree.Tree"]
TRACKED_PACKAGES = ["numpy", "pandas", "scikit-learn", "scipy", "xgboost", "skl2onnx", "onnxruntime",
                    "mlflow", "dvc", "joblib", "pyyaml"]


# ----------------------------------------------------------------------------- environnement
def git_info() -> dict:
    """Commit complet + état du dépôt (un run sur du code non commité n'est pas rejouable)."""
    def _git(*args):
        return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True,
                              timeout=10).stdout.strip()
    try:
        commit = _git("rev-parse", "HEAD") or "unknown"
        dirty = bool(_git("status", "--porcelain", "--untracked-files=no"))
        branch = _git("rev-parse", "--abbrev-ref", "HEAD")
    except (OSError, subprocess.SubprocessError):
        commit, dirty, branch = "unknown", None, ""
    return {"commit": commit, "short": commit[:10], "dirty": dirty, "branch": branch}


def env_info() -> dict:
    pk = {}
    for p in TRACKED_PACKAGES:
        try:
            pk[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pk[p] = None
    return {"python": sys.version.split()[0], "implementation": platform.python_implementation(),
            "os": f"{platform.system()} {platform.release()}", "machine": platform.machine(),
            "packages": pk}


# ----------------------------------------------------------------------------- manifeste
REQUIRED_FIELDS = ("run_id", "track", "started_at", "git", "data", "split", "seed", "params",
                   "primary_metric", "metrics", "variability", "environment", "quality_gate")


def write_manifest(track: str, *, data: dict, split: dict, seed: int, params: dict,
                   primary_metric: str, metrics: dict, variability: dict, quality_gate: dict,
                   registry_info: dict | None = None, extra: dict | None = None,
                   out_dir: Path = RUNS_DIR) -> dict:
    run_id = f"{track}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:6]}"
    man = {"run_id": run_id, "track": track,
           "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "git": git_info(), "data": data, "split": split, "seed": seed, "params": params,
           "primary_metric": primary_metric, "metrics": metrics, "variability": variability,
           "environment": env_info(), "quality_gate": quality_gate,
           "registry": registry_info or {}, **(extra or {})}
    out_dir.mkdir(parents=True, exist_ok=True)
    blob = json.dumps(man, indent=2, ensure_ascii=False, default=_json_default)
    (out_dir / f"{run_id}.json").write_text(blob, encoding="utf-8")
    (out_dir.parent / f"manifest_{track}.json").write_text(blob, encoding="utf-8")
    return man


def _json_default(o):
    try:
        return float(o)
    except (TypeError, ValueError):
        return str(o)


# ----------------------------------------------------------------------------- MLflow
def mlflow_enabled() -> bool:
    if os.environ.get("FRAUDML_MLFLOW", "1") == "0":
        return False
    try:
        import mlflow  # noqa: F401
        return True
    except ImportError:
        return False


def tracking_uri() -> str:
    return os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///" + MLFLOW_DB.as_posix())


def _display_uri() -> str:
    """URI sans chemin absolu local (ce dict est versionné dans les rapports)."""
    return "sqlite:///ml/mlflow.db" if "MLFLOW_TRACKING_URI" not in os.environ else tracking_uri()


def _setup():
    import mlflow
    mlflow.set_tracking_uri(tracking_uri())
    client = mlflow.MlflowClient()
    if client.get_experiment_by_name(EXPERIMENT) is None:
        MLFLOW_ARTIFACTS.mkdir(parents=True, exist_ok=True)
        client.create_experiment(EXPERIMENT, artifact_location=MLFLOW_ARTIFACTS.resolve().as_uri())
    mlflow.set_experiment(EXPERIMENT)
    return mlflow, client


def _flat(d: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flat(v, key + "."))
        else:
            out[key] = v
    return out


def log_run(manifest: dict, *, registry_name: str, registry_version: str, estimator, X_example,
            dataset_df=None, dataset_source: str = "", fold_scores: dict | None = None) -> dict:
    """
    Journalise un run d'entraînement dans MLflow et enregistre le modèle candidat.
    Ne lève jamais : un échec du suivi ne doit pas casser l'entraînement (mais il est rapporté).
    """
    if not mlflow_enabled():
        return {"enabled": False, "reason": "mlflow absent ou FRAUDML_MLFLOW=0"}
    try:
        mlflow, client = _setup()
        from mlflow.models import infer_signature
        name = MLFLOW_NAMES.get(registry_name, registry_name)
        with mlflow.start_run(run_name=manifest["run_id"]) as run:
            mlflow.set_tags({"track": manifest["track"], "git_commit": manifest["git"]["commit"],
                             "git_dirty": str(manifest["git"]["dirty"]),
                             "data_sha256": manifest["data"].get("sha256", ""),
                             "registry_internal": f"{registry_name}:{registry_version}",
                             "quality_gate": "passed" if manifest["quality_gate"]["passed"] else "failed",
                             "python": manifest["environment"]["python"]})
            params = {k: v for k, v in _flat(manifest["params"]).items() if not isinstance(v, (list, dict))}
            params.update({"seed": manifest["seed"], **{f"split.{k}": v for k, v in manifest["split"].items()}})
            mlflow.log_params({k: str(v)[:500] for k, v in params.items()})
            mlflow.log_metrics({k: float(v) for k, v in _flat(manifest["metrics"]).items()
                                if isinstance(v, (int, float)) and not isinstance(v, bool)})
            for metric, scores in (fold_scores or {}).items():      # une valeur par graine / pli
                for step, s in enumerate(scores):
                    mlflow.log_metric(metric, float(s), step=step)
            if dataset_df is not None:
                ds = mlflow.data.from_pandas(dataset_df, source=dataset_source,
                                             name=Path(dataset_source).name or "dataset",
                                             digest=manifest["data"].get("sha256", "")[:16] or None)
                mlflow.log_input(ds, context="training")
            mlflow.log_dict(manifest, "manifest.json")
            mlflow.log_dict(manifest["quality_gate"], "quality_gate.json")
            scores = -estimator.score_samples(X_example)
            info = mlflow.sklearn.log_model(
                sk_model=estimator, name="model", signature=infer_signature(X_example, scores),
                input_example=X_example[:5], registered_model_name=name,
                # sérialisation skops (pas de pickle arbitraire) : on déclare explicitement
                # les seuls types de confiance — modèles produits par notre propre pipeline.
                skops_trusted_types=SKOPS_TRUSTED)
            mv = client.get_model_version(name, info.registered_model_version) \
                if getattr(info, "registered_model_version", None) else \
                client.search_model_versions(f"name='{name}' and run_id='{run.info.run_id}'")[0]
            client.set_model_version_tag(name, mv.version, "validation_status",
                                         "pending" if manifest["quality_gate"]["passed"] else "rejected")
            client.set_model_version_tag(name, mv.version, "registry_internal_version", registry_version)
            client.set_model_version_tag(name, mv.version, "data_sha256", manifest["data"].get("sha256", ""))
            if manifest["quality_gate"]["passed"]:
                client.set_registered_model_alias(name, "candidate", mv.version)
        return {"enabled": True, "tracking_uri": _display_uri(), "experiment": EXPERIMENT,
                "run_id": run.info.run_id, "registered_model": name, "model_version": str(mv.version),
                "alias": "candidate" if manifest["quality_gate"]["passed"] else None}
    except Exception as exc:  # pragma: no cover - dépend de l'environnement
        return {"enabled": True, "error": f"{type(exc).__name__}: {exc}"}


def sync_alias(registry_name: str, registry_version: str, alias: str = "champion",
               approver: str = "", note: str = "") -> dict:
    """Reporte une promotion du registre interne sur l'alias MLflow correspondant."""
    if not mlflow_enabled():
        return {"enabled": False}
    try:
        mlflow, client = _setup()
        name = MLFLOW_NAMES.get(registry_name, registry_name)
        versions = client.search_model_versions(f"name='{name}'")
        match = [v for v in versions if v.tags.get("registry_internal_version") == registry_version]
        if not match:
            return {"enabled": True, "synced": False, "reason": "version absente de MLflow"}
        mv = max(match, key=lambda v: int(v.version))
        client.set_registered_model_alias(name, alias, mv.version)
        client.set_model_version_tag(name, mv.version, "validation_status", "approved")
        if approver:
            client.set_model_version_tag(name, mv.version, "approved_by", approver)
        if note:
            client.set_model_version_tag(name, mv.version, "approval_note", note[:500])
        return {"enabled": True, "synced": True, "model": name, "version": mv.version, "alias": alias}
    except Exception as exc:  # pragma: no cover
        return {"enabled": True, "synced": False, "error": str(exc)}
