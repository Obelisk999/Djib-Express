"""
MODEL REGISTRY + METADATA STORE (slides 24, 29, 31 du cours).

Arborescence :
    registry/
      registry.json                    ← metadata store (index de tout)
      <modèle>/<version>/model.joblib  ← artefact sérialisé
      <modèle>/<version>/metrics.json
      <modèle>/<version>/model_card.md ← documentation continue (auto-générée)

Chaque version mémorise : date, stage (production/staging/archived), métriques,
hyperparamètres, version des DONNÉES (hash), commit git, version des règles.
→ On peut toujours répondre à « quel modèle a pris cette décision, entraîné
  sur quelles données, avec quel code et quels paramètres ? » (traçabilité).

CLI :
    python -m fraudml.registry list
    python -m fraudml.registry promote djib-behavior v3 --approver "Nom" --note "justification"
    python -m fraudml.registry rollback djib-behavior
    python -m fraudml.registry delivery djib-behavior
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import joblib

from .config import REGISTRY_DIR, git_commit

INDEX = "registry.json"


def _index_path(root: Path) -> Path:
    return root / INDEX


def load_index(root: Path = REGISTRY_DIR) -> dict:
    p = _index_path(root)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"models": {}}


def save_index(idx: dict, root: Path = REGISTRY_DIR) -> None:
    root.mkdir(parents=True, exist_ok=True)
    _index_path(root).write_text(json.dumps(idx, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def _model_card(name: str, meta: dict) -> str:
    m = meta.get("metrics", {})
    lines = [f"# Model card — `{name}` {meta['version']}", "",
             f"*Générée automatiquement le {meta['created_at']} (Continuous Documentation).*", "",
             "| Champ | Valeur |", "|---|---|",
             f"| Stage | **{meta['stage']}** |",
             f"| Type | {meta.get('description', '')} |",
             f"| Version des données | `{meta.get('data_version')}` |",
             f"| Commit git | `{meta.get('git_commit')}` |",
             f"| Version des règles | `{meta.get('rules_version', '-')}` |",
             f"| Empreinte paramètres | `{meta.get('params_hash')}` |", "",
             "## Métriques principales", "", "| Métrique | Valeur |", "|---|---|"]
    for k, v in m.items():
        if isinstance(v, (int, float)):
            lines.append(f"| {k} | {v:.4f} |")
    lines += ["", "## Usage prévu", meta.get("intended_use", "Détection de transactions anormales."),
              "", "## Limites connues", meta.get("limitations", "-"),
              "", "## Considérations éthiques",
              "Système classé « à haut risque » (accès aux services essentiels) : "
              "aucune décision de blocage de compte sans revue humaine ; "
              "chaque décision est journalisée avec les versions de modèle et de règles."]
    return "\n".join(lines)


def register(name: str, obj, metrics: dict, params: dict, *, data_version: str,
             description: str = "", rules_version: str = "", params_hash: str = "",
             intended_use: str = "", limitations: str = "", extra_files: dict | None = None,
             root: Path = REGISTRY_DIR) -> str:
    idx = load_index(root)
    entry = idx["models"].setdefault(name, {"versions": [], "production": None, "staging": None})
    version = f"v{len(entry['versions']) + 1}"
    vdir = root / name / version
    vdir.mkdir(parents=True, exist_ok=True)
    joblib.dump(obj, vdir / "model.joblib", compress=3)
    for fname, content in (extra_files or {}).items():
        target = vdir / fname
        if isinstance(content, (str, Path)) and Path(content).exists():
            shutil.copy(content, target)
        elif hasattr(content, "to_parquet"):
            content.to_parquet(target)
        else:
            target.write_text(str(content), encoding="utf-8")
    meta = {
        "version": version, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "stage": "none", "path": str(vdir.relative_to(root)).replace("\\", "/"),
        "metrics": metrics, "params": params, "data_version": data_version,
        "git_commit": git_commit(), "rules_version": rules_version, "params_hash": params_hash,
        "description": description, "intended_use": intended_use, "limitations": limitations,
    }
    (vdir / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    entry["versions"].append(meta)
    save_index(idx, root)
    return version


def _find(entry: dict, version: str) -> dict:
    for v in entry["versions"]:
        if v["version"] == version:
            return v
    raise KeyError(version)


def set_stage(name: str, version: str, stage: str, root: Path = REGISTRY_DIR,
              approver: str = "", note: str = "", event: str = "") -> None:
    """stage ∈ {production, staging, archived}. Un seul modèle par stage actif."""
    idx = load_index(root)
    entry = idx["models"][name]
    target = _find(entry, version)
    if stage in ("production", "staging"):
        prev = entry.get(stage)
        if prev and prev != version:
            _find(entry, prev)["stage"] = "archived" if stage == "production" else "none"
        entry[stage] = version
        if stage == "production" and entry.get("staging") == version:
            entry["staging"] = None
    target["stage"] = stage
    h = {"stage": stage, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if approver:
        h["approver"] = approver
    if note:
        h["note"] = note
    if event:
        h["event"] = event
    target.setdefault("history", []).append(h)
    if stage == "staging":
        target["validation_status"] = "pending"
    elif stage == "production" and approver:
        target["validation_status"] = "approved"
    (root / target["path"] / "model_card.md").write_text(_model_card(name, target), encoding="utf-8")
    save_index(idx, root)


def champion_challenger(name: str, version: str, metric: str, gates_ok: bool,
                        root: Path = REGISTRY_DIR, auto_promote: bool = True) -> str:
    """
    Continuous Delivery du modèle :
      * gates KO                      → archivé (jamais déployé)
      * pas de modèle en production   → production
      * auto_promote=False (politique du cours, séance 4) → staging = CANDIDAT
        servi en SHADOW, validation_status=pending : la mise en production
        exige une approbation documentée (`promote`, approbateur + note) ;
      * auto_promote=True : meilleur que le champion → production, sinon staging.
    """
    if not gates_ok:
        set_stage(name, version, "archived", root, event="rejected_by_gate")
        return "rejected (quality gates)"
    idx = load_index(root)
    entry = idx["models"][name]
    champ = entry.get("production")
    new_val = _find(entry, version)["metrics"].get(metric, 0)
    if champ is None:
        set_stage(name, version, "production", root, event="first_model")
        return "production (premier modèle)"
    champ_val = _find(entry, champ)["metrics"].get(metric, 0)
    if not auto_promote:
        set_stage(name, version, "staging", root, event="candidate")
        return (f"candidate/shadow — en attente d'approbation ({metric} {new_val:.4f} "
                f"vs champion {champ}={champ_val:.4f})")
    if new_val >= champ_val:
        set_stage(name, version, "production", root, event="auto_promotion")
        return f"production ({metric} {new_val:.4f} ≥ champion {champ}={champ_val:.4f})"
    set_stage(name, version, "staging", root, event="candidate")
    return f"staging/shadow ({metric} {new_val:.4f} < champion {champ_val:.4f})"


def promote(name: str, version: str, approver: str, note: str, root: Path = REGISTRY_DIR) -> dict:
    """
    Promotion APPROUVÉE (séance 4, TD04) : candidat → production. Refusée sans
    approbateur ni justification, ou si la version a été rejetée par la porte.
    L'alias MLflow `champion` est déplacé sur la même version.
    """
    if not approver.strip() or not note.strip():
        raise ValueError("Promotion refusée : approbateur et justification obligatoires.")
    entry = load_index(root)["models"][name]
    meta = _find(entry, version)
    if any(h.get("event") == "rejected_by_gate" for h in meta.get("history", [])):
        raise ValueError(f"{name} {version} a échoué à la porte de qualité : promotion interdite.")
    set_stage(name, version, "production", root, approver=approver.strip(), note=note.strip(),
              event="approved_promotion")
    mlf = {}
    if root == REGISTRY_DIR:
        from .tracking import sync_alias
        mlf = sync_alias(name, version, "champion", approver, note)
    return {"model": name, "version": version, "approver": approver, "mlflow": mlf}


def rollback(name: str, root: Path = REGISTRY_DIR, approver: str = "", note: str = "") -> str:
    """Revient à la dernière version archivée qui a été en production."""
    idx = load_index(root)
    entry = idx["models"][name]
    current = entry.get("production")
    candidates = [v for v in entry["versions"]
                  if v["version"] != current and any(h["stage"] == "production" for h in v.get("history", []))]
    if not candidates:
        raise RuntimeError("Aucune version antérieure de production disponible.")
    target = candidates[-1]["version"]
    set_stage(name, target, "production", root, approver=approver, note=note or f"rollback depuis {current}",
              event="rollback")
    if root == REGISTRY_DIR:
        from .tracking import sync_alias
        sync_alias(name, target, "champion", approver, note or f"rollback depuis {current}")
    return target


def delivery_metrics(name: str, root: Path = REGISTRY_DIR) -> dict:
    """
    Les quatre indicateurs de livraison (« Principes, méthodes et
    architectures ») calculés sur l'historique du registre :
      * fréquence de déploiement  : mises en production / semaine ;
      * délai de mise en production : création → 1ʳᵉ mise en production (médiane) ;
      * taux d'échec des changements : rollbacks / mises en production ;
      * temps de restauration      : production défaillante → rollback (médiane).
    """
    entry = load_index(root)["models"].get(name)
    if not entry:
        return {}

    def ts(s):
        return datetime.fromisoformat(s)

    deploys, leads, rollbacks = [], [], []
    for v in entry["versions"]:
        prod = [h for h in v.get("history", []) if h["stage"] == "production"]
        for h in prod:
            deploys.append(ts(h["at"]))
            if h.get("event") == "rollback":
                rollbacks.append(ts(h["at"]))
        if prod:
            leads.append((ts(prod[0]["at"]) - ts(v["created_at"])).total_seconds() / 3600)
    if not deploys:
        return {"deployments": 0}
    deploys.sort()
    span_weeks = max((deploys[-1] - deploys[0]).total_seconds() / (7 * 86400), 1.0)
    restore = []
    for r in rollbacks:
        prev = [d for d in deploys if d < r]
        if prev:
            restore.append((r - prev[-1]).total_seconds() / 3600)

    def med(x):
        return float(sorted(x)[len(x) // 2]) if x else None

    return {"deployments": len(deploys), "deploys_per_week": round(len(deploys) / span_weeks, 2),
            "lead_time_h_median": med(leads), "rollbacks": len(rollbacks),
            "change_failure_rate": round(len(rollbacks) / len(deploys), 3),
            "time_to_restore_h_median": med(restore)}


def load(name: str, stage: str = "production", root: Path = REGISTRY_DIR):
    """Charge l'artefact du stage demandé (ou None si absent)."""
    idx = load_index(root)
    entry = idx["models"].get(name)
    if not entry or not entry.get(stage):
        return None
    meta = _find(entry, entry[stage])
    obj = joblib.load(root / meta["path"] / "model.joblib")
    if hasattr(obj, "version"):
        obj.version = meta["version"]
    return obj


