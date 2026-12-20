"""
Générateur de transactions SYNTHÉTIQUES Djib Express (mobile money, Fdj).

Pourquoi ? Le dataset Kaggle (V1..V28 anonymisés par PCA) ne contient AUCUNE
variable disponible dans un portefeuille mobile (destinataire, appareil,
heure locale, solde…). Pour entraîner et tester le moteur de l'application,
on simule une population réaliste de clients djiboutiens et on y injecte des
scénarios de fraude documentés (ATO, SIM-swap, mules, smurfing, APP scams…).

Chaque fraude est ÉTIQUETÉE (`label=1`, `scenario=<nom>`) : les labels ne
servent qu'à ÉVALUER (rappel par scénario), jamais à entraîner l'Isolation
Forest (apprentissage non supervisé, exigence du sujet).

L'agent IA de veille peut AJOUTER des scénarios (voir `SCENARIOS` et
`register_scenario`) : c'est la boucle « nouvelle menace → nouvelles données
→ ré-entraînement » (Continuous Training).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable

import numpy as np
import pandas as pd

START = datetime(2026, 9, 1)
PLATFORMS = ["waafi", "saba", "cac", "dmoney"]
NORMAL_DESCRIPTIONS = ["", "", "", "loyer", "courses", "famille", "remboursement repas",
                       "khat", "scolarite", "facture EDD", "transport", "cadeau", "salaire",
                       "Tabaski", "pharmacie", "credit telephone"]


@dataclass
class User:
    uid: str
    created: datetime
    balance: float
    typical: float          # montant typique (médiane) en Fdj
    rate: float             # transferts / jour
    contacts: list[str] = field(default_factory=list)
    device: str = ""
    night_owl: bool = False


@dataclass
class Event:
    ts: datetime
    sender: str
    receiver: str | None
    tx_type: str
    amount: float | None = None
    amount_frac: float | None = None   # fraction du solde (résolue à la simulation)
    description: str = ""
    device: str | None = None
    ip_country: str = "DJ"
    failed_logins_1h: int = 0
    cred_change_at: datetime | None = None
    sim_swap_at: datetime | None = None
    label: int = 0
    scenario: str = "normal"


# --------------------------------------------------------------------------
# Population et comportement normal
# --------------------------------------------------------------------------
def make_users(rng: np.random.Generator, n: int, days: int) -> list[User]:
    users = []
    for i in range(n):
        age_days = rng.choice([rng.uniform(1, days * 0.8), rng.uniform(days, 900)], p=[0.08, 0.92])
        users.append(User(
            uid=f"Djib{10000 + i}",
            created=START + timedelta(days=days * 0.1) - timedelta(days=float(age_days)),
            balance=float(rng.lognormal(np.log(60_000), 0.9)),
            typical=float(rng.lognormal(np.log(6_000), 0.7)),
            rate=float(rng.gamma(2.0, 0.5)),
            device=f"dev-{i:05d}",
            night_owl=rng.random() < 0.06,
        ))
    ids = [u.uid for u in users]
    for u in users:
        k = int(rng.integers(3, 12))
        u.contacts = list(rng.choice([x for x in ids if x != u.uid], size=k, replace=False))
    return users


def normal_events(rng, users: list[User], days: int) -> list[Event]:
    ev: list[Event] = []
    for u in users:
        t0 = max(u.created, START)
        # Salaire / dépôt mensuel + dépôts ponctuels
        d = t0 + timedelta(days=float(rng.uniform(0, 5)))
        while d < START + timedelta(days=days):
            ev.append(Event(d.replace(hour=int(rng.integers(8, 18))), u.uid, None, "deposit",
                            amount=round(float(u.typical * rng.uniform(6, 14)), -2),
                            description=f"depot {rng.choice(PLATFORMS)}", device=u.device))
            d += timedelta(days=float(rng.uniform(12, 30)))
        n_tx = rng.poisson(u.rate * max((START + timedelta(days=days) - t0).days, 1))
        for _ in range(n_tx):
            day = t0 + timedelta(days=float(rng.uniform(0, max((START + timedelta(days=days) - t0).days, 1))))
            hour = int(rng.integers(0, 24)) if u.night_owl else int(np.clip(rng.normal(14, 4), 6, 23))
            ts = day.replace(hour=hour, minute=int(rng.integers(0, 60)), second=int(rng.integers(0, 60)))
            if rng.random() < 0.88:
                to = str(rng.choice(u.contacts))
            else:
                to = f"Djib{10000 + int(rng.integers(0, len(users)))}"
                if to == u.uid:
                    continue
            amt = float(rng.lognormal(np.log(u.typical), 0.55))
            if rng.random() < 0.03:                # achat exceptionnel légitime (faux positifs réalistes)
                amt *= rng.uniform(4, 10)
            if ts.month == 10 and 10 <= ts.day <= 14 and rng.random() < 0.3:   # fête : pic légitime
                amt *= 2.5
            ev.append(Event(ts, u.uid, to, "transfer", amount=round(amt, -1),
                            description=str(rng.choice(NORMAL_DESCRIPTIONS)), device=u.device))
        for _ in range(rng.poisson(1.5)):
            ts = t0 + timedelta(days=float(rng.uniform(0, days)), hours=float(rng.uniform(8, 19)))
            ev.append(Event(ts, u.uid, None, "withdrawal", amount_frac=float(rng.uniform(0.1, 0.4)),
                            description=f"retrait {rng.choice(PLATFORMS)}", device=u.device))
    return ev


# --------------------------------------------------------------------------
# Scénarios de fraude (chacun renvoie une liste d'événements étiquetés)
# --------------------------------------------------------------------------
def _t(rng, days, night=False):
    base = START + timedelta(days=float(rng.uniform(days * 0.15, days - 1)))
    hour = int(rng.integers(0, 5)) if night else int(rng.integers(7, 23))
    return base.replace(hour=hour, minute=int(rng.integers(0, 60)))


def _mule(rng, users):
    """Compte « mule » : récent ou recruté (prête son compte contre rémunération)."""
    return users[int(rng.integers(0, len(users)))]


def sc_ato_drain(rng, users, days, victim):
    """Prise de contrôle de compte (phishing/credential stuffing) puis vidage."""
    ts = _t(rng, days, night=rng.random() < 0.6)
    mule = _mule(rng, users).uid
    dev = f"dev-fraud-{rng.integers(1e6)}"
    cred = ts - timedelta(minutes=float(rng.uniform(5, 120)))
    out = [Event(ts, victim.uid, mule, "transfer", amount_frac=float(rng.uniform(0.55, 0.8)),
                 device=dev, failed_logins_1h=int(rng.integers(3, 12)), cred_change_at=cred,
                 ip_country=str(rng.choice(["DJ", "ET", "SO", "FR", "NG"])), label=1, scenario="ato_drain")]
    out.append(Event(ts + timedelta(minutes=float(rng.uniform(1, 8))), victim.uid, _mule(rng, users).uid,
                     "transfer", amount_frac=0.95, device=dev, cred_change_at=cred,
                     label=1, scenario="ato_drain"))
    return out


def sc_sim_swap(rng, users, days, victim):
    """SIM-swap : le fraudeur récupère le numéro → reçoit l'OTP → vide le compte."""
    ts = _t(rng, days)
    swap = ts - timedelta(hours=float(rng.uniform(0.5, 30)))
    dev = f"dev-fraud-{rng.integers(1e6)}"
    return [Event(ts, victim.uid, _mule(rng, users).uid, "transfer", amount_frac=float(rng.uniform(0.7, 0.98)),
                  device=dev, sim_swap_at=swap, cred_change_at=swap + timedelta(minutes=10),
                  label=1, scenario="sim_swap")]


