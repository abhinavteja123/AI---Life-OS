"""
M7 · Spaced Repetition Engine (SM-2 algorithm — Wozniak 1987).

Combats the Ebbinghaus Forgetting Curve by scheduling reviews at
optimal intervals. Each topic maintains:
  - easiness_factor (EF): starts at 2.5, adjusts with quality
  - interval: days until next review
  - repetition: consecutive correct recalls

SM-2 formula:
  EF' = max(1.3, EF + 0.1 - (5-q)*(0.08+(5-q)*0.02))
  interval(1) = 1 day
  interval(2) = 6 days
  interval(n) = interval(n-1) * EF
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any


@dataclass
class ReviewCard:
    topic: str
    easiness_factor: float = 2.5
    interval: float = 1.0       # days
    repetition: int = 0
    next_review: datetime = field(default_factory=datetime.now)
    last_quality: int = 3       # 0-5 quality rating


def sm2_update(card: ReviewCard, quality: int) -> ReviewCard:
    """
    Apply SM-2 algorithm.
    quality: 0 (total blackout) to 5 (perfect recall).
    """
    q = max(0, min(5, quality))

    # Update easiness factor
    new_ef = card.easiness_factor + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)
    new_ef = max(1.3, new_ef)

    if q < 3:
        # Failed recall — reset
        new_rep = 0
        new_interval = 1.0
    else:
        if card.repetition == 0:
            new_interval = 1.0
        elif card.repetition == 1:
            new_interval = 6.0
        else:
            new_interval = card.interval * new_ef
        new_rep = card.repetition + 1

    return ReviewCard(
        topic=card.topic,
        easiness_factor=round(new_ef, 3),
        interval=round(new_interval, 1),
        repetition=new_rep,
        next_review=datetime.now() + timedelta(days=new_interval),
        last_quality=q,
    )


class SpacedRepetitionEngine:
    """Manages a deck of review cards for a user."""

    def __init__(self):
        self.cards: dict[str, ReviewCard] = {}

    def add_topic(self, topic: str) -> ReviewCard:
        """Register a new topic for spaced repetition."""
        if topic not in self.cards:
            self.cards[topic] = ReviewCard(topic=topic)
        return self.cards[topic]

    def record_review(self, topic: str, quality: int) -> ReviewCard:
        """Record a review attempt and update the card's schedule."""
        if topic not in self.cards:
            self.add_topic(topic)
        self.cards[topic] = sm2_update(self.cards[topic], quality)
        return self.cards[topic]

    def get_due_reviews(self) -> list[ReviewCard]:
        """Return all cards due for review (next_review <= now)."""
        now = datetime.now()
        return sorted(
            [c for c in self.cards.values() if c.next_review <= now],
            key=lambda c: c.next_review,
        )

    def get_upcoming_reviews(self, days: int = 7) -> list[ReviewCard]:
        """Return cards due in the next N days."""
        cutoff = datetime.now() + timedelta(days=days)
        return sorted(
            [c for c in self.cards.values() if c.next_review <= cutoff],
            key=lambda c: c.next_review,
        )

    def generate_review_tasks(self, max_tasks: int = 3) -> list[dict[str, Any]]:
        """Generate task dicts for due reviews — injects into the schedule."""
        due = self.get_due_reviews()[:max_tasks]
        tasks = []
        for card in due:
            difficulty = "hard" if card.easiness_factor < 2.0 else "normal"
            duration = 30 if difficulty == "hard" else 20
            tasks.append({
                "name": f"Review: {card.topic}",
                "deadline": "today",
                "duration": duration,
                "priority": 8 if difficulty == "hard" else 6,
                "urgency": 4,
                "optional": False,
                "type": "study",
                "srs_meta": {
                    "topic": card.topic,
                    "ef": card.easiness_factor,
                    "interval": card.interval,
                    "repetition": card.repetition,
                },
            })
        return tasks

    def summary(self) -> dict[str, Any]:
        return {
            "total_topics": len(self.cards),
            "due_now": len(self.get_due_reviews()),
            "upcoming_7d": len(self.get_upcoming_reviews(7)),
            "avg_ef": (
                round(sum(c.easiness_factor for c in self.cards.values()) / len(self.cards), 2)
                if self.cards else 0
            ),
        }
