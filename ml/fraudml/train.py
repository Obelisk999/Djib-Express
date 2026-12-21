"""
Pipeline d'ENTRAÎNEMENT (2ᵉ pipeline du cours, slide 12/29).

Deux familles de modèles, deux objectifs :

1. `kaggle`  — répond au SUJET du projet : détection NON SUPERVISÉE sur le
   dataset Credit Card Fraud, comparaison Isolation Forest / One-Class SVM /
   Local Outlier Factor (+ ensemble), visualisation des anomalies.
   XGBoost supervisé n'est entraîné QUE comme plafond de référence.

2. `djib`    — modèle comportemental de l'application Djib Express
   (Isolation Forest sur les features de `features.py`), combiné au moteur
   de règles. C'est lui qui tourne en production dans Django / FastAPI.

Usage :  python -m fraudml.train kaggle | djib | all
"""
from __future__ import annotations

import argparse
import json
import time
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.kernel_approximation import Nystroem
from sklearn.linear_model import SGDOneClassSVM
from sklearn.metrics import precision_recall_curve, roc_curve
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler

from . import registry
from .config import FIGURES_DIR, REPORTS_DIR, load_params, params_hash, repo_path
from .data import FEATURES_KAGGLE, build_kaggle_dataset, data_version, file_sha256, stratified_split, temporal_split
from .evaluate import (
    baseline_report,
    bootstrap_ci,
    full_report,
    mcnemar,
    metrics_at_threshold,
    ranking_metrics,
    robustness_test,
    slice_report,
)
from .features import ML_FEATURES, build_feature_frame
from .gates import QualityGate, non_regression
from .monitoring import drift_report
from .rules import RuleEngine
from .scoring import BehaviorModel, FraudScorer
from .tracking import log_run, write_manifest
from .validation import validate_djib

warnings.filterwarnings("ignore", category=UserWarning)

# Palette commune au site, à l'app et aux rapports
C = {"if": "#0EA5E9", "ocsvm": "#8B5CF6", "lof": "#F59E0B", "ens": "#10B981",
     "xgb": "#64748B", "fraud": "#F43F5E", "normal": "#94A3B8", "ink": "#0F172A"}
LABELS = {"if": "Isolation Forest", "ocsvm": "One-Class SVM", "lof": "LOF (novelty)",
          "ens": "Ensemble IF+OCSVM+LOF", "xgb": "XGBoost (supervisé, plafond)"}

plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 9,
                     "axes.titleweight": "bold", "axes.titlesize": 10})


def _save(fig, name):
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / name, bbox_inches="tight")
    plt.close(fig)


def _pct(ref_sorted: np.ndarray, s: np.ndarray) -> np.ndarray:
    return np.searchsorted(ref_sorted, s, side="right") / len(ref_sorted)


