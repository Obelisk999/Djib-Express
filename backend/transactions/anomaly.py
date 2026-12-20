"""
Algorithme de détection d'anomalies - Djib Express
Détecte : montants anormaux, fréquence élevée, escalade (structuring),
           smurfing, vidage de compte, compte neuf suspect, rafale.
"""
import numpy as np
from django.utils import timezone
from datetime import timedelta


def get_history_before_tx(user, current_tx_id, limit=100):
    from .models import Transaction
    return list(
        Transaction.objects.filter(sender=user, transaction_type='transfer')
        .exclude(pk=current_tx_id)
        .order_by('-created_at')[:limit]
    )


def compute_anomaly_score(user, amount, current_tx_id=None):
    """
    Retourne (is_anomaly: bool, score: float 0-1, reasons: list[str])
    Seuil signalement : 0.45 | Seuil blocage : 0.70
    """
    from .models import Transaction

    reasons = []
    amount_float = float(amount)
    now = timezone.now()

    history_objs = get_history_before_tx(user, current_tx_id, limit=100)
    hist_amounts = [float(t.amount) for t in history_objs]

    w_10m = now - timedelta(minutes=10)
    w_1h  = now - timedelta(hours=1)
    w_24h = now - timedelta(hours=24)

    txs_1h  = Transaction.objects.filter(sender=user, created_at__gte=w_1h)
    txs_10m = Transaction.objects.filter(sender=user, created_at__gte=w_10m)
    txs_24h = Transaction.objects.filter(sender=user, created_at__gte=w_24h)

    count_10m = txs_10m.count()
    count_1h  = txs_1h.count()

    past_volume_24h = sum(
        float(t.amount) for t in txs_24h.exclude(pk=current_tx_id)
    )
    total_volume_today = past_volume_24h + amount_float
    balance_before = float(user.balance) + amount_float

    # ====================================================
    # RÈGLE 1 — Z-score sur historique figé (avant cette tx)
    # ====================================================
    s1 = 0.0
    if len(hist_amounts) >= 5:
        mean_h = np.mean(hist_amounts)
        std_h  = np.std(hist_amounts)
        if std_h < 1:
            std_h = mean_h * 0.3 if mean_h > 0 else 100
        z = (amount_float - mean_h) / std_h
        if z > 6:
            s1 = 1.0
            reasons.append(f'Montant x{z:.0f} fois supérieur à la moyenne habituelle')
        elif z > 4:
            s1 = 0.85
            reasons.append(f'Montant très inhabituel (z-score={z:.1f})')
        elif z > 2.5:
            s1 = 0.55
            reasons.append(f'Montant élevé vs historique (z={z:.1f})')
        elif z > 1.5:
            s1 = 0.25
    elif len(hist_amounts) >= 1:
        max_past = max(hist_amounts)
        rm = amount_float / max_past if max_past > 0 else 1
        if rm >= 5:
            s1 = 0.85
            reasons.append(f'Montant x{rm:.0f} supérieur au maximum précédent ({max_past:,.0f} Fdj)')
        elif rm >= 3:
            s1 = 0.55
            reasons.append(f'Montant x{rm:.1f} supérieur au maximum précédent')
        elif rm >= 2:
            s1 = 0.3
    else:
        # Aucun historique
        if amount_float > 200_000:
            s1 = 0.75
            reasons.append(f'Montant très élevé sur compte sans historique ({amount_float:,.0f} Fdj)')
        elif amount_float > 100_000:
            s1 = 0.5
            reasons.append(f'Montant important sur compte sans historique')
        elif amount_float > 50_000:
            s1 = 0.3

    # ====================================================
    # RÈGLE 2 — Fréquence (1 heure)
    # ====================================================
    s2 = 0.0
    if count_1h >= 10:
        s2 = 1.0
        reasons.append(f'{count_1h} transferts en 1 heure')
    elif count_1h >= 7:
        s2 = 0.8
        reasons.append(f'{count_1h} transferts en 1 heure')
    elif count_1h >= 5:
        s2 = 0.6
        reasons.append(f'{count_1h} transferts en 1 heure')
    elif count_1h >= 3:
        s2 = 0.3

    # ====================================================
    # RÈGLE 3 — Volume journalier (% du solde avant cette tx)
    # ====================================================
    s3 = 0.0
    if balance_before > 0:
        ratio = total_volume_today / balance_before
        if ratio > 0.85:
            s3 = 1.0
            reasons.append(f'{ratio*100:.0f}% du solde envoyé en 24h ({total_volume_today:,.0f} Fdj)')
        elif ratio > 0.60:
            s3 = 0.75
            reasons.append(f'{ratio*100:.0f}% du solde envoyé en 24h')
        elif ratio > 0.40:
            s3 = 0.45
            reasons.append(f'{ratio*100:.0f}% du solde envoyé en 24h')
        elif ratio > 0.20:
            s3 = 0.2

    # ====================================================
    # RÈGLE 4 — Escalade de montants (structuring)
    # ====================================================
    s4 = 0.0
    past_1h_amounts = [
        float(t.amount) for t in txs_1h.exclude(pk=current_tx_id).order_by('created_at')
    ]
    if len(past_1h_amounts) >= 4:
        avg_rec = np.mean(past_1h_amounts)
        if avg_rec > 0:
            esc = amount_float / avg_rec
            if esc >= 8:
                s4 = 1.0
                reasons.append(f'Escalade suspecte: {amount_float:,.0f} Fdj vs moyenne récente {avg_rec:,.0f} Fdj (x{esc:.0f})')
            elif esc >= 5:
                s4 = 0.8
                reasons.append(f'Escalade de montant x{esc:.0f} vs transferts récents')
            elif esc >= 3:
                s4 = 0.5
                reasons.append(f'Montant inhabituel vs récents (x{esc:.1f})')

    # ====================================================
    # RÈGLE 5 — Rafale (10 minutes)
    # ====================================================
    s5 = 0.0
    if count_10m >= 6:
        s5 = 0.9
        reasons.append(f'{count_10m} transferts en 10 minutes')
    elif count_10m >= 4:
        s5 = 0.65
        reasons.append(f'{count_10m} transferts en 10 minutes')
    elif count_10m >= 3:
        s5 = 0.4

    # ====================================================
    # RÈGLE 6 — Smurfing (montants quasi-identiques répétés)
    # Beaucoup de transferts du même montant = technique de fractionnement
    # ====================================================
    s6 = 0.0
    all_1h_amounts = [float(t.amount) for t in txs_1h.order_by('created_at')]
    if len(all_1h_amounts) >= 5:
        # Coefficient de variation : si très faible = montants très similaires
        mean_all = np.mean(all_1h_amounts)
        std_all  = np.std(all_1h_amounts)
        cv = (std_all / mean_all) if mean_all > 0 else 1
        if cv < 0.05 and len(all_1h_amounts) >= 8:
            s6 = 0.9
            reasons.append(f'Smurfing détecté: {len(all_1h_amounts)} transferts identiques de {mean_all:,.0f} Fdj')
        elif cv < 0.10 and len(all_1h_amounts) >= 6:
            s6 = 0.65
            reasons.append(f'Montants répétitifs suspects: {len(all_1h_amounts)} transferts similaires')
        elif cv < 0.15 and len(all_1h_amounts) >= 5:
            s6 = 0.4

    # ====================================================
    # RÈGLE 7 — Vidage de compte (> 80% en peu de transferts)
    # ====================================================
    s7 = 0.0
    if balance_before > 0 and count_1h <= 4:
        ratio_single = amount_float / balance_before
        if ratio_single > 0.90:
            s7 = 0.85
            reasons.append(f'Tentative de vidage: {ratio_single*100:.0f}% du solde en 1 seul transfert')
        elif ratio_single > 0.75:
            s7 = 0.6
            reasons.append(f'Transfert de {ratio_single*100:.0f}% du solde disponible')
        elif ratio_single > 0.60:
            s7 = 0.4

    # ====================================================
    # SCORE FINAL — Moyenne pondérée (7 règles)
    # ====================================================
    weights    = [0.20, 0.15, 0.20, 0.15, 0.10, 0.10, 0.10]
    components = [s1,   s2,   s3,   s4,   s5,   s6,   s7  ]
    final_score = min(sum(s * w for s, w in zip(components, weights)), 1.0)

    is_anomaly = final_score >= 0.45 and len(reasons) > 0

    return is_anomaly, round(final_score, 4), reasons


def check_and_flag_anomaly(user, transaction, amount):
    from .models import AnomalyAlert

    is_anomaly, score, reasons = compute_anomaly_score(user, amount, current_tx_id=transaction.pk)

    if is_anomaly:
        transaction.is_anomaly = True
        transaction.anomaly_score = score
        transaction.anomaly_reason = ' | '.join(reasons)
        transaction.save(update_fields=['is_anomaly', 'anomaly_score', 'anomaly_reason'])

        AnomalyAlert.objects.create(
            user=user,
            transaction=transaction,
            reason=' | '.join(reasons),
            score=score,
        )

        if score >= 0.70:
            user.is_blocked = True
            user.blocked_reason = (
                f'Activité frauduleuse détectée automatiquement — Score: {score:.3f}. '
                f'Raisons: {" | ".join(reasons)}'
            )
            user.save(update_fields=['is_blocked', 'blocked_reason'])

        return True, score, reasons

    return False, score, []
