"""M6 Learning — PatternLearner + RL agent tests (Unit 5)."""
import numpy as np

from backend.modules.m6_learning.rl_agent import ScheduleRLAgent
from backend.modules.m6_learning.pattern_learner import PatternLearner


# ── RL Agent Tests ─────────────────────────────────────────────────────

def test_rl_discretize_state():
    agent = ScheduleRLAgent()
    state = agent.discretize_state({"sentiment": "tired", "energy_level": 0.2}, 4)
    assert isinstance(state, tuple)
    assert len(state) == 3
    assert state[0] == 0  # tired → 0


def test_rl_choose_action_returns_valid():
    agent = ScheduleRLAgent()
    state = (0, 1, 2)
    action = agent.choose_action(state)
    assert action in agent.actions


def test_rl_update_modifies_qtable():
    agent = ScheduleRLAgent()
    state = (2, 2, 1)
    action = "schedule_as_is"
    agent.update(state, action, reward=1.0, next_state=(2, 2, 0))
    assert state in agent.q_table
    assert agent.q_table[state][0] > 0  # schedule_as_is is index 0, reward > 0


def test_rl_epsilon_exploration():
    """With epsilon=1.0 the agent should always explore randomly."""
    agent = ScheduleRLAgent()
    agent.epsilon = 1.0
    # Pre-fill Q-table so greedy would always pick index 0
    state = (1, 1, 1)
    agent.q_table[state] = np.array([100.0, 0.0, 0.0, 0.0])
    actions = set()
    for _ in range(200):
        actions.add(agent.choose_action(state))
    # With full exploration, we should see multiple actions
    assert len(actions) > 1


# ── PatternLearner Tests ──────────────────────────────────────────────

def test_pattern_learner_untrained_prediction():
    """Before training, predict should return unknown."""
    pl = PatternLearner(db_path=":memory:")
    pl.trained = False
    pred = pl.predict_completion(
        {"name": "study", "duration": 60},
        {"sentiment": "neutral", "energy_level": 0.5},
    )
    assert pred["prediction"] == "unknown"
    assert pred["confidence"] == 0.0


def test_pattern_learner_adjust_weights_untrained():
    """When untrained, adjust_schedule_weights should still return tasks."""
    pl = PatternLearner(db_path=":memory:")
    pl.trained = False
    tasks = [
        {"name": "study", "duration": 60, "priority": 5},
        {"name": "gym", "duration": 30, "priority": 3},
    ]
    adjusted = pl.adjust_schedule_weights(tasks, {"sentiment": "neutral", "energy_level": 0.6})
    assert len(adjusted) == 2
    # Should have default completion_probability
    for t in adjusted:
        assert "completion_probability" in t


def test_pattern_learner_train_insufficient_data():
    """Training with < 10 real rows should still work via synthetic pre-seeding."""
    import tempfile, os, sqlite3
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        conn = sqlite3.connect(path)
        conn.execute("""
            CREATE TABLE behavior_history (
                id INTEGER PRIMARY KEY, user_id TEXT, task_name TEXT,
                mood_at_time TEXT, energy_at_time REAL,
                scheduled_duration INTEGER, actual_duration INTEGER, outcome TEXT
            )
        """)
        conn.execute(
            "INSERT INTO behavior_history (user_id, task_name, mood_at_time, energy_at_time, scheduled_duration, outcome) "
            "VALUES ('u1', 'study', 'tired', 0.3, 60, 'completed')"
        )
        conn.commit()
        conn.close()
        pl = PatternLearner(db_path=path)
        result = pl.train("u1")
        # With synthetic pre-seeding, training always succeeds
        assert result is True
        assert pl.trained is True
        # Verify predictions work after training
        pred = pl.predict_completion(
            {"name": "study", "duration": 60},
            {"sentiment": "tired", "energy_level": 0.3},
        )
        assert pred["prediction"] in ("completed", "skipped", "partial")
        assert pred["confidence"] > 0.0
    finally:
        os.unlink(path)
