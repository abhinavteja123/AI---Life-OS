"""Integration pipeline tests — full /api/schedule roundtrip."""
import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "nlp" in body["modules"]
    assert "decision" in body["modules"]


@pytest.mark.slow
def test_schedule_endpoint_returns_all_fields():
    """Full integration: POST natural language → all 6 modules fire → structured response."""
    r = client.post(
        "/api/schedule",
        json={"text": "I am tired and have an exam tomorrow and gym planned", "user_id": "test_user"},
    )
    assert r.status_code == 200
    body = r.json()
    # All spec-required top-level keys
    assert "schedule" in body
    assert "detailed_plan" in body
    assert "decisions" in body
    assert "nlp_analysis" in body
    assert "explanation" in body
    assert "session_id" in body
    assert "module_trace" in body
    assert "astar_log" in body
    assert "dag_edges" in body

    # schedule should be a list of slot dicts
    assert isinstance(body["schedule"], list)
    assert len(body["schedule"]) >= 1

    # NLP analysis should have correct fields
    nlp = body["nlp_analysis"]
    assert nlp["intent"] in ("study", "rest", "exercise", "work", "social", "mixed")
    assert nlp["sentiment"] in ("tired", "stressed", "motivated", "neutral", "overwhelmed")
    assert 0 <= nlp["energy_level"] <= 1.0

    # Decisions should have action + reason
    for d in body["decisions"]:
        assert "action" in d
        assert "reason" in d

    # Module trace should have all 6 modules
    trace = body["module_trace"]
    assert "M1_nlp" in trace
    assert "M2_rules" in trace
    assert "M3_memory" in trace
    assert "M4_astar" in trace
    assert "M4_csp" in trace
    assert "M5_planner" in trace
    assert "M6_learning" in trace


@pytest.mark.slow
def test_history_endpoint():
    """After creating a schedule, history should return it."""
    uid = "history_test_user"
    client.post("/api/schedule", json={"text": "Study for exam", "user_id": uid})
    r = client.get(f"/api/history/{uid}")
    assert r.status_code == 200
    body = r.json()
    assert "schedules" in body
    assert len(body["schedules"]) >= 1


@pytest.mark.slow
def test_explain_endpoint():
    """After creating a schedule, explain should return decisions."""
    r = client.post(
        "/api/schedule",
        json={"text": "I need to study", "user_id": "explain_test"},
    )
    sid = r.json()["session_id"]
    r2 = client.get(f"/api/explain/{sid}")
    assert r2.status_code == 200
    body = r2.json()
    assert body["session_id"] == sid


@pytest.mark.slow
def test_feedback_endpoint():
    """Submit feedback for a scheduled task."""
    r = client.post(
        "/api/schedule",
        json={"text": "gym and study", "user_id": "feedback_test"},
    )
    sid = r.json()["session_id"]
    r2 = client.post(
        "/api/feedback",
        json={"session_id": sid, "task_name": "gym", "outcome": "completed"},
    )
    assert r2.status_code == 200
    assert r2.json()["status"] == "ok"
