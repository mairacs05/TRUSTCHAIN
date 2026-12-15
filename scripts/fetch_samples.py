"""Collect a small labelled set for measuring the detectors.

Images: Defactify Image Dataset (real photos and five AI generators).
Texts:  HC3 (human and ChatGPT answers to the same questions).

Two separate sets are made, with no file in both:
  evaluation/data/train    used by train_fusion.py
  evaluation/data/holdout  only used by evaluate_models.py
"""
from collections import defaultdict
from pathlib import Path
import csv
import json
import time

import requests

DATA = Path(__file__).resolve().parent.parent / "evaluation" / "data"
ROWS = "https://datasets-server.huggingface.co/rows"
IMAGES = "Rajarshi-Roy-research/Defactify_Image_Dataset"
TEXTS = "https://huggingface.co/datasets/Hello-SimpleAI/HC3/resolve/main/"
SETS = {
    # folder: (image split, files per class, texts to skip per source)
    "train": ("test", 90, 0),
    "holdout": ("validation", 60, 30),
}


def get(url, **options):
    """GET with a few retries, because home connections drop."""
    for attempt in range(6):
        try:
            reply = requests.get(url, timeout=60, **options)
            reply.raise_for_status()
            return reply
        except requests.RequestException:
            if attempt == 5:
                raise
            time.sleep(2 * (attempt + 1))


def fetch_images(writer, out, split, per_class):
    groups = defaultdict(int)
    for offset in range(0, 5000, 100):
        page = get(ROWS, params={
            "dataset": IMAGES, "config": "default", "split": split,
            "offset": offset, "length": 100})
        for item in page.json()["rows"]:
            row = item["row"]
            is_ai, generator = row["Label_A"], row["Label_B"]
            limit = per_class if not is_ai else per_class // 5
            if groups[generator] >= limit:
                continue
            image = get(row["Image"]["src"])
            name = f"image_{'ai' if is_ai else 'real'}_{item['row_idx']}.jpg"
            (out / name).write_bytes(image.content)
            groups[generator] += 1
            writer.writerow([
                name, "image", "ai" if is_ai else "human",
                f"Defactify class {generator}"])
        if sum(groups.values()) >= 2 * per_class:
            break
    print("images", dict(groups))


def fetch_texts(writer, out, per_class, skip):
    counts = defaultdict(int)
    for source in ("finance", "medicine", "wiki_csai"):
        # Only the first part of each file is needed.
        reply = get(
            TEXTS + source + ".jsonl",
            headers={"Range": "bytes=0-1500000"})
        for number, line in enumerate(
                reply.content.decode("utf-8", "ignore").split("\n")[:-1]):
            if counts[source] >= skip + per_class // 3:
                break
            row = json.loads(line)
            human = (row["human_answers"] or [""])[0]
            ai = (row["chatgpt_answers"] or [""])[0]
            if min(len(human.split()), len(ai.split())) < 80:
                continue
            counts[source] += 1
            if counts[source] <= skip:
                continue
            for label, text in (("human", human), ("ai", ai)):
                name = f"text_{label}_{source}_{number}.txt"
                (out / name).write_text(text, encoding="utf-8")
                writer.writerow([name, "text", label, f"HC3 {source}"])
    print("texts per class", dict(counts))


def main():
    for folder, (split, per_class, skip) in SETS.items():
        out = DATA / folder
        out.mkdir(parents=True, exist_ok=True)
        print(folder)
        with (out / "labels.csv").open(
                "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["file", "type", "label", "source"])
            fetch_images(writer, out, split, per_class)
            fetch_texts(writer, out, per_class, skip)


if __name__ == "__main__":
    main()
