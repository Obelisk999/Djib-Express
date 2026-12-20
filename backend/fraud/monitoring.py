"""
Monitoring de production (slide 32) calculé à partir des RiskAssessment réels.

  * data drift   : PSI entre les features de référence (échantillon du jeu
                   d'entraînement, stocké dans le registre) et les features
                   des opérations des N derniers jours ;
  * model drift  : précision des alertes = part des alertes IA closes en
                   « fraude confirmée » (feedback des administrateurs) ;
  * opérationnel : volume, répartition des décisions, latence p50/p95 ;
  * shadow       : écart moyen et accord entre champion et challenger.
"""
from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd
from django.conf import settings
from django.db.models import Count
from django.utils import timezone

from fraudml import registry
from fraudml.config import REGISTRY_DIR, load_params
from fraudml.features import ML_FEATURES
from fraudml.monitoring import drift_report
from transactions.models import AnomalyAlert

from .models import RiskAssessment


def production_stats(days: int = 7) -> dict:
    since = timezone.now() - timedelta(days=days)
    qs = RiskAssessment.objects.filter(created_at__gte=since, is_preview=False)
    n = qs.count()
    by_dec = {d["decision"]: d["n"] for d in qs.values("decision").annotate(n=Count("id"))}
    lat = np.array(list(qs.values_list("latency_ms", flat=True)) or [0.0])
    closed = AnomalyAlert.objects.filter(resolved_at__gte=since).exclude(status="open")
    confirmed = closed.filter(status="confirmed").count()
    fp = closed.filter(status="false_positive").count()
    shadow = qs.exclude(shadow_score=None).values_list("ml_score", "shadow_score")
    sh = np.array(list(shadow)) if shadow else np.zeros((0, 2))
    return {
        "days": days, "n": n,
        "decisions": {k: by_dec.get(k, 0) for k in ("allow", "review", "hold", "block")},
        "alert_rate": (n - by_dec.get("allow", 0)) / n if n else 0.0,
        "latency_p50": float(np.percentile(lat, 50)), "latency_p95": float(np.percentile(lat, 95)),
        "alert_precision": confirmed / (confirmed + fp) if (confirmed + fp) else None,
        "confirmed": confirmed, "false_positives": fp,
        "shadow_n": len(sh),
        "shadow_mean_abs_diff": float(np.abs(sh[:, 0] - sh[:, 1]).mean()) if len(sh) else None,
        "shadow_agreement": float(((sh[:, 0] >= 0.5) == (sh[:, 1] >= 0.5)).mean()) if len(sh) else None,
    }


def data_drift(days: int = 7) -> dict | None:
    meta = registry.describe(settings.FRAUD["MODEL_NAME"])
    if not meta:
        return None
    ref_path = REGISTRY_DIR / meta["path"] / "reference_features.parquet"
    if not ref_path.exists():
        return None
    feats = list(RiskAssessment.objects.filter(created_at__gte=timezone.now() - timedelta(days=days), is_preview=False)
                 .values_list("features", flat=True)[:5000])
    if len(feats) < 30:
        return {"overall": "insufficient", "n": len(feats), "features": []}
    cur = pd.DataFrame(feats)
    m = load_params()["monitoring"]
    rep = drift_report(pd.read_parquet(ref_path), cur, ML_FEATURES, m["psi_warning"], m["psi_alert"])
    rep["n"] = len(feats)
    return rep


def score_histogram(days: int = 7, bins: int = 20) -> list[int]:
    s = list(RiskAssessment.objects.filter(created_at__gte=timezone.now() - timedelta(days=days), is_preview=False)
             .values_list("score", flat=True))
    return np.histogram(s, bins=bins, range=(0, 1))[0].tolist() if s else [0] * bins
