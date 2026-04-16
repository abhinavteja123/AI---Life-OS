"""
Comprehensive NLP extraction + pipeline robustness tests.
Covers: sentence types, edge cases, multi-task, priorities, task types.
"""
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.modules.m1_nlp.entity_extractor import extract

# ── Test cases: (input, expected_tasks_contain, expected_types, min_tasks) ──

CASES = [
    # === CATEGORY 1: Simple single-task ===
    ("I need to study for my ML exam", ["exam prep"], {"study"}, 1),
    ("gym today", ["gym"], {"exercise"}, 1),
    ("I have a meeting at 3pm", ["meeting"], {"general"}, 1),
    ("just need to do laundry", ["laundry"], {"general"}, 1),

    # === CATEGORY 2: Multi-task with conjunctions ===
    ("study ML, do gym, and attend a meeting", None, {"study", "exercise", "general"}, 3),
    ("I have coding homework and a presentation to prepare", None, {"study"}, 2),
    ("gym and yoga then study algorithms", None, {"exercise", "study"}, 3),

    # === CATEGORY 3: Stressed / emotional + tasks ===
    ("I'm so stressed. I have 5 deadlines this week, an internship task, and my parents are visiting",
     None, None, 3),
    ("feeling tired but need to finish my project and go to gym",
     None, {"study", "exercise"}, 2),
    ("exhausted. 3 assignments due tomorrow", None, {"study"}, 1),
    ("I'm very motivated today! Let me study physics, do yoga, and work on my thesis",
     None, {"study", "exercise"}, 3),

    # === CATEGORY 4: Count expansion ===
    ("I have 3 assignments to complete", None, {"study"}, 3),
    ("2 lab records and a project report", None, {"study"}, 3),
    ("5 tasks for today", None, None, 1),  # grouped as single task

    # === CATEGORY 5: Fixed times ===
    ("meeting at 3pm and gym at 6pm", ["meeting"], None, 2),
    ("doctor appointment at 10am, then study for exam", None, None, 2),

    # === CATEGORY 6: Deadlines / urgency ===
    ("ML exam tomorrow, need to revise everything", None, {"study"}, 1),
    ("project due in 3 days, also have a presentation next week", None, {"study"}, 2),
    ("urgent: submit assignment by tonight", None, {"study"}, 1),

    # === CATEGORY 7: Break handling ===
    ("study for 2 hours, take a 30 min break, then do assignments",
     None, {"study", "break"}, 2),
    ("gym, break, then coding", None, {"exercise", "break", "study"}, 3),

    # === CATEGORY 8: Social / family / lifestyle ===
    ("my parents are visiting and I need to clean the house",
     ["family visit", "cleaning"], {"general"}, 2),
    ("friend's birthday party tonight, need to buy a gift",
     None, {"general"}, 1),
    ("cook dinner and do laundry", ["cooking", "laundry"], {"general"}, 2),

    # === CATEGORY 9: Long complex sentences ===
    ("I woke up late, feeling a bit tired. I have an AI exam in 2 days, "
     "a DIP assignment due tomorrow, gym planned for the evening, "
     "and also need to attend a meeting at 4pm",
     None, {"study", "exercise", "general"}, 4),

    # === CATEGORY 10: Short / minimal inputs ===
    ("study", None, {"study"}, 1),
    ("gym", ["gym"], {"exercise"}, 1),
    ("relax", None, {"break"}, 1),

    # === CATEGORY 11: Edge cases ===
    ("I don't know what to do today", None, None, 1),  # fallback
    ("everything is fine, just a normal day with some work",
     None, None, 1),
]

def check_no_raw_sentence_fragments(tasks):
    """
    Tasks should never be raw sentence fragments like 'stressed. 5 d...'
    or 'my parents ar...'. They should be clean keyword-based names.
    """
    issues = []
    for t in tasks:
        # Should not contain sentence-ending punctuation mid-name
        if re.search(r"\.\s+\w", t):
            issues.append(f"Sentence fragment in task: '{t}'")
        # Should not be longer than 40 chars (indicates noise wasn't stripped)
        if len(t) > 50:
            issues.append(f"Task name too long ({len(t)} chars): '{t}'")
        # Should not start with common noise words
        if re.match(r"^(i'm|i am|i have|i need|feeling|having|being)\s", t, re.I):
            issues.append(f"Task starts with noise: '{t}'")
    return issues


def run_test(idx, inp, expected_tasks, expected_types, min_tasks):
    result = extract(inp)
    tasks = result["tasks"]
    types = result["task_types"]
    
    errors = []
    
    # 1. Minimum task count
    if len(tasks) < min_tasks:
        errors.append(f"Expected >= {min_tasks} tasks, got {len(tasks)}: {tasks}")
    
    # 2. Expected task names (substring match)
    if expected_tasks:
        for et in expected_tasks:
            found = any(et.lower() in t.lower() for t in tasks)
            if not found:
                errors.append(f"Expected task '{et}' not found in {tasks}")
    
    # 3. Expected types present
    if expected_types:
        actual_types = set(types.values())
        missing = expected_types - actual_types
        if missing:
            errors.append(f"Missing types {missing}, got {actual_types}")
    
    # 4. No raw sentence fragments
    frag_issues = check_no_raw_sentence_fragments(tasks)
    errors.extend(frag_issues)
    
    # 5. No empty task names
    for t in tasks:
        if not t or len(t.strip()) < 2:
            errors.append(f"Empty/tiny task name: '{t}'")
    
    status = "PASS" if not errors else "FAIL"
    print(f"  [{status}] TC{idx+1:02d}: {inp[:70]}...")
    if errors:
        print(f"         Tasks: {tasks}")
        for e in errors:
            print(f"         >> {e}")
    return len(errors) == 0


def main():
    print(f"\n{'='*70}")
    print(f"  NLP ROBUSTNESS TEST SUITE — {len(CASES)} cases")
    print(f"{'='*70}\n")
    
    passed = 0
    failed = 0
    fail_indices = []
    
    for i, (inp, exp_tasks, exp_types, min_t) in enumerate(CASES):
        ok = run_test(i, inp, exp_tasks, exp_types, min_t)
        if ok:
            passed += 1
        else:
            failed += 1
            fail_indices.append(i + 1)
    
    print(f"\n{'='*70}")
    print(f"  RESULTS: {passed}/{passed+failed} passed, {failed} failed")
    if fail_indices:
        print(f"  Failed: TC{fail_indices}")
    print(f"{'='*70}\n")
    
    return failed == 0


if __name__ == "__main__":
    ok = main()
    exit(0 if ok else 1)
