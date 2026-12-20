"""
Moteur de règles déclaratif (mini-DSL sûr, sans `eval`).

Une règle YAML :
    when:
      all:
        - {feature: new_device, op: "==", value: 1}
        - any:
            - {feature: failed_logins_1h, op: ">=", value: 3}
            - {feature: recent_credential_change, op: "==", value: 1}

Sécurité : les règles proposées par l'agent IA sont des DONNÉES, jamais du
code exécuté. Seuls les opérateurs de `OPS` sont autorisés, ce qui empêche toute
injection de code même si le texte source de la veille est malveillant.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from ..features import _norm

ACTION_RANK = {"allow": 0, "flag": 1, "review": 2, "hold": 3, "block": 4}

OPS = {
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "between": lambda a, b: b[0] <= a <= b[1],
    "in": lambda a, b: a in b,
}


class RuleError(ValueError):
    """Règle mal formée (refusée au chargement)."""


@dataclass
class RuleHit:
    id: str
    name: str
    category: str
    score: float
    action: str
    description: str

    def to_dict(self) -> dict:
        return self.__dict__.copy()


@dataclass
class Rule:
    id: str
    name: str
    category: str
    when: dict
    score: float
    action: str = "review"
    description: str = ""
    source: str = ""
    enabled: bool = True
    origin: str = "manual"           # manual | agent

    @classmethod
    def from_dict(cls, d: dict) -> "Rule":
        try:
            r = cls(**{k: d[k] for k in d if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise RuleError(f"Règle invalide {d.get('id')}: {exc}") from exc
        validate_condition(r.when)
        if not 0 < float(r.score) <= 1:
            raise RuleError(f"{r.id}: score doit être dans ]0,1]")
        if r.action not in ACTION_RANK:
            raise RuleError(f"{r.id}: action inconnue {r.action}")
        return r


def validate_condition(cond: Any, depth: int = 0) -> None:
    """Vérifie récursivement la structure d'une condition (anti-injection)."""
    if depth > 6:
        raise RuleError("condition trop imbriquée")
    if not isinstance(cond, dict):
        raise RuleError(f"condition invalide: {cond!r}")
    if "all" in cond or "any" in cond:
        key = "all" if "all" in cond else "any"
        if not isinstance(cond[key], list) or not cond[key]:
            raise RuleError(f"'{key}' doit être une liste non vide")
        for c in cond[key]:
            validate_condition(c, depth + 1)
        return
    if set(cond) - {"feature", "op", "value"} or "feature" not in cond or "op" not in cond:
        raise RuleError(f"feuille invalide: {cond}")
    if cond["op"] not in OPS and cond["op"] != "contains_any":
        raise RuleError(f"opérateur interdit: {cond['op']}")


class RuleEngine:
    def __init__(self, config: dict):
        self.config = config
        self.version = str(config.get("version", "unversioned"))
        self.keyword_lists: dict[str, list[str]] = config.get("keyword_lists", {})
        self.rules = [Rule.from_dict(r) for r in config.get("rules", [])]
        ids = [r.id for r in self.rules]
        if len(ids) != len(set(ids)):
            raise RuleError("identifiants de règles dupliqués")

    # -------------------------------------------------------------- chargement
    @classmethod
    def from_yaml(cls, path: str | Path) -> "RuleEngine":
        with open(path, encoding="utf-8") as f:
            return cls(yaml.safe_load(f))

    @classmethod
    def default(cls) -> "RuleEngine":
        from ..config import RULES_PATH
        return cls.from_yaml(RULES_PATH)

    def fingerprint(self) -> str:
        return hashlib.sha256(json.dumps(self.config, sort_keys=True, default=str).encode()).hexdigest()[:10]

    # -------------------------------------------------------------- évaluation
    def _leaf(self, c: dict, f: dict) -> bool:
        val = f.get(c["feature"])
        if val is None:
            return False
        target = c.get("value")
        if c["op"] == "contains_any":
            words = self.keyword_lists.get(target[1:], []) if isinstance(target, str) and target.startswith("@") else target
            text = _norm(str(val))
            return any(_norm(w) in text for w in words)
        try:
            return bool(OPS[c["op"]](val, target))
        except TypeError:
            return False

    def _eval(self, cond: dict, f: dict) -> bool:
        if "all" in cond:
            return all(self._eval(c, f) for c in cond["all"])
        if "any" in cond:
            return any(self._eval(c, f) for c in cond["any"])
        return self._leaf(cond, f)

    def evaluate(self, features: dict) -> tuple[float, str, list[RuleHit]]:
        """Retourne (score_règles ∈ [0,1], action_max, liste des règles déclenchées)."""
        hits = [RuleHit(r.id, r.name, r.category, float(r.score), r.action, r.description)
                for r in self.rules if r.enabled and self._eval(r.when, features)]
        survive = 1.0
        for h in hits:
            survive *= (1 - h.score)
        action = max((h.action for h in hits), key=ACTION_RANK.get, default="allow")
        return 1 - survive, action, hits

    def to_yaml(self) -> str:
        return yaml.safe_dump(self.config, allow_unicode=True, sort_keys=False)
