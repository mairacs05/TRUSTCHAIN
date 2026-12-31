"""Train the small layer that turns raw model scores into one likelihood.

This is logistic regression, trained with Newton's method on
evaluation/data/train. The large pretrained models are not changed.
"""
from pathlib import Path
import csv
import json
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.ai_image_detector import MODELS, model_scores, to_rgb  # noqa: E402
from core.ai_models import FUSION_PATH, sigmoid, to_logit  # noqa: E402
from core.ai_text_detector import window_scores  # noqa: E402

DATA = ROOT / "evaluation" / "data" / "train"
L2 = 0.05


def fit(features, labels):
    x = np.column_stack([features, np.ones(len(features))])
    penalty = np.diag([L2] * (x.shape[1] - 1) + [0.0])
    weights = np.zeros(x.shape[1])
    for _ in range(100):
        p = sigmoid(x @ weights)
        hessian = (x * (p * (1 - p))[:, None]).T @ x + penalty
        step = np.linalg.solve(
            hessian + 1e-9 * np.eye(len(weights)),
            x.T @ (p - labels) + penalty @ weights)
        weights -= step
        if np.abs(step).max() < 1e-8:
            break
    accuracy = float(((x @ weights > 0) == labels).mean())
    return weights, accuracy


def main():
    features = {"image": [], "text": []}
    labels = {"image": [], "text": []}
    with (DATA / "labels.csv").open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            path, kind = DATA / row["file"], row["type"]
            if kind == "image":
                with Image.open(path) as image:
                    scores = model_scores(to_rgb(image))
                values = [to_logit(scores[name]) for name in MODELS]
            else:
                text = " ".join(path.read_text(encoding="utf-8").split())
                scores, _ = window_scores(text)
                values = [to_logit(np.average(
                    [s for s, _ in scores], weights=[n for _, n in scores]))]
            features[kind].append(values)
            labels[kind].append(row["label"] == "ai")

    output = {}
    for kind in features:
        weights, accuracy = fit(
            np.array(features[kind]), np.array(labels[kind], dtype=float))
        output[kind] = {
            "inputs": list(MODELS) if kind == "image" else ["vanguard"],
            "weights": [round(float(w), 5) for w in weights[:-1]],
            "bias": round(float(weights[-1]), 5),
            "training_samples": len(labels[kind]),
            "training_accuracy": round(accuracy, 3),
        }
    FUSION_PATH.write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
