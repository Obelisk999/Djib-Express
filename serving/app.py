"""
Service de scoring « model-as-a-service » (cours, slide 30 : déploiement par API).

Pourquoi un service séparé du site Django ?
  * Le modèle évolue plus vite que l'application : on redéploie le service sans
    toucher au site, et l'app Flutter, le site et les batchs partagent le MÊME score.
  * On peut le passer à l'échelle (plusieurs répliques) indépendamment du web.
  * Le site garde un repli « model-in-service » (fraud/services.py) : si ce service
    tombe, les paiements continuent (la disponibilité d'un portefeuille prime).

Endpoints
  GET  /health              → vivant + versions chargées (sonde Docker/Kubernetes)
  POST /v1/score            → features Djib → score, décision, règles déclenchées, shadow
  POST /v1/lab/kaggle       → une transaction Kaggle brute (V1..V28, Amount, Time) → score d'anomalie (ONNX)
  POST /admin/reload        → recharge modèles + règles (après promotion / rollback)

Lancer :  uvicorn serving.app:app --port 8001
"""
from __future__ import annotations

import logging
import math
import os
import threading
import time
import warnings
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from fraudml import registry
from fraudml.config import REGISTRY_DIR
from fraudml.data import FEATURES_KAGGLE
from fraudml.rules import RuleEngine
from fraudml.scoring import FraudScorer

log = logging.getLogger("serving")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

MODEL_NAME = os.environ.get("FRAUD_MODEL_NAME", "djib-behavior")
RULES_URL = os.environ.get("FRAUD_RULES_URL", "")           # ex. http://web:8000/api/v1/agent/intel/
AGENT_TOKEN = os.environ.get("FRAUD_AGENT_TOKEN", "dev-agent-token")
RULES_REFRESH_S = int(os.environ.get("FRAUD_RULES_REFRESH_S", "30"))
ADMIN_TOKEN = os.environ.get("SERVING_ADMIN_TOKEN", AGENT_TOKEN)


class State:
    """Tout ce qui est chargé en mémoire, rechargeable à chaud sous verrou."""

    def __init__(self):
        self.lock = threading.Lock()
        self.scorer: FraudScorer | None = None
        self.rules_checked = 0.0
        self.kaggle = None          # (onnxruntime.InferenceSession, BehaviorModel)
        self.loaded_at = 0.0

    def _fetch_rules(self) -> RuleEngine:
        """Règles ACTIVES du backend (celles publiées par les analystes / l'agent), sinon le YAML du dépôt."""
        if RULES_URL:
            try:
                import httpx
                r = httpx.get(RULES_URL, headers={"X-Agent-Token": AGENT_TOKEN}, timeout=3)
                r.raise_for_status()
                return RuleEngine(r.json()["rules"])
            except Exception as exc:  # noqa: BLE001
                log.warning("Règles distantes indisponibles (%s) → fichier YAML", exc)
        return RuleEngine.default()

    def load(self):
        with self.lock:
            prod = registry.load(MODEL_NAME, "production")
            shadow = registry.load(MODEL_NAME, "staging")
            self.scorer = FraudScorer(self._fetch_rules(), prod, shadow=shadow)
            self.rules_checked = self.loaded_at = time.time()
            self.kaggle = self._load_kaggle()
        log.info("Chargé : règles %s, modèle %s, shadow %s", self.scorer.engine.version,
                 prod and prod.version, shadow and shadow.version)

    @staticmethod
    def _load_kaggle():
        onnx_path = REGISTRY_DIR / "kaggle-isoforest" / "model.onnx"
        if not Path(onnx_path).exists():
            return None
        import onnxruntime as ort
        sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
        return sess, registry.load("kaggle-isoforest", "production")

    def maybe_refresh_rules(self):
        """Les règles changent souvent (agent IA) : on les relit toutes les RULES_REFRESH_S secondes."""
        if RULES_URL and time.time() - self.rules_checked > RULES_REFRESH_S:
            engine = self._fetch_rules()
            with self.lock:
                self.rules_checked = time.time()
                if engine.version != self.scorer.engine.version:
                    log.info("Nouvelles règles : %s → %s", self.scorer.engine.version, engine.version)
                    self.scorer = FraudScorer(engine, self.scorer.model, shadow=self.scorer.shadow)


state = State()


@asynccontextmanager
async def lifespan(_app):
    if state.scorer is None:          # chargé une seule fois par processus
        state.load()
    yield


app = FastAPI(title="Djib Express — scoring de fraude", version="1.0.0", lifespan=lifespan,
              description="Model-as-a-service : moteur de règles + Isolation Forest comportemental.")


# ------------------------------------------------------------------ schémas
class ScoreIn(BaseModel):
    model_config = ConfigDict(extra="forbid")     # contrat strict : un champ inconnu → 422
    features: dict = Field(..., description="Sortie de fraudml.features.compute_features (26 signaux + contexte)")


class KaggleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    Time: float = Field(..., ge=0, description="Secondes depuis la première transaction du jeu")
    Amount: float = Field(..., ge=0)
    V: list[float] = Field(..., min_length=28, max_length=28, description="V1..V28 (composantes ACP)")


# ------------------------------------------------------------------ endpoints
@app.get("/health")
def health():
    s = state.scorer
    return {"status": "ok" if s else "loading",
            "rules_version": s and s.engine.version,
            "model_version": s and s.model and s.model.version,
            "shadow_version": s and s.shadow and s.shadow.version,
            "kaggle_onnx": state.kaggle is not None,
            "uptime_s": round(time.time() - state.loaded_at, 1)}


@app.post("/v1/score")
def score(body: ScoreIn):
    if state.scorer is None:
        raise HTTPException(503, "Modèle en cours de chargement")
    state.maybe_refresh_rules()
    res = state.scorer.score(body.features)
    d = res.to_dict()
    d["explanation"] = res.explanation
    return d


@app.post("/v1/lab/kaggle")
def lab_kaggle(body: KaggleIn):
    """Démonstration du sujet (Projet 5) : Isolation Forest exporté en ONNX, exécuté sans scikit-learn."""
    if state.kaggle is None:
        raise HTTPException(404, "Modèle Kaggle ONNX absent : lancez `python -m fraudml.train kaggle`")
    sess, bm = state.kaggle
    hour = (body.Time / 3600.0) % 24
    row = dict(zip([f"V{i}" for i in range(1, 29)], body.V))
    row |= {"amount_log": math.log1p(body.Amount), "hour_sin": math.sin(2 * math.pi * hour / 24),
            "hour_cos": math.cos(2 * math.pi * hour / 24)}
    x = np.array([[row[f] for f in FEATURES_KAGGLE]], dtype=np.float32)
    t = time.perf_counter()
    label, decision = sess.run(None, {sess.get_inputs()[0].name: x})
    latency = (time.perf_counter() - t) * 1000
    with warnings.catch_warnings():                # scikit-learn : vecteur sans noms de colonnes, attendu
        warnings.simplefilter("ignore")
        pct = bm.score_one(row) if bm else None    # même modèle côté scikit-learn → percentile calibré
    return {"anomaly_score": float(-np.asarray(decision).ravel()[0]),   # plus haut = plus anormal
            "is_outlier": bool(np.asarray(label).ravel()[0] == -1),
            "risk_percentile": pct, "runtime": "onnxruntime", "latency_ms": round(latency, 3)}


@app.post("/admin/reload")
def reload(x_admin_token: str = Header("")):
    if x_admin_token != ADMIN_TOKEN:
        raise HTTPException(403, "Jeton invalide")
    state.load()
    return health()
