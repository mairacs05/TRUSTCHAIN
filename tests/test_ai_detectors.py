from pathlib import Path

import pytest

from core.ai_image_detector import MODELS, detect_ai_image
from core.ai_models import MODELS_DIR
from core.ai_text_detector import MODEL_FILE, detect_ai_text

FIXTURES = Path(__file__).resolve().parent / "fixtures"
SAMPLES = Path(__file__).resolve().parents[1] / "samples"
INSTALLED = all((MODELS_DIR / path).exists() for path in [
    *(model[0] for model in MODELS.values()), MODEL_FILE])
needs_models = pytest.mark.skipif(
    not INSTALLED, reason="run scripts/download_models.py first")

AI_STYLE = (
    "Artificial intelligence has transformed the way organizations operate "
    "in today's fast-paced world. By leveraging advanced algorithms, "
    "businesses can streamline processes, enhance productivity, and make "
    "data-driven decisions. Moreover, it is important to note that ethical "
    "considerations play a crucial role in responsible adoption. In "
    "conclusion, embracing these technologies while addressing their "
    "challenges will enable organizations to unlock new opportunities and "
    "achieve sustainable growth in an ever-evolving landscape.")


@needs_models
def test_image_gives_an_estimate():
    result = detect_ai_image((FIXTURES / "unsigned_photo.jpg").read_bytes())
    assert result["status"] == "success"
    assert 0 <= result["ai_likelihood"] <= 1
    assert len(result["models"]) == 3


@needs_models
def test_typical_ai_text_is_detected():
    assert detect_ai_text(AI_STYLE)["label"] == "likely_ai"


@needs_models
def test_same_input_gives_same_answer():
    assert detect_ai_text(AI_STYLE) == detect_ai_text(AI_STYLE)


def test_plain_colour_is_not_assessed():
    result = detect_ai_image((SAMPLES / "sample.png").read_bytes())
    assert result["status"] == "not_assessed"
    assert result["ai_likelihood"] is None


def test_short_text_is_not_assessed():
    assert detect_ai_text("Too short.")["status"] == "not_assessed"


def test_urdu_text_is_not_assessed():
    result = detect_ai_text("یہ ایک اردو عبارت ہے " * 40)
    assert result["status"] == "not_assessed"


def test_damaged_image_is_an_error_not_a_score():
    result = detect_ai_image(b"not an image")
    assert result["status"] == "error"
    assert result["ai_likelihood"] is None
