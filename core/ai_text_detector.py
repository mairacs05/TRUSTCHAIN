"""Estimate whether English text was written by AI.

A pretrained ModernBERT model gives a raw score from the writing style. A
small layer we trained (scripts/train_fusion.py) corrects that score, so
human writing is rarely called AI.
"""
from threading import Lock

import numpy as np
from tokenizers import Tokenizer

from core.ai_models import (
    LIKELY_AI, MODELS_DIR, ai_result, combine, get_session, sigmoid,
    to_logit)


MODEL_ID = "ShantanuT01/vanguard-ai-text-detector"
MODEL_VERSION = "ModernBERT-large, 8-bit ONNX + trained calibration v2"
MODEL_FILE = "text/vanguard.onnx"
TOKENIZER_FILE = "text/vanguard_tokenizer.json"
MIN_WORDS = 60
RELIABLE_WORDS = 150
WINDOW = 510
MAX_WINDOWS = 4

_tokenizer = None
_lock = Lock()


def get_tokenizer():
    global _tokenizer
    with _lock:
        if _tokenizer is None:
            path = MODELS_DIR / TOKENIZER_FILE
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

    start, end = map(tokenizer.token_to_id, ("[CLS]", "[SEP]"))
    scores = []
    for window in windows:
        tokens = np.array([[start, *window, end]], dtype=np.int64)
        logit = session.run(None, {
            "input_ids": tokens,
            "attention_mask": np.ones_like(tokens),
        })[0][0, 0]
        scores.append((float(sigmoid(logit)), len(window)))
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
            reason="An estimate based on writing patterns, not proof." + (
                "" if words >= RELIABLE_WORDS else
                f" Under {RELIABLE_WORDS} words it is less reliable."))

    except Exception as error:
        return result(
            status="error",
            reason=f"Text analysis failed: {type(error).__name__}")
