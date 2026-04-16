"""
M4 · Heuristic helpers (Unit 2: informed search — priority × urgency).
"""


def priority_score(task: dict) -> float:
    """Scalar priority used by A* ordering."""
    return float(task.get("urgency", 1)) * float(task.get("priority", 5))


def remaining_load(remaining_tasks: list[dict], current_energy: float) -> float:
    """
    Unit 2: h(n) component — weighted remaining work plus energy penalty.
    """
    total = sum(priority_score(t) for t in remaining_tasks)
    energy_penalty = (1.0 - current_energy) * len(remaining_tasks) * 0.5
    return total + energy_penalty
