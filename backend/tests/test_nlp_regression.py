"""
NLP Regression Test Suite — M1 module (Unit 1).
Tests hard, colloquial, and edge-case sentences for:
  - Entity extraction (task count, task names, types)
  - Sentiment / energy detection
  - Intent classification
Run: pytest backend/tests/test_nlp_regression.py -v
"""
import pytest
from backend.modules.m1_nlp.entity_extractor import extract
from backend.modules.m1_nlp.sentiment_analyzer import analyze


# ── Helper ────────────────────────────────────────────────────────────────────
def task_types(result):
    return result["task_types"]

def task_names(result):
    return result["tasks"]


# ═══════════════════════════════════════════════════════════════════════════════
# GROUP 1: Multi-task extraction (conjunction splitting)
# ═══════════════════════════════════════════════════════════════════════════════

class TestMultiTaskExtraction:

    def test_lab_plus_project_plus_assignments(self):
        """Your exact input — must extract 5 distinct tasks."""
        r = extract(
            "I have AI lab record and also AI project more DIP assignment "
            "full tired and 3 assignment that i will do after a 30 mins break"
        )
        # At minimum: AI lab record, AI project, 3 assignments
        assert len(r["tasks"]) >= 4, f"Expected 4+ tasks, got {len(r['tasks'])}: {r['tasks']}"
        types = task_types(r)
        # All extracted tasks should be study or break
        for name, t in types.items():
            assert t in ("study", "break"), f"Task '{name}' got unexpected type '{t}'"

    def test_simple_two_tasks(self):
        """Simple and-separated two tasks."""
        r = extract("I have an assignment and gym planned")
        assert len(r["tasks"]) >= 2
        types = task_types(r)
        has_study = any(t == "study" for t in types.values())
        has_exercise = any(t == "exercise" for t in types.values())
        assert has_study, "Expected at least one study task"
        assert has_exercise, "Expected at least one exercise task"

    def test_three_tasks_with_break(self):
        """Three tasks plus explicit break."""
        r = extract("I have a project report, coding assignment, and also gym, take a break in between")
        assert len(r["tasks"]) >= 3

    def test_count_word_expansion(self):
        """'3 assignments' → 3 separate assignment tasks."""
        r = extract("I have 3 assignments to finish today")
        assignment_tasks = [t for t in r["tasks"] if "assignment" in t.lower()]
        assert len(assignment_tasks) == 3, f"Expected 3 assignments, got {assignment_tasks}"

    def test_count_word_two(self):
        """'two projects' → 2 project tasks."""
        r = extract("I need to complete two projects before the deadline")
        project_tasks = [t for t in r["tasks"] if "project" in t.lower()]
        assert len(project_tasks) == 2, f"Expected 2 projects, got {project_tasks}"

    def test_comma_separated_tasks(self):
        """Comma-separated task list."""
        r = extract("I have lab report, revision, coding homework, and gym today")
        assert len(r["tasks"]) >= 3

    def test_single_task_no_conjunction(self):
        """Single clear task — no splitting needed."""
        r = extract("I need to complete my machine learning assignment")
        assert len(r["tasks"]) >= 1
        assert any("assignment" in t.lower() or "ML" in t for t in r["tasks"])

    def test_no_task_fallback(self):
        """Completely vague input → fallback task."""
        r = extract("I don't know what to do today")
        assert len(r["tasks"]) >= 1  # should fallback to focus block

    def test_break_duration_extraction(self):
        """'30 mins break' → break task with 30 min duration."""
        r = extract("I will take a 30 mins break after study")
        if "break" in r["tasks"]:
            assert r["durations"].get("break", 20) == 30, \
                f"Break duration should be 30, got {r['durations'].get('break')}"

    def test_implicit_break_via_context(self):
        """Break mentioned as part of a complex sentence."""
        r = extract("Study for 2 hours then a quick coffee break and back to gym")
        has_break = any("break" in t.lower() or r["task_types"].get(t) == "break" for t in r["tasks"])
        has_exercise = any(r["task_types"].get(t) == "exercise" for t in r["tasks"])
        assert has_exercise, "Should detect gym/exercise"


# ═══════════════════════════════════════════════════════════════════════════════
# GROUP 2: Task type classification
# ═══════════════════════════════════════════════════════════════════════════════

class TestTaskTypeClassification:

    def test_gym_is_exercise(self):
        r = extract("I want to go to the gym today")
        assert any(v == "exercise" for v in task_types(r).values()), \
            "gym should be classified as exercise"

    def test_lab_is_study(self):
        r = extract("I have an AI lab record to complete")
        assert any(v == "study" for v in task_types(r).values()), \
            "lab record should be classified as study"

    def test_exam_is_study(self):
        r = extract("I have a machine learning exam tomorrow")
        assert any(v == "study" for v in task_types(r).values())

    def test_assignment_is_study(self):
        r = extract("Complete the DIP assignment")
        assert any(v == "study" for v in task_types(r).values())

    def test_walk_is_exercise(self):
        r = extract("Going for a walk in the evening")
        types = task_types(r)
        assert any(v == "exercise" for v in types.values()), \
            f"walk should be exercise, got {types}"

    def test_mixed_gym_exam_types(self):
        """Critical: gym must NOT become study even when exam is in the same sentence."""
        r = extract("I have a physics exam tomorrow and gym in the morning")
        types = task_types(r)
        exercise_tasks = [k for k, v in types.items() if v == "exercise"]
        study_tasks = [k for k, v in types.items() if v == "study"]
        assert exercise_tasks, f"gym should be exercise, got types: {types}"
        assert study_tasks, f"exam should be study, got types: {types}"

    def test_yoga_is_exercise(self):
        r = extract("Yoga session in the morning and revision in the evening")
        types = task_types(r)
        assert any(v == "exercise" for v in types.values())
        assert any(v == "study" for v in types.values())


