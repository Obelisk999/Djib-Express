"""
Gestion versionnée des règles (activation, ajout d'une règle proposée, rollback).
Chaque modification crée une NOUVELLE version : on ne modifie jamais une
version existante (immutabilité → traçabilité des décisions passées).
"""
from __future__ import annotations

import yaml
from django.db import transaction
from django.utils import timezone

from fraudml.rules import Rule, RuleEngine

from .models import RuleSetVersion
from .services import active_rules, reset_cache


def _next_version(prefix: str | None = None) -> str:
    base = timezone.localdate().strftime("%Y.%m.%d")
    n = RuleSetVersion.objects.filter(version__startswith=base).count() + 1
    return f"{base}-{n}"


@transaction.atomic
def publish(config: dict, source: str, changelog: str, user=None) -> RuleSetVersion:
    """Valide puis active un nouveau jeu de règles (refuse toute règle mal formée)."""
    config = dict(config)
    config["version"] = _next_version()
    RuleEngine(config)                                   # validation stricte (lève RuleError)
    RuleSetVersion.objects.filter(is_active=True).update(is_active=False)
    rs = RuleSetVersion.objects.create(version=config["version"], source=source, changelog=changelog,
                                       created_by=user, is_active=True,
                                       yaml_text=yaml.safe_dump(config, allow_unicode=True, sort_keys=False))
    reset_cache()
    return rs


def add_rule(rule: dict, source: str, changelog: str, user=None, keywords: dict | None = None) -> RuleSetVersion:
    Rule.from_dict(rule)
    cfg = dict(active_rules().config)
    cfg["rules"] = [r for r in cfg["rules"] if r["id"] != rule["id"]] + [rule]
    if keywords:
        kl = dict(cfg.get("keyword_lists", {}))
        for k, words in keywords.items():
            kl[k] = sorted(set(kl.get(k, [])) | set(words))
        cfg["keyword_lists"] = kl
    return publish(cfg, source, changelog, user)


def toggle_rule(rule_id: str, enabled: bool, user=None) -> RuleSetVersion:
    cfg = dict(active_rules().config)
    cfg["rules"] = [{**r, "enabled": enabled} if r["id"] == rule_id else r for r in cfg["rules"]]
    return publish(cfg, "analyst", f"{'Activation' if enabled else 'Désactivation'} de {rule_id}", user)


@transaction.atomic
def activate(version: str) -> RuleSetVersion:
    """Rollback / roll-forward vers une version existante."""
    RuleSetVersion.objects.filter(is_active=True).update(is_active=False)
    rs = RuleSetVersion.objects.get(version=version)
    rs.is_active = True
    rs.save(update_fields=["is_active"])
    reset_cache()
    return rs