def sc_mule_fan_in(rng, users, days, _):
    """Plusieurs victimes envoient à un même compte mule, qui reverse aussitôt."""
    ts = _t(rng, days)
    mule = _mule(rng, users)
    out = []
    for k in range(int(rng.integers(4, 9))):
        v = users[int(rng.integers(0, len(users)))]
        if v.uid == mule.uid:
            continue
        out.append(Event(ts + timedelta(minutes=5 * k), v.uid, mule.uid, "transfer",
                         amount=round(float(rng.uniform(15_000, 60_000)), -2),
                         description=str(rng.choice(["investissement", "frais de dossier", "colis douane", ""])),
                         device=v.device, label=1, scenario="mule_fan_in"))
    out.append(Event(ts + timedelta(minutes=50), mule.uid, _mule(rng, users).uid, "transfer",
                     amount_frac=0.95, device=mule.device, label=1, scenario="mule_pass_through"))
    return out


def sc_smurfing(rng, users, days, victim):
    """Fractionnement : beaucoup de petits montants identiques en < 1 h."""
    ts = _t(rng, days)
    amt = round(float(rng.uniform(8_000, 25_000)), -3)
    return [Event(ts + timedelta(minutes=float(4 * k + rng.uniform(0, 3))), victim.uid,
                  str(rng.choice(victim.contacts + [_mule(rng, users).uid])), "transfer", amount=amt,
                  device=victim.device, label=1, scenario="smurfing")
            for k in range(int(rng.integers(6, 12)))]


