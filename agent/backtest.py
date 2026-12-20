"""
Backtest d'une règle proposée sur l'historique (données synthétiques étiquetées Djib).

Questions posées avant de montrer la règle à un humain :
  * fp_rate     : quelle part du trafic LÉGITIME déclencherait-elle ? (le coût pour les clients honnêtes)
  * recall      : quelle part des fraudes connues attrape-t-elle ?
  * new_catches : combien de fraudes manquées par les règles actuelles attrape-t-elle en plus ?
  * safe        : fp_rate ≤ AGENT_MAX_FP_RATE (0,2 % par défaut) → condition de l'auto-publication

Les features sont calculées une fois puis mises en cache (data/synthetic/_features.parquet).
"""
from __future__ import annotations

import logging
from functools import lru_cache

import numpy as np
import pandas as pd

from fraudml.config import repo_path
from fraudml.features import build_feature_frame
from fraudml.rules import RuleEngine

from . import config

log = logging.getLogger("agent.backtest")


@lru_cache(maxsize=1)
def _frame(keyword_key: str = "") -> pd.DataFrame:
    raw = repo_path("data/synthetic/djib_transactions.parquet")
    cache = repo_path("data/synthetic/_features.parquet")
    if cache.exists() and cache.stat().st_mtime >= raw.stat().st_mtime:
        return pd.read_parquet(cache)
    log.info("Calcul des features de backtest (une seule fois)…")
    df = pd.read_parquet(raw)
    feats = build_feature_frame(df, RuleEngine.default().keyword_lists)
    feats.to_parquet(cache)
    return feats


def _fires(engine: RuleEngine, frame: pd.DataFrame) -> np.ndarray:
    recs = frame.to_dict("records")
    return np.array([bool(engine.evaluate(r)[2]) for r in recs])


def backtest(rule: dict, active_config: dict | None = None) -> dict:
    frame = _frame()
    active = RuleEngine(active_config) if active_config else RuleEngine.default()
    kw = dict(active.keyword_lists) | (rule.get("_keywords") or {})
    clean = {k: v for k, v in rule.items() if k != "_keywords"} | {"action": "flag"}
    fires = _fires(RuleEngine({"version": "backtest", "keyword_lists": kw, "rules": [clean]}), frame)

    y = frame["label"].to_numpy() == 1
    n_norm, n_fraud = int((~y).sum()), int(y.sum())
    already = _fires(active, frame.loc[y]) if n_fraud else np.array([], bool)   # fraudes déjà détectées
    caught = fires[y]
    by_sc = (frame.loc[y].assign(hit=caught).groupby("scenario")["hit"].mean().round(3)
             .loc[lambda s: s > 0].to_dict())
    fp_rate = float(fires[~y].sum() / n_norm) if n_norm else 0.0
    return {"n": int(len(frame)), "hits_normal": int(fires[~y].sum()), "hits_fraud": int(caught.sum()),
            "fp_rate": round(fp_rate, 5), "recall": round(float(caught.mean()), 4) if n_fraud else None,
            "new_catches": int((caught & ~already).sum()), "by_scenario": by_sc,
            "safe": fp_rate <= config.MAX_FP_RATE}
