"""
FEATURE STORE (version minimale) — slide 24/28 du cours.

Principe clé : UNE SEULE fonction `compute_features()` calcule les variables
comportementales d'une transaction, que ce soit :
  * hors-ligne, pour entraîner le modèle (`build_feature_frame`) ;
  * en ligne, dans Django au moment où l'utilisateur clique « Envoyer ».
Si on codait deux fois le calcul (pandas d'un côté, ORM Django de l'autre),
les deux versions divergeraient tôt ou tard : c'est le « training/serving
skew », cause n°1 de modèles qui marchent en notebook et pas en production.

Vocabulaire :
  event   = dict {timestamp, amount, direction ('in'|'out'), counterparty, tx_type, hour}
  history = événements PASSÉS de l'expéditeur (entrants et sortants)
  rcv_in  = transferts PASSÉS reçus par le destinataire (pour le fan-in)
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Iterable, Sequence

import numpy as np
import pandas as pd

# Seuil de déclaration (inspiré des seuils LBC/FT) : les fraudeurs fractionnent juste en dessous.
REPORTING_THRESHOLD = 100_000  # Fdj

DEFAULT_KEYWORDS = {
    "scam": ["urgent", "gagnant", "loterie", "lot gagne", "investissement", "crypto",
             "bitcoin", "doubler", "remboursement", "frais de dossier", "colis", "douane",
             "code", "otp", "verification", "compte bloque", "promo", "bonus"],
}

# Variables utilisées par le modèle ML (numériques, sans fuite de label).
ML_FEATURES = [
    "amount_log", "amount_robust_z", "amount_to_max_ratio", "amount_to_balance",
    "out_count_10m", "out_count_1h", "out_count_24h", "out_sum_24h_share",
    "distinct_recipients_1h", "new_recipient", "recipient_fanin_1h",
    "pass_through_ratio", "same_amount_count_1h", "hour_sin", "hour_cos",
    "night_unusual", "account_age_log", "new_device", "device_accounts",
    "failed_logins_1h", "recent_credential_change", "sim_swap_recent", "ip_foreign",
    "keyword_hits", "round_trip", "history_len_log",
]


def _norm(text: str) -> str:
    """minuscules + suppression des accents → matching robuste des mots-clés."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text.lower())


def keyword_hits(description: str, keywords: dict[str, list[str]] | None = None) -> int:
    kw = keywords or DEFAULT_KEYWORDS
    d = _norm(description)
    return sum(1 for words in kw.values() for w in words if _norm(w) in d)