def describe(name: str, stage: str = "production", root: Path = REGISTRY_DIR) -> dict | None:
    entry = load_index(root)["models"].get(name)
    if not entry or not entry.get(stage):
        return None
    return _find(entry, entry[stage])


def _cli():
    ap = argparse.ArgumentParser(description="Registre de modèles Djib Express")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p = sub.add_parser("promote"); p.add_argument("name"); p.add_argument("version")
    p.add_argument("--approver", required=True, help="Nom de la personne qui approuve")
    p.add_argument("--note", required=True, help="Justification documentée de la promotion")
    r = sub.add_parser("rollback"); r.add_argument("name")
    r.add_argument("--approver", default=""); r.add_argument("--note", default="")
    d = sub.add_parser("delivery"); d.add_argument("name")
    a = ap.parse_args()
    if a.cmd == "list":
        for name, e in load_index()["models"].items():
            print(f"{name}  (production={e.get('production')}, staging={e.get('staging')})")
            for v in e["versions"]:
                key = next((k for k in ("pr_auc", "hybrid_recall_review") if k in v["metrics"]), None)
                print(f"   {v['version']:>4}  {v['stage']:<10} {v['created_at']}  "
                      f"data={v['data_version']}  {key}={v['metrics'].get(key, 0):.4f}" if key else "")
    elif a.cmd == "promote":
        print(json.dumps(promote(a.name, a.version, a.approver, a.note), indent=2, ensure_ascii=False))
    elif a.cmd == "rollback":
        print("Rollback →", rollback(a.name, approver=a.approver, note=a.note))
    elif a.cmd == "delivery":
        print(json.dumps(delivery_metrics(a.name), indent=2))


if __name__ == "__main__":
    _cli()
