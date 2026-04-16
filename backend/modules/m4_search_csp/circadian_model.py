"""
M4 · Circadian Rhythm Model (Unit 2 extension — biologically-informed CSP constraints).

Models cognitive performance across the day using:
  - Dual-oscillator alertness model (Borbély 1982)
  - Folkard & Monk (1985) cognitive performance peaks
  - Configurable chronotype (morning/evening person)

Returns a focus_score [0,1] per 30-min slot so the scheduler can place
hard study tasks during peak cognitive windows.
"""
from __future__ import annotations

import math
from typing import Any

import backend.config as _cfg


# ── Chronotype profiles ──────────────────────────────────────────────────────
# Each profile defines peak hours, dip, and recovery
CHRONOTYPES = {
    "morning": {
        "peak_1": (9, 12),      # Primary peak: 9am–12pm
        "dip": (13, 14.5),      # Post-lunch dip
        "peak_2": (15, 17),     # Secondary peak: 3–5pm
        "wind_down": 20,        # After 8pm cognitive decline
    },
    "evening": {
        "peak_1": (11, 14),     # Later morning peak
        "dip": (15, 16),        # Afternoon dip
        "peak_2": (18, 21),     # Strong evening peak
        "wind_down": 23,        # Can work until 11pm
    },
    "neutral": {
        "peak_1": (10, 12),
        "dip": (13, 14),
        "peak_2": (16, 18),
        "wind_down": 21,
    },
}


def _cosine_alertness(hour: float) -> float:
    """Simplified circadian alertness using a cosine curve.
    Peak at ~10am (hour 10), trough at ~3am (hour 3).
    Based on the Borbély two-process model."""
    # Circadian component (Process C)
    phase = (hour - 10.0) / 24.0 * 2 * math.pi
    circadian = 0.5 + 0.5 * math.cos(phase)

    # Homeostatic sleep pressure component (Process S) — increases through the day
    wake_hours = max(0, hour - 7)  # assuming 7am wake
    sleep_pressure = min(1.0, wake_hours / 16.0) * 0.3

    return max(0.0, min(1.0, circadian - sleep_pressure))


def focus_scores(
    chronotype: str = "neutral",
    wake_hour: float = 7.0,
) -> list[dict[str, Any]]:
    """
    Generate per-slot focus scores for the full day.
    Returns list of {slot_index, hour, time_label, focus_score, recommendation}.
    """
    profile = CHRONOTYPES.get(chronotype, CHRONOTYPES["neutral"])
    peak1 = profile["peak_1"]
    dip = profile["dip"]
    peak2 = profile["peak_2"]
    wind_down = profile["wind_down"]

    total_minutes = (_cfg.DAY_END_HOUR - _cfg.DAY_START_HOUR) * 60
    n_slots = total_minutes // _cfg.SLOT_MINUTES
    scores = []

    for i in range(n_slots):
        minutes = _cfg.DAY_START_HOUR * 60 + i * _cfg.SLOT_MINUTES
        hour = minutes / 60.0
        h = minutes // 60
        m = minutes % 60
        label = f"{h:02d}:{m:02d}"

        # Base circadian alertness
        base = _cosine_alertness(hour)

        # Profile-specific modifiers
        if peak1[0] <= hour < peak1[1]:
            score = min(1.0, base + 0.25)  # Boost during peak 1
        elif dip[0] <= hour < dip[1]:
            score = max(0.15, base - 0.20)  # Post-lunch dip
        elif peak2[0] <= hour < peak2[1]:
            score = min(1.0, base + 0.15)  # Boost during peak 2
        elif hour >= wind_down:
            # Gradual decline after wind-down (not a cliff) — minimum 0.15 so bars stay visible
            decline = (hour - wind_down) * 0.08
            score = max(0.15, base - decline)
        else:
            score = max(0.2, base)  # floor of 0.2 for all daytime hours

        score = max(0.0, min(1.0, score))

        # Recommendation based on score
        if score >= 0.75:
            rec = "deep_work"
        elif score >= 0.50:
            rec = "moderate_work"
        elif score >= 0.30:
            rec = "light_work"
        else:
            rec = "rest_or_break"

        scores.append({
            "slot_index": i,
            "hour": round(hour, 2),
            "time_label": label,
            "focus_score": round(score, 3),
            "recommendation": rec,
        })

    return scores


def get_peak_slots(chronotype: str = "neutral") -> list[int]:
    """Return slot indices where focus_score >= 0.70 (best for study)."""
    return [
        s["slot_index"]
        for s in focus_scores(chronotype)
        if s["focus_score"] >= 0.70
    ]


def detect_chronotype(history_start_hours: list[float]) -> str:
    """Given user's historical task start hours, guess their chronotype."""
    if not history_start_hours:
        return "neutral"
    avg = sum(history_start_hours) / len(history_start_hours)
    if avg < 9.5:
        return "morning"
    elif avg > 12.0:
        return "evening"
    return "neutral"