def compute_features(
    tx: dict,
    history: Sequence[dict],
    rcv_in: Sequence[dict],
    ctx: dict,
    keywords: dict[str, list[str]] | None = None,
) -> dict:
    """
    Calcule ~35 variables pour UNE transaction.

    tx  : {timestamp: datetime, amount, tx_type, receiver_id, description}
    ctx : {balance_before, account_age_days, new_device, device_accounts,
           failed_logins_1h, cred_change_hours, sim_swap_hours, ip_country,
           receiver_age_days, receiver_flagged, receiver_sent_to_sender_24h}
    """
    ts: datetime = tx["timestamp"]
    amount = float(tx["amount"])
    balance = max(float(ctx.get("balance_before", 0.0)), 1.0)

    def window(events: Iterable[dict], delta: timedelta, direction: str | None = None):
        start = ts - delta
        return [e for e in events if start <= e["timestamp"] < ts
                and (direction is None or e["direction"] == direction)]

    out_30d = window(history, timedelta(days=30), "out")
    out_24h = window(out_30d, timedelta(hours=24))
    out_1h = window(out_24h, timedelta(hours=1))
    out_10m = window(out_1h, timedelta(minutes=10))
    in_2h = window(history, timedelta(hours=2), "in")

    past_amounts = np.array([e["amount"] for e in out_30d], dtype=float)
    n_hist = len(past_amounts)

    # --- Montant vs profil : z-score ROBUSTE (médiane / MAD) -------------------
    # La moyenne/écart-type de l'ancien code étaient tirés par les valeurs extrêmes ;
    # la médiane et la MAD ne le sont pas (statistique robuste).
    if n_hist >= 3:
        med = float(np.median(past_amounts))
        mad = float(np.median(np.abs(past_amounts - med))) * 1.4826
        scale = max(mad, 0.25 * med, 500.0)
        robust_z = (amount - med) / scale
        max_ratio = amount / max(past_amounts.max(), 1.0)
    else:
        robust_z, max_ratio = 0.0, 1.0

    # --- Destinataires ------------------------------------------------------
    past_recipients = {e["counterparty"] for e in out_30d}
    receiver = tx.get("receiver_id")
    is_transfer = tx.get("tx_type", "transfer") == "transfer"
    new_recipient = int(is_transfer and receiver not in past_recipients and n_hist > 0) \
        if n_hist > 0 else int(is_transfer)
    rec_1h = {e["counterparty"] for e in out_1h} | ({receiver} if is_transfer else set())
    rec_24h = {e["counterparty"] for e in out_24h} | ({receiver} if is_transfer else set())
    fanin = {e["counterparty"] for e in rcv_in if ts - timedelta(hours=1) <= e["timestamp"] < ts}
    fanin_1h = len(fanin | ({tx.get("sender_id")} if is_transfer else set()))

    # --- Pass-through (mule) : l'argent reçu ressort aussitôt -------------------
    incoming_2h = sum(e["amount"] for e in in_2h)
    pass_through = min(amount / incoming_2h, 1.5) if incoming_2h > 0 and amount >= 0.5 * incoming_2h else 0.0

    # --- Smurfing : montants quasi identiques répétés --------------------------
    same_amount = sum(1 for e in out_1h if abs(e["amount"] - amount) <= 0.05 * amount)
    near_thr_24h = sum(1 for e in out_24h if 0.85 * REPORTING_THRESHOLD <= e["amount"] < REPORTING_THRESHOLD)

    # --- Temps ---------------------------------------------------------------
    hour = ts.hour + ts.minute / 60
    is_night = int(0 <= ts.hour < 5)
    night_share = (np.mean([0 <= e["timestamp"].hour < 5 for e in out_30d]) if n_hist else 0.0)
    night_unusual = int(is_night and night_share < 0.10)

    out_sum_24h = sum(e["amount"] for e in out_24h)
    cred_h = ctx.get("cred_change_hours")
    sim_h = ctx.get("sim_swap_hours")
    age = float(ctx.get("account_age_days", 365))

    f = {
        "amount": amount,
        "amount_log": math.log1p(amount),
        "amount_robust_z": float(np.clip(robust_z, -10, 50)),
        "amount_to_max_ratio": float(min(max_ratio, 50)),
        "amount_to_balance": float(min(amount / balance, 1.5)),
        "out_count_10m": len(out_10m) + 1,
        "out_count_1h": len(out_1h) + 1,
        "out_count_24h": len(out_24h) + 1,
        "out_sum_24h_share": float(min((out_sum_24h + amount) / (balance + out_sum_24h), 1.5)),
        "distinct_recipients_1h": len(rec_1h),
        "distinct_recipients_24h": len(rec_24h),
        "new_recipient": new_recipient,
        "recipient_fanin_1h": fanin_1h,
        "recipient_age_days": float(ctx.get("receiver_age_days", 365)),
        "receiver_flagged": int(bool(ctx.get("receiver_flagged", False))),
        "pass_through_ratio": float(pass_through),
        "same_amount_count_1h": same_amount,
        "near_threshold": int(0.85 * REPORTING_THRESHOLD <= amount < REPORTING_THRESHOLD),
        "near_threshold_count_24h": near_thr_24h,
        "round_amount": int(amount >= 50_000 and amount % 10_000 == 0),
        "hour": hour,
        "hour_sin": math.sin(2 * math.pi * hour / 24),
        "hour_cos": math.cos(2 * math.pi * hour / 24),
        "is_night": is_night,
        "night_unusual": night_unusual,
        "account_age_days": age,
        "account_age_log": math.log1p(max(age, 0)),
        "is_new_account": int(age < 7),
        "new_device": int(bool(ctx.get("new_device", False))),
        "device_accounts": int(ctx.get("device_accounts", 1)),
        "failed_logins_1h": int(ctx.get("failed_logins_1h", 0)),
        "hours_since_credential_change": float(min(cred_h, 720)) if cred_h is not None else 720.0,
        "recent_credential_change": int(cred_h is not None and cred_h < 24),
        "sim_swap_recent": int(sim_h is not None and sim_h < 72),
        "ip_foreign": int(ctx.get("ip_country", "DJ") not in ("DJ", "", None)),
        "keyword_hits": keyword_hits(tx.get("description", ""), keywords),
        "round_trip": int(bool(ctx.get("receiver_sent_to_sender_24h", False))),
        "history_len": n_hist,
        "history_len_log": math.log1p(n_hist),
        "is_withdrawal": int(tx.get("tx_type") == "withdrawal"),
        "description": tx.get("description", "") or "",
    }
    return f


