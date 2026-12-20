"""
Service de scoring EN LIGNE.

Étapes pour chaque opération (transfert ou retrait) :
  1. `build_context` reconstruit, depuis la base, exactement les mêmes
     entrées que celles utilisées à l'entraînement (historique 30 j,
     transferts reçus par le destinataire, appareil, échecs de connexion,
     SIM-swap…) ;
  2. `fraudml.features.compute_features` calcule les features (code PARTAGÉ
     avec l'entraînement → pas de training/serving skew) ;
  3. le `FraudScorer` (règles actives + modèle de PRODUCTION du registre,
     + challenger en SHADOW s'il existe) rend score et décision ;
  4. tout est journalisé dans `RiskAssessment` (audit, monitoring).

Deux stratégies de déploiement (slide 30), choisies par configuration :
  * local  : model-in-service, le modèle est chargé dans Django ;
  * remote : model-as-a-service, appel HTTP au micro-service FastAPI, avec
             repli automatique en local si le service ne répond pas
             (résilience : un paiement ne doit jamais rester bloqué).
"""
from __future__ import annotations

import logging
import threading
from datetime import timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

import yaml
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from fraudml import registry
from fraudml.config import RULES_PATH
from fraudml.features import compute_features
from fraudml.rules import RuleEngine
from fraudml.scoring import FraudScorer, RiskResult

if TYPE_CHECKING:
    from transactions.models import AnomalyAlert

log = logging.getLogger("fraud")
_lock = threading.Lock()
_cache: dict = {}


# ------------------------------------------------------------------ règles & modèles
def active_rules() -> "RuleEngine":
    """Règles actives : dernière version activée en base, sinon le YAML du dépôt."""
    from .models import RuleSetVersion
    rs = RuleSetVersion.objects.filter(is_active=True).only("version", "yaml_text").first()
    if rs is None:
        text = RULES_PATH.read_text(encoding="utf-8")
        cfg = yaml.safe_load(text)
        rs, _ = RuleSetVersion.objects.get_or_create(
            version=str(cfg["version"]), defaults={"yaml_text": text, "is_active": True, "source": "file",
                                                   "changelog": "Import initial depuis ml/fraudml/rules"})
        if not rs.is_active:
            rs.is_active = True
            rs.save(update_fields=["is_active"])
    key = ("rules", rs.version)
    if key not in _cache:
        _cache[key] = RuleEngine(yaml.safe_load(rs.yaml_text))
    return _cache[key]


def _models():
    """Charge (et met en cache) les modèles production + staging du registre."""
    name = settings.FRAUD["MODEL_NAME"]
    prod_meta, stag_meta = registry.describe(name, "production"), registry.describe(name, "staging")
    key = ("models", prod_meta and prod_meta["version"], stag_meta and stag_meta["version"])
    with _lock:
        if key not in _cache:
            _cache[key] = (registry.load(name, "production"), registry.load(name, "staging"))
    return _cache[key]


def get_scorer() -> FraudScorer:
    prod, shadow = _models()
    return FraudScorer(active_rules(), prod, shadow=shadow)


def reset_cache():
    _cache.clear()


# ------------------------------------------------------------------ contexte
def _events_for(user, since, until):
    """Historique de l'utilisateur au format `fraudml` (in/out)."""
    from transactions.models import Transaction
    qs = (Transaction.objects.filter(Q(sender=user) | Q(receiver=user), created_at__gte=since, created_at__lt=until)
          .exclude(status__in=["rejected", "reversed"]).select_related("sender", "receiver").order_by("created_at"))
    out = []
    for t in qs:
        if t.transaction_type == "deposit" and t.receiver_id == user.id:
            out.append({"timestamp": t.created_at, "amount": float(t.amount), "direction": "in",
                        "counterparty": "WALLET", "tx_type": "deposit"})
        elif t.sender_id == user.id:
            out.append({"timestamp": t.created_at, "amount": float(t.amount), "direction": "out",
                        "counterparty": t.receiver.djib_id if t.receiver else None, "tx_type": t.transaction_type})
        else:
            out.append({"timestamp": t.created_at, "amount": float(t.amount), "direction": "in",
                        "counterparty": t.sender.djib_id if t.sender else "WALLET", "tx_type": t.transaction_type})
    return out


