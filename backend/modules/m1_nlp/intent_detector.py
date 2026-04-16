"""
M1 · Intent detection (Unit 1: semantic similarity with sentence-transformers).
Extended with more prototypes for hard/mixed inputs.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

INTENT_PROTOTYPES: dict[str, list[str]] = {
    "study": [
        "I have an exam tomorrow and need to study",
        "I need to revise and complete assignments",
        "I have lab record, project, and homework to finish",
        "I need to prepare for a test and complete coursework",
        "I have DIP assignment and coding tasks to do",
        "Lots of academic work and deadlines this week",
        "I need to read chapters and take notes",
        "I have a viva preparation and submission due",
    ],
    "rest": [
        "I am very tired and need to sleep",
        "I feel drained and exhausted",
        "I just want to rest and recover today",
        "I'm burned out and need a break",
        "I'm sleepy and have no energy for anything",
    ],
    "exercise": [
        "I have gym planned for today",
        "I want to work out and go running",
        "I have a fitness session scheduled",
        "I need to exercise and stay active",
        "Going to the gym for a workout",
    ],
    "work": [
        "I have a project deadline at work",
        "I need to finish my internship task",
        "I have a meeting and work deliverables",
        "Working on a client project with a tight deadline",
        "Professional tasks and office work to complete",
    ],
    "social": [
        "My parents are visiting today",
        "I have a party and friends coming over",
        "Family dinner and social commitments tonight",
        "Meeting friends and family plans",
        "Social event and gathering this evening",
    ],
    "mixed": [
        "I have both study and gym today",
        "I need to balance academics and personal tasks",
        "Multiple tasks including exercise and assignments",
        "I have lab work, a project, and also planned gym",
        "Busy day with studies, breaks, and personal errands",
        "Tired but have many assignments and also gym",
    ],
}


class IntentDetector:
    """Embedding-based intent classifier (zero-shot, no fine-tuning)."""

    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.prototype_embeddings: dict[str, np.ndarray] = {}
        for intent, sentences in INTENT_PROTOTYPES.items():
            self.prototype_embeddings[intent] = self.model.encode(sentences)

    def detect(self, text: str) -> dict:
        user_embedding = self.model.encode([text])
        scores: dict[str, float] = {}
        for intent, proto_embs in self.prototype_embeddings.items():
            sims = cosine_similarity(user_embedding, proto_embs)
            scores[intent] = float(np.max(sims))

        best_intent = max(scores, key=scores.get)

        # Disambiguate mixed vs study if multiple strong signals
        top2 = sorted(scores.items(), key=lambda x: -x[1])[:2]
        if top2[1][1] > 0.75 and abs(top2[0][1] - top2[1][1]) < 0.05:
            best_intent = "mixed"

        return {
            "intent": best_intent,
            "confidence": scores[best_intent],
            "all_scores": scores,
        }
