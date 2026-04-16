"""M1 NLP — lightweight checks (intent model loads)."""
import pytest

from backend.modules.m1_nlp.sentiment_analyzer import analyze
from backend.modules.m1_nlp.entity_extractor import extract


def test_sentiment_tired():
    r = analyze("I am exhausted and need sleep")
    assert r["sentiment"] == "tired"
    assert r["energy_level"] < 0.5


def test_entity_extract_has_tasks():
    r = extract("I need to finish my assignment and go to gym tomorrow")
    assert "tasks" in r
    assert len(r["tasks"]) >= 1


@pytest.mark.slow
def test_intent_detector_loads():
    from backend.modules.m1_nlp.intent_detector import IntentDetector

    d = IntentDetector()
    out = d.detect("I have an exam tomorrow and must revise")
    assert out["intent"] == "study"
    assert out["confidence"] > 0.4
