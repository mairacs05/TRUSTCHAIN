"""Estimate whether English text was written by AI.

A pretrained RoBERTa model gives a raw score. That model is over-confident
on human writing, so a small layer we trained (scripts/train_fusion.py)
corrects the score.
"""
from threading import Lock

import numpy as np
from tokenizers import Tokenizer

from core.ai_models import (
    LIKELY_AI, MODELS_DIR, ai_result, combine, get_session, sigmoid,
    to_logit)


MODEL_ID = "Oxidane/tmr-ai-text-detector"
MODEL_VERSION = "RoBERTa-base, ONNX INT8 + trained calibration v1"
MODEL_FILE = "text/model_int8.onnx"
MIN_WORDS = 60
WINDOW = 510
MAX_WINDOWS = 8

_tokenizer = None
_lock = Lock()


def get_tokenizer():
    global _tokenizer
    with _lock:
        if _tokenizer is None:
            path = MODELS_DIR / "text" / "tokenizer.json"
            if not path.exists():
                return None
            tokenizer = Tokenizer.from_file(str(path))
            tokenizer.no_truncation()
            tokenizer.no_padding()
            _tokenizer = tokenizer
        return _tokenizer


def is_mostly_latin(text):
    letters = [char for char in text if char.isalpha()]
    latin = sum(char.isascii() for char in letters)
    return bool(letters) and latin / len(letters) > 0.85


def window_scores(text):
    """Raw model score for each ~400-word section, or None if missing."""
    session, tokenizer = get_session(MODEL_FILE), get_tokenizer()
    if session is None or tokenizer is None:
        return None

    ids = tokenizer.encode(text[:400_000], add_special_tokens=False).ids
    windows = [ids[i:i + WINDOW] for i in range(0, len(ids), WINDOW)]
    if len(windows) > 1 and len(windows[-1]) < WINDOW // 4:
        windows.pop()
    total = len(windows)
    if total > MAX_WINDOWS:
        # Long files: check sections spread from start to end.
        picks = np.linspace(0, total - 1, MAX_WINDOWS).round()
        windows = [windows[int(i)] for i in picks]

    names = {item.name for item in session.get_inputs()}
    scores = []
    for window in windows:
        tokens = np.array([[0, *window, 2]], dtype=np.int64)
        feed = {
            "input_ids": tokens,
            "attention_mask": np.ones_like(tokens),
            "token_type_ids": np.zeros_like(tokens),
        }
        logits = session.run(None, {
            key: value for key, value in feed.items() if key in names
        })[0][0]
        scores.append((float(sigmoid(logits[1] - logits[0])), len(window)))
    return scores, total


def detect_ai_text(text: str) -> dict:
    def result(**values):
        return ai_result("text", MODEL_ID, MODEL_VERSION, **values)

    try:
        # Layout line breaks from PDFs are not a writing style.
        text = " ".join((text or "").split())
        words = len(text.split())

        if words < MIN_WORDS:
            return result(
                words_analysed=words,
                reason=f"At least {MIN_WORDS} words are needed; "
                       f"this file has {words}.")
        if not is_mostly_latin(text):
            return result(
                words_analysed=words,
                reason="The model only understands English text.")

        output = window_scores(text)
        if output is None:
            return result(
                status="unavailable",
                reason="The text model is not installed. "
                       "Run scripts/download_models.py.")

        raw, total = output
        scores = [combine("text", [to_logit(score)]) for score, _ in raw]
        return result(
            status="success",
            likelihood=float(np.average(
                scores, weights=[size for _, size in raw])),
            words_analysed=words,
            sections_checked=len(scores),
            sections_total=total,
            sections_likely_ai=sum(
                score >= LIKELY_AI for score in scores),
            reason="An estimate based on writing patterns, not proof.")

    except Exception as error:
        return result(
            status="error",
            reason=f"Text analysis failed: {type(error).__name__}")
