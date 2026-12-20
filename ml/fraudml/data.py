"""
Pipeline de DONNÉES (1er des 3 pipelines du cours, slide 12) :

    CSV brut  ──►  nettoyage/typage  ──►  validation  ──►  Parquet versionné
                                                         + manifest (SHA-256)

Usage CLI :  python -m fraudml.data           (depuis le dossier ml/)
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import load_params, repo_path
from .validation import validate_kaggle

FEATURES_KAGGLE = [f"V{i}" for i in range(1, 29)] + ["amount_log", "hour_sin", "hour_cos"]


def file_sha256(path: Path, chunk: int = 1 << 20) -> str:
    """Empreinte du fichier = identifiant de VERSION des données."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def read_kaggle_csv(path: Path) -> pd.DataFrame:
    """
    Lecture robuste du CSV Kaggle tel qu'il a été fourni.

    Pièges rencontrés dans le fichier du projet :
      * séparateur « ; » (export Excel français) au lieu de « , » ;
      * une valeur de Time écrite « 1,00E+05 » (virgule décimale) qui
        rendait toute la colonne de type `object` dans l'ancien notebook.
    """
    df = pd.read_csv(path, sep=";", dtype={"Time": str}, low_memory=False)
    df["Time"] = pd.to_numeric(df["Time"].str.replace(",", ".", regex=False), errors="coerce")
    return df


def clean_kaggle(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Nettoyage + ingénierie de variables minimale. Retourne (df, journal)."""
    log = {"rows_in": len(df)}
    n_dup = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)
    log["duplicates_removed"] = n_dup
    df = df.dropna(subset=["Time"]).reset_index(drop=True)
    df = df.sort_values("Time", kind="stable").reset_index(drop=True)
    # Montant très asymétrique → log ; heure de la journée → encodage cyclique
    df["amount_log"] = np.log1p(df["Amount"])
    hour = (df["Time"] / 3600.0) % 24
    df["hour"] = hour
    df["hour_sin"] = np.sin(2 * np.pi * hour / 24)
    df["hour_cos"] = np.cos(2 * np.pi * hour / 24)
    log["rows_out"] = len(df)
    log["fraud_rate"] = float(df["Class"].mean())
    return df, log


def temporal_split(df: pd.DataFrame, train=0.7, val=0.2) -> tuple[pd.DataFrame, ...]:
    """
    Split CHRONOLOGIQUE : train = passé, val = présent, test = futur.
    Évite qu'un modèle « voie le futur » (fuite temporelle) et simule
    la mise en production réelle.
    """
    n = len(df)
    i_tr, i_va = int(n * train), int(n * (train + val))
    return df.iloc[:i_tr].copy(), df.iloc[i_tr:i_va].copy(), df.iloc[i_va:].copy()


def stratified_split(df: pd.DataFrame, train=0.7, val=0.2, seed=42) -> tuple[pd.DataFrame, ...]:
    """
    Split ALÉATOIRE STRATIFIÉ 70/20/10 : même taux de fraude dans chaque partie.
    Protocole principal (comparable au sujet et à la version précédente).
    Le split temporel est conservé comme TEST DE DÉRIVE (voir train.py).
    """
    from sklearn.model_selection import train_test_split
    tr, tmp = train_test_split(df, train_size=train, stratify=df["Class"], random_state=seed)
    va, te = train_test_split(tmp, train_size=val / (1 - train), stratify=tmp["Class"], random_state=seed)
    return tr.copy(), va.copy(), te.copy()


def build_kaggle_dataset(force: bool = False) -> pd.DataFrame:
    """Étape `prepare` du pipeline : CSV → validation → Parquet + manifest."""
    p = load_params()["data"]
    raw, out, manifest_path = repo_path(p["raw_csv"]), repo_path(p["processed"]), repo_path(p["manifest"])
    if out.exists() and manifest_path.exists() and not force:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("raw_sha256") == file_sha256(raw):
            return pd.read_parquet(out)

    df = read_kaggle_csv(raw)
    df, log = clean_kaggle(df)
    report = validate_kaggle(df)
    print(report.summary())
    if not report.success:
        raise ValueError("Validation des données échouée — entraînement interrompu.")

    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "raw_file": p["raw_csv"],
        "raw_sha256": file_sha256(raw),
        "processed_file": p["processed"],
        "processed_sha256": file_sha256(out),
        "cleaning": log,
        "validation": report.to_dict(),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return df


def data_version() -> str:
    """Version courte des données traitées (12 premiers caractères du SHA-256)."""
    m = json.loads(repo_path(load_params()["data"]["manifest"]).read_text(encoding="utf-8"))
    return m["processed_sha256"][:12]


if __name__ == "__main__":
    d = build_kaggle_dataset(force=True)
    print(f"→ {len(d):,} lignes écrites, version données = {data_version()}")