def sc_structuring(rng, users, days, victim):
    """Structuring : plusieurs montants juste sous le seuil de déclaration (100 000 Fdj)."""
    ts = _t(rng, days)
    out = [Event(ts - timedelta(hours=1), victim.uid, None, "deposit", amount=400_000,
                 description="depot cac", device=victim.device, label=0, scenario="structuring_setup")]
    for k in range(int(rng.integers(3, 5))):
        out.append(Event(ts + timedelta(minutes=12 * k), victim.uid, _mule(rng, users).uid, "transfer",
                         amount=round(float(rng.uniform(88_000, 99_500)), -2), device=victim.device,
                         label=1, scenario="structuring"))
    return out


def sc_fan_out(rng, users, days, victim):
    """Compte compromis qui distribue vers de nombreux NOUVEAUX destinataires."""
    ts = _t(rng, days)
    return [Event(ts + timedelta(minutes=float(3 * k)), victim.uid, _mule(rng, users).uid, "transfer",
                  amount_frac=0.12, device=victim.device, label=1, scenario="fan_out")
            for k in range(int(rng.integers(5, 9)))]


def sc_app_scam(rng, users, days, victim):
    """Arnaque au virement autorisé (faux investissement, faux lot gagnant…)."""
    ts = _t(rng, days)
    return [Event(ts, victim.uid, _mule(rng, users).uid, "transfer",
                  amount=round(float(victim.typical * rng.uniform(8, 25)), -2),
                  description=str(rng.choice(["investissement crypto urgent", "frais de dossier lot gagnant",
                                              "doubler votre argent", "colis bloque douane", "urgent code"])),
                  device=victim.device, label=1, scenario="app_scam")]


def sc_synthetic_identity(rng, users, days, _):
    """Plusieurs comptes neufs ouverts sur le MÊME appareil, qui font transiter de l'argent."""
    ts = _t(rng, days)
    dev = f"dev-farm-{rng.integers(1e6)}"
    accts = [users[int(rng.integers(0, len(users)))] for _ in range(4)]
    out = []
    for k, a in enumerate(accts):
        out.append(Event(ts + timedelta(minutes=10 * k), a.uid, accts[(k + 1) % 4].uid, "transfer",
                         amount=round(float(rng.uniform(30_000, 90_000)), -3), device=dev,
                         label=1, scenario="synthetic_identity"))
    return out


def sc_round_trip(rng, users, days, victim):
    """Aller-retour A→B→A (blanchiment / gonflement artificiel d'activité)."""
    ts = _t(rng, days)
    b = _mule(rng, users)
    amt = round(float(rng.uniform(50_000, 150_000)), -3)
    return [Event(ts, victim.uid, b.uid, "transfer", amount=amt, device=victim.device, label=1, scenario="round_trip"),
            Event(ts + timedelta(hours=float(rng.uniform(1, 6))), b.uid, victim.uid, "transfer",
                  amount=amt * 0.97, device=b.device, label=1, scenario="round_trip")]


def sc_cash_out(rng, users, days, victim):
    """Dépôt (fonds volés) puis retrait quasi total dans l'heure."""
    ts = _t(rng, days)
    amt = round(float(rng.uniform(80_000, 300_000)), -3)
    return [Event(ts, victim.uid, None, "deposit", amount=amt, description="depot dmoney",
                  device=victim.device, label=0, scenario="cash_out_setup"),
            Event(ts + timedelta(minutes=float(rng.uniform(5, 50))), victim.uid, None, "withdrawal",
                  amount=amt * 0.98, device=victim.device, label=1, scenario="cash_out")]


def sc_velocity_bot(rng, users, days, victim):
    """Rafale automatisée de micro-transferts (test de compte volé)."""
    ts = _t(rng, days, night=True)
    return [Event(ts + timedelta(seconds=float(40 * k)), victim.uid, _mule(rng, users).uid, "transfer",
                  amount=round(float(rng.uniform(100, 600)), -1), device=f"dev-bot-{rng.integers(1e4)}",
                  label=1, scenario="velocity_bot") for k in range(int(rng.integers(8, 15)))]


