"""
Tests de données « à la Great Expectations » (slide 28 du cours).

Idée : on écrit ce que l'on *s'attend* à trouver dans les données (schéma,
plages de valeurs, absence de nulls, taux de fraude plausible…) et on le
vérifie automatiquement à chaque ingestion, comme des tests unitaires pour
les données. Si une attente critique échoue, le pipeline s'arrête AVANT
d'entraîner un modèle sur des données corrompues.

On n'utilise pas la librairie Great Expectations elle-même (lourde, API
instable) : 80 lignes suffisent pour le même principe, sans dépendance.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import pandas as pd

KAGGLE_COLUMNS = ["Time"] + [f"V{i}" for i in range(1, 29)] + ["Amount", "Class"]


@dataclass
class Expectation:
    name: str
    success: bool
    critical: bool = True
    details: str = ""


@dataclass
class ValidationReport:
    dataset: str
    n_rows: int
    results: list[Expectation] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return all(r.success for r in self.results if r.critical)

    def add(self, name: str, success: bool, details: str = "", critical: bool = True):
        self.results.append(Expectation(name, bool(success), critical, details))

    def to_dict(self) -> dict:
        return {
            "dataset": self.dataset,
            "n_rows": self.n_rows,
            "success": self.success,
            "results": [asdict(r) for r in self.results],
        }

    def summary(self) -> str:
        lines = [f"Validation « {self.dataset} » — {self.n_rows:,} lignes — "
                 f"{'OK' if self.success else 'ÉCHEC'}"]
        for r in self.results:
            flag = "✔" if r.success else ("✘" if r.critical else "⚠")
            lines.append(f"  {flag} {r.name}  {r.details}")
        return "\n".join(lines)


def validate_kaggle(df: pd.DataFrame) -> ValidationReport:
    """Suite d'attentes pour le dataset Credit Card Fraud (Kaggle)."""
    rep = ValidationReport("kaggle_creditcard", len(df))

    # 1. Schéma
    missing = [c for c in KAGGLE_COLUMNS if c not in df.columns]
    rep.add("colonnes attendues présentes", not missing, f"manquantes={missing}")
    if missing:
        return rep
    rep.add("toutes les colonnes sont numériques",
            all(pd.api.types.is_numeric_dtype(df[c]) for c in KAGGLE_COLUMNS),
            "après correction des valeurs mal formatées")

    # 2. Complétude
    n_null = int(df[KAGGLE_COLUMNS].isna().sum().sum())
    rep.add("aucune valeur manquante", n_null == 0, f"nulls={n_null}")

    # 3. Domaines de valeurs
    rep.add("Class ∈ {0,1}", set(df["Class"].unique()) <= {0, 1})
    rep.add("Amount ≥ 0", (df["Amount"] >= 0).all(), f"min={df['Amount'].min():.2f}")
    rep.add("Amount ≤ 100 000 (plausible)", (df["Amount"] <= 1e5).all(),
            f"max={df['Amount'].max():.2f}")
    rep.add("Time ∈ [0, 48h]", df["Time"].between(0, 2 * 86400).all(),
            f"max={df['Time'].max():.0f}s")
    rep.add("Time croissant (ordre chronologique)", df["Time"].is_monotonic_increasing,
            critical=False)

    # 4. Variables PCA : centrées (propriété de la PCA d'origine)
    means = df[[f"V{i}" for i in range(1, 29)]].mean().abs()
    rep.add("V1..V28 centrées (|moyenne| < 0,1)", (means < 0.1).all(),
            f"max |moy|={means.max():.3f}")

    # 5. Cible : taux de fraude plausible (détecte un mauvais fichier / un filtrage)
    rate = df["Class"].mean()
    rep.add("taux de fraude ∈ [0,05 % ; 1 %]", 0.0005 <= rate <= 0.01, f"taux={rate:.4%}")

    # 6. Doublons : non bloquant mais signalé (ils seront supprimés)
    n_dup = int(df.duplicated().sum())
    rep.add("pas de doublons exacts", n_dup == 0, f"doublons={n_dup}", critical=False)

    # 7. Volume minimal
    rep.add("au moins 100 000 lignes", len(df) >= 100_000, f"n={len(df):,}")
    return rep


def validate_djib(df: pd.DataFrame) -> ValidationReport:
    """Suite d'attentes pour les transactions Djib Express (synthétiques ou prod)."""
    rep = ValidationReport("djib_transactions", len(df))
    required = ["tx_id", "timestamp", "sender_id", "receiver_id", "amount", "tx_type"]
    missing = [c for c in required if c not in df.columns]
    rep.add("colonnes obligatoires présentes", not missing, f"manquantes={missing}")
    if missing:
        return rep
    rep.add("tx_id unique", df["tx_id"].is_unique)
    rep.add("montants > 0", (df["amount"] > 0).all())
    rep.add("montants ≤ 5 000 000 Fdj", (df["amount"] <= 5_000_000).all(),
            f"max={df['amount'].max():,.0f}")
    rep.add("types connus", df["tx_type"].isin(["transfer", "deposit", "withdrawal"]).all())
    rep.add("horodatages valides", pd.to_datetime(df["timestamp"], errors="coerce").notna().all())
    rep.add("pas d'auto-transfert",
            (df.loc[df.tx_type == "transfer", "sender_id"]
             != df.loc[df.tx_type == "transfer", "receiver_id"]).all())
    if "label" in df.columns:
        rate = df["label"].mean()
        rep.add("taux de fraude ∈ [0,1 % ; 15 %]", 0.001 <= rate <= 0.15, f"taux={rate:.2%}",
                critical=False)
    return rep