# =============================================================================
#  1) PISTE KAGGLE — exigence du sujet
# =============================================================================
def train_kaggle() -> dict:
    P = load_params()
    kp, seed = P["kaggle"], P["seed"]
    t0 = time.time()
    df = build_kaggle_dataset()
    tr, va, te = stratified_split(df, P["data"]["split"]["train"], P["data"]["split"]["val"], seed)
    print(f"[kaggle] train={len(tr):,} ({tr.Class.mean():.3%})  val={len(va):,} ({va.Class.mean():.3%})"
          f"  test={len(te):,} ({te.Class.mean():.3%})")

    # Normalisation : RobustScaler AJUSTÉ SUR LE TRAIN UNIQUEMENT (pas de fuite)
    scaler = RobustScaler().fit(tr[FEATURES_KAGGLE])
    Xtr, Xva, Xte = (scaler.transform(d[FEATURES_KAGGLE]) for d in (tr, va, te))
    ytr, yva, yte = tr.Class.values, va.Class.values, te.Class.values
    rng = np.random.default_rng(seed)

    # --- Isolation Forest ------------------------------------------------------
    ip = kp["isolation_forest"]
    iso = IsolationForest(n_estimators=ip["n_estimators"], max_samples=ip["max_samples"],
                          max_features=ip["max_features"], random_state=seed, n_jobs=-1).fit(Xtr)
    # --- One-Class SVM (noyau RBF approché par Nystroem → linéaire en n) --------
    op = kp["ocsvm"]
    idx = rng.choice(len(Xtr), size=min(op["fit_sample"], len(Xtr)), replace=False)
    ocsvm = make_pipeline(Nystroem(gamma=op["gamma"], n_components=op["nystroem_components"], random_state=seed),
                          SGDOneClassSVM(nu=op["nu"], random_state=seed)).fit(Xtr[idx])
    # --- LOF en mode novelty (fit sur le passé, score sur le futur) -----------
    lp = kp["lof"]
    idx = rng.choice(len(Xtr), size=min(lp["fit_sample"], len(Xtr)), replace=False)
    lof = LocalOutlierFactor(n_neighbors=lp["n_neighbors"], novelty=True, n_jobs=-1).fit(Xtr[idx])

    scorers = {"if": iso.score_samples, "ocsvm": ocsvm.score_samples, "lof": lof.score_samples}
    S_val, S_te = {}, {}
    for k, fn in scorers.items():
        S_val[k], S_te[k] = -fn(Xva), -fn(Xte)             # + grand = + anormal
    # Ensemble : moyenne des RANGS (percentiles calibrés sur la validation, sans label)
    refs = {k: np.sort(S_val[k]) for k in scorers}
    S_val["ens"] = np.mean([_pct(refs[k], S_val[k]) for k in scorers], axis=0)
    S_te["ens"] = np.mean([_pct(refs[k], S_te[k]) for k in scorers], axis=0)

    # --- Plafond supervisé (XGBoost) — pour situer les modèles non supervisés ---
    try:
        from xgboost import XGBClassifier
        xgb = XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.08, subsample=0.8,
                            scale_pos_weight=(ytr == 0).sum() / max((ytr == 1).sum(), 1),
                            eval_metric="aucpr", random_state=seed, n_jobs=-1).fit(Xtr, ytr)
        S_val["xgb"], S_te["xgb"] = xgb.predict_proba(Xva)[:, 1], xgb.predict_proba(Xte)[:, 1]
    except Exception as exc:  # pragma: no cover
        print("XGBoost indisponible :", exc)

    budgets = kp["alert_budgets"]
    results = {k: full_report(yva, S_val[k], yte, S_te[k], budgets, te.Amount.values) for k in S_te}
    op_b = str(kp["operating_budget"])

    print(f"\n{'Modèle':<32}{'ROC-AUC':>9}{'PR-AUC':>9}{'Préc@0,2%':>11}{'Rappel@0,2%':>13}")
    for k, r in results.items():
        b = r["budgets"][op_b]
        print(f"{LABELS[k]:<32}{r['roc_auc']:>9.4f}{r['pr_auc']:>9.4f}{b['precision']:>11.3f}{b['recall']:>13.3f}")

    # --- Tests de modèle (slides 29) -----------------------------------------
    te_eval = te.assign(score=S_te["if"])
    te_eval["amount_bucket"] = pd.cut(te_eval.Amount, [-1, 10, 100, 500, 1e9],
                                      labels=["<10€", "10-100€", "100-500€", ">500€"])
    te_eval["period"] = np.where(te_eval.hour.between(0, 6), "nuit (0-6h)", "jour")
    slices = pd.concat([slice_report(te_eval, "score", "Class", "amount_bucket"),
                        slice_report(te_eval, "score", "Class", "period")])
    robust = robustness_test(lambda X: -iso.score_samples(X), Xte, yte)
    print(f"[robustesse IF] spearman={robust['spearman']:.4f}  ΔPR-AUC={robust['pr_auc_drop']:+.4f}")

    # --- Test de DÉRIVE : même Isolation Forest, mais split CHRONOLOGIQUE --------
    # (entraîné sur le passé, évalué sur le futur) → mesure l'effet du temps.
    ttr, tva, tte = temporal_split(df, P["data"]["split"]["train"], P["data"]["split"]["val"])
    tsc = RobustScaler().fit(ttr[FEATURES_KAGGLE])
    tiso = IsolationForest(n_estimators=ip["n_estimators"], max_samples=ip["max_samples"],
                           random_state=seed, n_jobs=-1).fit(tsc.transform(ttr[FEATURES_KAGGLE]))
    temporal = full_report(tva.Class.values, -tiso.score_samples(tsc.transform(tva[FEATURES_KAGGLE])),
                           tte.Class.values, -tiso.score_samples(tsc.transform(tte[FEATURES_KAGGLE])),
                           budgets, tte.Amount.values)
    temporal["fraud_rate_by_period"] = {"train": float(ttr.Class.mean()), "val": float(tva.Class.mean()),
                                        "test": float(tte.Class.mean())}
    print(f"[dérive temporelle IF] PR-AUC stratifié={results['if']['pr_auc']:.3f} → temporel={temporal['pr_auc']:.3f}")

    # --- Figures -------------------------------------------------------------
    _kaggle_figures(df, tr, te, Xte, yte, S_te, results, iso, op_b, kp, slices)

    # --- Choix du modèle : sur la VALIDATION, jamais sur le test (Lones §4.3) -----
    best_unsup = max(("if", "ocsvm", "lof", "ens"), key=lambda k: results[k]["val"]["pr_auc"])
    print(f"[sélection] meilleur non supervisé sur la validation : {LABELS[best_unsup]} "
          f"(PR-AUC val={results[best_unsup]['val']['pr_auc']:.4f})")

    # --- Lignes de base sur le MÊME test (séance 3 : comparer à un Dummy) -----------
    baselines = baseline_report(yte, {"hasard": rng.random(len(yte)),
                                      "montant élevé (heuristique naïve)": te.Amount.values})
    baselines["hasard"]["pr_auc_theorique"] = float(yte.mean())
    best_baseline = max(b["pr_auc"] for b in baselines.values())

    # --- Variabilité : 5 graines + bootstrap (séance 2 : moyenne ± dispersion) ------
    seeds, var_scores = P["evaluation"]["seeds"], []
    for s in seeds:
        m = IsolationForest(n_estimators=ip["n_estimators"], max_samples=ip["max_samples"],
                            max_features=ip["max_features"], random_state=s, n_jobs=-1).fit(Xtr)
        var_scores.append(ranking_metrics(yte, -m.score_samples(Xte))["pr_auc"])
    boot = bootstrap_ci(yte, S_te["if"], n=P["evaluation"]["bootstrap"], seed=seed)
    variability = {"seeds": seeds, "pr_auc_by_seed": var_scores, "pr_auc_mean": float(np.mean(var_scores)),
                   "pr_auc_std": float(np.std(var_scores, ddof=1)), "bootstrap_pr_auc": boot}
    print(f"[variabilité IF] PR-AUC = {variability['pr_auc_mean']:.4f} ± {variability['pr_auc_std']:.4f} "
          f"(5 graines) · IC95 bootstrap [{boot['ci_low']:.4f} ; {boot['ci_high']:.4f}]")

    # --- Porte de qualité (séance 3, TP03) -------------------------------------
    qg = P["quality_gates"]
    champ = registry.describe("kaggle-isoforest")
    delta, delta_min = non_regression(results["if"]["pr_auc"], champ["metrics"].get("pr_auc") if champ else None,
                                      qg["max_regression"])
    manifest_data = json.loads(repo_path(P["data"]["manifest"]).read_text(encoding="utf-8"))
    gate = (QualityGate("kaggle-isoforest")
            .require("contrat de données respecté", bool(manifest_data["validation"]["success"]), "==", True)
            .require("pr_auc ≥ min", results["if"]["pr_auc"], ">=", qg["kaggle_min_pr_auc"])
            .require("roc_auc ≥ min", results["if"]["roc_auc"], ">=", qg["kaggle_min_roc_auc"])
            .require("pr_auc > meilleure ligne de base", results["if"]["pr_auc"], ">", best_baseline)
            .require("non-régression Δpr_auc vs champion", delta, ">=", delta_min)
            .require("robustesse (chute PR-AUC sous bruit)", robust["pr_auc_drop"], "<=", qg["max_robustness_drop"]))
    print(gate.summary())

    model = BehaviorModel(make_pipeline(scaler, iso), FEATURES_KAGGLE, -iso.score_samples(Xva),
                          name="kaggle-isoforest")
    flat = {"roc_auc": results["if"]["roc_auc"], "pr_auc": results["if"]["pr_auc"],
            "pr_auc_val": results["if"]["val"]["pr_auc"],
            "pr_auc_seed_mean": variability["pr_auc_mean"], "pr_auc_seed_std": variability["pr_auc_std"],
            "precision_at_budget": results["if"]["budgets"][op_b]["precision"],
            "recall_at_budget": results["if"]["budgets"][op_b]["recall"],
            "mcc_at_budget": results["if"]["budgets"][op_b]["mcc"],
            "robust_spearman": robust["spearman"]}
    version = registry.register(
        "kaggle-isoforest", model, flat, kp, data_version=data_version(),
        description="Isolation Forest non supervisé (dataset Kaggle Credit Card Fraud)",
        params_hash=params_hash(kp),
        intended_use="Benchmark académique et endpoint /lab du service de scoring (format V1..V28).",
        limitations="Variables PCA anonymisées : non transposable aux transactions mobile money.")
    decision = registry.champion_challenger("kaggle-isoforest", version, "pr_auc", gate.passed,
                                            auto_promote=P["registry"]["auto_promote"])
    print(f"[registre] kaggle-isoforest {version} → {decision}")

    try:
        from .export_onnx import export_kaggle_onnx
        onnx_info = export_kaggle_onnx(model, Xva[:2000], va[FEATURES_KAGGLE].values[:2000])
    except Exception as exc:
        onnx_info = {"error": str(exc)}
    print("[onnx]", onnx_info)

    split = {"train": len(tr), "val": len(va), "test": len(te), "strategy": "stratifiée 70/20/10",
             "fraud_train": int(ytr.sum()), "fraud_val": int(yva.sum()), "fraud_test": int(yte.sum())}
    raw = repo_path(P["data"]["raw_csv"])
    man = write_manifest(
        "kaggle", data={"raw_path": P["data"]["raw_csv"], "sha256": manifest_data.get("raw_sha256", ""),
                        "processed_path": P["data"]["processed"],
                        "processed_sha256": manifest_data.get("processed_sha256", ""),
                        "rows": int(len(df))},
        split=split, seed=seed, params=kp, primary_metric="pr_auc (test, Isolation Forest)",
        metrics={**flat, "best_unsupervised_on_val": best_unsup}, variability=variability,
        quality_gate=gate.to_dict(), registry_info={"name": "kaggle-isoforest", "version": version,
                                                    "decision": decision})
    mlf = log_run(man, registry_name="kaggle-isoforest", registry_version=version,
                  estimator=make_pipeline(scaler, iso), X_example=va[FEATURES_KAGGLE].values[:200],
                  dataset_df=df[FEATURES_KAGGLE + ["Class"]].head(1000), dataset_source=str(raw),
                  fold_scores={"pr_auc_seed": var_scores})
    print("[mlflow]", mlf)

    out = {"split": split, "models": results, "best_unsupervised": best_unsup,
           "selection": "PR-AUC de validation (le test n'est utilisé qu'une fois, pour le rapport final)",
           "baselines": baselines, "variability": variability, "slices": slices.to_dict("records"),
           "robustness": robust, "temporal_check": temporal, "quality_gates": gate.as_flags(),
           "quality_gate": gate.to_dict(), "registry": {"version": version, "decision": decision},
           "run_id": man["run_id"], "mlflow": mlf,
           "onnx": onnx_info, "duration_s": round(time.time() - t0, 1)}
    (REPORTS_DIR / "metrics_kaggle.json").write_text(json.dumps(out, indent=2, default=float), encoding="utf-8")
    return out


