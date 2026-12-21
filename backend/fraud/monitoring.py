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


# ---------------------------------------------------------------------------
#  Diagnostic d'incident (TD01) — les indicateurs à regarder quand la
#  performance baisse, chacun avec un statut et l'action recommandée.
# ---------------------------------------------------------------------------
def _window(days: int, offset: int = 0):
    end = timezone.now() - timedelta(days=offset)
    return RiskAssessment.objects.filter(created_at__gte=end - timedelta(days=days), created_at__lt=end,
                                         is_preview=False)


def _fr(x: float, pattern: str) -> str:
    """Format français : virgule décimale, espace insécable avant %."""
    return pattern.format(x).replace(".", ",").replace("%", "\u00a0%")


def incident_checks(days: int = 7) -> list[dict]:
    from fraudml.monitoring import psi, status

    m = load_params()["monitoring"]
    cur, prev = _window(days), _window(days, offset=days)
    checks = []

    # 1. Intégrité des entrées : features manquantes / non numériques dans les requêtes servies
    feats = list(cur.values_list("features", flat=True)[:5000])
    bad = sum(1 for f in feats if any(not isinstance(f.get(k), (int, float)) for k in ML_FEATURES))
    rate = bad / len(feats) if feats else 0.0
    checks.append({"name": "Intégrité des entrées", "value": _fr(rate, "{:.1%}") + " de requêtes incomplètes",
                   "status": "ok" if rate < 0.01 else ("warning" if rate < 0.05 else "alert"),
                   "action": "Vérifier le contrat d'entrée du service (schéma, valeurs nulles) avant tout ré-entraînement."})

    # 2. Dérive des PRÉDICTIONS : PSI de la distribution des scores vs la période précédente
    s_cur = np.array(list(cur.values_list("score", flat=True)))
    s_prev = np.array(list(prev.values_list("score", flat=True)))
    if len(s_cur) >= 30 and len(s_prev) >= 30:
        p = psi(s_prev, s_cur)
        checks.append({"name": "Distribution des scores (PSI vs période précédente)", "value": _fr(p, "{:.3f}"),
                       "status": status(p, m["psi_warning"], m["psi_alert"]),
                       "action": "Si alerte : comparer au data drift des features ; une dérive de P(X) "
                                 "appelle une investigation, pas forcément un ré-entraînement."})
    else:
        checks.append({"name": "Distribution des scores (PSI vs période précédente)", "value": "historique insuffisant",
                       "status": "insufficient", "action": "Attendre au moins 30 opérations par période."})

    # 3. Répartition des décisions : variation du taux d'alerte
    def alert_rate(qs):
        n = qs.count()
        return (n - qs.filter(decision="allow").count()) / n if n else None
    a_cur, a_prev = alert_rate(cur), alert_rate(prev)
    if a_cur is not None and a_prev:
        ratio = a_cur / a_prev
        checks.append({"name": "Taux d'alerte (vs période précédente)", "value": _fr(a_cur, "{:.1%}") + " (×" + _fr(ratio, "{:.2f}") + ")",
                       "status": "ok" if 0.67 <= ratio <= 1.5 else ("warning" if 0.5 <= ratio <= 2 else "alert"),
                       "action": "Un taux d'alerte qui double sature les analystes : vérifier les règles publiées "
                                 "récemment et la version du modèle servie."})
    else:
        checks.append({"name": "Taux d'alerte (vs période précédente)", "value": "historique insuffisant",
                       "status": "insufficient", "action": "—"})

    # 4. Service : latence p95
    lat = np.array(list(cur.values_list("latency_ms", flat=True)) or [0.0])
    p95 = float(np.percentile(lat, 95))
    checks.append({"name": "Latence p95 du scoring", "value": f"{p95:.0f}\u00a0ms",
                   "status": "ok" if p95 < 150 else ("warning" if p95 < 500 else "alert"),
                   "action": "Au-delà de 500 ms : inspecter le service (charge, chargement du modèle)."})

    # 5. Modèle : précision des alertes sur les étiquettes fraîches des analystes
    st = production_stats(days)
    prec = st["alert_precision"]
    checks.append({"name": "Précision des alertes (étiquettes analystes)",
                   "value": _fr(prec, "{:.0%}") + f" sur {st['confirmed'] + st['false_positives']} alertes closes"
                   if prec is not None else "aucune alerte close",
                   "status": "insufficient" if prec is None else ("ok" if prec >= 0.3 else
                                                                  ("warning" if prec >= 0.15 else "alert")),
                   "action": "Si elle chute : concept drift probable → rollback vers le champion précédent, "
                             "puis ré-entraînement sur les nouvelles étiquettes."})
    return checks
