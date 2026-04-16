# -*- coding: utf-8 -*-
"""
AI Life OS - 50-Case Regression Test Suite
Tests NLP extraction + full pipeline for correctness.
Run: $env:PYTHONIOENCODING='utf-8'; python backend/stress_test.py
"""
import sys, os
sys.path.insert(0, ".")
os.environ["PYTHONIOENCODING"] = "utf-8"

from backend.modules.m1_nlp.entity_extractor import extract
from backend.modules.m1_nlp import parse as nlp_parse
from backend.pipeline import build_task_list, apply_decisions
from backend.modules.m2_decision.rule_engine import run_rules

# ============================================================================
# TEST CASES: (id, input_text, expected_checks)
#
# Check types:
#   ("has_task", "exam prep")       - task name must appear
#   ("no_task", "tired")            - this must NOT be a task
#   ("task_count", 5)               - exactly N tasks extracted
#   ("task_count_min", 3)           - at least N tasks
#   ("has_type", "exercise")        - at least one task of this type
#   ("no_type", "study")            - no tasks of this type
#   ("has_fixed", "meeting", 1260)  - meeting fixed at 1260 minutes
#   ("has_deadline", "tomorrow")    - deadline detected
#   ("sentiment", "tired")          - sentiment detected
#   ("priority_gte", "exam prep", 9)- task priority >= N (after pipeline)
#   ("not_dropped", "meeting")      - task survives apply_decisions
#   ("duration_eq", "math", 45)     - task duration equals N
#   ("duration_range", "study", 30, 120) - duration in range
# ============================================================================