def _kaggle_figures(df, tr, te, Xte, yte, S, results, iso, op_b, kp, slices):
    keys = [k for k in ("if", "ocsvm", "lof", "ens", "xgb") if k in S]
    # 1. Courbes PR et ROC
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for k in keys:
        p, r, _ = precision_recall_curve(yte, S[k])
        fpr, tpr, _ = roc_curve(yte, S[k])
        ls = "--" if k == "xgb" else "-"
        ax[0].plot(r, p, ls, color=C[k], label=f"{LABELS[k]} (AP={results[k]['pr_auc']:.3f})")
        ax[1].plot(fpr, tpr, ls, color=C[k], label=f"{LABELS[k]} (AUC={results[k]['roc_auc']:.3f})")
    ax[0].axhline(yte.mean(), color="grey", lw=0.8, ls=":", label=f"hasard ({yte.mean():.3%})")
    ax[0].set(xlabel="Rappel", ylabel="Précision", title="Courbes précision-rappel (test)")
    ax[1].plot([0, 1], [0, 1], ":", color="grey")
    ax[1].set(xlabel="Taux de faux positifs", ylabel="Taux de vrais positifs", title="Courbes ROC (test)")
    for a in ax:
        a.legend(fontsize=7)
    _save(fig, "kaggle_pr_roc.png")

    # 2. Rappel en fonction du budget d'alertes
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    budgets = kp["alert_budgets"]
    for k in keys:
        ax.plot([b * 100 for b in budgets], [results[k]["budgets"][str(b)]["recall"] for b in budgets],
                "o-" if k != "xgb" else "s--", color=C[k], label=LABELS[k])
    ax.set(xlabel="Budget d'alertes (% des transactions revues)", ylabel="Rappel (fraudes détectées)",
           title="Fraudes détectées selon la capacité de revue")
    ax.legend(fontsize=7)
    _save(fig, "kaggle_budget_recall.png")

    # 3. Distribution des scores IF
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    bins = np.linspace(S["if"].min(), S["if"].max(), 80)
    ax.hist(S["if"][yte == 0], bins, color=C["normal"], alpha=0.7, density=True, label="Normales")
    ax.hist(S["if"][yte == 1], bins, color=C["fraud"], alpha=0.7, density=True, label="Fraudes")
    thr = results["if"]["budgets"][op_b]["threshold"]
    ax.axvline(thr, color=C["ink"], ls="--", lw=1, label=f"seuil budget {float(op_b):.1%}")
    ax.set(xlabel="Score d'anomalie Isolation Forest", ylabel="Densité", title="Séparation des scores (test)")
    ax.legend(fontsize=7)
    _save(fig, "kaggle_score_dist.png")

    # 4. Matrices de confusion au point de fonctionnement
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.3))
    for a, k in zip(axes, ("if", "ocsvm", "lof")):
        b = results[k]["budgets"][op_b]
        m = np.array([[b["tn"], b["fp"]], [b["fn"], b["tp"]]])
        a.imshow(m, cmap="Blues")
        for (i, j), v in np.ndenumerate(m):
            a.text(j, i, f"{v:,}", ha="center", va="center", color="white" if v > m.max() / 2 else C["ink"],
                   fontsize=10, fontweight="bold")
        a.set_xticks([0, 1], ["Normal", "Alerte"]); a.set_yticks([0, 1], ["Normal", "Fraude"])
        a.set_title(f"{LABELS[k]}\nP={b['precision']:.2f}  R={b['recall']:.2f}")
        a.grid(False)
    _save(fig, "kaggle_confusion.png")

    # 5. PCA 2D : vraies fraudes vs alertes IF
    rng = np.random.default_rng(0)
    idx = np.concatenate([np.where(yte == 1)[0], rng.choice(np.where(yte == 0)[0], 6000, replace=False)])
    Z = PCA(n_components=2, random_state=0).fit_transform(Xte[idx])
    alert = S["if"][idx] >= thr
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), sharex=True, sharey=True)
    ax[0].scatter(Z[:, 0], Z[:, 1], s=3, c=np.where(yte[idx] == 1, C["fraud"], C["normal"]), alpha=0.6)
    ax[0].set_title("Vérité terrain (rouge = fraude)")
    ax[1].scatter(Z[~alert, 0], Z[~alert, 1], s=3, c=C["normal"], alpha=0.4)
    ax[1].scatter(Z[alert, 0], Z[alert, 1], s=10, c=C["if"], edgecolor=C["ink"], lw=0.3, label="alerte IF")
    ax[1].set_title("Anomalies détectées par Isolation Forest")
    ax[1].legend(fontsize=7)
    _save(fig, "kaggle_pca.png")

    # 6. Profil des anomalies : écart standardisé moyen anomalies vs normales
    te_df = te.copy()
    te_df["alert"] = S["if"] >= thr
    cols = [f"V{i}" for i in range(1, 29)] + ["amount_log"]
    diff = ((te_df[te_df.alert][cols].mean() - te_df[~te_df.alert][cols].mean()) / te_df[cols].std())
    top = diff.abs().sort_values(ascending=False).head(12).index
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.barh(top[::-1], diff[top[::-1]], color=[C["fraud"] if v > 0 else C["if"] for v in diff[top[::-1]]])
    ax.set(xlabel="Écart moyen standardisé (alertes − normales)",
           title="Caractéristiques des transactions détectées")
    _save(fig, "kaggle_anomaly_profile.png")

    # 7. EDA rapide : classes + montants + temps
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.3))
    ax[0].bar(["Normales", "Fraudes"], df.Class.value_counts().sort_index(), color=[C["normal"], C["fraud"]])
    ax[0].set_yscale("log"); ax[0].set_title(f"Classes (fraudes = {df.Class.mean():.3%})")
    ax[1].hist(np.log1p(df.Amount[df.Class == 0]), 60, density=True, alpha=0.6, color=C["normal"], label="Normales")
    ax[1].hist(np.log1p(df.Amount[df.Class == 1]), 60, density=True, alpha=0.6, color=C["fraud"], label="Fraudes")
    ax[1].set(title="log(1 + montant)", xlabel="log1p(Amount)"); ax[1].legend(fontsize=7)
    ax[2].hist(df.hour[df.Class == 0], 48, density=True, alpha=0.6, color=C["normal"])
    ax[2].hist(df.hour[df.Class == 1], 48, density=True, alpha=0.6, color=C["fraud"])
    ax[2].set(title="Heure de la journée", xlabel="heure")
    _save(fig, "kaggle_eda.png")

    # 8. Slices
    if len(slices):
        fig, ax = plt.subplots(figsize=(6.5, 3.2))
        ax.bar(slices["slice"], slices["roc_auc"], color=C["if"])
        ax.set_ylim(0.5, 1); ax.set(title="ROC-AUC Isolation Forest par tranche (slices & edges)")
        ax.tick_params(axis="x", rotation=20)
        _save(fig, "kaggle_slices.png")


