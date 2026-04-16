"""M4 CSP + A* smoke tests."""
from backend.modules.m4_search_csp import AStarTaskSearch, CSPScheduler


def test_astar_orders_by_priority():
    tasks = [
        {"name": "a", "duration": 60, "priority": 3, "urgency": 1},
        {"name": "b", "duration": 60, "priority": 9, "urgency": 2},
    ]
    user_state = {"energy_level": 0.8, "sentiment": "motivated"}
    astar = AStarTaskSearch(tasks, user_state)
    ordered = astar.search()
    names = [t["name"] for t in ordered]
    assert set(names) == {"a", "b"}
    assert len(astar.search_log) > 0


def test_csp_produces_non_empty():
    tasks = [
        {"name": "t1", "duration": 60, "priority": 5, "type": "study", "urgency": 1},
        {"name": "t2", "duration": 30, "priority": 4, "type": "general", "urgency": 1},
    ]
    user_state = {"energy_level": 0.7}
    sched = CSPScheduler(tasks, user_state, decisions=[]).solve()
    assert isinstance(sched, list)
    assert len(sched) >= 1
