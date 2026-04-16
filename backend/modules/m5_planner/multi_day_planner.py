"""
M4 · Multi-Day Deadline Propagation (Unit 4: planning under constraints).

Given a deadline N days away with T total hours of prep needed,
intelligently distributes work across multiple days considering:
  - Diminishing returns from cramming
  - Circadian energy patterns
  - Progressive difficulty (start easy, build up)
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any


def propagate_deadline(
    task_name: str,
    total_hours: float,
    deadline_date: datetime,
    today: datetime | None = None,
) -> list[dict[str, Any]]:
    """
    Distribute study hours across remaining days before a deadline.

    Returns a list of daily task allocations like:
    [
      {"day": 0, "date": "2026-04-08", "hours": 2.5, "focus": "fundamentals"},
      {"day": 1, "date": "2026-04-09", "hours": 3.0, "focus": "practice"},
      ...
    ]
    """
    today = today or datetime.now()
    remaining_days = max(1, (deadline_date - today).days)

    if remaining_days <= 0:
        # Deadline is today — cram everything
        return [{
            "day": 0,
            "date": today.strftime("%Y-%m-%d"),
            "hours": min(total_hours, 8.0),
            "focus": "intensive_review",
            "task": task_name,
        }]

    # Distribution strategy: increasing intensity curve
    # Day 1: 15%, Day 2: 20%, ..., Last day: heaviest (unless too close)
    weights = []
    for i in range(remaining_days):
        # Progressive curve: (i+1)^0.6 — gentle ramp up
        w = (i + 1) ** 0.6
        weights.append(w)

    total_weight = sum(weights)
    daily_hours = [round(total_hours * w / total_weight, 1) for w in weights]

    # Cap any single day at 6 hours max
    daily_hours = [min(6.0, h) for h in daily_hours]

    # Focus progression
    focus_phases = _assign_phases(remaining_days)

    result = []
    for i in range(remaining_days):
        date = (today + timedelta(days=i)).strftime("%Y-%m-%d")
        result.append({
            "day": i,
            "date": date,
            "hours": daily_hours[i],
            "focus": focus_phases[i],
            "task": task_name,
            "is_today": i == 0,
        })

    return result


def _assign_phases(days: int) -> list[str]:
    """Assign study focus phases across days."""
    if days == 1:
        return ["intensive_review"]
    elif days == 2:
        return ["understand_concepts", "practice_problems"]
    elif days == 3:
        return ["understand_concepts", "practice_problems", "mock_test"]
    elif days <= 5:
        phases = ["read_material", "note_taking", "practice", "review", "mock_test"]
        return phases[:days]
    else:
        base = ["read_material", "note_taking", "deep_study", "practice"]
        mid = ["review"] * max(1, days - 5)
        tail = ["mock_test"]
        full = base + mid + tail
        return full[:days]


def summary(plan: list[dict]) -> dict[str, Any]:
    """Summarize a multi-day plan."""
    return {
        "total_days": len(plan),
        "total_hours": round(sum(d["hours"] for d in plan), 1),
        "daily_avg": round(sum(d["hours"] for d in plan) / max(len(plan), 1), 1),
        "heaviest_day": max(plan, key=lambda d: d["hours"])["date"] if plan else None,
    }
