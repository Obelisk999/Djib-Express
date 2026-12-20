"""Chemins du projet et chargement des paramètres (`params.yaml`)."""
from __future__ import annotations

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

import yaml

# ml/fraudml/config.py -> ml/ -> racine du dépôt
ML_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = ML_DIR.parent
PARAMS_PATH = ML_DIR / "params.yaml"
REGISTRY_DIR = Path(os.environ.get("FRAUDML_REGISTRY", ML_DIR / "registry"))
RULES_PATH = Path(os.environ.get("FRAUDML_RULES", Path(__file__).parent / "rules" / "fraud_rules.yaml"))
FIGURES_DIR = ML_DIR / "reports" / "figures"
REPORTS_DIR = ML_DIR / "reports"


@lru_cache(maxsize=1)
def load_params() -> dict:
    """Charge `params.yaml` une seule fois (mis en cache)."""
    with open(PARAMS_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def params_hash(section: dict) -> str:
    """Empreinte courte d'un bloc de paramètres → traçabilité des modèles."""
    blob = json.dumps(section, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:12]


def repo_path(relative: str) -> Path:
    """Résout un chemin relatif à la racine du dépôt."""
    return REPO_ROOT / relative


def git_commit() -> str:
    """Commit git courant (ou 'unknown') — enregistré dans le metadata store."""
    head = REPO_ROOT / ".git" / "HEAD"
    try:
        ref = head.read_text().strip()
        if ref.startswith("ref:"):
            ref_path = REPO_ROOT / ".git" / ref.split(" ", 1)[1]
            if ref_path.exists():
                return ref_path.read_text().strip()[:10]
            packed = REPO_ROOT / ".git" / "packed-refs"
            if packed.exists():
                for line in packed.read_text().splitlines():
                    if line.endswith(ref.split(" ", 1)[1]):
                        return line.split()[0][:10]
            return "no-commit"
        return ref[:10]
    except OSError:
        return "unknown"
