"""M5 Planner — STRIPS decomposition + DAG tests (Unit 4)."""
from backend.modules.m5_planner.planner_agent import PlannerAgent, TASK_LIBRARY
from backend.modules.m5_planner.goal_decomposer import map_task_name_to_goal


def test_exam_revision_decomposes_into_subtasks():
    """Spec: exam_revision → gather_notes, read_chapter, practice_mcq, review_mistakes.
    STRIPS inserts a prerequisite break for 'focus_possible' precondition — correct behavior.
    """
    user_state = {"energy_level": 0.7, "sentiment": "neutral"}
    planner = PlannerAgent(["exam_revision"], user_state, [])
    plan = planner.build_plan()
    labels = [step["label"] for step in plan]
    # Core 4 subtasks must be present in order
    core = ["gather_notes", "read_chapter", "practice_mcq", "review_mistakes"]
    core_in_plan = [l for l in labels if l in core]
    assert core_in_plan == core
    # Break may be inserted as prerequisite (STRIPS precondition satisfaction)
    assert len(plan) >= 4


def test_gym_decomposes_into_3_subtasks():
    user_state = {"energy_level": 0.8, "sentiment": "motivated"}
    planner = PlannerAgent(["gym"], user_state, [])
    plan = planner.build_plan()
    labels = [step["label"] for step in plan]
    assert labels == ["warmup", "main_workout", "cooldown"]


def test_dag_has_correct_edges():
    """Subtasks are sequentially ordered in DAG."""
    user_state = {"energy_level": 0.6, "sentiment": "neutral"}
    planner = PlannerAgent(["gym"], user_state, [])
    planner.build_plan()
    edges = list(planner.dag.edges())
    assert ("gym_warmup", "gym_main_workout") in edges
    assert ("gym_main_workout", "gym_cooldown") in edges


def test_precondition_insertion():
    """If energy is low, break subtask should appear before gym."""
    user_state = {"energy_level": 0.3, "sentiment": "tired"}  # Below 0.5 → no energy_sufficient
    planner = PlannerAgent(["gym"], user_state, [])
    plan = planner.build_plan()
    labels = [step["label"] for step in plan]
    # Break's "rest" subtask should be inserted before gym subtasks
    assert "rest" in labels
    gym_idx = labels.index("warmup")
    rest_idx = labels.index("rest")
    assert rest_idx < gym_idx, "Break should come before gym when energy is low"


def test_multiple_goals_produce_valid_plan():
    user_state = {"energy_level": 0.8, "sentiment": "motivated"}
    planner = PlannerAgent(["exam_revision", "gym"], user_state, [])
    plan = planner.build_plan()
    goals = set(step["goal"] for step in plan)
    assert "exam_revision" in goals
    assert "gym" in goals
    assert len(plan) >= 7  # 4 exam + 3 gym


def test_goal_decomposer_mapping():
    assert map_task_name_to_goal("ML exam revision") == "exam_revision"
    assert map_task_name_to_goal("gym") == "gym"
    assert map_task_name_to_goal("assignment 1") == "assignment"
    assert map_task_name_to_goal("read a book") == "reading"
    assert map_task_name_to_goal("internship task") == "internship"
    assert map_task_name_to_goal("parents visiting") == "social"


def test_world_state_effects():
    """After decomposing a goal, its effects should be in world_state."""
    user_state = {"energy_level": 0.8, "sentiment": "neutral"}
    planner = PlannerAgent(["exam_revision"], user_state, [])
    planner.build_plan()
    assert "exam_prepared" in planner.world_state
    assert "energy_reduced" in planner.world_state
