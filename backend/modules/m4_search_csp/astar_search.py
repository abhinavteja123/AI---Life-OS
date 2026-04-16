"""
M4 · A* over task ordering (Unit 2: state-space search with heuristic).
Logs g, h, f and expansions for academic traceability.
"""
from __future__ import annotations

import heapq
import logging
from typing import Any

import networkx as nx

from backend.config import ASTAR_LOG_MAX_ENTRIES
from backend.modules.m4_search_csp.heuristics import remaining_load

logger = logging.getLogger(__name__)


class AStarTaskSearch:
    """Order tasks by minimizing f = g + h; state = remaining + scheduled order."""

    def __init__(self, tasks: list[dict[str, Any]], user_state: dict[str, Any]):
        self.tasks = tasks
        self.user_state = user_state
        self.graph = nx.DiGraph()
        self.search_log: list[dict[str, Any]] = []

    def heuristic(self, remaining_tasks: list[dict], current_energy: float) -> float:
        """
        Unit 2: A* heuristic — h(n) = sum of (urgency × priority) for remaining tasks
        plus energy penalty (spec: admissible-style optimistic bound for demo).
        """
        return remaining_load(remaining_tasks, current_energy)

    def cost(self, task: dict, current_energy: float) -> float:
        """
        Unit 2: g(n) step cost — duration scaled by inverse priority and fatigue.
        """
        priority = max(float(task.get("priority", 5)), 0.1)
        duration = float(task.get("duration", 60))
        return (duration / priority) * (1.0 + (1.0 - current_energy))

    def search(self) -> list[dict[str, Any]]:
        if not self.tasks:
            return []

        task_by_name = {t["name"]: dict(t) for t in self.tasks}
        names = tuple(t["name"] for t in self.tasks)
        energy0 = float(self.user_state.get("energy_level", 0.6))

        initial_state = (names, (), 8 * 60, energy0)
        open_set: list[tuple[float, int, tuple]] = [(0.0, 0, initial_state)]
        heapq.heapify(open_set)
        g_scores: dict[tuple, float] = {initial_state: 0.0}
        counter = 0
        goal_state: tuple | None = None

        while open_set:
            _, _, current = heapq.heappop(open_set)
            remaining, scheduled, time_mins, energy = current
            h_cur = self.heuristic(
                [task_by_name[n] for n in remaining if n in task_by_name], energy
            )
            g_cur = g_scores.get(current, 0.0)
            if len(self.search_log) < ASTAR_LOG_MAX_ENTRIES:
                self.search_log.append(
                    {
                        "state": {
                            "remaining": remaining,
                            "scheduled_len": len(scheduled),
                            "time_mins": time_mins,
                            "energy": energy,
                        },
                        "g": g_cur,
                        "h": h_cur,
                        "f": g_cur + h_cur,
                    }
                )

            if not remaining:
                goal_state = current
                break

            for task_name in remaining:
                task = task_by_name.get(task_name)
                if not task:
                    continue
                new_remaining = tuple(n for n in remaining if n != task_name)
                new_scheduled = scheduled + (task_name,)
                dur = int(task.get("duration", 60))
                new_time = time_mins + dur + 15
                new_energy = max(0.0, energy - 0.05 * (dur / 60.0))
                new_state = (new_remaining, new_scheduled, new_time, new_energy)
                tentative_g = g_cur + self.cost(task, energy)

                if new_state not in g_scores or tentative_g < g_scores[new_state]:
                    g_scores[new_state] = tentative_g
                    h = self.heuristic(
                        [task_by_name[n] for n in new_remaining if n in task_by_name],
                        new_energy,
                    )
                    f = tentative_g + h
                    counter += 1
                    heapq.heappush(open_set, (f, counter, new_state))
                    if len(self.search_log) < ASTAR_LOG_MAX_ENTRIES:
                        self.search_log.append(
                            {
                                "expand_chosen": task_name,
                                "g": tentative_g,
                                "h": h,
                                "f": f,
                            }
                        )
                    if len(self.graph):
                        pass
                    if scheduled:
                        self.graph.add_edge(scheduled[-1], task_name)
                    else:
                        self.graph.add_node(task_name)

        if goal_state is not None:
            ordered_names = goal_state[1]
            return [task_by_name[n] for n in ordered_names if n in task_by_name]

        return sorted(self.tasks, key=lambda t: (-t.get("priority", 5), t["name"]))
