"""
M6 · Tabular Q-learning with persistent Q-table (Unit 5: reinforcement learning).

Q-table is stored in SQLite so it persists across server restarts,
enabling true long-term learning from accumulated user feedback.
State space: (mood_bucket, energy_bucket, task_count_bucket)
Action space: schedule_as_is | reduce_workload | add_mandatory_break | reorder_by_priority
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np

from backend.config import PROJECT_ROOT


class ScheduleRLAgent:
    """Q-table over discretized (mood, energy, task load) × actions, persisted to SQLite."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or str(PROJECT_ROOT / "ailifeos.db")
        self.alpha = 0.1
        self.gamma = 0.9
        self.epsilon = 0.1
        self.actions = [
            "schedule_as_is",
            "reduce_workload",
            "add_mandatory_break",
            "reorder_by_priority",
        ]
        self.q_table: dict[tuple, np.ndarray] = {}
        self._load_q_table()

    # ── Persistence ──────────────────────────────────────────────────────────

    def _load_q_table(self) -> None:
        """Load Q-table from SQLite on startup."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.execute(
                "SELECT state_key, q_values FROM rl_q_table"
            )
            for state_key, q_json in cursor:
                state = tuple(json.loads(state_key))
                values = np.array(json.loads(q_json), dtype=float)
                self.q_table[state] = values
            conn.close()
        except (sqlite3.OperationalError, sqlite3.OperationalError):
            # Table doesn't exist yet — will be created on first save
            pass

    def _save_q_table(self) -> None:
        """Persist Q-table to SQLite."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS rl_q_table (
                    state_key TEXT PRIMARY KEY,
                    q_values TEXT NOT NULL
                )
            """)
            # Upsert all entries
            for state, values in self.q_table.items():
                state_key = json.dumps(list(state))
                q_json = json.dumps(values.tolist())
                conn.execute(
                    "INSERT OR REPLACE INTO rl_q_table (state_key, q_values) VALUES (?, ?)",
                    (state_key, q_json),
                )
            conn.commit()
            conn.close()
        except sqlite3.OperationalError:
            pass

    # ── RL Logic ─────────────────────────────────────────────────────────────

    def discretize_state(self, user_state: dict, task_count: int) -> tuple:
        mood_map = {"tired": 0, "stressed": 1, "neutral": 2, "motivated": 3}
        energy_bucket = min(int(float(user_state.get("energy_level", 0.5)) * 3), 3)
        mood_val = mood_map.get(str(user_state.get("sentiment", "neutral")), 2)
        task_bucket = min(task_count // 2, 4)
        return (mood_val, energy_bucket, task_bucket)

    def choose_action(self, state: tuple) -> str:
        if np.random.random() < self.epsilon:
            return str(np.random.choice(self.actions))
        if state not in self.q_table:
            return "schedule_as_is"
        return self.actions[int(np.argmax(self.q_table[state]))]

    def update(self, state: tuple, action: str, reward: float, next_state: tuple) -> None:
        if state not in self.q_table:
            self.q_table[state] = np.zeros(len(self.actions))
        action_idx = self.actions.index(action)
        next_max = float(np.max(self.q_table.get(next_state, np.zeros(len(self.actions)))))
        q = self.q_table[state][action_idx]
        self.q_table[state][action_idx] += self.alpha * (
            reward + self.gamma * next_max - q
        )
        # Persist after each update
        self._save_q_table()