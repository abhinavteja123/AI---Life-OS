"""
Pipeline orchestration: M1 → M2 → M3 load → M6 (optional) → M4 A* → M4 CSP → M5 → M3 save.
"""
from __future__ import annotations

import re
from typing import Any

from backend.modules.m2_decision.rule_engine import run_rules
from backend.modules.m3_memory.memory_store import (
    load_fol_facts,
    load_user_history,
    new_session_id,
    save_fol_facts,
    save_schedule,
)
from backend.modules.m4_search_csp import AStarTaskSearch, CSPScheduler
from backend.modules.m4_search_csp.ga_optimizer import GeneticScheduleOptimizer
from backend.modules.m5_planner.planner_agent import PlannerAgent
from backend.modules.m6_learning.pattern_learner import PatternLearner
from backend.modules.m6_learning.rl_agent import ScheduleRLAgent

_pattern_learner: PatternLearner | None = None
_rl_agent: ScheduleRLAgent | None = None


def get_pattern_learner() -> PatternLearner:
    global _pattern_learner
    if _pattern_learner is None:
        _pattern_learner = PatternLearner()
    return _pattern_learner


def get_rl_agent() -> ScheduleRLAgent:
    """Singleton RL agent — persists Q-table across requests (Unit 5: RL)."""
    global _rl_agent
    if _rl_agent is None:
        _rl_agent = ScheduleRLAgent()
    return _rl_agent


def _normalize_task_name(raw: str) -> str:
    low = raw.strip().lower()
    if "gym" in low or "workout" in low:
        return "gym"
    if "sleep" in low:
        return "sleep"
    return raw.strip()[:80]


