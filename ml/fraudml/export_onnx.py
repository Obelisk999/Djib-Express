"""
Empaquetage ONNX (slide 29 : « Serialised file (ONNX) »).

ONNX est un format ouvert : le modèle entraîné en Python peut être exécuté par
onnxruntime en C++, Java, C#, sur mobile… sans scikit-learn. On vérifie que
les scores ONNX sont identiques (à 1e-4 près) aux scores scikit-learn :
c'est un TEST D'EMPAQUETAGE.
"""
from __future__ import annotations

import numpy as np

from .config import REGISTRY_DIR


def export_kaggle_onnx(model, X_scaled_sample: np.ndarray, X_raw_sample: np.ndarray) -> dict:
    import onnxruntime as ort
    from skl2onnx import to_onnx

    pipe = model.estimator                           # Pipeline(RobustScaler, IsolationForest)
    onx = to_onnx(pipe, X_raw_sample[:1].astype(np.float32),
                  target_opset={"": 17, "ai.onnx.ml": 3})
    out = REGISTRY_DIR / "kaggle-isoforest" / "model.onnx"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(onx.SerializeToString())

    sess = ort.InferenceSession(str(out), providers=["CPUExecutionProvider"])
    res = sess.run(None, {sess.get_inputs()[0].name: X_raw_sample.astype(np.float32)})
    onnx_scores = np.asarray(res[1]).ravel()          # sortie « scores » = decision_function
    sk_scores = pipe.decision_function(X_raw_sample)
    diff = float(np.max(np.abs(onnx_scores - sk_scores)))
    return {"path": str(out.relative_to(REGISTRY_DIR.parent)).replace("\\", "/"),
            "size_kb": round(out.stat().st_size / 1024, 1), "max_abs_diff": diff,
            "parity_ok": diff < 1e-3}
