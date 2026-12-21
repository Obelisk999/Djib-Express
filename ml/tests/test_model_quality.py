"""
Tests de MODÈLE et de PIPELINE issus des séances 3-4 et des TP03-TP04 :

  * la porte de qualité échoue vraiment (seuil impossible 1,01) ;
  * non-régression Δ ≥ −0,02 ;
  * politique de promotion : approbation documentée obligatoire ;
  * manifeste de run complet (champs exigés au TD02) ;
  * métriques adaptées au déséquilibre (MCC, exactitude équilibrée) ;
  * McNemar, bootstrap ;
  * rechargement de l'artefact de production + prédiction (forme, bornes) ;
  * parité ONNX ↔ scikit-learn (ε = 1e-3, comme le test de parité PMML du cours) ;
  * le modèle de production bat sa ligne de base sur le jeu de test.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from fraudml import gates, registry
from fraudml.config import REGISTRY_DIR, REPORTS_DIR
from fraudml.evaluate import bootstrap_ci, mcnemar, metrics_at_threshold
from fraudml.features import ML_FEATURES
from fraudml.tracking import REQUIRED_FIELDS, write_manifest


# ------------------------------------------------------------------ porte de qualité
def test_gate_passes_then_fails_with_impossible_threshold():
    ok = gates.QualityGate("demo").require("f1 ≥ seuil", 0.91, ">=", 0.85)
    assert ok.passed
    ko = gates.QualityGate("demo").require("f1 ≥ seuil", 0.91, ">=", 1.01)   # TP03 : seuil 1,01
    assert not ko.passed
    assert ko.to_dict()["checks"][0]["passed"] is False


def test_gate_requires_every_check_and_is_never_empty():
    g = gates.QualityGate("demo").require("a", 1, "==", 1).require("b", 0.4, ">", 0.5)
    assert not g.passed and g.as_flags() == {"a": True, "b": False}
    assert not gates.QualityGate("vide").passed


@pytest.mark.parametrize("new, champ, ok", [(0.80, 0.81, True), (0.78, 0.81, False), (0.9, None, True)])
def test_non_regression_tolerance(new, champ, ok):
    delta, minimum = gates.non_regression(new, champ, 0.02)
    assert (delta >= minimum) is ok


# ------------------------------------------------------------------ politique de promotion
def test_promotion_needs_approver_and_note(tmp_path):
    for i in range(2):
        v = registry.register("m", {"w": i}, {"pr_auc": 0.5 + i / 10}, {}, data_version="d", root=tmp_path)
        registry.champion_challenger("m", v, "pr_auc", True, root=tmp_path, auto_promote=False)
    entry = registry.load_index(tmp_path)["models"]["m"]
    assert entry["production"] == "v1" and entry["staging"] == "v2"          # candidat en shadow
    assert entry["versions"][1]["validation_status"] == "pending"
    with pytest.raises(ValueError):
        registry.promote("m", "v2", "", "", root=tmp_path)
    registry.promote("m", "v2", "Analyste", "Meilleure PR-AUC, revue OK", root=tmp_path)
    entry = registry.load_index(tmp_path)["models"]["m"]
    assert entry["production"] == "v2"
    last = entry["versions"][1]["history"][-1]
    assert last["approver"] == "Analyste" and last["event"] == "approved_promotion"


def test_rejected_version_cannot_be_promoted(tmp_path):
    registry.register("m", {}, {"pr_auc": 0.9}, {}, data_version="d", root=tmp_path)
    v2 = registry.register("m", {}, {"pr_auc": 0.1}, {}, data_version="d", root=tmp_path)
    registry.champion_challenger("m", "v1", "pr_auc", True, root=tmp_path)
    registry.champion_challenger("m", v2, "pr_auc", False, root=tmp_path)
    with pytest.raises(ValueError):
        registry.promote("m", v2, "Analyste", "forcer", root=tmp_path)


def test_delivery_metrics_count_rollbacks(tmp_path):
    for i in range(2):
        v = registry.register("m", {}, {"pr_auc": 0.5 + i}, {}, data_version="d", root=tmp_path)
        registry.champion_challenger("m", v, "pr_auc", True, root=tmp_path)
    registry.rollback("m", root=tmp_path)
    d = registry.delivery_metrics("m", root=tmp_path)
    assert d["deployments"] == 3 and d["rollbacks"] == 1
    assert d["change_failure_rate"] == pytest.approx(1 / 3, abs=1e-3)


# ------------------------------------------------------------------ manifeste (TD02)
def test_manifest_has_required_fields(tmp_path):
    man = write_manifest("demo", data={"path": "x", "sha256": "ab" * 32}, split={"train": 7, "test": 3},
                         seed=42, params={"a": 1}, primary_metric="pr_auc", metrics={"pr_auc": 0.5},
                         variability={"std": 0.01}, quality_gate={"passed": True}, out_dir=tmp_path / "runs")
    for f in REQUIRED_FIELDS:
        assert f in man, f
    assert len(man["git"]["commit"]) >= 7 and man["environment"]["packages"]["scikit-learn"]
    saved = json.loads((tmp_path / "runs" / f"{man['run_id']}.json").read_text(encoding="utf-8"))
    assert saved["data"]["sha256"] == "ab" * 32


@pytest.mark.parametrize("track", ["kaggle", "djib"])
def test_last_training_run_left_a_manifest(track):
    p = REPORTS_DIR / f"manifest_{track}.json"
    if not p.exists():
        pytest.skip("pas encore de run tracé")
    man = json.loads(p.read_text(encoding="utf-8"))
    assert all(f in man for f in REQUIRED_FIELDS)
    assert len(man["data"]["sha256"]) == 64
    assert man["quality_gate"]["checks"]


# ------------------------------------------------------------------ métriques
def test_mcc_exposes_a_useless_always_normal_model():
    y = np.array([0] * 995 + [1] * 5)
    m = metrics_at_threshold(y, np.zeros(1000), 0.5)
    assert m["accuracy"] > 0.99                 # l'accuracy flatte…
    assert m["mcc"] == 0 and m["balanced_accuracy"] == 0.5   # … MCC et exactitude équilibrée non


def test_mcnemar_and_bootstrap():
    rng = np.random.default_rng(0)
    y = (rng.random(4000) < 0.05).astype(int)
    good, bad = y.copy(), np.zeros_like(y)
    assert mcnemar(y, good, bad)["significant_5pct"]
    assert not mcnemar(y, good, good)["significant_5pct"]
    ci = bootstrap_ci(y, y + rng.normal(0, 0.5, len(y)), n=200)
    assert ci["ci_low"] <= ci["point"] <= ci["ci_high"]


# ------------------------------------------------------------------ artefact de production
def test_production_artifact_reloads_and_predicts_in_range():
    model = registry.load("djib-behavior")
    if model is None:
        pytest.skip("aucun modèle en production")
    meta = registry.describe("djib-behavior")
    ref = pd.read_parquet(REGISTRY_DIR / meta["path"] / "reference_features.parquet")
    X = ref[ML_FEATURES].astype(float).values[:500]
    risk = model.risk(X)
    assert risk.shape == (500,) and np.all((risk >= 0) & (risk <= 1))
    assert np.array_equal(risk, registry.load("djib-behavior").risk(X))     # déterministe


def test_onnx_export_matches_sklearn():
    """Parité de sérialisation (cf. test de parité PMML du cours, ε = 1e-3)."""
    pytest.importorskip("onnxruntime")
    import joblib
    import onnxruntime as ort
    onnx_path = REGISTRY_DIR / "kaggle-isoforest" / "model.onnx"
    entry = registry.load_index()["models"].get("kaggle-isoforest")
    if not entry or not onnx_path.exists():
        pytest.skip("export ONNX absent")
    latest = entry["versions"][-1]                     # l'export suit la dernière version entraînée
    model = joblib.load(REGISTRY_DIR / latest["path"] / "model.joblib")
    rng = np.random.default_rng(0)
    X = rng.normal(size=(300, len(model.features))).astype(np.float32)
    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    onnx_scores = np.asarray(sess.run(None, {sess.get_inputs()[0].name: X})[1]).ravel()
    sk = model.estimator.decision_function(X)
    assert np.max(np.abs(onnx_scores - sk)) < 1e-3


@pytest.mark.parametrize("report, model_key, base_key", [
    ("metrics_djib.json", ("comparison", "hybrid", "pr_auc"), ("comparison", "rules", "pr_auc")),
    ("metrics_kaggle.json", ("models", "if", "pr_auc"), ("baselines", "montant élevé (heuristique naïve)", "pr_auc")),
])
def test_model_beats_its_baseline(report, model_key, base_key):
    p = REPORTS_DIR / report
    d = json.loads(p.read_text(encoding="utf-8"))

    def get(keys):
        cur = d
        for k in keys:
            if k not in cur:
                pytest.skip(f"{report} antérieur aux lignes de base")
            cur = cur[k]
        return cur
    assert get(model_key) > get(base_key)
