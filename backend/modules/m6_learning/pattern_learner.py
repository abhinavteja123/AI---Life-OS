"""
M6 · RandomForest on behavior_history (Unit 5: supervised learning).

Pre-seeded with synthetic training data so the model activates immediately
for demos. As real user behavior accumulates, synthetic data is diluted
and eventually replaced entirely by real observations.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder

from backend.config import PROJECT_ROOT


# ── Synthetic pre-seeding data ───────────────────────────────────────────────
# Representative student behavior patterns so the RandomForest activates
# from session 1 (instead of requiring 10+ sessions). These are replaced
# by real data as it accumulates.
_SYNTHETIC_ROWS = [
    # (mood, energy, task_name, scheduled_duration, outcome)
    ("tired", 0.20, "exam prep", 90, "completed"),
    ("tired", 0.15, "gym", 60, "skipped"),
    ("tired", 0.25, "assignment", 60, "completed"),
    ("tired", 0.10, "project", 120, "partial"),
    ("stressed", 0.30, "exam prep", 90, "completed"),
    ("stressed", 0.35, "assignment 1", 60, "completed"),
    ("stressed", 0.25, "gym", 60, "skipped"),
    ("stressed", 0.40, "lab record", 90, "partial"),
    ("stressed", 0.20, "DIP assignment", 60, "skipped"),
    ("neutral", 0.60, "exam prep", 90, "completed"),
    ("neutral", 0.55, "gym", 60, "completed"),
    ("neutral", 0.50, "assignment", 60, "completed"),
    ("neutral", 0.65, "project", 120, "completed"),
    ("neutral", 0.50, "coding", 90, "completed"),
    ("motivated", 0.85, "exam prep", 90, "completed"),
    ("motivated", 0.90, "gym", 60, "completed"),
    ("motivated", 0.80, "assignment 1", 60, "completed"),
    ("motivated", 0.85, "assignment 2", 60, "completed"),
    ("motivated", 0.75, "assignment 3", 60, "completed"),
    ("motivated", 0.90, "project", 120, "completed"),
    ("tired", 0.15, "coding", 90, "skipped"),
    ("tired", 0.20, "lab record", 90, "partial"),
    ("stressed", 0.30, "project", 120, "partial"),
    ("neutral", 0.55, "DIP assignment", 60, "completed"),
    ("motivated", 0.85, "gym", 60, "completed"),
    ("neutral", 0.60, "reading", 60, "completed"),
    ("tired", 0.10, "assignment 1", 60, "skipped"),
    ("stressed", 0.35, "exam prep", 120, "completed"),
    ("neutral", 0.50, "report", 60, "completed"),
    ("motivated", 0.80, "presentation", 90, "completed"),
]


def _synthetic_df() -> pd.DataFrame:
    """Build a DataFrame of synthetic behavior observations."""
    rows = []
    for mood, energy, task, dur, outcome in _SYNTHETIC_ROWS:
        rows.append({
            "mood_at_time": mood,
            "energy_at_time": energy,
            "task_name": task,
            "scheduled_duration": dur,
            "outcome": outcome,
        })
    return pd.DataFrame(rows)


class PatternLearner:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or str(PROJECT_ROOT / "ailifeos.db")
        self.model = RandomForestClassifier(n_estimators=50, random_state=42)
        self.trained = False
        self._mood_le: LabelEncoder | None = None
        self._task_le: LabelEncoder | None = None

    def load_data(self, user_id: str) -> pd.DataFrame:
        import sqlite3

        conn = sqlite3.connect(self.db_path)
        try:
            df = pd.read_sql(
                "SELECT * FROM behavior_history WHERE user_id = ?",
                conn,
                params=[user_id],
            )
        finally:
            conn.close()
        return df

    def train(self, user_id: str) -> bool:
        df = self.load_data(user_id)
        real_count = len(df)

        # Pre-seed with synthetic data if not enough real data
        if real_count < 10:
            synth_df = _synthetic_df()
            if real_count > 0:
                # Mix real + synthetic; real data rows are duplicated to
                # dilute synthetic patterns as real data grows
                repeat = max(1, real_count // 2)
                real_augmented = pd.concat([df] * repeat, ignore_index=True)
                df = pd.concat([real_augmented, synth_df], ignore_index=True)
            else:
                df = synth_df

        self._mood_le = LabelEncoder()
        self._task_le = LabelEncoder()
        df = df.copy()
        df["mood_encoded"] = self._mood_le.fit_transform(df["mood_at_time"].astype(str))
        df["task_encoded"] = self._task_le.fit_transform(df["task_name"].astype(str))
        X = df[["mood_encoded", "energy_at_time", "task_encoded", "scheduled_duration"]].fillna(0)
        y = df["outcome"].astype(str)
        self.model.fit(X, y)
        self.trained = True
        return True

    def _encode_mood(self, mood: str) -> int:
        if self._mood_le is None:
            return 0
        if mood in self._mood_le.classes_:
            return int(self._mood_le.transform([mood])[0])
        return 0

    def _encode_task(self, name: str) -> int:
        if self._task_le is None:
            return 0
        if name in self._task_le.classes_:
            return int(self._task_le.transform([name])[0])
        return 0

    def predict_completion(self, task: dict, user_state: dict[str, Any]) -> dict[str, Any]:
        if not self.trained:
            return {"prediction": "unknown", "confidence": 0.0}
        features = np.array(
            [
                [
                    self._encode_mood(str(user_state.get("sentiment", "neutral"))),
                    float(user_state.get("energy_level", 0.5)),
                    self._encode_task(str(task.get("name", ""))),
                    int(task.get("duration", 60)),
                ]
            ]
        )
        prediction = self.model.predict(features)[0]
        confidence = float(np.max(self.model.predict_proba(features)[0]))
        return {"prediction": str(prediction), "confidence": confidence}

    def adjust_schedule_weights(
        self, tasks: list[dict[str, Any]], user_state: dict[str, Any]
    ) -> list[dict[str, Any]]:
        adjusted = []
        for task in tasks:
            t = dict(task)
            pred = self.predict_completion(t, user_state)
            t["completion_probability"] = pred.get("confidence", 0.5)
            if pred.get("prediction") == "skipped":
                t["schedule_note"] = (
                    "Historically skipped in this mood — consider reducing duration"
                )
            adjusted.append(t)
        return adjusted