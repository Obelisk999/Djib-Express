"""Figures d'analyse exploratoire pour la soutenance (palette du deck).

Lit les vraies données du projet :
  - data/processed/creditcard.parquet   (Kaggle, 284 807 transactions)
  - data/synthetic/djib_transactions.parquet (Djib, données synthétiques)
Écrit des PNG dans reports/assets/soutenance/ et les statistiques utilisées
par le deck dans reports/assets/soutenance/eda_stats.json.

    python reports/src/soutenance_figures.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "assets" / "soutenance"
OUT.mkdir(parents=True, exist_ok=True)

VIOLET, CORAL, TURQ, INK, BODY, MUTED, LINE = "#5B2BE0", "#E5484D", "#0E9F91", "#15123A", "#4B4870", "#7E7AA0", "#E2DDF5"
plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 13, "axes.edgecolor": LINE, "axes.labelcolor": BODY,
    "xtick.color": BODY, "ytick.color": BODY, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#EFECF8", "grid.linewidth": 1, "axes.axisbelow": True,
    "axes.titleweight": "bold", "axes.titlesize": 14, "axes.titlecolor": INK, "axes.titlelocation": "left",
    "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
    "savefig.transparent": False, "figure.facecolor": "white",
})


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)
    print("écrit", name)


stats: dict = {}

# ------------------------------------------------------------------ Kaggle
k = pd.read_parquet(ROOT / "data" / "processed" / "creditcard.parquet")
fraud, legit = k[k.Class == 1], k[k.Class == 0]
stats["kaggle"] = {
    "n": int(len(k)), "n_fraud": int(len(fraud)), "fraud_rate": float(k.Class.mean()),
    "n_features": int(k.shape[1] - 1), "duplicates": int(k.duplicated().sum()),
    "missing": int(k.isna().sum().sum()),
    "amount_median_fraud": float(fraud.Amount.median()), "amount_median_legit": float(legit.Amount.median()),
    "amount_mean_fraud": float(fraud.Amount.mean()), "amount_mean_legit": float(legit.Amount.mean()),
    "hours": float(k.Time.max() / 3600),
}

# 1. Montants : distributions comparées (échelle log, densités)
fig, ax = plt.subplots(figsize=(7.2, 4.2))
bins = np.logspace(-1, 4.5, 45)
for sub, c, lab in [(legit, VIOLET, "Légitimes"), (fraud, CORAL, "Fraudes")]:
    a = sub.Amount.clip(lower=0.1)
    w = np.full(len(a), 100 / len(a))
    ax.hist(a, bins=bins, weights=w, histtype="stepfilled", alpha=.22, color=c)
    ax.hist(a, bins=bins, weights=w, histtype="step", lw=2, color=c, label=lab)
ax.set_xscale("log")
ax.set_xlabel("Montant (€, échelle logarithmique)")
ax.set_ylabel("% des transactions de la classe")
for v, c, lab, y in [(legit.Amount.median(), VIOLET, "médiane légitime", .93), (fraud.Amount.median(), CORAL, "médiane fraude", .80)]:
    ax.axvline(v, color=c, lw=1.5, ls="--")
    ax.text(v * 1.15, ax.get_ylim()[1] * y, f"{lab} : {v:.0f} €", color=INK, fontsize=11)
ax.legend(loc="upper right", bbox_to_anchor=(1, .7))
save(fig, "k_amount.png")

# 2. Activité par heure (volume) et taux de fraude par heure : deux panneaux, pas de double axe
k["hour"] = (k.Time // 3600 % 24).astype(int)
by_h = k.groupby("hour").agg(n=("Class", "size"), f=("Class", "sum"))
by_h["rate"] = by_h.f / by_h.n * 100
stats["kaggle"]["rate_by_hour"] = by_h.rate.round(3).tolist()
stats["kaggle"]["n_by_hour"] = by_h.n.tolist()
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 4.6), sharex=True, gridspec_kw={"hspace": .35})
a1.bar(by_h.index, by_h.n / 1000, color=VIOLET, width=.75)
a1.set_title("Volume de transactions (milliers)", fontsize=12)
a2.bar(by_h.index, by_h.rate, color=[CORAL if r > .5 else "#F2A5A7" for r in by_h.rate], width=.75)
a2.set_title("Taux de fraude (%)", fontsize=12)
a2.set_xlabel("Heure relative (h, depuis la 1re transaction modulo 24)")
a2.set_xticks(range(0, 24, 2))
top = by_h.rate.idxmax()
a2.annotate(f"{by_h.rate.max():.2f} % à {top} h", (top, by_h.rate.max()), xytext=(top + 3, by_h.rate.max() * .85),
            fontsize=11, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED})
save(fig, "k_hour.png")

# 3. Variables les plus séparatrices (statistique KS) et densités des 4 meilleures
feats = [f"V{i}" for i in range(1, 29)] + ["Amount"]
ks = sorted(((f, ks_2samp(fraud[f], legit[f]).statistic) for f in feats), key=lambda t: -t[1])
stats["kaggle"]["ks_top"] = [[f, round(float(s), 3)] for f, s in ks[:10]]
fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.8), gridspec_kw={"hspace": .5, "wspace": .2})
for ax, (f, s) in zip(axes.ravel(), ks[:4]):
    lo, hi = np.percentile(k[f], [0.5, 99.5])
    lo, hi = min(lo, fraud[f].quantile(.02)), max(hi, fraud[f].quantile(.98))
    b = np.linspace(lo, hi, 60)
    ax.hist(legit[f].clip(lo, hi), bins=b, density=True, histtype="stepfilled", alpha=.25, color=VIOLET)
    ax.hist(legit[f].clip(lo, hi), bins=b, density=True, histtype="step", lw=1.8, color=VIOLET)
    ax.hist(fraud[f].clip(lo, hi), bins=b, density=True, histtype="stepfilled", alpha=.25, color=CORAL)
    ax.hist(fraud[f].clip(lo, hi), bins=b, density=True, histtype="step", lw=1.8, color=CORAL)
    ax.set_title(f"{f}   (KS = {s:.2f})", fontsize=12)
    ax.set_yticklabels([])
    ax.tick_params(labelsize=10)
fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=VIOLET, alpha=.6), plt.Rectangle((0, 0), 1, 1, color=CORAL, alpha=.6)],
           labels=["Légitimes", "Fraudes"], loc="upper center", ncol=2, bbox_to_anchor=(.5, 1.03))
save(fig, "k_features.png")

# 4. Corrélation des variables avec la classe
corr = k[feats].corrwith(k.Class).sort_values()
stats["kaggle"]["corr_class"] = {f: round(float(v), 3) for f, v in corr.items()}

# ------------------------------------------------------------------ Djib
d = pd.read_parquet(ROOT / "data" / "synthetic" / "djib_transactions.parquet")
d["is_fraud"] = d.label == 1
scen = d[d.is_fraud].scenario.value_counts()
stats["djib"] = {
    "n": int(len(d)), "n_fraud": int(d.label.sum()), "fraud_rate": float(d.label.mean()),
    "n_users": int(pd.concat([d.sender_id, d.receiver_id]).nunique()), "days": int((d.timestamp.max() - d.timestamp.min()).days) + 1,
    "n_cols": int(d.shape[1]), "types": d.tx_type.value_counts().to_dict(),
    "scenarios": scen.to_dict(), "n_scenarios": int(scen.size),
    "start": str(d.timestamp.min().date()), "end": str(d.timestamp.max().date()),
}

NAMES = {"velocity_bot": "Robot (rafales)", "smurfing": "Smurfing", "mule_fan_in": "Mule (fan-in)", "fan_out": "Fan-out",
         "synthetic_identity": "Identité synthétique", "structuring": "Structuration", "ato_drain": "Prise de compte (ATO)",
         "cash_out_setup": "Cash-out (prépa.)", "cash_out": "Cash-out", "mule_pass_through": "Mule (transit)",
         "app_scam": "Arnaque (APP)", "structuring_setup": "Structuration (prépa.)", "sim_swap": "SIM swap",
         "round_trip": "Aller-retour", "normal": "Normal"}
stats["djib"]["scenario_names"] = NAMES

# 5. Montants par scénario (boîtes, échelle log)
order = d[d.is_fraud].groupby("scenario").amount.median().sort_values().index.tolist()
fig, ax = plt.subplots(figsize=(7.4, 5.0))
data = [d[d.scenario == "normal"].amount] + [d[d.scenario == s].amount for s in order]
labels = ["Normal"] + [NAMES[s] for s in order]
bp = ax.boxplot(data, vert=False, patch_artist=True, widths=.6, showfliers=False,
                medianprops={"color": INK, "lw": 1.6}, whiskerprops={"color": MUTED}, capprops={"color": MUTED})
for i, p in enumerate(bp["boxes"]):
    p.set_facecolor(VIOLET if i == 0 else CORAL)
    p.set_alpha(.75 if i == 0 else .55)
    p.set_edgecolor("white")
ax.set_yticks(range(1, len(labels) + 1), labels, fontsize=11)
ax.set_xscale("log")
ax.set_xlabel("Montant (Fdj, échelle logarithmique)")
ax.grid(axis="y", visible=False)
save(fig, "d_amount_scenario.png")

# 6. Carte de chaleur : part horaire des opérations, normal vs chaque famille de fraude
d["hour"] = d.timestamp.dt.hour
top_s = scen.index[:8].tolist()
rows = ["normal"] + top_s
mat = np.vstack([np.bincount(d[d.scenario == s].hour, minlength=24) / max(1, (d.scenario == s).sum()) for s in rows])
fig, ax = plt.subplots(figsize=(7.6, 4.0))
im = ax.imshow(mat * 100, aspect="auto", cmap=matplotlib.colors.LinearSegmentedColormap.from_list("v", ["#FFFFFF", "#CFC6EE", VIOLET, "#2A0E7A"]))
ax.set_yticks(range(len(rows)), [NAMES[s] for s in rows], fontsize=11)
ax.set_xticks(range(0, 24, 2))
ax.set_xlabel("Heure de la journée")
ax.grid(False)
cb = fig.colorbar(im, ax=ax, fraction=.03, pad=.02)
cb.set_label("% des opérations du scénario", fontsize=11)
cb.outline.set_visible(False)
save(fig, "d_heatmap_hour.png")

# 7. Signaux binaires : taux de fraude avec / sans le signal
sig = {
    "Nouvel appareil": d.new_device == 1,
    "Appareil partagé (≥ 3 comptes)": d.device_accounts >= 3,
    "Échecs de connexion (1 h)": d.failed_logins_1h > 0,
    "Identifiants changés < 48 h": d.cred_change_hours.fillna(1e9) < 48,
    "SIM changée < 48 h": d.sim_swap_hours.fillna(1e9) < 48,
    "Compte de moins de 7 jours": d.account_age_days < 7,
    "IP hors Djibouti": d.ip_country != "DJ",
}
stats["djib"]["signals"] = {name: {"with": round(float(d[m].label.mean() * 100), 2), "without": round(float(d[~m].label.mean() * 100), 2),
                                   "share": round(float(m.mean() * 100), 3)} for name, m in sig.items()}

# 8. Volume quotidien et fraudes (deux panneaux)
daily = d.set_index("timestamp").resample("D").agg({"tx_id": "size", "label": "sum"})
daily = daily[daily.tx_id >= 100]  # derniers jours tronqués par la génération
stats["djib"]["daily_n"] = daily.tx_id.tolist()
stats["djib"]["daily_fraud"] = daily.label.astype(int).tolist()
cut = d.timestamp.quantile(.7)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.6, 4.2), sharex=True, gridspec_kw={"hspace": .35, "height_ratios": [1.3, 1]})
a1.fill_between(daily.index, daily.tx_id, color=VIOLET, alpha=.18)
a1.plot(daily.index, daily.tx_id, color=VIOLET, lw=2)
a1.set_title("Opérations par jour", fontsize=12)
a2.bar(daily.index, daily.label, color=CORAL, width=.8)
a2.set_title("Fraudes injectées par jour", fontsize=12)
for a in (a1, a2):
    a.axvline(cut, color=INK, lw=1.2, ls="--")
a1.text(cut, 300, "train 70 %  ", fontsize=10.5, color=INK, ha="right")
a1.text(cut, 300, "  test 30 %", fontsize=10.5, color=INK, ha="left")
a2.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d/%m"))
save(fig, "d_daily.png")

(OUT / "eda_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print("écrit eda_stats.json")
