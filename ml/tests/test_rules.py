"""
Tests du moteur de règles — « If it isn't tested, it is broken » (slide 18).
Chaque règle critique est vérifiée sur un cas positif ET un cas négatif.
"""
import pytest

from fraudml.rules import RuleEngine, RuleError

BASE = {  # transaction banale d'un client installé
    "amount": 5000, "amount_robust_z": 0.2, "history_len": 40, "amount_to_balance": 0.05,
    "out_count_10m": 1, "out_count_1h": 1, "out_count_24h": 2, "out_sum_24h_share": 0.1,
    "distinct_recipients_1h": 1, "new_recipient": 0, "recipient_fanin_1h": 1,
    "pass_through_ratio": 0, "same_amount_count_1h": 0, "near_threshold": 0,
    "near_threshold_count_24h": 0, "round_trip": 0, "recipient_age_days": 400,
    "receiver_flagged": 0, "new_device": 0, "recent_credential_change": 0,
    "failed_logins_1h": 0, "sim_swap_recent": 0, "device_accounts": 1,
    "description": "loyer", "night_unusual": 0, "account_age_days": 500,
    "is_withdrawal": 0, "ip_foreign": 0,
}


@pytest.fixture(scope="module")
def engine():
    return RuleEngine.default()


def hits(engine, **over):
    _, _, h = engine.evaluate({**BASE, **over})
    return {x.id for x in h}


def test_baseline_is_clean(engine):
    score, action, h = engine.evaluate(BASE)
    assert h == [] and score == 0 and action == "allow"


@pytest.mark.parametrize("over,rule", [
    ({"out_count_10m": 6}, "R01_BURST_10MIN"),
    ({"near_threshold": 1, "near_threshold_count_24h": 2}, "R06_STRUCTURING"),
    ({"same_amount_count_1h": 4}, "R07_SMURFING"),
    ({"distinct_recipients_1h": 5, "new_recipient": 1}, "R08_FAN_OUT"),
    ({"recipient_fanin_1h": 6}, "R09_FAN_IN_MULE"),
    ({"pass_through_ratio": 0.95, "new_recipient": 1, "amount": 50000}, "R10_PASS_THROUGH"),
    ({"receiver_flagged": 1}, "R13_WATCHLIST"),
    ({"new_device": 1, "new_recipient": 1, "failed_logins_1h": 4}, "R14_ATO_SIGNALS"),
    ({"sim_swap_recent": 1, "amount": 20000}, "R15_SIM_SWAP"),
    ({"device_accounts": 4}, "R17_DEVICE_FARM"),
    ({"description": "Frais de dossier LOT GAGNANT", "new_recipient": 1}, "R18_SCAM_KEYWORDS"),
    ({"is_withdrawal": 1, "pass_through_ratio": 0.98, "amount": 120000}, "R20_CASH_OUT"),
])
def test_rule_fires(engine, over, rule):
    assert rule in hits(engine, **over)


def test_structuring_needs_repetition(engine):
    """Un seul montant à 95 000 Fdj n'est PAS du structuring."""
    assert "R06_STRUCTURING" not in hits(engine, near_threshold=1, near_threshold_count_24h=0)


def test_keywords_are_accent_insensitive(engine):
    assert "R18_SCAM_KEYWORDS" in hits(engine, description="Félicitations, vous êtes GAGNANT !", new_recipient=1)


def test_scam_keywords_ignored_for_known_recipient(engine):
    assert "R18_SCAM_KEYWORDS" not in hits(engine, description="investissement", new_recipient=0)


def test_noisy_or_combination(engine):
    s1, _, _ = engine.evaluate({**BASE, "device_accounts": 4})
    s2, _, _ = engine.evaluate({**BASE, "device_accounts": 4, "sim_swap_recent": 1, "amount": 20000})
    assert 0 < s1 < s2 < 1
    assert s2 == pytest.approx(1 - (1 - 0.55) * (1 - 0.80))


def test_strongest_action_wins(engine):
    _, action, _ = engine.evaluate({**BASE, "receiver_flagged": 1, "out_count_1h": 9})
    assert action == "block"


@pytest.mark.parametrize("bad", [
    {"id": "X", "name": "x", "category": "c", "score": 0.5, "when": {"feature": "a", "op": "__import__", "value": 1}},
    {"id": "X", "name": "x", "category": "c", "score": 1.5, "when": {"feature": "a", "op": ">", "value": 1}},
    {"id": "X", "name": "x", "category": "c", "score": 0.5, "action": "nuke", "when": {"feature": "a", "op": ">", "value": 1}},
    {"id": "X", "name": "x", "category": "c", "score": 0.5, "when": {"all": []}},
])
def test_malformed_rules_rejected(bad):
    """Sécurité : une règle injectée (par ex. par un texte web malveillant) est refusée."""
    with pytest.raises(RuleError):
        RuleEngine({"version": "t", "rules": [bad]})


def test_unique_ids_and_version(engine):
    assert len({r.id for r in engine.rules}) == len(engine.rules) >= 20
    assert engine.version
