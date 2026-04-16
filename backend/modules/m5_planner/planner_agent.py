"""
M5 · STRIPS-style planner + DAG (Unit 4: planning, NetworkX execution graph).
"""
from __future__ import annotations

from typing import Any

import networkx as nx

from backend.modules.m5_planner.goal_decomposer import map_task_name_to_goal

TASK_LIBRARY: dict[str, dict[str, Any]] = {
    "exam_revision": {
        "preconditions": ["materials_available", "focus_possible"],
        "effects": ["exam_prepared", "energy_reduced"],
        "subtasks": ["gather_notes", "read_chapter", "practice_mcq", "review_mistakes"],
        "duration_per_subtask": 30,
    },
    "lab_record": {
        "preconditions": ["materials_available", "time_available"],
        "effects": ["lab_record_submitted", "energy_reduced"],
        "subtasks": ["collect_observations", "write_procedure", "draw_diagrams", "write_results", "conclusion"],
        "duration_per_subtask": 18,
    },
    "project": {
        "preconditions": ["materials_available", "focus_possible"],
        "effects": ["project_progress", "energy_reduced"],
        "subtasks": ["review_requirements", "design_architecture", "implement_feature", "test", "document"],
        "duration_per_subtask": 20,
    },
    "dip_assignment": {
        "preconditions": ["materials_available"],
        "effects": ["assignment_submitted"],
        "subtasks": ["understand_problem", "research_technique", "implement_algorithm", "run_experiments", "write_report"],
        "duration_per_subtask": 15,
    },
    "coding": {
        "preconditions": ["focus_possible", "time_available"],
        "effects": ["code_completed"],
        "subtasks": ["read_requirements", "write_pseudocode", "implement", "debug", "test_cases"],
        "duration_per_subtask": 15,
    },
    "assignment": {
        "preconditions": ["materials_available"],
        "effects": ["assignment_progress"],
        "subtasks": ["outline", "draft", "polish"],
        "duration_per_subtask": 30,
    },
    "presentation": {
        "preconditions": ["materials_available"],
        "effects": ["presentation_ready"],
        "subtasks": ["create_outline", "design_slides", "add_content", "practice_delivery", "review"],
        "duration_per_subtask": 15,
    },
    "notes": {
        "preconditions": ["focus_possible"],
        "effects": ["notes_complete"],
        "subtasks": ["skim_content", "identify_key_points", "write_summary", "review"],
        "duration_per_subtask": 15,
    },
    "gym": {
        "preconditions": ["energy_sufficient", "time_available"],
        "effects": ["fitness_maintained", "energy_increased_later"],
        "subtasks": ["warmup", "main_workout", "cooldown"],
        "duration_per_subtask": 20,
    },
    "break": {
        "preconditions": [],
        "effects": ["energy_restored", "focus_possible"],
        "subtasks": ["rest"],
        "duration_per_subtask": 20,
    },
    "reading": {
        "preconditions": ["focus_possible"],
        "effects": ["reading_done"],
        "subtasks": ["skim", "deep_read", "notes"],
        "duration_per_subtask": 25,
    },
    "internship": {
        "preconditions": ["time_available"],
        "effects": ["work_done"],
        "subtasks": ["check_in", "execute_task", "update_status", "report"],
        "duration_per_subtask": 30,
    },
    "social": {
        "preconditions": [],
        "effects": ["social_met"],
        "subtasks": ["prepare", "visit", "wrap_up"],
        "duration_per_subtask": 30,
    },
}

PRECOND_SATISFIERS: dict[str, str] = {
    "energy_sufficient": "break",
    "focus_possible": "break",
    "time_available": "break",
    "materials_available": "exam_revision",
}


class PlannerAgent:
    """Build DAG of subtasks from high-level goals."""

    def __init__(
        self,
        goals: list[str],
        user_state: dict[str, Any],
        decisions: list[dict[str, Any]],
    ):
        self.goals = goals
        self.user_state = user_state
        self.decisions = decisions
        self.dag = nx.DiGraph()
        self.world_state: set[str] = set()
        if float(user_state.get("energy_level", 0.5)) > 0.5:
            self.world_state.add("energy_sufficient")
        self.world_state.add("materials_available")
        self.world_state.add("time_available")

    def _find_satisfying_task(self, precond: str) -> str | None:
        return PRECOND_SATISFIERS.get(precond)

    def decompose_goal(self, goal_name: str) -> None:
        task_def = TASK_LIBRARY.get(goal_name, TASK_LIBRARY["assignment"])
        preconditions = task_def.get("preconditions", [])
        for precond in preconditions:
            if precond not in self.world_state:
                satisfying = self._find_satisfying_task(precond)
                if satisfying and satisfying != goal_name:
                    self.decompose_goal(satisfying)

        subtasks = task_def.get("subtasks", [goal_name])
        prev = None
        for subtask in subtasks:
            node_id = f"{goal_name}_{subtask}"
            self.dag.add_node(
                node_id,
                label=subtask,
                parent_goal=goal_name,
                duration=task_def.get("duration_per_subtask", 30),
            )
            if prev:
                self.dag.add_edge(prev, node_id)
            prev = node_id

        for effect in task_def.get("effects", []):
            self.world_state.add(effect)

    def build_plan(self) -> list[dict[str, Any]]:
        for g in self.goals:
            key = map_task_name_to_goal(g)
            self.decompose_goal(key)
        if self.dag.number_of_nodes() == 0:
            return []
        execution_order = list(nx.topological_sort(self.dag))
        return self._format_plan(execution_order)

    def _format_plan(self, execution_order: list[str]) -> list[dict[str, Any]]:
        plan = []
        for node in execution_order:
            data = self.dag.nodes[node]
            plan.append(
                {
                    "step": node,
                    "label": data.get("label", node),
                    "goal": data.get("parent_goal"),
                    "duration": data.get("duration", 30),
                }
            )
        return plan