TESTS = [
    # ---- CATEGORY 1: Basic single-task (5 tests) ----
    ("R01", "study for my exam",
     [("has_task", "exam prep"), ("has_type", "study")]),

    ("R02", "go to the gym",
     [("has_task", "gym"), ("has_type", "exercise")]),

    ("R03", "take a break",
     [("has_task", "break"), ("has_type", "break")]),

    ("R04", "complete my assignment",
     [("has_task", "assignment"), ("has_type", "study")]),

    ("R05", "need to do my project report",
     [("has_task", "report"), ("has_type", "study")]),

    # ---- CATEGORY 2: Multi-task (5 tests) ----
    ("R06", "study math and physics",
     [("task_count_min", 2), ("has_type", "study")]),

    ("R07", "gym, study, and sleep",
     [("has_type", "exercise"), ("has_type", "study")]),

    ("R08", "finish thesis and prepare for viva",
     [("has_task", "thesis"), ("has_task", "viva prep")]),

    ("R09", "complete project report and revise chemistry",
     [("task_count_min", 2), ("has_type", "study")]),

    ("R10", "yoga in morning, coding in afternoon, reading at night",
     [("has_type", "exercise"), ("task_count_min", 2)]),

    # ---- CATEGORY 3: Count expressions (5 tests) ----
    ("R11", "I have 3 assignments",
     [("has_task", "assignment 1"), ("has_task", "assignment 2"), ("has_task", "assignment 3")]),

    ("R12", "need to read 2 chapters",
     [("has_task", "chapter 1"), ("has_task", "chapter 2")]),

    ("R13", "submit 4 lab reports",
     [("task_count_min", 4)]),

    ("R14", "I have 2 assignments and an exam tomorrow",
     [("has_task", "assignment 1"), ("has_task", "assignment 2"), ("has_task", "exam prep")]),

    ("R15", "3 chapters to read and 2 assignments to submit",
     [("task_count_min", 5)]),

    # ---- CATEGORY 4: Fixed-time expressions (5 tests) ----
    ("R16", "meeting at 21:00",
     [("has_task", "meeting"), ("has_fixed", "meeting", 1260)]),

    ("R17", "lab session at 10:00 and lecture at 14:00",
     [("task_count_min", 2)]),

    ("R18", "doctor appointment at 3pm",
     [("has_fixed", "doctor appointment at 3pm", 900)]),

    ("R19", "team call at 15:00 and gym after",
     [("has_task", "call"), ("has_task", "gym"), ("has_fixed", "call", 900)]),

    ("R20", "meeting at 9am and another meeting at 4pm",
     [("task_count_min", 1), ("has_task", "meeting")]),

    # ---- CATEGORY 5: Mood / sentiment (5 tests) ----
    ("R21", "I'm tired",
     [("sentiment", "tired"), ("no_task", "tired")]),

    ("R22", "feeling stressed and anxious",
     [("no_task", "stressed"), ("no_task", "anxious")]),

    ("R23", "burned out completely",
     [("no_task", "burned out completely"), ("no_task", "burned")]),

    ("R24", "I'm exhausted but need to study",
     [("sentiment", "tired"), ("has_type", "study")]),

    ("R25", "feeling great today, very motivated!",
     [("no_task", "great"), ("no_task", "motivated")]),

    # ---- CATEGORY 6: Compound clauses (5 tests) ----
    ("R26", "gym planned have 2 assignments to do",
     [("has_task", "gym"), ("has_task", "assignment 1"), ("has_task", "assignment 2")]),

    ("R27", "tired, exam tomorrow, gym planned and 2 assignments",
     [("has_task", "exam prep"), ("has_task", "gym"), ("has_task", "assignment 1")]),

    ("R28", "I need to finish coding, do 3 exercises, and study for quiz",
     [("has_task", "coding"), ("task_count_min", 4)]),

    ("R29", "gym and 2 chapters to read plus meeting at 21:00",
     [("has_task", "gym"), ("has_task", "chapter 1"), ("has_task", "meeting")]),

    ("R30", "submit thesis, do 2 assignments, yoga, and call at 16:00",
     [("has_task", "thesis"), ("has_task", "assignment 1"), ("has_type", "exercise")]),

    # ---- CATEGORY 7: Duration expressions (5 tests) ----
    ("R31", "study math for 45 minutes",
     [("has_type", "study"), ("duration_eq", "study math for 45 minutes", 45)]),

    ("R32", "30 minute break then physics for 1 hour",
     [("has_type", "break"), ("duration_eq", "break", 30)]),

    ("R33", "quick 15 minute revision",
     [("has_type", "study")]),

    ("R34", "2 hour coding session",
     [("has_type", "study"), ("duration_eq", "coding", 120)]),

    ("R35", "study for 2 hours and gym for 1 hour",
     [("has_type", "study"), ("has_type", "exercise")]),

    # ---- CATEGORY 8: Priority / urgency signals (5 tests) ----
    ("R36", "URGENT: submit lab record by tonight",
     [("has_task", "lab record"), ("has_deadline", "tonight")]),

    ("R37", "exam tomorrow, very important",
     [("has_task", "exam prep"), ("has_deadline", "tomorrow")]),

    ("R38", "nothing urgent, just light reading",
     [("no_task", "nothing urgent"), ("no_task", "nothing")]),

    ("R39", "deadline today for project submission",
     [("has_task", "project"), ("has_deadline", "today")]),

    ("R40", "final exam next week, start preparing",
     [("has_task", "exam prep"), ("has_type", "study")]),

    # ---- CATEGORY 9: Edge cases (5 tests) ----
    ("R41", "study",
     [("has_task", "study"), ("has_type", "study")]),

    ("R42", "gym",
     [("has_task", "gym"), ("has_type", "exercise")]),

    ("R43", "tired",
     [("sentiment", "tired"), ("no_task", "tired")]),

    ("R44", "",
     [("task_count_min", 0)]),

    ("R45", "asdfghjkl random gibberish xyz",
     [("task_count_min", 0)]),

    # ---- CATEGORY 10: Full real-world scenarios (5 tests) ----
    ("R46", "I'm tired, exam tomorrow, gym planned have 2 assignments i have to manage that and also need to have a meeting at 21:00",
     [("has_task", "exam prep"), ("has_task", "gym"), ("has_task", "assignment 1"),
      ("has_task", "assignment 2"), ("has_task", "meeting"), ("has_fixed", "meeting", 1260),
      ("sentiment", "tired"), ("has_deadline", "tomorrow")]),

    ("R47", "woke up feeling motivated! 3 chapters to read, coding project due tomorrow, team call at 15:00, and evening run",
     [("has_task", "chapter 1"), ("has_task", "chapter 2"), ("has_task", "chapter 3"),
      ("has_task", "project"), ("has_task", "call"), ("has_task", "running"),
      ("has_fixed", "call", 900)]),

    ("R48", "stressed out, have thesis defense tomorrow, need to prepare slides and practice presentation, also gym at 17:00",
     [("has_type", "study"), ("has_deadline", "tomorrow"), ("no_task", "stressed")]),

    ("R49", "easy day today, just need to submit one assignment and maybe go for a walk",
     [("has_task", "assignment"), ("has_type", "exercise")]),

    ("R50", "super busy day: 4 lectures, lab at 14:00, gym at 18:00, study for quiz, and 2 assignments due tomorrow",
     [("task_count_min", 5), ("has_deadline", "tomorrow")]),
]


def check_task_exists(tasks, name):
    """Check if any task contains the given name (case-insensitive partial match)."""
    name_l = name.lower()
    return any(name_l in t.lower() for t in tasks)

def check_no_task(tasks, name):
    """Check that no task matches the given name exactly."""
    name_l = name.lower()
    return not any(t.lower() == name_l for t in tasks)

