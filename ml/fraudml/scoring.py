"""
Scoring HYBRIDE règles + ML et décision.

        features ──► RuleEngine ──► score_règles, action minimale, règles déclenchées
            │
            └──────► BehaviorModel (Isolation Forest) ──► score_ML (0-1, calibré)

        risque = 1 − (1 − score_règles) × (1 − w · score_ML)

Décision (seuils dans params.yaml → `decision`) :
    allow  < review (0,45) ≤ REVIEW < hold (0,70) ≤ HOLD < block (0,90) ≤ BLOCK

Garde-fous « IA à haut risque » (slide 34) :
  * le ML seul ne peut JAMAIS dépasser REVIEW (pas de gel d'argent sans règle
    explicable) ;
  * BLOCK refuse la transaction mais ne bloque pas le compte : seul un
    analyste humain peut bloquer un compte.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np

from .features import ML_FEATURES
from .rules.engine import ACTION_RANK, RuleEngine

DECISIONS = ["allow", "review", "hold", "block"]


class BehaviorModel:
    """
    Enveloppe d'un détecteur non supervisé scikit-learn + CALIBRATION.

    `score_samples` d'un Isolation Forest n'a pas d'unité interprétable. On
    le convertit en percentile par rapport aux scores de l'entraînement
    (« cette transaction est plus anormale que 99,3 % des transactions
    normales »), puis en risque 0-1 : seuls les 10 % les plus atypiques
    obtiennent un risque non nul.
    """

    def __init__(self, estimator, features: list[str], reference_scores: np.ndarray,
                 name: str = "djib-behavior", version: str = "dev"):
        self.estimator = estimator
        self.features = list(features)
        self.reference = np.sort(np.asarray(reference_scores, dtype=float))
        self.name, self.version = name, version

    def raw_scores(self, X) -> np.ndarray:
        """Score d'anomalie brut : plus c'est grand, plus c'est anormal."""
        return -self.estimator.score_samples(X)

    def percentiles(self, raw: np.ndarray) -> np.ndarray:
        return np.searchsorted(self.reference, raw, side="right") / len(self.reference)

    @staticmethod
    def pct_to_risk(pct: np.ndarray) -> np.ndarray:
        return np.clip((pct - 0.90) / 0.099, 0.0, 1.0)

    def risk(self, X) -> np.ndarray:
        return self.pct_to_risk(self.percentiles(self.raw_scores(X)))

    def vectorize(self, features: dict) -> np.ndarray:
        return np.array([[float(features.get(f, 0.0)) for f in self.features]])

    def score_one(self, features: dict) -> float:
        return float(self.risk(self.vectorize(features))[0])


@dataclass
class RiskResult:
    score: float
    rule_score: float
    ml_score: float
    decision: str
    hits: list = field(default_factory=list)
    rules_version: str = ""
    model_version: str = ""
    shadow_score: float | None = None
    shadow_version: str | None = None
    latency_ms: float = 0.0

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["hits"] = [h.to_dict() if hasattr(h, "to_dict") else h for h in self.hits]
        return d

    @property
    def explanation(self) -> str:
        if not self.hits:
            return f"Aucune règle déclenchée · anomalie comportementale ML {self.ml_score:.0%}"
        return " | ".join(h.name for h in self.hits) + f" · ML {self.ml_score:.0%}"


class FraudScorer:
    def __init__(self, engine: RuleEngine, model: BehaviorModel | None = None,
                 decision: dict | None = None, shadow: BehaviorModel | None = None):
        from .config import load_params
        self.engine, self.model, self.shadow = engine, model, shadow
        self.cfg = decision or load_params()["decision"]

    def decide(self, score: float, rule_action: str, has_hits: bool) -> str:
        if score >= self.cfg["block"]:
            d = "block"
        elif score >= self.cfg["hold"]:
            d = "hold"
        elif score >= self.cfg["review"]:
            d = "review"
        else:
            d = "allow"
        if not has_hits and ACTION_RANK[d] > ACTION_RANK["review"]:
            d = "review"                       # le ML seul ne gèle jamais l'argent
        forced = rule_action if rule_action in DECISIONS else "allow"
        return max(d, forced, key=ACTION_RANK.get)

    def score(self, features: dict) -> RiskResult:
        t0 = time.perf_counter()
        rule_score, action, hits = self.engine.evaluate(features)
        ml = self.model.score_one(features) if self.model else 0.0
        w = float(self.cfg.get("ml_weight", 0.6))
        total = 1 - (1 - rule_score) * (1 - w * ml)
        res = RiskResult(
            score=round(total, 4), rule_score=round(rule_score, 4), ml_score=round(ml, 4),
            decision=self.decide(total, action, bool(hits)), hits=hits,
            rules_version=self.engine.version,
            model_version=f"{self.model.name}:{self.model.version}" if self.model else "none",
        )
        if self.shadow is not None:         # déploiement SHADOW : on score, on ne décide pas
            res.shadow_score = round(self.shadow.score_one(features), 4)
            res.shadow_version = f"{self.shadow.name}:{self.shadow.version}"
        res.latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        return res

    def score_frame(self, df, use_ml: bool = True):
        """Version vectorisée pour l'évaluation hors-ligne (mêmes formules)."""
        import pandas as pd
        evals = [self.engine.evaluate(r) for r in df.to_dict("records")]
        rs = np.array([e[0] for e in evals])
        acts = [e[1] for e in evals]
        nhits = np.array([len(e[2]) for e in evals])
        hit_ids = [",".join(h.id for h in e[2]) for e in evals]
        ml = self.model.risk(df[self.model.features].astype(float).values) if (use_ml and self.model) else np.zeros(len(df))
        w = float(self.cfg.get("ml_weight", 0.6))
        total = 1 - (1 - rs) * (1 - w * ml)
        dec = [self.decide(t, a, n > 0) for t, a, n in zip(total, acts, nhits)]
        return pd.DataFrame({"rule_score": rs, "ml_score": ml, "score": total,
                             "decision": dec, "n_hits": nhits, "rules": hit_ids}, index=df.index)


def ml_feature_list() -> list[str]:
    return list(ML_FEATURES)
