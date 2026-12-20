"""État local de l'agent : articles déjà traités, demandes de ré-entraînement (CT)."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from . import config

SEEN = config.STATE_DIR / "seen.json"
CT_REQUEST = config.STATE_DIR / "ct_request.json"


def load_seen() -> set[str]:
    return set(json.loads(SEEN.read_text(encoding="utf-8"))) if SEEN.exists() else set()


def save_seen(seen: set[str]) -> None:
    config.STATE_DIR.mkdir(parents=True, exist_ok=True)
    SEEN.write_text(json.dumps(sorted(seen)[-5000:]), encoding="utf-8")


def request_retraining(reason: str, categories: list[str]) -> None:
    """Continuous Training : le workflow CI `ct.yml` ré-entraîne le modèle quand ce fichier existe."""
    config.STATE_DIR.mkdir(parents=True, exist_ok=True)
    prev = json.loads(CT_REQUEST.read_text(encoding="utf-8")) if CT_REQUEST.exists() else {"reasons": []}
    prev["reasons"].append({"at": datetime.now(timezone.utc).isoformat(), "reason": reason, "categories": categories})
    CT_REQUEST.write_text(json.dumps(prev, ensure_ascii=False, indent=2), encoding="utf-8")
