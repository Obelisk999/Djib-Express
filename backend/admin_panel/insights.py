"""
Données des pages « pilotage MLOps » du Centre de contrôle.

  * live_snapshot()     : surveillance en temps réel (présence des utilisateurs,
                          flux des opérations, décisions du moteur, connexions) ;
  * governance()        : qui a décidé quoi et quand (registre, règles, alertes,
                          veille), rôles et politique de promotion (séance 4) ;
  * reproducibility()   : de quoi dépend chaque version (données, code, seed,
                          environnement, étapes DVC) et contrôle d'intégrité (séance 2) ;
  * models_and_metrics(): modèles comparés, versions, registre et définition de
                          chaque métrique utilisée (séance 3).

Tout est lu dans les vraies sources : base Django, ml/registry/registry.json,
ml/reports/*.json, ml/params.yaml et ml/dvc.lock. Rien n'est inventé ici.
"""
from __future__ import annotations

import hashlib
import json
from datetime import timedelta
from pathlib import Path

import yaml
from django.db.models import Count, Q, Sum
from django.utils import timezone

from accounts.models import LoginEvent, User
from fraud.models import RiskAssessment, RuleSetVersion
from fraudml import registry
from fraudml.config import ML_DIR, PARAMS_PATH, REGISTRY_DIR, REPORTS_DIR
from intel.models import ThreatIntel
from transactions.models import AnomalyAlert, Transaction

