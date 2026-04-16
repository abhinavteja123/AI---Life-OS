"""
M6 · Burnout Risk Detector (Unit 5: ML pattern recognition).

Hybrid approach: Logistic Regression classifier trained on behavior_history
when sufficient data exists (10+ sessions), falling back to heuristic
weighted scoring based on Maslach Burnout Inventory dimensions.

Features:
  1. avg_daily_study_hours (last 7 sessions)
  2. task_completion_rate (from feedback)
  3. energy_trend (declining energy over recent sessions)
  4. mood_trend (tired/stressed frequency)
  5. consecutive_heavy_days (≥3h study without rest day)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class BurnoutAssessment:
    risk_level: str          # "low", "moderate", "high"
    risk_score: float        # 0.0 – 1.0
    factors: list[str]       # which signals contributed
    recommendation: str      # what to do
    method: str              # "ml_classifier" or "heuristic_rules"


# ── Heuristic weights (fallback when insufficient data) ────────────────────────
_WEIGHTS = {
    "high_study_hours":     0.25,
    "low_completion_rate":  0.20,
    "declining_energy":     0.25,
    "negative_mood":        0.15,
    "no_rest_days":         0.15,
}


# ── ML classifier (trained on behavior_history) ──────────────────────────────
_BURNOUT_MODEL = None
_MODEL_TRAINED = False


def _get_model():
    """Lazy-load and train the burnout classifier."""
    global _BURNOUT_MODEL, _MODEL_TRAINED
    if _MODEL_TRAINED:
        return _BURNOUT_MODEL, _MODEL_TRAINED

    try:
        from sklearn.linear_model import LogisticRegression
        from backend.config import PROJECT_ROOT
        import sqlite3
        import pandas as pd

        db_path = str(PROJECT_ROOT / "ailifeos.db")
        conn = sqlite3.connect(db_path)
        try:
            df = pd.read_sql("SELECT * FROM behavior_history", conn)
        finally:
            conn.close()

        if len(df) < 10:
            _MODEL_TRAINED = False
            return None, False

        # Build features per session
        # Group by approximate session (using date from created_at)
        df["created_at"] = pd.to_datetime(df.get("created_at", pd.Timestamp.now()))
        df["session_date"] = df["created_at"].dt.date.astype(str)

        # Create session-level features
        session_features = []
        session_labels = []

        for date, group in df.groupby("session_date"):
            study_mins = sum(group["scheduled_duration"].fillna(0))
            energy_avg = group["energy_at_time"].mean() if "energy_at_time" in group else 0.5
            # Label: high burnout risk if low energy + many study hours
            is_burnout = int(energy_avg < 0.35 and study_mins > 300)
            session_features.append([
                study_mins / 60.0,                # avg_study_hours
                energy_avg,                       # avg_energy
                len(group),                        # task_count
                study_mins / max(len(group), 1),   # avg_duration_per_task
            ])
            session_labels.append(is_burnout)

        X = np.array(session_features)
        y = np.array(session_labels)

        # Only train if we have both classes
        if len(set(y)) < 2:
            # Create synthetic minority class if needed
            if sum(y) == 0 and len(y) >= 5:
                # Add synthetic burnout examples
                syn_X = np.array([
                    [7.0, 0.15, 8, 60],
                    [6.5, 0.20, 7, 55],
                    [8.0, 0.10, 9, 50],
                ])
                syn_y = np.array([1, 1, 1])
                X = np.vstack([X, syn_X])
                y = np.concatenate([y, syn_y])
            else:
                _MODEL_TRAINED = False
                return None, False

        _BURNOUT_MODEL = LogisticRegression(
            max_iter=500, random_state=42, class_weight="balanced"
        )
        _BURNOUT_MODEL.fit(X, y)
        _MODEL_TRAINED = True
        return _BURNOUT_MODEL, True

    except Exception:
        _MODEL_TRAINED = False
        return None, False


def _extract_features(recent_sessions: list[dict[str, Any]]) -> np.ndarray:
    """Extract the feature vector used by the ML model."""
    n = max(len(recent_sessions), 1)
    avg_study_hours = sum(s.get("total_study_minutes", 0) for s in recent_sessions) / n / 60.0
    avg_energy = sum(s.get("energy_level", 0.6) for s in recent_sessions) / n
    avg_tasks = sum(s.get("tasks_planned", 1) for s in recent_sessions) / n
    avg_dur = sum(s.get("total_study_minutes", 0) for s in recent_sessions) / max(avg_tasks, 1)
    return np.array([[avg_study_hours, avg_energy, avg_tasks, avg_dur]])


# ── Heuristic scoring (fallback) ──────────────────────────────────────────────

def _heuristic_score(recent_sessions: list[dict[str, Any]], current_nlp: dict[str, Any] | None) -> tuple[float, list[str]]:
    """Original weighted heuristic scoring."""
    n = len(recent_sessions)
    score = 0.0
    factors: list[str] = []

    # 1. Average daily study hours
    avg_study_mins = sum(s.get("total_study_minutes", 0) for s in recent_sessions) / n
    avg_study_hours = avg_study_mins / 60.0
    if avg_study_hours > 6.0:
        score += _WEIGHTS["high_study_hours"] * 1.0
        factors.append(f"High study load: {avg_study_hours:.1f}h/day average")
    elif avg_study_hours > 4.5:
        score += _WEIGHTS["high_study_hours"] * 0.5
        factors.append(f"Elevated study load: {avg_study_hours:.1f}h/day average")

    # 2. Task completion rate
    total_planned = sum(s.get("tasks_planned", 1) for s in recent_sessions)
    total_completed = sum(s.get("tasks_completed", 0) for s in recent_sessions)
    completion_rate = total_completed / max(total_planned, 1)
    if completion_rate < 0.50:
        score += _WEIGHTS["low_completion_rate"] * 1.0
        factors.append(f"Low task completion: {completion_rate:.0%}")
    elif completion_rate < 0.70:
        score += _WEIGHTS["low_completion_rate"] * 0.5
        factors.append(f"Below-target completion: {completion_rate:.0%}")

    # 3. Energy trend
    energies = [s.get("energy_level", 0.6) for s in recent_sessions]
    if len(energies) >= 3:
        first_half = sum(energies[: len(energies) // 2]) / max(len(energies) // 2, 1)
        second_half = sum(energies[len(energies) // 2 :]) / max(len(energies) - len(energies) // 2, 1)
        if second_half < first_half - 0.1:
            score += _WEIGHTS["declining_energy"] * 1.0
            factors.append(f"Energy declining: {first_half:.2f} → {second_half:.2f}")
        elif second_half < first_half - 0.05:
            score += _WEIGHTS["declining_energy"] * 0.4

    # 4. Mood trend
    negative_moods = sum(
        1 for s in recent_sessions
        if s.get("sentiment") in ("tired", "stressed", "sad", "overwhelmed")
    )
    neg_ratio = negative_moods / n
    if neg_ratio > 0.6:
        score += _WEIGHTS["negative_mood"] * 1.0
        factors.append(f"Frequent negative mood: {neg_ratio:.0%} of sessions")
    elif neg_ratio > 0.4:
        score += _WEIGHTS["negative_mood"] * 0.5

    # 5. Consecutive heavy days
    heavy_streak = 0
    max_streak = 0
    for s in recent_sessions:
        if s.get("total_study_minutes", 0) > 180:
            heavy_streak += 1
            max_streak = max(max_streak, heavy_streak)
        else:
            heavy_streak = 0
    if max_streak >= 5:
        score += _WEIGHTS["no_rest_days"] * 1.0
        factors.append(f"No rest day in {max_streak} consecutive sessions")
    elif max_streak >= 3:
        score += _WEIGHTS["no_rest_days"] * 0.4

    # 6. Current session bump
    if current_nlp:
        current_energy = float(current_nlp.get("energy_level", 0.6))
        current_mood = current_nlp.get("sentiment", "neutral")
        if current_energy < 0.3 and current_mood in ("tired", "stressed"):
            score += 0.1
            factors.append("Currently showing fatigue signals")

    return min(1.0, score), factors


def assess_burnout(
    recent_sessions: list[dict[str, Any]],
    current_nlp: dict[str, Any] | None = None,
) -> BurnoutAssessment:
    """
    Evaluate burnout risk from recent session data.

    Uses LogisticRegression when 10+ sessions available (genuine ML),
    falls back to weighted heuristic scoring otherwise.

    Each session should have:
      - total_study_minutes: int
      - tasks_planned: int
      - tasks_completed: int
      - energy_level: float
      - sentiment: str
    """
    if not recent_sessions:
        return BurnoutAssessment(
            risk_level="low",
            risk_score=0.0,
            factors=[],
            recommendation="Not enough data yet. Keep using AI Life OS and I'll track your wellness.",
            method="heuristic_rules",
        )

    # Try ML classifier first
    model, trained = _get_model()
    if trained and model is not None:
        features = _extract_features(recent_sessions)
        try:
            prob = float(model.predict_proba(features)[0][1])  # P(burnout=1)
            # Also run heuristic for factor explanations
            heuristic_score, factors = _heuristic_score(recent_sessions, current_nlp)
            # Blend: 60% ML, 40% heuristic (best of both worlds)
            blended = 0.6 * prob + 0.4 * heuristic_score
            score = min(1.0, blended)
            if not factors:
                factors.append(f"ML burnout probability: {prob:.0%}")
        except Exception:
            score, factors = _heuristic_score(recent_sessions, current_nlp)
            return _classify(score, factors, "heuristic_rules")

        return _classify(score, factors, "ml_classifier")

    # Fallback: heuristic rules
    score, factors = _heuristic_score(recent_sessions, current_nlp)
    return _classify(score, factors, "heuristic_rules")


def _classify(score: float, factors: list[str], method: str) -> BurnoutAssessment:
    """Map risk score to level + recommendation."""
    if score >= 0.60:
        risk_level = "high"
        recommendation = (
            "High burnout risk detected. I strongly recommend:\n"
            "• Take a full rest day (no study)\n"
            "• Reduce tomorrow's workload by 50%\n"
            "• Prioritize sleep (8+ hours)\n"
            "• Light exercise or a walk can help recovery"
        )
    elif score >= 0.35:
        risk_level = "moderate"
        recommendation = (
            "Moderate burnout risk. Consider:\n"
            "• Add extra breaks between tasks\n"
            "• Limit study to 4 hours today\n"
            "• Include a fun/relaxing activity"
        )
    else:
        risk_level = "low"
        recommendation = "You're doing well! Keep up the balanced schedule."

    return BurnoutAssessment(
        risk_level=risk_level,
        risk_score=round(score, 3),
        factors=factors,
        recommendation=recommendation,
        method=method,
    )