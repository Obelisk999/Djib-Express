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

Compléments issus des séances 3-4 et de Lones (« Éviter les pièges du ML ») :
  * MCC et exactitude équilibrée (l'accuracy cache l'échec sur classes rares) ;
  * intervalle de confiance BOOTSTRAP (on rapporte une dispersion, pas un
    chiffre unique) ;
  * test de McNemar pour comparer deux classifieurs sur le MÊME jeu de test ;
  * lignes de base (hasard / heuristique naïve) évaluées sur les mêmes données.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import binomtest, spearmanr
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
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
        "mcc": float(matthews_corrcoef(y, pred)) if pred.min() != pred.max() else 0.0,
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "accuracy": float((pred == np.asarray(y)).mean()),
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
    # Métriques de la VALIDATION : seules autorisées pour CHOISIR un modèle (Lones §4.3)
    rep["val"] = ranking_metrics(y_val, s_val)
    return rep


# ------------------------------------------------------------------ variabilité & comparaisons
def bootstrap_ci(y, scores, metric=average_precision_score, n: int = 1000, alpha: float = 0.05,
                 seed: int = 0) -> dict:
    """
    Intervalle de confiance percentile par ré-échantillonnage bootstrap du jeu de
    test (stratifié : on ré-échantillonne positifs et négatifs séparément pour
    garder la prévalence, indispensable avec 0,17 % de fraudes).
    """
    y, scores = np.asarray(y), np.asarray(scores)
    rng = np.random.default_rng(seed)
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    vals = np.empty(n)
    for i in range(n):
        idx = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
        vals[i] = metric(y[idx], scores[idx])
    lo, hi = np.quantile(vals, [alpha / 2, 1 - alpha / 2])
    return {"point": float(metric(y, scores)), "mean": float(vals.mean()), "std": float(vals.std(ddof=1)),
            "ci_low": float(lo), "ci_high": float(hi), "level": 1 - alpha, "n_boot": n}


def mcnemar(y, pred_a, pred_b) -> dict:
    """
    Test de McNemar (exact, binomial) : A et B se trompent-ils sur les MÊMES
    transactions ? b = A juste / B faux, c = A faux / B juste. H0 : b = c.
    """
    y = np.asarray(y).astype(bool)
    ok_a, ok_b = (np.asarray(pred_a).astype(bool) == y), (np.asarray(pred_b).astype(bool) == y)
    b, c = int((ok_a & ~ok_b).sum()), int((~ok_a & ok_b).sum())
    p = float(binomtest(min(b, c), b + c, 0.5).pvalue) if b + c else 1.0
    return {"a_right_b_wrong": b, "a_wrong_b_right": c, "p_value": p, "significant_5pct": p < 0.05}


def baseline_report(y, scores_by_name: dict[str, np.ndarray]) -> dict:
    """Lignes de base évaluées sur le même test (le modèle doit faire strictement mieux)."""
    return {k: ranking_metrics(y, s) for k, s in scores_by_name.items()}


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
