"""Figures complémentaires du rapport (calculées sur les données réelles du dépôt).

Produit reports/assets/fig_correlation.png et affiche les effectifs du découpage
70/20/10, à partir de data/processed/creditcard.parquet. Lancer depuis la racine du dépôt :
    python reports/src/make_figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "assets"
df = pd.read_parquet(ROOT / "data" / "processed" / "creditcard.parquet")

# Matrice de corrélation : V1-V10, les features les plus discriminantes, Amount et Class
cols = [f"V{i}" for i in range(1, 11)] + ["V12", "V14", "V17", "Amount", "Class"]
corr = df[cols].corr()
fig, ax = plt.subplots(figsize=(8.5, 7))
im = ax.imshow(corr, cmap="BrBG", vmin=-1, vmax=1)
ax.set_xticks(range(len(cols)), cols, rotation=45, ha="right")
ax.set_yticks(range(len(cols)), cols)
for i in range(len(cols)):
    for j in range(len(cols)):
        v = corr.iloc[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7,
                color="white" if abs(v) > 0.5 else "#2C1F14")
fig.colorbar(im, ax=ax, shrink=0.8)
ax.set_title("Corrélations (283 726 transactions, doublons retirés)")
fig.tight_layout()
fig.savefig(OUT / "fig_correlation.png", dpi=130)

# Découpage stratifié 70 / 20 / 10 (le même que fraudml.train)
import sys
sys.path.insert(0, str(ROOT / "ml"))
from fraudml.data import stratified_split  # noqa: E402

rows = [(name, len(part), int(part["Class"].sum()))
        for name, part in zip(["Train", "Validation", "Test"], stratified_split(df, 0.7, 0.2, 42))]
print(rows)
