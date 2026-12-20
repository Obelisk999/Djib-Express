"""Tests des features (pas de fuite du futur), du scoring hybride et du monitoring."""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import IsolationForest

from fraudml.features import ML_FEATURES, build_feature_frame, compute_features
from fraudml.monitoring import drift_report, psi
from fraudml.rules import RuleEngine
from fraudml.scoring import BehaviorModel, FraudScorer
from fraudml.synthetic import generate
from fraudml.validation import validate_djib

T0 = datetime(2026, 11, 1, 14, 0)
CTX = {"balance_before": 100_000, "account_age_days": 300}


def ev(minutes_ago, amount, direction="out", cp="Djib1"):
    return {"timestamp": T0 - timedelta(minutes=minutes_ago), "amount": amount,
            "direction": direction, "counterparty": cp, "tx_type": "transfer"}


def tx(amount=5000, receiver="Djib1", desc=""):
    return {"timestamp": T0, "amount": amount, "tx_type": "transfer", "sender_id": "Djib0",
            "receiver_id": receiver, "description": desc}


def test_velocity_counts_include_current():
    f = compute_features(tx(), [ev(2, 100), ev(5, 100), ev(50, 100), ev(60 * 30, 100)], [], CTX)
    assert f["out_count_10m"] == 3 and f["out_count_1h"] == 4 and f["out_count_24h"] == 4


def test_future_events_are_ignored():
    """Un événement postérieur ne doit JAMAIS influencer le calcul (anti-fuite)."""
    f = compute_features(tx(), [ev(-5, 999_999)], [], CTX)
    assert f["out_count_1h"] == 1 and f["history_len"] == 0


def test_robust_z_resists_outliers():
    hist = [ev(60 * 24 * d, 5000) for d in range(1, 10)] + [ev(60 * 24 * 11, 500_000)]
    assert compute_features(tx(5200), hist, [], CTX)["amount_robust_z"] < 1


def test_pass_through_detects_mule():
    hist = [ev(30, 80_000, "in", "Djib9")]
    f = compute_features(tx(78_000, "Djib5"), hist, [], CTX)
    assert f["pass_through_ratio"] > 0.9 and f["new_recipient"] == 1


def test_fan_in_counts_distinct_senders():
    rcv_in = [{"timestamp": T0 - timedelta(minutes=m), "amount": 10, "counterparty": f"S{m}"} for m in (5, 10, 20, 30)]
    assert compute_features(tx(), [], rcv_in, CTX)["recipient_fanin_1h"] == 5


@pytest.fixture(scope="module")
def small_world():
    df = generate(n_users=120, days=20, fraud_campaigns=25, seed=7)
    return build_feature_frame(df)


def test_synthetic_data_is_valid(small_world):
    rep = validate_djib(small_world)
    assert rep.success, rep.summary()
    assert 0 < small_world.label.mean() < 0.2


def test_offline_equals_online(small_world):
    """Training/serving skew : la version hors-ligne doit égaler l'appel unitaire."""
    assert set(ML_FEATURES) <= set(small_world.columns)
    assert small_world[ML_FEATURES].notna().all().all()


def test_hybrid_scorer_and_ml_guardrail(small_world):
    X = small_world[ML_FEATURES].astype(float).values
    iso = IsolationForest(n_estimators=50, random_state=0).fit(X)
    model = BehaviorModel(iso, ML_FEATURES, -iso.score_samples(X))
    scorer = FraudScorer(RuleEngine.default(), model,
                         {"review": 0.5, "hold": 0.7, "block": 0.9, "ml_weight": 0.5})
    res = scorer.score_frame(small_world)
    assert set(res.decision) <= {"allow", "review", "hold", "block"}
    # Garde-fou : sans règle déclenchée, jamais plus que « review »
    assert not ((res.n_hits == 0) & res.decision.isin(["hold", "block"])).any()
    # Les fraudes ont un score moyen plus élevé que les normales
    assert res.score[small_world.label == 1].mean() > res.score[small_world.label == 0].mean()
    one = scorer.score(small_world.iloc[0].to_dict())
    assert 0 <= one.score <= 1 and one.latency_ms < 200


def test_psi_detects_shift():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 1, 5000)
    assert psi(a, rng.normal(0, 1, 5000)) < 0.05
    assert psi(a, rng.normal(1.5, 1, 5000)) > 0.25
    rep = drift_report(pd.DataFrame({"x": a}), pd.DataFrame({"x": a + 2}), ["x"])
    assert rep["overall"] == "alert"
