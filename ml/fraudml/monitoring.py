"""
CONTINUOUS MONITORING — détection de dérive (slide 32 du cours).

PSI (Population Stability Index), indicateur standard du risque bancaire :

    PSI = Σ (p_cur − p_ref) · ln(p_cur / p_ref)     sur des classes (bins)

    PSI < 0,10  → stable
    0,10 – 0,25 → dérive modérée (surveiller)
    PSI > 0,25  → dérive forte (alerte → ré-entraînement / revue des seuils)

Rappel examen : DATA drift = les entrées changent (mesuré ici par le PSI) ;
MODEL drift = la qualité baisse (mesurée par la précision des alertes
confirmées par les analystes). Le premier précède souvent le second.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def psi(reference, current, bins: int = 10, eps: float = 1e-4) -> float:
    ref = np.asarray(reference, dtype=float)
    cur = np.asarray(current, dtype=float)
    ref, cur = ref[~np.isnan(ref)], cur[~np.isnan(cur)]
    if len(ref) == 0 or len(cur) == 0:
        return 0.0
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:          # variable quasi constante → comparer les modalités
        vals = np.union1d(np.unique(ref), np.unique(cur))
        p = np.array([(ref == v).mean() for v in vals]) + eps
        q = np.array([(cur == v).mean() for v in vals]) + eps
    else:
        edges[0], edges[-1] = -np.inf, np.inf
        p = np.histogram(ref, edges)[0] / len(ref) + eps
        q = np.histogram(cur, edges)[0] / len(cur) + eps
    return float(np.sum((q - p) * np.log(q / p)))


def status(value: float, warn: float = 0.10, alert: float = 0.25) -> str:
    return "alert" if value >= alert else "warning" if value >= warn else "ok"


def drift_report(reference: pd.DataFrame, current: pd.DataFrame, features: list[str],
                 warn: float = 0.10, alert: float = 0.25) -> dict:
    rows = []
    for f in features:
        if f in reference and f in current:
            v = psi(reference[f], current[f])
            rows.append({"feature": f, "psi": round(v, 4), "status": status(v, warn, alert)})
    rows.sort(key=lambda r: -r["psi"])
    worst = rows[0]["status"] if rows else "ok"
    overall = "alert" if any(r["status"] == "alert" for r in rows) else (
        "warning" if any(r["status"] == "warning" for r in rows) else "ok")
    return {"overall": overall, "worst": worst, "n_features": len(rows),
            "n_alert": sum(r["status"] == "alert" for r in rows), "features": rows}
