"""Tests du service de scoring (contrat d'API + cohérence avec la bibliothèque)."""
import pytest
from fastapi.testclient import TestClient

from serving.app import app

NORMAL = {"amount": 3000, "amount_log": 8.0, "amount_robust_z": 0.2, "amount_to_max_ratio": 0.5,
      "amount_to_balance": 0.05, "out_count_10m": 0, "out_count_1h": 0, "out_count_24h": 1,
      "out_sum_24h_share": 0.05, "distinct_recipients_1h": 1, "new_recipient": 0, "recipient_fanin_1h": 1,
      "pass_through_ratio": 0, "same_amount_count_1h": 0, "hour_sin": 0.5, "hour_cos": -0.8,
      "night_unusual": 0, "account_age_log": 5.3, "account_age_days": 200, "new_device": 0, "device_accounts": 1,
      "failed_logins_1h": 0, "recent_credential_change": 0, "sim_swap_recent": 0, "ip_foreign": 0,
      "keyword_hits": 0, "round_trip": 0, "history_len_log": 3.5, "history_len": 30, "tx_type": "transfer",
      "is_withdrawal": 0, "description": "courses", "near_threshold": 0, "near_threshold_count_24h": 0,
      "round_amount": 0}


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as client:      # modèles chargés une fois pour tout le module
        yield client


def test_health_and_score(c):
    h = c.get("/health").json()
    assert h["status"] == "ok" and h["rules_version"] and h["model_version"]
    r = c.post("/v1/score", json={"features": NORMAL}).json()
    assert r["decision"] in ("allow", "review") and 0 <= r["score"] <= 1


def test_sim_swap_drain_is_held(c):
    bad = NORMAL | {"amount": 140000, "amount_log": 11.85, "amount_to_balance": 0.97, "new_recipient": 1,
                    "new_device": 1, "sim_swap_recent": 1, "recent_credential_change": 1, "amount_robust_z": 25}
    r = c.post("/v1/score", json={"features": bad}).json()
    assert r["decision"] in ("hold", "block")
    assert any("SIM" in h["name"] for h in r["hits"])


def test_kaggle_lab_onnx(c):
    normal = c.post("/v1/lab/kaggle", json={"Time": 40000, "Amount": 20, "V": [0.0] * 28}).json()
    weird = c.post("/v1/lab/kaggle", json={"Time": 3600, "Amount": 1, "V": [-15.0] * 14 + [12.0] * 14}).json()
    assert normal["runtime"] == "onnxruntime"
    assert weird["anomaly_score"] > normal["anomaly_score"]


def test_validation_and_admin(c):
    assert c.post("/v1/lab/kaggle", json={"Time": 1, "Amount": -5, "V": [0] * 28}).status_code == 422
    assert c.post("/v1/lab/kaggle", json={"Time": 1, "Amount": 5}).status_code == 422          # champ absent
    assert c.post("/v1/lab/kaggle", json={"Time": 1, "Amount": 5, "V": [0] * 28,
                                          "Class": 1}).status_code == 422                       # champ en trop
    assert c.post("/admin/reload", headers={"X-Admin-Token": "faux"}).status_code == 403