ONLINE_MIN = 5          # « en ligne » = vu dans les 5 dernières minutes
ACTIVE_MIN = 30         # « actif » = vu dans les 30 dernières minutes


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# ============================================================ temps réel
def live_snapshot() -> dict:
    now = timezone.now()
    clients = User.objects.filter(is_admin=False, is_staff=False)
    online = clients.filter(last_seen__gte=now - timedelta(minutes=ONLINE_MIN))
    active = clients.filter(last_seen__gte=now - timedelta(minutes=ACTIVE_MIN))

    hour = now - timedelta(hours=1)
    tx_hour = Transaction.objects.filter(created_at__gte=hour)
    ra_hour = RiskAssessment.objects.filter(created_at__gte=hour, is_preview=False)
    decisions = dict(ra_hour.values_list("decision").annotate(n=Count("id")))
    lat = sorted(ra_hour.values_list("latency_ms", flat=True))

    # opérations par minute sur les 30 dernières minutes (graphique en direct)
    start = now - timedelta(minutes=30)
    per_min = [0] * 30
    for t in Transaction.objects.filter(created_at__gte=start).values_list("created_at", flat=True):
        i = int((t - start).total_seconds() // 60)
        if 0 <= i < 30:
            per_min[i] += 1

    # utilisateurs : en ligne d'abord, avec leur activité de l'heure
    users = []
    for u in active.order_by("-last_seen")[:25]:
        ops = Transaction.objects.filter(Q(sender=u) | Q(receiver=u), created_at__gte=hour)
        last_ra = RiskAssessment.objects.filter(user=u, is_preview=False).first()
        users.append({
            "name": u.full_name, "djib_id": u.djib_id, "pk": u.pk,
            "seen_s": int((now - u.last_seen).total_seconds()),
            "online": u.last_seen >= now - timedelta(minutes=ONLINE_MIN),
            "channel": u.last_channel or "web", "page": u.last_path,
            "ops_hour": ops.count(),
            "out_hour": float(ops.filter(sender=u).aggregate(s=Sum("amount"))["s"] or 0),
            "blocked": u.is_blocked,
            "last_decision": last_ra.decision if last_ra else "",
            "held": float(u.held_balance),
        })

    # flux d'événements : opérations, connexions et alertes, fusionnés par date
    events = []
    for t in Transaction.objects.select_related("sender", "receiver").order_by("-created_at")[:14]:
        who = t.sender or t.receiver
        risk = getattr(t, "risk", None)
        events.append({"at": t.created_at, "kind": "op", "type": t.get_transaction_type_display(),
                       "who": who.full_name if who else "—", "amount": float(t.amount),
                       "status": t.status, "decision": risk.decision if risk else "",
                       "channel": t.channel})
    for e in LoginEvent.objects.select_related("user").order_by("-created_at")[:8]:
        events.append({"at": e.created_at, "kind": "login", "who": e.user.full_name if e.user else e.email,
                       "success": e.success, "channel": e.channel, "country": e.country})
    for a in AnomalyAlert.objects.select_related("user").order_by("-created_at")[:6]:
        events.append({"at": a.created_at, "kind": "alert", "who": a.user.full_name, "pk": a.pk,
                       "decision": a.decision, "score": round(a.score * 100) if a.score <= 1 else round(a.score),
                       "status": a.status})
    events.sort(key=lambda e: e["at"], reverse=True)
    for e in events:
        e["ago_s"] = int((now - e["at"]).total_seconds())
        e["at"] = timezone.localtime(e["at"]).strftime("%H:%M:%S")

    return {
        "now": timezone.localtime(now).strftime("%H:%M:%S"),
        "online": online.count(), "active": active.count(), "clients": clients.count(),
        "ops_hour": tx_hour.count(),
        "volume_hour": float(tx_hour.aggregate(s=Sum("amount"))["s"] or 0),
        "decisions": {k: decisions.get(k, 0) for k in ("allow", "review", "hold", "block")},
        "scored_hour": ra_hour.count(),
        "latency_p95": round(lat[int(0.95 * (len(lat) - 1))], 1) if lat else None,
        "failed_logins_hour": LoginEvent.objects.filter(created_at__gte=hour, success=False).count(),
        "open_alerts": AnomalyAlert.objects.filter(status="open").count(),
        "held_total": float(clients.aggregate(s=Sum("held_balance"))["s"] or 0),
        "per_min": per_min,
        "users": users,
        "events": events[:22],
    }


# ============================================================ gouvernance
def governance() -> dict:
    idx = registry.load_index()
    model_events = []
    for name, entry in idx["models"].items():
        for v in entry["versions"]:
            for h in v.get("history", []):
                model_events.append({"at": h["at"], "model": name, "version": v["version"],
                                     "stage": h["stage"], "event": h.get("event", ""),
                                     "approver": h.get("approver", ""), "note": h.get("note", "")})
    model_events.sort(key=lambda e: e["at"], reverse=True)
    for e in model_events:
        e["at"] = e["at"][:16].replace("T", " ")

    params = yaml.safe_load(PARAMS_PATH.read_text(encoding="utf-8"))
    cards = []
    for name, entry in idx["models"].items():
        prod = entry.get("production")
        meta = next((v for v in entry["versions"] if v["version"] == prod), None)
        if meta:
            cards.append({"name": name, "version": prod, "description": meta.get("description", ""),
                          "intended_use": meta.get("intended_use", ""), "limitations": meta.get("limitations", ""),
                          "status": meta.get("validation_status", "")})

    decided = AnomalyAlert.objects.exclude(status="open")
    return {
        "model_events": model_events[:30],
        "rulesets": RuleSetVersion.objects.select_related("created_by")[:12],
        "alert_decisions": decided.select_related("user", "analyst").order_by("-resolved_at")[:12],
        "alert_counts": dict(AnomalyAlert.objects.values_list("status").annotate(n=Count("id"))),
        "intel_reviews": ThreatIntel.objects.exclude(status__in=["new", "irrelevant"])
                                           .select_related("reviewed_by")[:8],
        "admins": User.objects.filter(Q(is_admin=True) | Q(is_staff=True)).order_by("full_name"),
        "gates": params.get("quality_gates", {}),
        "auto_promote": params.get("registry", {}).get("auto_promote", False),
        "cards": cards,
    }


# ============================================================ reproductibilité
def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def reproducibility(check_integrity: bool = False) -> dict:
    idx = registry.load_index()
    versions = []
    for name, entry in idx["models"].items():
        for v in reversed(entry["versions"]):
            art = REGISTRY_DIR / v["path"] / "model.joblib"
            row = {"model": name, "version": v["version"], "stage": v["stage"],
                   "data_version": v.get("data_version", ""), "git": v.get("git_commit", ""),
                   "params_hash": v.get("params_hash", ""), "rules": v.get("rules_version", ""),
                   "size_kb": round(art.stat().st_size / 1024) if art.exists() else None}
            if check_integrity and art.exists():
                row["sha256"] = _sha256(art)
            versions.append(row)

    manifests = []
    for track in ("kaggle", "djib"):
        m = _read_json(REPORTS_DIR / f"manifest_{track}.json")
        if not m:
            continue
        var = m.get("variability", {})
        seeds_key = next((k for k in var if k.endswith("_by_seed")), "")
        manifests.append({
            "track": track, "run_id": m.get("run_id"), "started_at": m.get("started_at", "")[:16].replace("T", " "),
            "git": m.get("git", {}), "split": m.get("split", {}),
            "data": {"path": m.get("data", {}).get("path") or m.get("data", {}).get("raw_path", ""),
                     "sha256": m.get("data", {}).get("sha256", ""), "rows": m.get("data", {}).get("rows"),
                     "contract_ok": m.get("data", {}).get("contract_ok")},
            "seed": m.get("seed"), "env": m.get("environment", {}),
            "seeds": var.get("seeds", []), "by_seed": var.get(seeds_key, []),
            "seed_std": next((v for k, v in var.items() if k.endswith("_std") and isinstance(v, float)), None),
            "boot": next((v for k, v in var.items() if k.startswith("bootstrap_")), None),
            "primary": m.get("primary_metric", ""),
        })

    lock = yaml.safe_load((ML_DIR / "dvc.lock").read_text(encoding="utf-8")) if (ML_DIR / "dvc.lock").exists() else {}
    stages = []
    for sname, st in (lock.get("stages") or {}).items():
        stages.append({"name": sname, "cmd": st.get("cmd", ""),
                       "deps": [(d["path"], d.get("md5", "")[:10]) for d in st.get("deps", [])],
                       "outs": [(o["path"], o.get("md5", "")[:10]) for o in st.get("outs", [])]})

    runs = sorted((REPORTS_DIR / "runs").glob("*.json"), reverse=True) if (REPORTS_DIR / "runs").exists() else []
    mlf = _read_json(REPORTS_DIR / "metrics_kaggle.json").get("mlflow", {})
    return {"versions": versions, "manifests": manifests, "stages": stages,
            "runs": [r.stem for r in runs[:8]], "mlflow": mlf, "checked": check_integrity}


# ============================================================ modèles et métriques
METRICS = [
    ("ROC-AUC", "Aire sous la courbe ROC : probabilité qu'une fraude reçoive un score plus élevé qu'une "
                "opération normale. 0,5 = hasard, 1 = parfait.",
     "Peu informative quand les fraudes sont très rares : elle reste haute même avec beaucoup de fausses alertes."),
    ("PR-AUC", "Aire sous la courbe précision-rappel. Résume la qualité des alertes sur les fraudes seules.",
     "Métrique principale du projet : adaptée au déséquilibre (0,17 % de fraudes sur Kaggle). "
     "Le hasard vaut le taux de fraude (≈ 0,0017)."),
    ("Rappel (recall)", "TP / (TP + FN) : part des fraudes réellement arrêtées.",
     "Ce que la banque veut maximiser : une fraude manquée coûte son montant."),
    ("Précision", "TP / (TP + FP) : part des alertes qui sont de vraies fraudes.",
     "Mesure la charge des analystes : une précision faible = beaucoup de dossiers inutiles."),
    ("F1", "Moyenne harmonique de la précision et du rappel.",
     "Compromis unique entre les deux, utilisé pour choisir un seuil sur la validation."),
    ("Budget d'alertes", "Seuil choisi pour ne signaler qu'une part fixe des opérations (0,1 %, 0,2 %, 0,5 %, 1 %).",
     "Traduit la capacité réelle de l'équipe : on mesure rappel et précision à ce budget, pas à un seuil arbitraire."),
    ("MCC", "Coefficient de corrélation de Matthews, de −1 à 1, qui utilise les quatre cases de la matrice de confusion.",
     "Reste honnête sur des classes déséquilibrées, contrairement à l'accuracy (séance 3)."),
    ("Balanced accuracy", "Moyenne du rappel des fraudes et du rappel des opérations normales.",
     "Une accuracy de 99,8 % ne veut rien dire quand 99,8 % des opérations sont normales."),
    ("Taux de gel légitime", "Part des clients honnêtes dont une opération est bloquée ou réservée.",
     "Contrainte métier : doit rester sous 1 % (porte de qualité)."),
    ("Écart-type sur 5 graines", "Dispersion du score quand on change seulement la graine aléatoire.",
     "Montre que le résultat n'est pas un coup de chance (reproductibilité, séance 2)."),
    ("Intervalle bootstrap 95 %", "Fourchette obtenue en rééchantillonnant 1 000 fois le jeu de test.",
     "Donne l'incertitude du score final au lieu d'un chiffre isolé."),
    ("Test de McNemar", "Test statistique sur les erreurs appariées de deux modèles évalués sur les mêmes données.",
     "Dit si l'hybride fait significativement mieux que les règles seules."),
    ("PSI", "Population Stability Index : écart entre la distribution d'une variable à l'entraînement et en production.",
     "Surveillance de la dérive des données : < 0,1 stable, 0,1–0,25 à surveiller, > 0,25 dérive."),
    ("Latence p95", "95 % des décisions sont rendues en moins de ce temps.",
     "Exigence de service : la décision arrive avant le débit (séance 5)."),
    ("Précision des alertes en production", "Part des alertes closes par un administrateur en « fraude confirmée ».",
     "Signal de dérive de concept : si elle chute, on revient au champion précédent puis on réentraîne."),
    ("Accord shadow", "Part des opérations où le candidat et le modèle en production prennent la même décision.",
     "Le candidat note les vraies opérations sans décider : on le compare avant de le promouvoir."),
    ("Indicateurs DORA", "Nombre de mises en production, délai de livraison, taux d'échec, temps de restauration.",
     "Mesurent la qualité de la chaîne de livraison elle-même (séance 6)."),
]

MODEL_INFO = {
    "if": ("Isolation Forest", "Non supervisé",
           "Isole les points rares par des coupes aléatoires : une fraude est isolée en peu de coupes."),
    "ocsvm": ("One-Class SVM (Nystroem)", "Non supervisé",
              "Apprend la frontière des opérations normales ; l'approximation de Nystroem le rend rapide."),
    "lof": ("Local Outlier Factor (novelty)", "Non supervisé",
            "Compare la densité locale d'un point à celle de ses voisins."),
    "ens": ("Ensemble des trois", "Non supervisé", "Moyenne des rangs des trois scores."),
    "xgb": ("XGBoost", "Supervisé (plafond)",
            "Utilise les étiquettes de fraude : sert de plafond de comparaison, pas de modèle livré."),
}


def models_and_metrics() -> dict:
    k = _read_json(REPORTS_DIR / "metrics_kaggle.json")
    d = _read_json(REPORTS_DIR / "manifest_djib.json")
    dj = _read_json(REPORTS_DIR / "metrics_djib.json")
    budget = "0.002"
    kaggle = []
    for key, m in (k.get("models") or {}).items():
        name, kind, how = MODEL_INFO.get(key, (key, "", ""))
        b = m.get("budgets", {}).get(budget, {})
        kaggle.append({"key": key, "name": name, "kind": kind, "how": how,
                       "roc_auc": m.get("roc_auc"), "pr_auc": m.get("pr_auc"),
                       "recall": b.get("recall"), "precision": b.get("precision"), "mcc": b.get("mcc"),
                       "best": key == k.get("best_unsupervised")})
    kaggle.sort(key=lambda r: (r["kind"].startswith("Supervisé"), -(r["pr_auc"] or 0)))

    dm = d.get("metrics", {})
    djib = [
        {"name": "Règles seules (21 règles)", "pr_auc": dm.get("rules_pr_auc"), "recall": dm.get("rules_recall")},
        {"name": "Isolation Forest comportemental seul", "pr_auc": dm.get("ml_pr_auc"), "recall": None},
        {"name": "Hybride règles + ML (livré)", "pr_auc": dm.get("hybrid_pr_auc"),
         "recall": dm.get("hybrid_recall_review"), "best": True},
    ]

    idx = registry.load_index()
    versions = []
    for name, entry in idx["models"].items():
        for v in entry["versions"]:
            versions.append({"model": name, "version": v["version"], "stage": v["stage"],
                             "status": v.get("validation_status", ""), "created": v["created_at"][:10],
                             "metrics": {mk: mv for mk, mv in v["metrics"].items() if isinstance(mv, (int, float))},
                             "production": entry.get("production") == v["version"],
                             "staging": entry.get("staging") == v["version"]})
    return {
        "kaggle": kaggle, "kaggle_split": k.get("split", {}), "temporal": k.get("temporal_check", {}),
        "baselines": k.get("baselines", {}), "budget": budget,
        "djib": djib, "djib_split": d.get("split", {}), "mcnemar": dj.get("mcnemar_rules_vs_hybrid"),
        "versions": versions, "metrics": METRICS,
        "mlflow_kaggle": k.get("mlflow", {}), "mlflow_djib": dj.get("mlflow", {}),
    }