def build_context(user, receiver, device_id: str, country: str, now=None) -> tuple[list, list, dict]:
    from accounts.models import Device, LoginEvent
    from transactions.models import Transaction

    from .models import Watchlist

    now = now or timezone.now()
    history = _events_for(user, now - timedelta(days=30), now)
    rcv_in = []
    receiver_sent_back = False
    if receiver is not None:
        rcv_in = [{"timestamp": t.created_at, "amount": float(t.amount), "counterparty": t.sender.djib_id}
                  for t in Transaction.objects.filter(receiver=receiver, transaction_type="transfer",
                                                      created_at__gte=now - timedelta(hours=1), created_at__lt=now)
                  .exclude(sender=user).select_related("sender")]
        receiver_sent_back = Transaction.objects.filter(sender=receiver, receiver=user, transaction_type="transfer",
                                                        created_at__gte=now - timedelta(hours=24), created_at__lt=now).exists()
    known_device = Device.objects.filter(user=user, device_id=device_id, first_seen__lt=now - timedelta(minutes=1)).exists()
    had_devices = Device.objects.filter(user=user, first_seen__lt=now).exists()
    ctx = {
        "balance_before": float(user.balance),
        "account_age_days": user.account_age_days,
        "new_device": int(not known_device and had_devices),
        "device_accounts": Device.objects.filter(device_id=device_id).values("user").distinct().count() or 1,
        "failed_logins_1h": LoginEvent.objects.filter(email=user.email, success=False,
                                                      created_at__gte=now - timedelta(hours=1), created_at__lte=now).count(),
        "cred_change_hours": ((now - user.password_changed_at).total_seconds() / 3600
                              if user.password_changed_at and user.password_changed_at > user.created_at + timedelta(minutes=5) else None),
        "sim_swap_hours": (now - user.sim_swap_at).total_seconds() / 3600 if user.sim_swap_at else None,
        "ip_country": country or "DJ",
        "receiver_age_days": receiver.account_age_days if receiver else 365.0,
        "receiver_flagged": bool(receiver and Watchlist.objects.filter(user=receiver).exists()),
        "receiver_sent_to_sender_24h": receiver_sent_back,
    }
    return history, rcv_in, ctx


# ------------------------------------------------------------------ scoring
def _remote_score(features: dict) -> RiskResult | None:
    import httpx
    cfg = settings.FRAUD
    try:
        r = httpx.post(f"{cfg['SERVING_URL']}/v1/score", json={"features": features},
                       timeout=cfg["SERVING_TIMEOUT_S"])
        r.raise_for_status()
        d = r.json()
        res = RiskResult(**{k: d[k] for k in ("score", "rule_score", "ml_score", "decision", "rules_version",
                                              "model_version", "shadow_score", "shadow_version", "latency_ms")})
        res.hits = d.get("hits", [])
        return res
    except Exception as exc:  # repli local : la disponibilité prime
        log.warning("Service de scoring indisponible (%s) → repli model-in-service", exc)
        return None


def score_operation(user, *, amount: Decimal, tx_type: str, receiver=None, description: str = "",
                    device_id: str = "", country: str = "DJ", preview: bool = False, at=None):
    """
    Score une opération AVANT exécution. Retourne (RiskResult, RiskAssessment, features).
    `at` permet de REJOUER une opération à une date passée (peuplement, backtest) :
    seul l'historique antérieur à `at` est alors pris en compte.
    """
    from .models import RiskAssessment

    now = at or timezone.now()
    history, rcv_in, ctx = build_context(user, receiver, device_id, country, now)
    tx = {"timestamp": now, "amount": float(amount), "tx_type": tx_type, "sender_id": user.djib_id,
          "receiver_id": receiver.djib_id if receiver else None, "description": description}
    engine = active_rules()
    features = compute_features(tx, history, rcv_in, ctx, engine.keyword_lists)

    mode, res = settings.FRAUD["SERVING_MODE"], None
    if mode == "remote":
        res = _remote_score(features)
    if res is None:
        mode = "local"
        res = get_scorer().score(features)

    hits = [h.to_dict() if hasattr(h, "to_dict") else h for h in res.hits]
    ra = RiskAssessment.objects.create(
        user=user, tx_type=tx_type, amount=amount, score=res.score, rule_score=res.rule_score,
        ml_score=res.ml_score, decision=res.decision, hits=hits,
        features={k: (round(v, 4) if isinstance(v, float) else v) for k, v in features.items()},
        rules_version=res.rules_version, model_version=res.model_version, shadow_score=res.shadow_score,
        shadow_version=res.shadow_version or "", serving_mode=mode, latency_ms=res.latency_ms, is_preview=preview,
        created_at=now)
    log.info("risk user=%s type=%s amount=%s score=%.3f decision=%s rules=%s",
             user.djib_id, tx_type, amount, res.score, res.decision, [h["id"] for h in hits])
    return res, ra, features


def open_case_if_needed(ra) -> AnomalyAlert | None:
    """
    Toute décision autre que « allow » ouvre une alerte IA dans le Centre de
    Contrôle. La transaction est marquée suspecte, avec les raisons lisibles
    (mêmes champs is_anomaly / anomaly_score / anomaly_reason qu'à l'origine).
    """
    from transactions.models import AnomalyAlert
    if ra.decision == "allow":
        return None
    reasons = " | ".join(h["name"] for h in ra.hits) or "Comportement inhabituel détecté par le modèle"
    tx = ra.transaction
    if tx is not None:
        tx.is_anomaly, tx.anomaly_score, tx.anomaly_reason = True, round(ra.score, 4), reasons
        tx.save(update_fields=["is_anomaly", "anomaly_score", "anomaly_reason"])
    priority = {"review": 2, "hold": 3, "block": 4}[ra.decision]
    return AnomalyAlert.objects.create(user=ra.user, transaction=tx, reason=reasons, score=round(ra.score, 4),
                                       assessment=ra, decision=ra.decision, priority=priority,
                                       created_at=ra.created_at)