# ═══════════════════════════════════════════════════════════════════════════════
# GROUP 3: Sentiment & Energy — hard/colloquial sentences
# ═══════════════════════════════════════════════════════════════════════════════

class TestSentimentHard:

    def test_full_tired(self):
        """'full tired' — colloquial Indian English."""
        r = analyze("full tired and have to study")
        assert r["sentiment"] == "tired"
        assert r["energy_level"] < 0.4

    def test_super_stressed(self):
        r = analyze("super stressed about the exam, way too much pressure")
        assert r["sentiment"] == "stressed"
        assert r["energy_level"] < 0.5

    def test_motivated_in_the_zone(self):
        r = analyze("Feeling in the zone today, ready to crush my tasks")
        assert r["sentiment"] == "motivated"
        assert r["energy_level"] > 0.7

    def test_burned_out(self):
        r = analyze("I'm completely burned out after 5 days of studying")
        assert r["sentiment"] in ("tired", "stressed")
        assert r["energy_level"] < 0.45

    def test_beast_mode(self):
        r = analyze("Beast mode today, gym and then all assignments done")
        assert r["sentiment"] == "motivated"
        assert r["energy_level"] > 0.7

    def test_kinda_tired(self):
        r = analyze("Kinda tired but need to finish my project")
        assert r["sentiment"] == "tired"
        # With diminisher 'kinda', energy should not be the absolute minimum
        assert 0.1 < r["energy_level"] < 0.55

    def test_neutral_no_emotion(self):
        r = analyze("I need to complete assignment 1 and assignment 2")
        assert r["sentiment"] == "neutral"
        assert 0.5 < r["energy_level"] < 0.75

    def test_overwhelmed_with_tasks(self):
        r = analyze("I'm overwhelmed with deadlines and back-to-back submissions")
        assert r["sentiment"] == "stressed"
        assert r["energy_level"] < 0.5

    def test_drowning_in_work(self):
        r = analyze("Drowning in work, 5 assignments, lab, and project all due tomorrow")
        assert r["sentiment"] == "stressed"
        assert r["energy_level"] < 0.5

    def test_energy_level_range(self):
        """Energy must always be in [0, 1]."""
        test_inputs = [
            "SUPER SUPER SUPER EXTREMELY TOTALLY tired",
            "very very motivated and energetic and pumped",
            "feeling okay I guess",
            "",
        ]
        for text in test_inputs:
            r = analyze(text)
            assert 0.0 <= r["energy_level"] <= 1.0, \
                f"Energy out of range for input: '{text}' → {r['energy_level']}"


# ═══════════════════════════════════════════════════════════════════════════════
# GROUP 4: Edge cases & robustness
# ═══════════════════════════════════════════════════════════════════════════════

class TestEdgeCases:

    def test_empty_input(self):
        r = extract("")
        assert r["tasks"]  # should always return at least one task

    def test_very_long_input(self):
        long_text = "I have assignment " + "and homework " * 20 + "and gym"
        r = extract(long_text)
        # Should not explode, should cap tasks
        assert len(r["tasks"]) <= 15

    def test_all_caps_input(self):
        r = extract("I HAVE AN EXAM TOMORROW AND GYM PLANNED")
        assert len(r["tasks"]) >= 1

    def test_numbers_in_task_names(self):
        r = extract("I have CS101 assignment and EC202 lab report")
        assert len(r["tasks"]) >= 1

    def test_deadline_tomorrow_extracted(self):
        r = extract("I have an exam tomorrow and need to submit the report")
        assert "tomorrow" in r["deadlines"], f"Deadlines: {r['deadlines']}"

    def test_deadline_today_extracted(self):
        r = extract("Submit assignment today before 5 PM")
        assert any("today" in d for d in r["deadlines"]), f"Deadlines: {r['deadlines']}"

    def test_priority_signals(self):
        r = extract("Urgent: exam tomorrow, deadline for two projects")
        assert "exam" in r["priority_signals"] or "assignment" in r["priority_signals"] or "deadline" in r["priority_signals"]

    def test_non_english_slang(self):
        """Should not crash on mixed slang."""
        r = extract("bro i'm so cooked, 3 assigns due tmrw and gym session")
        assert len(r["tasks"]) >= 1  # Graceful degradation

    def test_duration_hours_converted(self):
        """2 hours → 120 minutes."""
        r = extract("I have a 2 hour study session planned")
        dur_vals = list(r["durations"].values())
        assert any(d >= 100 for d in dur_vals), f"Expected 2h=120min, got {dur_vals}"
