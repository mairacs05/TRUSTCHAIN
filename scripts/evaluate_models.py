"""Measure the detectors on the hold-out set and save the results.

None of these files were used to train the fusion layer.

Accuracy is measured twice: at the plain 0.5 cut-off, and with the
"unclear" zone used in the app, where the model is allowed to abstain.
"""
from pathlib import Path
from time import perf_counter
import csv
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.ai_image_detector import detect_ai_image  # noqa: E402
from core.ai_models import LIKELY_AI, LIKELY_HUMAN  # noqa: E402
from core.ai_text_detector import detect_ai_text  # noqa: E402

DATA = ROOT / "evaluation" / "data" / "holdout"


def summarise(rows):
    tp = sum(r["p"] >= 0.5 and r["ai"] for r in rows)
    fp = sum(r["p"] >= 0.5 and not r["ai"] for r in rows)
    fn = sum(r["p"] < 0.5 and r["ai"] for r in rows)
    tn = sum(r["p"] < 0.5 and not r["ai"] for r in rows)
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    decided = [r for r in rows
               if r["p"] >= LIKELY_AI or r["p"] <= LIKELY_HUMAN]
    right = sum((r["p"] >= LIKELY_AI) == r["ai"] for r in decided)
    return {
        "samples": len(rows),
        "auc": round(sum(
            (a["p"] > h["p"]) + 0.5 * (a["p"] == h["p"])
            for a in rows if a["ai"] for h in rows if not h["ai"]
        ) / max(1, (tp + fn) * (fp + tn)), 3),
        "true_positive": tp, "false_positive": fp,
        "true_negative": tn, "false_negative": fn,
        "accuracy": round((tp + tn) / len(rows), 3),
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(2 * precision * recall / (precision + recall), 3)
        if precision + recall else 0,
        "app_decided": len(decided),
        "app_unclear": len(rows) - len(decided),
        "app_correct_when_decided": right,
        "human_flagged_as_ai_in_app": sum(
            r["p"] >= LIKELY_AI and not r["ai"] for r in rows),
        "average_ms": round(sum(r["ms"] for r in rows) / len(rows)),
        "mistakes": [
            {"file": r["file"], "source": r["source"],
             "ai_likelihood": r["p"]}
            for r in rows if (r["p"] >= 0.5) != r["ai"]],
    }


def main():
    rows, skipped = {"image": [], "text": []}, []
    model = {}
    with (DATA / "labels.csv").open(encoding="utf-8") as file:
        for item in csv.DictReader(file):
            data = (DATA / item["file"]).read_bytes()
            start = perf_counter()
            result = (
                detect_ai_image(data) if item["type"] == "image"
                else detect_ai_text(data.decode("utf-8")))
            elapsed = (perf_counter() - start) * 1000
            if result["status"] != "success":
                skipped.append([item["file"], result["reason"]])
                continue
            model[item["type"]] = result["model_id"]
            rows[item["type"]].append({
                "file": item["file"], "source": item["source"],
                "ai": item["label"] == "ai",
                "p": result["ai_likelihood"], "ms": elapsed})

    report = {
        "likely_ai_from": LIKELY_AI, "likely_human_to": LIKELY_HUMAN,
        "skipped": skipped,
        **{kind: {"model": model[kind], **summarise(items)}
           for kind, items in rows.items() if items},
    }
    output = ROOT / "evaluation" / "results.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