# =============================================================================
#  2) PISTE DJIB EXPRESS — modèle de production
# =============================================================================
def load_djib_features(engine: RuleEngine):
    """
    Charge les transactions Djib, applique le CONTRAT DE DONNÉES (bloquant :
    séance 2 « un contrat qui bloque le pipeline et conserve un rapport »),
    puis construit les features. Renvoie (features, sha256, rapport).
    """
    P = load_params()
    raw = repo_path("data/synthetic/djib_transactions.parquet")
    if not raw.exists():
        from .synthetic import generate
        sp = P["djib"]["synthetic"]
        raw.parent.mkdir(parents=True, exist_ok=True)
        generate(sp["n_users"], sp["days"], sp["fraud_campaigns"], P["seed"]).to_parquet(raw, index=False)
    df = pd.read_parquet(raw)
    report = validate_djib(df)
    print(report.summary())
    if not report.success:
        raise ValueError("Contrat de données Djib non respecté — entraînement interrompu.")
    return build_feature_frame(df, engine.keyword_lists), file_sha256(raw), report


def train_djib() -> dict:
    P = load_params()
    seed, dp = P["seed"], P["djib"]
    t0 = time.time()
    engine = RuleEngine.default()
    feats, sha, contract = load_djib_features(engine)
    dver = sha[:12]
    feats = feats[feats.tx_type.isin(["transfer", "withdrawal"])].sort_values("timestamp").reset_index(drop=True)
    # Split TEMPOREL (Lones : respecter l'ordre du temps — on prédit le futur)
    cut = int(len(feats) * 0.7)
    tr, te = feats.iloc[:cut], feats.iloc[cut:]
    print(f"[djib] train={len(tr):,} ({tr.label.mean():.2%})  test={len(te):,} ({te.label.mean():.2%})")

    ip = dp["isolation_forest"]
    Xtr = tr[ML_FEATURES].astype(float).values
    iso = IsolationForest(n_estimators=ip["n_estimators"], max_samples=ip["max_samples"],
                          random_state=seed, n_jobs=-1).fit(Xtr)       # NON supervisé
    model = BehaviorModel(iso, ML_FEATURES, -iso.score_samples(Xtr), name="djib-behavior")

    scorer = FraudScorer(engine, model, P["decision"])
    res = scorer.score_frame(te, use_ml=True)
    rules_only = FraudScorer(engine, None, P["decision"]).score_frame(te, use_ml=False)
    ml_risk = res["ml_score"].values
    y = te.label.values

    def detect(dec):
        return (dec != "allow").values

    out = {"n_train": len(tr), "n_test": len(te), "fraud_test": int(y.sum()),
           "split": "temporel 70/30 (train = passé, test = futur)", "data_contract": contract.to_dict()}
    # ML seul : alerte sur les `operating_budget` % les plus atypiques du train
    ml_flag = ml_risk >= model.pct_to_risk(np.array([1 - dp["operating_budget"]]))[0]
    flags = {"rules": detect(rules_only.decision), "ml": ml_flag, "hybrid": detect(res.decision)}
    comp = {}
    for name, score in (("rules", rules_only.score.values), ("ml", ml_risk), ("hybrid", res.score.values)):
        m = metrics_at_threshold(y, flags[name].astype(float), 0.5, te.amount.values)
        m.update(ranking_metrics(y, score))
        comp[name] = m
    out["comparison"] = comp
    out["hybrid_decisions"] = res.decision.value_counts().to_dict()
    out["normal_hold_rate"] = float(((res.decision.isin(["hold", "block"])) & (y == 0)).sum() / max((y == 0).sum(), 1))
    per_sc = te.assign(**flags)
    sc_tab = per_sc[per_sc.label == 1].groupby("scenario")[["rules", "ml", "hybrid"]].mean()
    out["recall_by_scenario"] = sc_tab.round(3).to_dict("index")
    print(pd.DataFrame(comp).T[["precision", "recall", "mcc", "balanced_accuracy", "pr_auc"]].round(3))

    # Lignes de base + test statistique (Lones §5 : comparaisons équitables)
    rng = np.random.default_rng(seed)
    out["baselines"] = baseline_report(y, {"hasard": rng.random(len(y)), "règles seules (système actuel)":
                                           rules_only.score.values})
    out["mcnemar_rules_vs_hybrid"] = mcnemar(y, flags["rules"], flags["hybrid"])
    print(f"[McNemar règles vs hybride] p={out['mcnemar_rules_vs_hybrid']['p_value']:.2e}")

    # Variabilité : 5 graines pour l'IF (les règles sont déterministes) + bootstrap
    w, rs = float(P["decision"].get("ml_weight", 0.6)), rules_only.rule_score.values
    by_seed = []
    for s in P["evaluation"]["seeds"]:
        m_s = IsolationForest(n_estimators=ip["n_estimators"], max_samples=ip["max_samples"],
                              random_state=s, n_jobs=-1).fit(Xtr)
        bm = BehaviorModel(m_s, ML_FEATURES, -m_s.score_samples(Xtr))
        ml_s = bm.risk(te[ML_FEATURES].astype(float).values)
        by_seed.append(ranking_metrics(y, 1 - (1 - rs) * (1 - w * ml_s))["pr_auc"])
    out["variability"] = {"seeds": P["evaluation"]["seeds"], "hybrid_pr_auc_by_seed": by_seed,
                          "hybrid_pr_auc_mean": float(np.mean(by_seed)),
                          "hybrid_pr_auc_std": float(np.std(by_seed, ddof=1)),
                          "bootstrap_hybrid_pr_auc": bootstrap_ci(y, res.score.values, n=P["evaluation"]["bootstrap"],
                                                                  seed=seed),
                          "bootstrap_rules_pr_auc": bootstrap_ci(y, rules_only.score.values,
                                                                 n=P["evaluation"]["bootstrap"], seed=seed)}
    v = out["variability"]
    print(f"[variabilité hybride] PR-AUC = {v['hybrid_pr_auc_mean']:.4f} ± {v['hybrid_pr_auc_std']:.4f}")

    # Drift : référence (train) vs période récente (test) — démonstration du monitoring
    out["drift_train_vs_test"] = drift_report(tr, te, ML_FEATURES)

    qg = P["quality_gates"]
    champ = registry.describe("djib-behavior")
    delta, delta_min = non_regression(comp["hybrid"]["pr_auc"],
                                      champ["metrics"].get("hybrid_pr_auc") if champ else None, qg["max_regression"])
    gate = (QualityGate("djib-behavior")
            .require("contrat de données respecté", contract.success, "==", True)
            .require("hybrid_recall ≥ min", comp["hybrid"]["recall"], ">=", qg["djib_min_recall_at_budget"])
            .require("hybrid_pr_auc > règles seules (ligne de base)", comp["hybrid"]["pr_auc"], ">",
                     comp["rules"]["pr_auc"])
            .require("non-régression Δhybrid_pr_auc vs champion", delta, ">=", delta_min)
            .require("taux de gel des clients légitimes < 1 %", out["normal_hold_rate"], "<",
                     qg["max_normal_hold_rate"]))
    print(gate.summary())
    out["quality_gates"] = gate.as_flags()
    out["quality_gate"] = gate.to_dict()
    flat = {"hybrid_recall_review": comp["hybrid"]["recall"], "hybrid_precision": comp["hybrid"]["precision"],
            "hybrid_pr_auc": comp["hybrid"]["pr_auc"], "hybrid_mcc": comp["hybrid"]["mcc"],
            "hybrid_balanced_accuracy": comp["hybrid"]["balanced_accuracy"],
            "hybrid_pr_auc_seed_std": v["hybrid_pr_auc_std"], "rules_recall": comp["rules"]["recall"],
            "rules_pr_auc": comp["rules"]["pr_auc"], "ml_pr_auc": comp["ml"]["pr_auc"],
            "normal_hold_rate": out["normal_hold_rate"], "alert_rate": comp["hybrid"]["alert_rate"]}
    ref = tr[ML_FEATURES].sample(min(20000, len(tr)), random_state=seed)
    version = registry.register(
        "djib-behavior", model, flat, ip, data_version=dver, rules_version=engine.version,
        description="Isolation Forest comportemental Djib Express (26 features) + calibration percentile",
        params_hash=params_hash(dp), extra_files={"reference_features.parquet": ref},
        intended_use="Score ML temps réel des transferts/retraits, fusionné avec le moteur de règles.",
        limitations="Entraîné sur données synthétiques : à ré-entraîner sur les transactions réelles "
                    "étiquetées par les analystes dès qu'elles sont disponibles.")
    decision = registry.champion_challenger("djib-behavior", version, "hybrid_pr_auc", gate.passed,
                                            auto_promote=P["registry"]["auto_promote"])
    out["registry"] = {"version": version, "decision": decision}
    print(f"[registre] djib-behavior {version} → {decision}")

    man = write_manifest(
        "djib", data={"path": "data/synthetic/djib_transactions.parquet", "sha256": sha,
                      "rows": int(len(feats)), "contract_ok": contract.success},
        split={"train": len(tr), "test": len(te), "strategy": "temporelle 70/30",
               "fraud_train": int(tr.label.sum()), "fraud_test": int(y.sum())},
        seed=seed, params={"djib": dp, "decision": P["decision"]},
        primary_metric="hybrid_pr_auc (test temporel)", metrics=flat, variability=v,
        quality_gate=gate.to_dict(), registry_info={"name": "djib-behavior", "version": version,
                                                    "decision": decision},
        extra={"rules_version": engine.version})
    out["run_id"] = man["run_id"]
    out["mlflow"] = log_run(man, registry_name="djib-behavior", registry_version=version, estimator=iso,
                            X_example=tr[ML_FEATURES].astype(float).values[:200],
                            dataset_df=tr[ML_FEATURES + ["label"]].head(1000),
                            dataset_source="data/synthetic/djib_transactions.parquet",
                            fold_scores={"hybrid_pr_auc_seed": by_seed})
    print("[mlflow]", out["mlflow"])

    _djib_figures(sc_tab, comp, res, te)
    out["duration_s"] = round(time.time() - t0, 1)
    (REPORTS_DIR / "metrics_djib.json").write_text(json.dumps(out, indent=2, default=float), encoding="utf-8")
    return out


