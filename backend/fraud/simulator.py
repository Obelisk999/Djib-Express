"""
Simulateur d'attaques EN CONDITIONS RÉELLES (démo de soutenance + tests).

Chaque scénario rejoue une vraie fraude à travers le VRAI flux de paiement
(`transactions.services.transfer`) : aucune décision n'est truquée, on observe ce
que le moteur règles + ML décide réellement.
"""
from __future__ import annotations

import random
import uuid
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from accounts.models import Device, LoginEvent, User
from transactions import services

SCENARIOS = {
    "ato_drain": "Prise de contrôle de compte puis vidage",
    "sim_swap": "SIM-swap puis transfert",
    "smurfing": "Smurfing (montants identiques répétés)",
    "mule_fan_in": "Compte mule collecteur (fan-in)",
    "app_scam": "Arnaque au faux investissement",
    "structuring": "Structuring sous 100 000 Fdj",
    "velocity_bot": "Rafale de micro-transferts (bot)",
}


def _clients():
    return list(User.objects.filter(is_admin=False, is_staff=False, is_blocked=False))


def _mule() -> User:
    """Compte mule fraîchement créé (identifiant différent à chaque fois)."""
    tag = uuid.uuid4().hex[:6]
    return User.objects.create_user(email=f"mule-{tag}@exemple.dj", password=uuid.uuid4().hex,
                                    full_name=f"Compte {tag.upper()}", phone=f"7{random.randint(1000000, 9999999)}",
                                    address="Djibouti")


def _send(user, to, amount, desc="", device=None, country="DJ"):
    try:
        out = services.transfer(user, to.djib_id, Decimal(int(amount)), desc, device or f"dev-{user.pk}", country)
        return out.decision
    except services.WalletError as e:
        return f"refus métier ({e})"


def _victim(min_balance=60000):
    rich = [u for u in _clients() if u.balance >= min_balance and not u.email.startswith("mule-")]
    return random.choice(rich) if rich else None


def run_scenario(name: str) -> str:
    v = _victim()
    if v is None:
        return "Aucun client avec un solde suffisant pour la simulation."
    decisions = []
    if name == "ato_drain":
        attacker_dev = f"dev-attacker-{uuid.uuid4().hex[:6]}"
        for _ in range(4):
            LoginEvent.objects.create(email=v.email, success=False, device_id=attacker_dev, country="NG")
        v.password_changed_at = timezone.now()
        v.save(update_fields=["password_changed_at"])
        Device.objects.get_or_create(device_id=attacker_dev, user=v)
        decisions.append(_send(v, _mule(), float(v.balance) * 0.92, "", attacker_dev, "NG"))
    elif name == "sim_swap":
        v.sim_swap_at = timezone.now() - timedelta(hours=2)
        v.save(update_fields=["sim_swap_at"])
        decisions.append(_send(v, _mule(), float(v.balance) * 0.8, "", f"dev-new-{uuid.uuid4().hex[:4]}"))
    elif name == "smurfing":
        m = _mule()
        for _ in range(6):
            decisions.append(_send(v, m, 9000))
    elif name == "mule_fan_in":
        m = _mule()
        for s in random.sample([u for u in _clients() if u.balance > 20000 and u.pk != m.pk], 5):
            decisions.append(_send(s, m, random.randint(15, 40) * 1000, "frais de dossier"))
        if m.balance > 0:
            m.refresh_from_db()
            decisions.append(_send(m, _mule(), float(m.balance) * 0.95, "", f"dev-{m.pk}"))
    elif name == "app_scam":
        decisions.append(_send(v, _mule(), min(float(v.balance) * 0.6, 150000),
                               "investissement crypto urgent - doubler votre argent"))
    elif name == "structuring":
        m = _mule()
        v.balance += Decimal(400000)
        v.save(update_fields=["balance"])
        for amt in (95000, 97500, 98000):
            decisions.append(_send(v, m, amt))
    elif name == "velocity_bot":
        bot = f"dev-bot-{uuid.uuid4().hex[:4]}"
        for _ in range(8):
            decisions.append(_send(v, _mule(), random.randint(1, 5) * 100, "", bot))
    else:
        return f"Scénario inconnu : {name}"
    return f"Simulation « {SCENARIOS.get(name, name)} » sur {v.djib_id} → décisions : {', '.join(decisions)}"