def run_check(check, nlp_result, ent_result, pipeline_tasks):
    """Run a single check and return (passed, description)."""
    check_type = check[0]

    if check_type == "has_task":
        name = check[1]
        tasks = ent_result["tasks"]
        ok = check_task_exists(tasks, name)
        return ok, f"has_task('{name}'): {'FOUND' if ok else 'MISSING in ' + str(tasks)}"

    elif check_type == "no_task":
        name = check[1]
        tasks = ent_result["tasks"]
        ok = check_no_task(tasks, name)
        return ok, f"no_task('{name}'): {'OK' if ok else 'FOUND as task: ' + str(tasks)}"

    elif check_type == "task_count":
        n = check[1]
        actual = len(ent_result["tasks"])
        ok = actual == n
        return ok, f"task_count({n}): actual={actual}"

    elif check_type == "task_count_min":
        n = check[1]
        actual = len(ent_result["tasks"])
        ok = actual >= n
        return ok, f"task_count_min({n}): actual={actual}"

    elif check_type == "has_type":
        t = check[1]
        types = ent_result.get("task_types", {})
        ok = t in types.values()
        return ok, f"has_type('{t}'): {'FOUND' if ok else 'types=' + str(set(types.values()))}"

    elif check_type == "no_type":
        t = check[1]
        types = ent_result.get("task_types", {})
        ok = t not in types.values()
        return ok, f"no_type('{t}'): {'OK' if ok else 'FOUND'}"

    elif check_type == "has_fixed":
        name, expected_min = check[1], check[2]
        fixed = ent_result.get("fixed_times", {})
        actual = fixed.get(name)
        if actual is None:
            # Try partial match
            for k, v in fixed.items():
                if name.lower() in k.lower() or k.lower() in name.lower():
                    actual = v
                    break
        ok = actual == expected_min
        return ok, f"has_fixed('{name}', {expected_min}): actual={actual}"

    elif check_type == "has_deadline":
        dl = check[1]
        deadlines = ent_result.get("deadlines", [])
        ok = dl.lower() in [d.lower() for d in deadlines]
        return ok, f"has_deadline('{dl}'): {'FOUND' if ok else 'deadlines=' + str(deadlines)}"

    elif check_type == "sentiment":
        expected = check[1]
        actual = nlp_result.get("sentiment", "neutral")
        ok = actual == expected
        return ok, f"sentiment('{expected}'): actual='{actual}'"

    elif check_type == "priority_gte":
        name, min_p = check[1], check[2]
        for t in pipeline_tasks:
            if name.lower() in t["name"].lower():
                ok = t["priority"] >= min_p
                return ok, f"priority_gte('{name}', {min_p}): actual={t['priority']}"
        return False, f"priority_gte('{name}', {min_p}): task not found"

    elif check_type == "not_dropped":
        name = check[1]
        ok = any(name.lower() in t["name"].lower() for t in pipeline_tasks)
        return ok, f"not_dropped('{name}'): {'KEPT' if ok else 'DROPPED'}"

    elif check_type == "duration_eq":
        name, expected = check[1], check[2]
        durs = ent_result.get("durations", {})
        actual = None
        for k, v in durs.items():
            if name.lower() in k.lower() or k.lower() in name.lower():
                actual = v
                break
        ok = actual == expected
        return ok, f"duration_eq('{name}', {expected}): actual={actual}"

    elif check_type == "duration_range":
        name, lo, hi = check[1], check[2], check[3]
        durs = ent_result.get("durations", {})
        actual = None
        for k, v in durs.items():
            if name.lower() in k.lower():
                actual = v
                break
        ok = actual is not None and lo <= actual <= hi
        return ok, f"duration_range('{name}', {lo}-{hi}): actual={actual}"

    return False, f"UNKNOWN CHECK: {check_type}"


def main():
    passed = 0
    failed = 0
    total_checks = 0
    failures = []

    print("=" * 100)
    print("  AI LIFE OS - 50-Case Regression Test Suite")
    print("=" * 100)

    for tid, text, checks in TESTS:
        # Run NLP
        if text.strip():
            ent = extract(text)
            nlp = nlp_parse(text)
        else:
            ent = {"tasks": [], "task_types": {}, "deadlines": [], "durations": {},
                   "priority_signals": [], "raw_entities": [], "post_break_tasks": [],
                   "explicit_break_duration": None, "fixed_times": {}}
            nlp = {"intent": "neutral", "sentiment": "neutral", "energy_level": 0.5,
                   "entities": ent}

        # Run pipeline
        tasks = build_task_list(nlp)
        decisions = run_rules(nlp, tasks, [])
        tasks_after = apply_decisions(tasks, decisions, nlp)

        # Run checks
        test_passed = True
        check_results = []
        for check in checks:
            total_checks += 1
            ok, desc = run_check(check, nlp, ent, tasks_after)
            check_results.append((ok, desc))
            if not ok:
                test_passed = False

        if test_passed:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"
            failures.append(tid)

        # Print result
        short_text = text[:72] + "..." if len(text) > 72 else text
        print(f"\n  [{status}] {tid}: {short_text}")
        print(f"         tasks={ent['tasks']}")
        for ok, desc in check_results:
            mark = "  ok" if ok else "  FAIL"
            print(f"         {mark}  {desc}")

    # Summary
    print("\n" + "=" * 100)
    print(f"  RESULTS: {passed}/{passed+failed} tests passed  |  {total_checks} checks total")
    print("=" * 100)

    if failures:
        print(f"\n  Failed tests: {', '.join(failures)}")
    else:
        print("\n  ALL 50 TESTS PASSED!")

    print()
    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
