"""
Évaluation adaptée au DÉSÉQUILIBRE extrême (0,17 % de fraudes).

Pourquoi pas l'accuracy ? Un modèle qui dit « jamais fraude » a 99,83 %
d'accuracy… et ne sert à rien. On utilise :
  * PR-AUC (average precision) : métrique principale, sensible aux rares positifs ;
  * ROC-AUC : capacité globale de classement (souvent flatteuse ici) ;
  * précision / rappel À BUDGET D'ALERTES : « si l'équipe peut examiner
    0,2 % des transactions, combien de fraudes attrape-t-on ? » → seuil
    choisi sur la VALIDATION, appliqué tel quel au TEST ;
  * coût métier : montant des fraudes manquées + coût de revue des fausses alertes.

On y ajoute les tests de modèle demandés par le cours (slide 29) :
slices & edges, robustesse au bruit, comportement.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)

REVIEW_COST = 5.0   # coût (€) d'une revue analyste — hypothèse documentée


def threshold_for_budget(val_scores: np.ndarray, budget: float) -> float:
    """Seuil tel qu'une fraction `budget` des transactions de validation est alertée."""
    return float(np.quantile(val_scores, 1 - budget))


def metrics_at_threshold(y, scores, thr, amounts=None) -> dict:
    pred = (scores >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    out = {
        "threshold": float(thr), "alert_rate": float(pred.mean()),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }
    if amounts is not None:
        amounts = np.asarray(amounts)
        out["missed_fraud_amount"] = float(amounts[(y == 1) & (pred == 0)].sum())
        out["caught_fraud_amount"] = float(amounts[(y == 1) & (pred == 1)].sum())
        out["business_cost"] = out["missed_fraud_amount"] + REVIEW_COST * fp
    return out


def ranking_metrics(y, scores) -> dict:
    return {"roc_auc": float(roc_auc_score(y, scores)),
            "pr_auc": float(average_precision_score(y, scores))}


def best_f1_threshold(y_val, val_scores) -> float:
    p, r, t = precision_recall_curve(y_val, val_scores)
    f1 = 2 * p * r / np.clip(p + r, 1e-12, None)
    return float(t[np.nanargmax(f1[:-1])])


def full_report(y_val, s_val, y_test, s_test, budgets, amounts_test=None) -> dict:
    rep = {**ranking_metrics(y_test, s_test), "budgets": {}}
    for b in budgets:
        thr = threshold_for_budget(s_val, b)
        rep["budgets"][str(b)] = metrics_at_threshold(y_test, s_test, thr, amounts_test)
    thr = best_f1_threshold(y_val, s_val)
    rep["best_f1_val_threshold"] = metrics_at_threshold(y_test, s_test, thr, amounts_test)
    return rep


# ------------------------------------------------------------------ tests de modèle
def slice_report(df: pd.DataFrame, score_col: str, label_col: str, slice_col: str) -> pd.DataFrame:
    """PR-AUC et rappel par tranche (slices & edges, fairness)."""
    rows = []
    for key, g in df.groupby(slice_col, observed=True):
        if g[label_col].nunique() < 2:
            continue
        rows.append({"slice": str(key), "n": len(g), "fraud_rate": g[label_col].mean(),
                     "pr_auc": average_precision_score(g[label_col], g[score_col]),
                     "roc_auc": roc_auc_score(g[label_col], g[score_col])})
    return pd.DataFrame(rows)


def robustness_test(score_fn, X: np.ndarray, y, noise: float = 0.01, seed: int = 0) -> dict:
    """
    Robustesse : on ajoute un bruit gaussien faible (1 % de l'écart-type de chaque
    variable). Un modèle robuste garde le même classement (Spearman ≈ 1) et la
    même PR-AUC.
    """
    rng = np.random.default_rng(seed)
    base = score_fn(X)
    Xn = X + rng.normal(0, noise, X.shape) * X.std(axis=0, keepdims=True)
    noisy = score_fn(Xn)
    pa, pb = average_precision_score(y, base), average_precision_score(y, noisy)
    return {"spearman": float(spearmanr(base, noisy).statistic), "pr_auc_clean": float(pa),
            "pr_auc_noisy": float(pb), "pr_auc_drop": float(pa - pb)}
