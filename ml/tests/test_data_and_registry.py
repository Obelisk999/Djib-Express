"""Tests de données (Great Expectations-like), du registre et de la qualité du modèle de production."""
import numpy as np
import pandas as pd
import pytest

from fraudml import registry
from fraudml.config import REGISTRY_DIR
from fraudml.data import clean_kaggle
from fraudml.validation import KAGGLE_COLUMNS, validate_kaggle


def fake_kaggle(n=200_000, fraud=0.002, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(rng.normal(0, 1, (n, 28)), columns=[f"V{i}" for i in range(1, 29)])
    df.insert(0, "Time", np.sort(rng.uniform(0, 172000, n)))
    df["Amount"] = rng.exponential(80, n)
    df["Class"] = (rng.random(n) < fraud).astype(int)
    return df[KAGGLE_COLUMNS]


def test_validation_passes_on_clean_data():
    assert validate_kaggle(fake_kaggle()).success


def test_validation_catches_corruption():
    df = fake_kaggle()
    df.loc[5, "Amount"] = -10                    # montant négatif
    df.loc[7, "V3"] = np.nan                     # valeur manquante
    rep = validate_kaggle(df)
    assert not rep.success
    failed = {r.name for r in rep.results if not r.success}
    assert "Amount ≥ 0" in failed and "aucune valeur manquante" in failed


def test_validation_catches_wrong_file():
    df = fake_kaggle(fraud=0.30)                 # taux de fraude absurde → mauvais fichier
    assert not validate_kaggle(df).success


def test_cleaning_removes_duplicates_and_adds_features():
    df = fake_kaggle(1000)
    df = pd.concat([df, df.iloc[:10]])
    out, log = clean_kaggle(df)
    assert log["duplicates_removed"] == 10 and len(out) == 1000
    assert {"amount_log", "hour_sin", "hour_cos"} <= set(out.columns)


def test_registry_lifecycle(tmp_path):
    v1 = registry.register("m", {"w": 1}, {"pr_auc": 0.3}, {}, data_version="d1", root=tmp_path)
    registry.champion_challenger("m", v1, "pr_auc", True, root=tmp_path)
    v2 = registry.register("m", {"w": 2}, {"pr_auc": 0.2}, {}, data_version="d1", root=tmp_path)
    assert "staging" in registry.champion_challenger("m", v2, "pr_auc", True, root=tmp_path)
    v3 = registry.register("m", {"w": 3}, {"pr_auc": 0.4}, {}, data_version="d2", root=tmp_path)
    assert registry.champion_challenger("m", v3, "pr_auc", True, root=tmp_path).startswith("production")
    assert registry.load("m", root=tmp_path) == {"w": 3}
    assert registry.rollback("m", root=tmp_path) == "v1"
    assert registry.load("m", root=tmp_path) == {"w": 1}
    v4 = registry.register("m", {"w": 4}, {"pr_auc": 0.9}, {}, data_version="d3", root=tmp_path)
    assert "rejected" in registry.champion_challenger("m", v4, "pr_auc", False, root=tmp_path)
    assert (tmp_path / "m" / "v3" / "model_card.md").exists()


@pytest.mark.skipif(registry.describe("djib-behavior", root=REGISTRY_DIR) is None,
                    reason="aucun modèle en production (lancer python -m fraudml.train)")
def test_production_model_meets_quality_gates():
    """Test de MODÈLE : le modèle servi en production respecte les seuils de params.yaml."""
    from fraudml.config import load_params
    meta = registry.describe("djib-behavior")
    qg = load_params()["quality_gates"]
    assert meta["metrics"]["hybrid_recall_review"] >= qg["djib_min_recall_at_budget"]
    assert meta["metrics"]["normal_hold_rate"] < 0.01
    model = registry.load("djib-behavior")
    assert model.score_one({}) >= 0     # robuste à des features manquantes