def _djib_figures(sc_tab, comp, res, te):
    fig, ax = plt.subplots(figsize=(9, 4))
    x = np.arange(len(sc_tab))
    for i, (k, col) in enumerate((("rules", "#F59E0B"), ("ml", "#8B5CF6"), ("hybrid", "#10B981"))):
        ax.bar(x + (i - 1) * 0.27, sc_tab[k], 0.27, color=col,
               label={"rules": "Règles seules", "ml": "ML seul (IF)", "hybrid": "Hybride règles + ML"}[k])
    ax.set_xticks(x, sc_tab.index, rotation=35, ha="right")
    ax.set(ylabel="Rappel", title="Détection par scénario de fraude (Djib Express, test)", ylim=(0, 1.05))
    ax.legend(fontsize=7, ncol=3, loc="lower right")
    _save(fig, "djib_recall_by_scenario.png")

    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    names = ["rules", "ml", "hybrid"]
    ax[0].bar(["Règles", "ML", "Hybride"], [comp[n]["precision"] for n in names], color="#0EA5E9", label="Précision")
    ax[0].plot(["Règles", "ML", "Hybride"], [comp[n]["recall"] for n in names], "o-", color="#F43F5E", label="Rappel")
    ax[0].set(ylim=(0, 1.05), title="Précision / rappel des alertes"); ax[0].legend(fontsize=7)
    counts = res.decision.value_counts().reindex(["allow", "review", "hold", "block"]).fillna(0)
    ax[1].bar(counts.index, counts.values, color=["#10B981", "#F59E0B", "#F97316", "#F43F5E"])
    ax[1].set_yscale("log"); ax[1].set(title="Décisions du moteur hybride (échelle log)")
    _save(fig, "djib_decisions.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("track", choices=["kaggle", "djib", "all"], nargs="?", default="all")
    a = ap.parse_args()
    if a.track in ("kaggle", "all"):
        train_kaggle()
    if a.track in ("djib", "all"):
        train_djib()


if __name__ == "__main__":
    main()
