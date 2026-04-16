"""M6 · Record outcomes for supervised learning (Unit 5)."""
from __future__ import annotations

from backend.modules.m3_memory.memory_store import record_behavior


def track_outcome(
    user_id: str,
    task_name: str,
    mood: str,
    energy: float,
    scheduled_duration: int,
    outcome: str,
) -> None:
    record_behavior(user_id, task_name, mood, energy, scheduled_duration, outcome)