SCENARIOS: dict[str, Callable] = {
    "ato_drain": sc_ato_drain, "sim_swap": sc_sim_swap, "mule_fan_in": sc_mule_fan_in,
    "smurfing": sc_smurfing, "structuring": sc_structuring, "fan_out": sc_fan_out,
    "app_scam": sc_app_scam, "synthetic_identity": sc_synthetic_identity,
    "round_trip": sc_round_trip, "cash_out": sc_cash_out, "velocity_bot": sc_velocity_bot,
}


def register_scenario(name: str, fn: Callable) -> None:
    """Point d'extension utilisé par l'agent de veille pour ajouter une menace."""
    SCENARIOS[name] = fn


# --------------------------------------------------------------------------
# Simulation : résolution des soldes et du contexte appareil
# --------------------------------------------------------------------------
def simulate(users: list[User], events: list[Event]) -> pd.DataFrame:
    by_id = {u.uid: u for u in users}
    bal = {u.uid: u.balance for u in users}
    seen_dev: dict[str, set] = {u.uid: {u.device} for u in users}
    dev_accounts: dict[str, set] = {}
    for u in users:
        dev_accounts.setdefault(u.device, set()).add(u.uid)
    rows = []
    for i, e in enumerate(sorted(events, key=lambda x: x.ts)):
        s = by_id[e.sender]
        if e.ts < s.created:
            continue
        amount = e.amount if e.amount is not None else round(bal[e.sender] * (e.amount_frac or 0.1), -1)
        if e.tx_type in ("transfer", "withdrawal") and (amount <= 0 or amount > bal[e.sender]):
            if e.label == 1 and bal[e.sender] > 1000:
                amount = round(bal[e.sender] * 0.9, -1)    # le fraudeur prend ce qu'il y a
            else:
                continue
        if amount <= 0:
            continue
        dev = e.device or s.device
        new_dev = dev not in seen_dev[e.sender]
        seen_dev[e.sender].add(dev)
        dev_accounts.setdefault(dev, set()).add(e.sender)
        rcv = by_id.get(e.receiver) if e.receiver else None
        rows.append({
            "tx_id": f"T{i:07d}", "timestamp": e.ts, "sender_id": e.sender,
            "receiver_id": e.receiver, "tx_type": e.tx_type, "amount": float(amount),
            "description": e.description, "device_id": dev, "ip_country": e.ip_country,
            "balance_before": bal[e.sender],
            "account_age_days": (e.ts - s.created).total_seconds() / 86400,
            "receiver_age_days": (e.ts - rcv.created).total_seconds() / 86400 if rcv else 365.0,
            "new_device": int(new_dev), "device_accounts": len(dev_accounts[dev]),
            "failed_logins_1h": e.failed_logins_1h,
            "cred_change_hours": (e.ts - e.cred_change_at).total_seconds() / 3600 if e.cred_change_at else np.nan,
            "sim_swap_hours": (e.ts - e.sim_swap_at).total_seconds() / 3600 if e.sim_swap_at else np.nan,
            "label": e.label, "scenario": e.scenario,
        })
        if e.tx_type == "deposit":
            bal[e.sender] += amount
        else:
            bal[e.sender] -= amount
            if e.tx_type == "transfer" and e.receiver:
                bal[e.receiver] += amount
    return pd.DataFrame(rows)


def generate(n_users=1500, days=60, fraud_campaigns=220, seed=42,
             scenarios: list[str] | None = None) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    users = make_users(rng, n_users, days)
    events = normal_events(rng, users, days)
    names = scenarios or list(SCENARIOS)
    for _ in range(fraud_campaigns):
        name = str(rng.choice(names))
        victim = users[int(rng.integers(0, len(users)))]
        events += SCENARIOS[name](rng, users, days, victim)
    df = simulate(users, events)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


if __name__ == "__main__":
    from .config import load_params, repo_path
    p = load_params()["djib"]["synthetic"]
    data = generate(p["n_users"], p["days"], p["fraud_campaigns"], load_params()["seed"])
    out = repo_path("data/synthetic/djib_transactions.parquet")
    out.parent.mkdir(parents=True, exist_ok=True)
    data.to_parquet(out, index=False)
    print(data.groupby("scenario").size().sort_values(ascending=False))
    print(f"{len(data):,} transactions, taux de fraude = {data.label.mean():.2%} → {out}")