def build_feature_frame(df: pd.DataFrame, keywords: dict | None = None,
                        history_days: int = 30) -> pd.DataFrame:
    """
    Version hors-ligne : rejoue les transactions dans l'ordre chronologique et
    appelle `compute_features` avec exactement l'historique disponible à cet
    instant (pas de fuite du futur). Colonnes attendues : voir synthetic.py.
    """
    df = df.sort_values("timestamp", kind="stable").reset_index(drop=True)
    hist: dict[str, deque] = defaultdict(deque)       # événements par utilisateur
    rcv_in: dict[str, deque] = defaultdict(deque)     # transferts reçus par utilisateur
    last_sent: dict[tuple, datetime] = {}             # (a,b) -> dernier envoi a→b
    horizon = timedelta(days=history_days)
    rows = []

    for r in df.itertuples(index=False):
        ts = r.timestamp.to_pydatetime() if hasattr(r.timestamp, "to_pydatetime") else r.timestamp
        s, rcv = r.sender_id, r.receiver_id
        for q in (hist[s], rcv_in[rcv] if isinstance(rcv, str) else ()):
            while q and ts - q[0]["timestamp"] > horizon:
                q.popleft()
        back = last_sent.get((rcv, s))
        ctx = {
            "balance_before": r.balance_before,
            "account_age_days": r.account_age_days,
            "new_device": r.new_device,
            "device_accounts": r.device_accounts,
            "failed_logins_1h": r.failed_logins_1h,
            "cred_change_hours": None if pd.isna(r.cred_change_hours) else r.cred_change_hours,
            "sim_swap_hours": None if pd.isna(r.sim_swap_hours) else r.sim_swap_hours,
            "ip_country": r.ip_country,
            "receiver_age_days": r.receiver_age_days,
            "receiver_flagged": False,
            "receiver_sent_to_sender_24h": back is not None and ts - back < timedelta(hours=24),
        }
        tx = {"timestamp": ts, "amount": r.amount, "tx_type": r.tx_type, "sender_id": s,
              "receiver_id": rcv, "description": r.description}
        feats = compute_features(tx, hist[s], rcv_in[rcv] if isinstance(rcv, str) else (), ctx, keywords)
        feats["tx_id"] = r.tx_id
        rows.append(feats)

        # Mise à jour de l'état APRÈS calcul (l'événement courant n'est pas son propre historique)
        if r.tx_type in ("transfer", "withdrawal"):
            hist[s].append({"timestamp": ts, "amount": r.amount, "direction": "out",
                            "counterparty": rcv, "tx_type": r.tx_type})
        if r.tx_type == "transfer":
            hist[rcv].append({"timestamp": ts, "amount": r.amount, "direction": "in",
                              "counterparty": s, "tx_type": "transfer"})
            rcv_in[rcv].append({"timestamp": ts, "amount": r.amount, "counterparty": s})
            last_sent[(s, rcv)] = ts
        if r.tx_type == "deposit":
            hist[s].append({"timestamp": ts, "amount": r.amount, "direction": "in",
                            "counterparty": "WALLET", "tx_type": "deposit"})

    feats = pd.DataFrame(rows)
    # Les colonnes de contexte déjà présentes (new_device, amount…) ne sont pas dupliquées.
    dup = [c for c in feats.columns if c in df.columns and c != "tx_id"]
    return df.merge(feats.drop(columns=dup), on="tx_id", how="left")
