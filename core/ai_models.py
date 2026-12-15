"""Shared helpers for the local ONNX detection models."""
from functools import lru_cache
from pathlib import Path
from threading import Lock
import json

import numpy as np
import onnxruntime as ort


ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
FUSION_PATH = ROOT / "config" / "ai_fusion.json"

# Cut-offs for the label shown to the user. The evaluation script
# (scripts/evaluate_models.py) measures accuracy with these values.
LIKELY_AI = 0.80
LIKELY_HUMAN = 0.20

_sessions = {}
_lock = Lock()


def get_session(relative_path):
    """Load a model once and reuse it. Returns None when missing."""
    with _lock:
        if relative_path not in _sessions:
            path = MODELS_DIR / relative_path
            if not path.exists():
                return None
            _sessions[relative_path] = ort.InferenceSession(
                str(path), providers=["CPUExecutionProvider"])
        return _sessions[relative_path]


def sigmoid(value):
    return 1 / (1 + np.exp(-np.asarray(value, dtype=np.float64)))


def to_logit(probability):
    p = np.clip(probability, 1e-5, 1 - 1e-5)
    return float(np.log(p / (1 - p)))


@lru_cache(maxsize=1)
def load_fusion():
    return json.loads(FUSION_PATH.read_text(encoding="utf-8"))


def combine(kind, logits):
    """Apply the trained layer: sigmoid(weights . logits + bias)."""
    layer = load_fusion()[kind]
    return float(sigmoid(
        np.dot(layer["weights"], logits) + layer["bias"]))


def label_for(likelihood):
    if likelihood is None:
        return None
    if likelihood >= LIKELY_AI:
        return "likely_ai"
    if likelihood <= LIKELY_HUMAN:
        return "likely_not_ai"
    return "unclear"


def ai_result(kind, model_id, version, status="not_assessed",
              likelihood=None, reason=None, **extra):
    return {
        "status": status,
        "content_type": kind,
        "model_id": model_id,
        "model_version": version,
        "ai_likelihood":
            None if likelihood is None else round(float(likelihood), 4),
        "label": label_for(likelihood),
        "reason": reason,
        **extra,
    }
