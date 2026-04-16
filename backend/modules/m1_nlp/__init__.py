"""M1 NLP engine — structured parse for the pipeline."""
from __future__ import annotations

from backend.modules.m1_nlp.entity_extractor import extract as extract_entities
from backend.modules.m1_nlp.intent_detector import IntentDetector
from backend.modules.m1_nlp import sentiment_analyzer

_detector: IntentDetector | None = None


def get_intent_detector() -> IntentDetector:
    global _detector
    if _detector is None:
        _detector = IntentDetector()
    return _detector


def parse(user_input: str) -> dict:
    """
    Full M1 output: intent, sentiment, energy_level, entities, raw_text.
    """
    det = get_intent_detector()
    intent_result = det.detect(user_input)
    sent = sentiment_analyzer.analyze(user_input)
    entities = extract_entities(user_input)

    return {
        "intent": intent_result["intent"],
        "confidence": intent_result["confidence"],
        "intent_scores": intent_result["all_scores"],
        "sentiment": sent["sentiment"],
        "energy_level": sent["energy_level"],
        "entities": entities,
        "raw_text": user_input,
    }