def build_task_list(nlp_result: dict[str, Any], user_prefs: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Convert M1 entities into weighted task dicts for M2/M4."""
    prefs = user_prefs or {}
    ent = nlp_result.get("entities") or {}
    tasks_raw = ent.get("tasks") or ["focus block"]
    durations = ent.get("durations") or {}
    type_hints = ent.get("task_types") or {}  # NEW: per-task type from entity extractor
    deadlines = ent.get("deadlines") or []
    priority_signals = ent.get("priority_signals") or []
    fixed_times = ent.get("fixed_times") or {}  # task_name → start_minutes
    raw_text = nlp_result.get("raw_text", "")

    deadline_val = "none"
    if any("tomorrow" in str(d).lower() for d in deadlines):
        deadline_val = "tomorrow"
    elif deadlines:
        deadline_val = "today"

    has_exam = "exam" in priority_signals or re.search(r"\bexam\b", raw_text, re.I)
    has_deadline = deadline_val in ("tomorrow", "today")

    out: list[dict[str, Any]] = []
    used_names: set[str] = set()

    for i, tr in enumerate(tasks_raw):
        name = _normalize_task_name(tr)
        base = name
        n = 0
        while name in used_names:
            n += 1
            name = f"{base}_{n}"
        used_names.add(name)

        # Duration: use explicit duration from extractor, fallback by type
        dur = int(durations.get(tr) or durations.get(name) or durations.get(tr.lower()) or 0)

        # Task type: trust entity extractor's per-task classification first
        hint = type_hints.get(tr) or type_hints.get(name) or type_hints.get(tr.lower())
        if hint in ("study", "exercise", "break", "general", "sleep"):
            task_type = hint
        else:
            # Fallback: keyword scan on name only
            if re.search(r"gym|workout|run|exercise|jog|cycling|yoga|swim|sport", name, re.I):
                task_type = "exercise"
            elif re.search(r"break|rest|nap|relax|chill|pause|snack", name, re.I):
                task_type = "break"
            elif re.search(r"exam|assignment|lab|record|project|revision|study|report|notes|coding|homework|chapter", name, re.I):
                task_type = "study"
            else:
                task_type = "general"

        # Default duration by type if not specified — use user preferences
        if dur == 0:
            explicit_brk_dur = ent.get("explicit_break_duration")
            defaults = {
                "study": prefs.get("study_duration", 90),
                "exercise": prefs.get("exercise_duration", 60),
                "break": explicit_brk_dur or prefs.get("break_duration", 20),
                "general": 60,
            }
            dur = defaults.get(task_type, 60)

        # Priority and urgency
        urgency = 3
        priority = 5

        if task_type == "study":
            priority = 7
            is_exam_task = "exam" in name.lower()
            if has_exam and is_exam_task:
                # THE exam task itself — highest study priority, morning slot
                priority = 10
                urgency = 5
            elif has_exam:
                # Other study tasks on an exam day — important but secondary
                priority = 7
                urgency = 4
            elif has_deadline:
                priority = 8
                urgency = 4
            if "assignment" in name.lower():
                priority = max(priority, 7)
                urgency = max(urgency, 3)

        elif task_type == "exercise":
            priority = 4
            urgency = 2

        elif task_type == "break":
            priority = 10  # Mandatory — always respected
            urgency = 1

        # Fixed-time detection: if NLP found "meeting at 21:00" → fixed_start=1260
        ft_start = fixed_times.get(tr) or fixed_times.get(name)
        is_fixed = ft_start is not None
        if is_fixed:
            priority = max(priority, 8)  # fixed-time tasks are important
            urgency = max(urgency, 4)

        out.append(
            {
                "name": name,
                "deadline": deadline_val,
                "duration": dur,
                "priority": priority,
                "urgency": urgency,
                "optional": task_type == "exercise",  # exercise is optional under stress
                "type": task_type,
                "fixed_time": is_fixed,
                "fixed_start": ft_start,  # minutes from midnight, or None
            }
        )
    return out


def apply_decisions(
    tasks: list[dict[str, Any]], decisions: list[dict[str, Any]], nlp_result: dict[str, Any]
) -> list[dict[str, Any]]:
    """Apply M2 Decision actions to task list (priority caps, optional flags, limits)."""
    tcopy = [dict(t) for t in tasks]
    by_name = {t["name"]: t for t in tcopy}

    cap_hours = None
    limit_count = None
    insert_break = False
    # Use explicit break duration from NLP if available (e.g., "30 mins break")
    nlp_brk_dur = (nlp_result.get("entities") or {}).get("explicit_break_duration")
    break_mins = nlp_brk_dur or 20

    for d in decisions:
        act = d.get("action")
        if act == "reduce_total_hours":
            cap_hours = float(d.get("value", 5))
        elif act == "limit_task_count":
            limit_count = int(d.get("value", 4))
        elif act == "set_optional":
            tgt = str(d.get("target", ""))
            for t in tcopy:
                if tgt.lower() in t["name"].lower() or t["name"] == tgt:
                    t["optional"] = True
        elif act == "raise_priority":
            tgt = d.get("target")
            if tgt and tgt in by_name:
                by_name[tgt]["priority"] = min(10, int(by_name[tgt]["priority"]) + 2)
        elif act == "insert_break":
            insert_break = True
            rule_dur = int(d.get("duration", 20))
            # NLP explicit duration (user said "30 mins break") takes priority over rule default
            break_mins = nlp_brk_dur or rule_dur

    if limit_count is not None and len(tcopy) > limit_count:
        tcopy.sort(key=lambda x: (-x.get("urgency", 1) * x.get("priority", 5), x["name"]))
        tcopy = tcopy[:limit_count]

    if cap_hours is not None:
        total = sum(t["duration"] for t in tcopy) / 60.0
        while tcopy and total > cap_hours + 1e-6:
            # Protected tasks: never drop these
            # 1. Fixed-time tasks (user explicitly set a time like "meeting at 21:00")
            # 2. Study tasks with near deadlines (exam tomorrow = critical)
            # 3. Break tasks (mandatory wellness)
            droppable = [
                t for t in tcopy
                if not t.get("fixed_time")
                and not (t.get("type") == "study" and t.get("deadline") in ("tomorrow", "today"))
                and t.get("type") != "break"
            ]
            if not droppable:
                # Can't drop anything critical — reduce durations by 20% instead
                for t in tcopy:
                    if t.get("type") in ("study", "general") and t.get("type") != "break":
                        t["duration"] = max(30, int(t["duration"] * 0.80))
                break
            # Drop lowest priority optional first, else lowest priority droppable
            opt = [t for t in droppable if t.get("optional")]
            if opt:
                victim = min(opt, key=lambda x: x["priority"])
            else:
                victim = min(droppable, key=lambda x: x["priority"])
            tcopy.remove(victim)
            total = sum(t["duration"] for t in tcopy) / 60.0

    if insert_break:
        tcopy.append(
            {
                "name": "break",
                "deadline": "none",
                "duration": break_mins,
                "priority": 10,
                "urgency": 1,
                "optional": False,
                "type": "break",
            }
        )

    return tcopy


def _dedupe_decisions(decisions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple] = set()
    out = []
    for d in decisions:
        key = (d.get("action"), str(d.get("target")), str(d.get("reason", "")))
        if key in seen:
            continue
        seen.add(key)
        out.append(d)
    return out


def generate_explanation(
    decisions: list[dict[str, Any]],
    scheduled_slots: list[dict[str, Any]],
    nlp_result: dict[str, Any],
    rl_action: str | None = None,
    ga_summary: dict | None = None,
) -> list[str]:
    """Human-readable trace mapping outputs to rules / algorithms."""
    lines = [
        f"M1 NLP: intent={nlp_result.get('intent')}, sentiment={nlp_result.get('sentiment')}, "
        f"energy={float(nlp_result.get('energy_level') or 0):.2f} (sentence-transformers + rules)."
    ]
    for d in decisions:
        lines.append(f"M2 Experta: {d.get('action')} — {d.get('reason', '')}")
    lines.append(
        "M4 A*: ordered tasks by f=g+h using priority×urgency heuristic (Unit 2 informed search)."
    )
    if ga_summary:
        gens = ga_summary.get("generations_run", 0)
        improvement = ga_summary.get("improvement", 0)
        lines.append(
            f"M4 GA: Genetic Algorithm refined ordering over {gens} generations "
            f"(fitness +{improvement:.2f}) — OX crossover, swap mutation, tournament selection."
        )
    lines.append(
        "M4 CSP: assigned non-overlapping start slots with python-constraint (or greedy fallback)."
    )
    lines.append("M5 Planner: STRIPS-style subtask DAG via NetworkX topological sort.")
    if rl_action:
        lines.append(f"M6 RL: Q-learning agent chose strategy → '{rl_action}' (Unit 5 RL).")
    lines.append(f"Schedule blocks: {len(scheduled_slots)} intervals generated.")
    return lines


async def run_pipeline(
    user_input: str, user_id: str, session_id: str,
    start_hour: int | None = None, end_hour: int | None = None,
    user_prefs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Full AI Life OS pipeline:
    Input text → M1 NLP → M2 Decision → M6 RL → M6 RF (optional)
    → M4 A* → M4-GA Genetic Optimizer → M4 CSP → M5 Planner → M3 persist.
    """
    import backend.config as cfg
    from backend.modules.m1_nlp import parse as nlp_parse

    # Apply custom time frame if provided
    orig_start = cfg.DAY_START_HOUR
    orig_end = cfg.DAY_END_HOUR
    if start_hour is not None:
        cfg.DAY_START_HOUR = start_hour
    if end_hour is not None:
        cfg.DAY_END_HOUR = end_hour
    try:
        return await _run_pipeline_inner(user_input, user_id, session_id, nlp_parse, cfg, user_prefs)
    finally:
        cfg.DAY_START_HOUR = orig_start
        cfg.DAY_END_HOUR = orig_end


async def _run_pipeline_inner(
    user_input: str, user_id: str, session_id: str,
    nlp_parse, cfg, user_prefs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Inner pipeline logic."""

    # ── STEP 1: NLP Engine (M1) ──────────────────────────────────────
    nlp_result = nlp_parse(user_input)

    # ── STEP 2: Load memory from DB (M3) ─────────────────────────────
    _ = load_user_history(user_id)
    fol_facts = load_fol_facts(user_id)

    # ── STEP 3: Decision Engine (M2) ─────────────────────────────────
    tasks = build_task_list(nlp_result, user_prefs=user_prefs)

    # Inject fixed tasks from user preferences (e.g. "Gym at 6 PM")
    if user_prefs:
        for ft in user_prefs.get("fixed_tasks") or []:
            ft_name = ft.get("name", "").strip()
            if not ft_name:
                continue
            ft_hour = int(ft.get("hour", 18))
            ft_dur = int(ft.get("duration", 60))
            ft_start = ft_hour * 60 + int(ft.get("minute", 0))
            # Detect type
            low = ft_name.lower()
            ft_type = "general"
            if any(w in low for w in ("gym", "workout", "exercise", "run", "yoga")):
                ft_type = "exercise"
            elif any(w in low for w in ("study", "exam", "homework", "revision", "coding")):
                ft_type = "study"
            elif any(w in low for w in ("break", "rest", "nap", "lunch")):
                ft_type = "break"
            # Don't duplicate if user already typed it
            if not any(ft_name.lower() in t["name"].lower() for t in tasks):
                tasks.append({
                    "name": ft_name,
                    "deadline": None,
                    "duration": ft_dur,
                    "priority": 8,
                    "urgency": 4,
                    "optional": False,
                    "type": ft_type,
                    "fixed_time": True,
                    "fixed_start": ft_start,
                })

        # Cap tasks at max_tasks_per_day
        max_tasks = int(user_prefs.get("max_tasks_per_day", 8))
        if len(tasks) > max_tasks:
            # Keep fixed-time tasks + highest-priority others
            fixed = [t for t in tasks if t.get("fixed_time")]
            flexible = sorted(
                [t for t in tasks if not t.get("fixed_time")],
                key=lambda t: t.get("priority", 0) * t.get("urgency", 1),
                reverse=True,
            )
            tasks = fixed + flexible[:max(max_tasks - len(fixed), 1)]

    decisions = _dedupe_decisions(run_rules(nlp_result, tasks, fol_facts))
    tasks = apply_decisions(tasks, decisions, nlp_result)

    # ── STEP 4: RL Agent — choose schedule modification strategy (M6) ─
    rl = get_rl_agent()
    rl_state = rl.discretize_state(nlp_result, len(tasks))
    rl_action = rl.choose_action(rl_state)
    # Apply RL-chosen strategy (lightweight adjustments)
    if rl_action == "reduce_workload" and len(tasks) > 2:
        # Reduce the lowest-priority task's duration by 25%
        # BUT never reduce study tasks on exam days or fixed-time tasks
        eligible = [t for t in tasks
                    if t.get("priority", 5) < 8
                    and not t.get("fixed_time")
                    and t.get("type") != "break"]
        if eligible:
            lowest = min(eligible, key=lambda t: t.get("priority", 5))
            lowest["duration"] = max(15, int(lowest["duration"] * 0.75))
    elif rl_action == "add_mandatory_break":
        has_break = any(t["name"] == "break" for t in tasks)
        if not has_break:
            brk_dur = (nlp_result.get("entities") or {}).get("explicit_break_duration") or 20
            tasks.append({
                "name": "break",
                "deadline": "none",
                "duration": brk_dur,
                "priority": 10,
                "urgency": 1,
                "optional": False,
                "type": "break",
            })
    elif rl_action == "reorder_by_priority":
        tasks.sort(key=lambda t: (-t.get("priority", 5), -t.get("urgency", 1)))

    # ── STEP 5: Learning adjustment — RandomForest (M6) ──────────────
    pl = get_pattern_learner()
    try:
        pl.train(user_id)
    except Exception:
        pl.trained = False
    if pl.trained:
        tasks = pl.adjust_schedule_weights(tasks, nlp_result)

    # ── STEP 6: A* Search for initial ordering (M4) ──────────────────────
    work_tasks = [t for t in tasks if t.get("type") != "sleep"]
    astar = AStarTaskSearch(work_tasks, nlp_result)
    astar_ordered = astar.search()

    # ── STEP 6b: Genetic Algorithm — multi-objective refinement (M4-GA) ──
    post_break_tasks = (nlp_result.get("entities") or {}).get("post_break_tasks") or []
    ga = GeneticScheduleOptimizer(
        tasks=astar_ordered,
        user_state=nlp_result,
        post_break_tasks=post_break_tasks,
    )
    ordered_tasks = ga.optimize()  # GA refines A* ordering

    # ── STEP 7: CSP Scheduling for time assignment (M4) ──────────────
    scheduler = CSPScheduler(ordered_tasks, nlp_result, decisions, post_break_tasks=post_break_tasks)
    scheduled_slots = scheduler.solve()

    if scheduled_slots:
        end_h = cfg.DAY_END_HOUR
        scheduled_slots.append(
            {
                "task": "sleep",
                "start": f"{end_h:02d}:00",
                "start_minutes": end_h * 60,
                "duration": 0,
                "priority": 1,
                "optional": False,
                "type": "sleep",
            }
        )

    # ── STEP 8: STRIPS Planning / DAG (M5) ───────────────────────────
    goals = [t["name"] for t in ordered_tasks if t.get("type") not in ("sleep", "break")]
    planner = PlannerAgent(goals or ["focus"], nlp_result, decisions)
    detailed_plan = planner.build_plan()

    # Extract DAG edges for frontend visualization
    dag_edges = list(planner.dag.edges())

    # ── STEP 9: Persist to memory (M3) ───────────────────────────────
    save_fol_facts(user_id, session_id, nlp_result)
    save_schedule(user_id, session_id, user_input, scheduled_slots, decisions)

    # ── STEP 10: RL reward (computed after full pipeline for next session)
    # Simple heuristic reward: +0.5 for scheduling success, penalty for overload
    reward = 0.5 if scheduled_slots else -0.5
    next_rl_state = rl.discretize_state(nlp_result, len(scheduled_slots))
    rl.update(rl_state, rl_action, reward, next_rl_state)

    explanation = generate_explanation(decisions, scheduled_slots, nlp_result, rl_action, ga_summary=ga.summary)

    module_trace = {
        "M1_nlp": {"intent": nlp_result.get("intent"), "sentiment": nlp_result.get("sentiment")},
        "M2_rules": {"decision_count": len(decisions)},
        "M3_memory": {"fol_facts_loaded": len(fol_facts)},
        "M4_astar": {"log_entries": len(astar.search_log)},
        "M4_ga": {
            "generations": ga.summary.get("generations_run", 0),
            "final_fitness": ga.summary.get("final_fitness", 0),
            "improvement": ga.summary.get("improvement", 0),
            "converged_early": ga.summary.get("converged_early", False),
        },
        "M4_csp": {"slots": len(scheduled_slots)},
        "M5_planner": {"steps": len(detailed_plan)},
        "M6_learning": {"trained": pl.trained, "rl_action": rl_action, "rl_state": list(rl_state)},
    }

    return {
        "schedule": scheduled_slots,
        "detailed_plan": detailed_plan,
        "dag_edges": dag_edges,
        "decisions": decisions,
        "nlp_analysis": nlp_result,
        "explanation": explanation,
        "session_id": session_id,
        "module_trace": module_trace,
        "astar_log": astar.search_log[:50],
        "ga_log": ga.generation_log,          # for GA fitness evolution chart
    }
