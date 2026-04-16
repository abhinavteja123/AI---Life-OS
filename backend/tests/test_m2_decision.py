"""M2 Experta rules — smoke tests."""
from backend.modules.m2_decision.rule_engine import run_rules


def test_tired_tomorrow_raises_priority():
    nlp = {
        "intent": "study",
        "sentiment": "tired",
        "energy_level": 0.25,
        "raw_text": "exam tomorrow",
    }
    tasks = [
        {
            "name": "revision",
            "deadline": "tomorrow",
            "duration": 90,
            "priority": 7,
            "urgency": 3,
            "optional": False,
            "type": "study",
        }
    ]
    decisions = run_rules(nlp, tasks, [])
    actions = [d.get("action") for d in decisions]
    assert "raise_priority" in actions or "reduce_total_hours" in actions


def test_stressed_many_tasks_limits():
    nlp = {"sentiment": "stressed", "energy_level": 0.4}
    tasks = [
        {
            "name": f"t{i}",
            "deadline": "none",
            "duration": 60,
            "priority": 5,
            "urgency": 1,
            "optional": False,
            "type": "general",
        }
        for i in range(6)
    ]
    decisions = run_rules(nlp, tasks, [])
    actions = [d.get("action") for d in decisions]
    assert "limit_task_count" in actions
