"""
M4 · CSP scheduling with python-constraint (Unit 2: CSP + backtracking solver).

Variables = tasks; domains = start slot indices.
Hard constraints: non-overlap, study before 9pm, break-before-post-break.
Soft constraints (optimised via solution ranking): morning energy alignment,
break placement quality, circadian rhythm preference.

When multiple solutions exist, the best one is selected by a soft-constraint
scoring function — this turns the CSP from "find any feasible solution" into
"find the best feasible solution".
"""
from __future__ import annotations

from typing import Any

import backend.config as _cfg

from constraint import AllDifferentConstraint, Problem


def _slot_count() -> int:
    """30-minute blocks from DAY_START_HOUR to DAY_END_HOUR (exclusive end slot)."""
    total_minutes = (_cfg.DAY_END_HOUR - _cfg.DAY_START_HOUR) * 60
    return total_minutes // _cfg.SLOT_MINUTES


def _slot_to_label(idx: int) -> str:
    minutes = _cfg.DAY_START_HOUR * 60 + idx * _cfg.SLOT_MINUTES
    h = minutes // 60
    m = minutes % 60
    return f"{h:02d}:{m:02d}"


def _slot_start_minutes(idx: int) -> int:
    return _cfg.DAY_START_HOUR * 60 + idx * _cfg.SLOT_MINUTES


def _circadian_score(hour: float) -> float:
    """
    Soft constraint: circadian focus quality for a given hour.
    Peaks at ~9am (1.0), broad high-focus window 8-11am,
    troughs at 3pm (0.4), recovers slightly by 5pm.
    Returns 0.0-1.0.
    """
    # Simplified Folkard & Monk curve — shifted for student schedules
    import math
    circadian = 0.5 + 0.5 * math.cos((hour - 9.0) / 12.0 * math.pi)
    return max(0.0, min(1.0, circadian))


class CSPScheduler:
    """Assign start slots to tasks; fallback greedy packing on failure."""

    def __init__(
        self,
        tasks: list[dict[str, Any]],
        user_state: dict[str, Any],
        decisions: list[dict[str, Any]],
        post_break_tasks: list[str] | None = None,
        max_solutions: int = 50,
    ):
        self.tasks = [t for t in tasks if t]
        self.user_state = user_state
        self.decisions = decisions
        self.post_break_tasks = post_break_tasks or []
        self.max_solutions = max_solutions  # explore multiple solutions for soft-opt

    def build_time_slots(self) -> list[str]:
        n = _slot_count()
        return [_slot_to_label(i) for i in range(n)]

    def _active_tasks(self) -> list[dict[str, Any]]:
        """All tasks that participate in hard-constraint solving.

        Optional tasks (e.g. gym when tired) are EXCLUDED from the CSP
        variable set so they don't consume constrained slots, but they are
        appended to the final schedule as clearly-flagged optional blocks.
        When energy >= 0.4, optional tasks are treated as mandatory.
        """
        energy = float(self.user_state.get("energy_level", 0.6))
        out = []
        for t in self.tasks:
            # Only exclude from hard solving when energy is very low
            if t.get("optional") and energy < 0.4:
                continue
            out.append(t)
        return out or self.tasks[:1]

    def _optional_skipped(self) -> list[dict[str, Any]]:
        """Tasks excluded from CSP solving (optional + low energy).
        These are appended at the end of the schedule as optional blocks.
        """
        energy = float(self.user_state.get("energy_level", 0.6))
        if energy >= 0.4:
            return []
        return [t for t in self.tasks if t.get("optional")]

    def _no_overlap(self, t_a: dict, t_a_slot: int, t_b: dict, t_b_slot: int) -> bool:
        sa = _slot_start_minutes(int(t_a_slot))
        sb = _slot_start_minutes(int(t_b_slot))
        da = int(t_a.get("duration", 60))
        db = int(t_b.get("duration", 60))
        ea = sa + da
        eb = sb + db
        return ea <= sb or eb <= sa

    def add_constraints(self) -> None:
        self.problem = Problem()
        slots = self.build_time_slots()
        n_slots = len(slots)
        active = self._active_tasks()
        names = [t["name"] for t in active]
        energy = float(self.user_state.get("energy_level", 0.6))
        sentiment = str(self.user_state.get("sentiment", "neutral")).lower()
        is_tired = energy < 0.35 or sentiment in ("tired", "exhausted")
        is_stressed = sentiment in ("stressed", "anxious", "overwhelmed")
        total_slots = n_slots  # number of available 30-min slots

        # ── Domain reduction: restrict domains based on task preferences ──
        for t in active:
            dom = list(range(n_slots))
            task_type = str(t.get("type", "general"))
            priority = int(t.get("priority", 5))

            # Hard constraint 1: fixed-time tasks get exactly one slot
            if t.get("fixed_time") and t.get("fixed_start") is not None:
                fixed_min = int(t["fixed_start"])
                fixed_slot = (fixed_min - _cfg.DAY_START_HOUR * 60) // _cfg.SLOT_MINUTES
                fixed_slot = max(0, min(fixed_slot, n_slots - 1))
                dom = [fixed_slot]

            # Hard constraint 2: exercise never in first slot (too early)
            elif task_type == "exercise":
                # Exercise must be at least 1 hour into the day
                min_exercise_slot = max(1, (2 * 60) // _cfg.SLOT_MINUTES)  # at least +1h from start
                dom = [s for s in dom if s >= min_exercise_slot]

            # Hard constraint 3: study tasks respect HIGH-priority domain pruning
            elif task_type == "study" and priority >= 7:
                cutoff = int(n_slots * 0.85)
                dom = dom[:cutoff] if cutoff > 3 else dom
                # If tired: further restrict to first 70% of slots (no late studying)
                if is_tired:
                    tired_cutoff = int(n_slots * 0.70)
                    dom = dom[:tired_cutoff] if tired_cutoff > 2 else dom

            # Hard constraint 4: sleep tasks must not appear in first 80% of slots
            elif task_type == "sleep":
                sleep_start = int(n_slots * 0.8)
                dom = dom[sleep_start:] if len(dom[sleep_start:]) > 0 else dom

            if not dom:  # safety: always have at least one slot
                dom = list(range(n_slots))
            self.problem.addVariable(t["name"], dom)

        # ── Hard constraints ──────────────────────────────────────────────

        # HC1: All tasks get different start slots (no two tasks at same time)
        self.problem.addConstraint(AllDifferentConstraint(), names)

        # HC2: No task overlaps with any other (they must not share clock time)
        for i, ta in enumerate(active):
            for tb in active[i + 1:]:
                self.problem.addConstraint(
                    lambda s1, s2, a=ta, b=tb: self._no_overlap(a, s1, b, s2),
                    [ta["name"], tb["name"]],
                )

        # HC3: Study tasks must end before 9pm (21:00)
        def study_before_9pm(slot: int) -> bool:
            h = _slot_start_minutes(int(slot)) // 60
            return h < 21

        for t in active:
            if str(t.get("type")) == "study":
                self.problem.addConstraint(study_before_9pm, [t["name"]])

        # HC4: If stressed → study tasks must end before last 2 slots (wind-down buffer)
        if is_stressed:
            def study_winds_down(slot: int) -> bool:
                return int(slot) < (total_slots - 2)
            for t in active:
                if str(t.get("type")) == "study":
                    self.problem.addConstraint(study_winds_down, [t["name"]])

        # HC5: Priority precedence — higher-priority study first
        # Ensures exam prep (P10) always before assignments (P7)
        study_tasks = [t for t in active if t.get("type") == "study" and not t.get("fixed_time")]
        for i, ta in enumerate(study_tasks):
            for tb in study_tasks[i + 1:]:
                pa = int(ta.get("priority", 5))
                pb = int(tb.get("priority", 5))
                if pa != pb:
                    if pa > pb:
                        self.problem.addConstraint(
                            lambda s1, s2: int(s1) <= int(s2),
                            [ta["name"], tb["name"]],
                        )
                    else:
                        self.problem.addConstraint(
                            lambda s1, s2: int(s2) <= int(s1),
                            [ta["name"], tb["name"]],
                        )

        # HC6: Break ordering — break must come BEFORE any post_break task
        break_tasks = [t for t in active if t.get("type") == "break"]
        for post_name in self.post_break_tasks:
            for brk in break_tasks:
                def _break_before(brk_slot: int, post_slot: int, brk_dur=brk.get("duration", 20)) -> bool:
                    brk_end = _slot_start_minutes(int(brk_slot)) + brk_dur
                    post_start = _slot_start_minutes(int(post_slot))
                    return brk_end <= post_start
                if post_name in [t["name"] for t in active]:
                    self.problem.addConstraint(
                        _break_before,
                        [brk["name"], post_name],
                    )

        # HC7: Tired users — cap individual task slot usage
        # If tired, no task should start in last 30% of day (rest time)
        if is_tired:
            cutoff_tired = int(n_slots * 0.70)
            def not_too_late_if_tired(slot: int) -> bool:
                return int(slot) < cutoff_tired
            for t in active:
                if t.get("type") not in ("sleep", "break") and not t.get("fixed_time"):
                    self.problem.addConstraint(not_too_late_if_tired, [t["name"]])

        # HC8: General tasks must not overlap with study tasks in same slot neighbourhood
        # (Ensures study has breathing room — not squeezed by general tasks)
        # This is already handled by HC2 (no overlap), so no extra constraint needed here.

    # ── Soft constraint scoring ───────────────────────────────────────────

    def _soft_score(self, solution: dict[str, int]) -> float:
        """
        Score a CSP solution by soft constraints. Higher is better.

        Soft constraints:
          1. Morning energy alignment: high-priority study in morning gets bonus
          2. Break quality: breaks between 11am-3pm get bonus (natural break time)
          3. Circadian matching: study during high-focus hours gets bonus
          4. Exercise afternoon preference: exercise after 3pm gets bonus
          5. Compactness: schedules with less idle time between tasks get bonus
          6. Priority ordering: higher-priority tasks earlier = bonus
          7. Ideal start: schedule should begin at configured DAY_START_HOUR
          8. Break count bonus: at least one break for long days
          9. Study cluster: consecutive study blocks get mild bonus (focus flow)
        """
        active = self._active_tasks()
        energy = float(self.user_state.get("energy_level", 0.6))
        score = 0.0

        slots = []
        for t in active:
            if t["name"] not in solution:
                continue
            idx = int(solution[t["name"]])
            start_min = _slot_start_minutes(idx)
            dur = int(t.get("duration", 60))
            task_type = t.get("type", "general")
            priority = int(t.get("priority", 5))
            slots.append((start_min, dur, task_type, priority, t["name"]))

        slots.sort()

        for start_min, dur, task_type, priority, name in slots:
            hour = start_min / 60.0
            circ = _circadian_score(hour)

            # SC1. Circadian-weighted study bonus
            if task_type == "study" and priority >= 10:
                score += circ * 5.0   # Exam-level: MUST be in morning peak
            elif task_type == "study" and priority >= 7:
                score += circ * 2.0   # Regular study: prefer good hours
            elif task_type == "study":
                score += circ * 1.5

            # SC2. Break quality: natural break time (11am-3pm)
            if task_type == "break":
                if 11 <= hour <= 15:
                    score += 3.0      # Break at natural time
                elif hour < 10 or hour > 17:
                    score -= 2.0       # Break too early or late

            # SC3. Exercise afternoon preference (3-7pm is optimal)
            if task_type == "exercise":
                if 15 <= hour <= 19:
                    score += 2.0      # Optimal exercise window
                elif hour >= 19:
                    score -= 0.5      # Too late for exercise
                elif hour < 10:
                    score -= 1.5      # Too early for exercise

            # SC4. General tasks prefer afternoon (leave mornings for study)
            if task_type == "general":
                if 12 <= hour <= 17:
                    score += 0.5

        # SC5. Compactness: penalize large gaps between consecutive tasks
        for i in range(1, len(slots)):
            prev_end = slots[i - 1][0] + slots[i - 1][1]
            curr_start = slots[i][0]
            gap = curr_start - prev_end
            if gap > 90:   # More than 1.5 hour gap
                score -= (gap - 90) / 60.0 * 0.8
            elif gap > 30:  # Small gap ok, big gap penalized
                score -= (gap - 30) / 60.0 * 0.3

        # SC6. Priority ordering: higher-priority tasks earn more if earlier
        for start_min, dur, task_type, priority, name in slots:
            if task_type in ("study", "general"):
                window_minutes = (_cfg.DAY_END_HOUR - _cfg.DAY_START_HOUR) * 60
                earliness = max(0.0, 1.0 - (start_min - _cfg.DAY_START_HOUR * 60) / window_minutes)
                score += earliness * priority * 0.5

        # SC7. Ideal start: schedule should begin near DAY_START_HOUR
        if slots:
            first_start = slots[0][0]
            ideal_start = _cfg.DAY_START_HOUR * 60  # adapts to custom window
            deviation = abs(first_start - ideal_start) / 60.0
            score -= deviation * 1.5

        # SC8. Break presence bonus on long days
        task_count = len([s for s in slots if s[2] not in ("break", "sleep")])
        has_break = any(s[2] == "break" for s in slots)
        if task_count >= 3 and not has_break:
            score -= 2.0  # Penalize days with 3+ tasks and no break
        elif task_count >= 3 and has_break:
            score += 1.5  # Reward good break planning

        # SC9. Energy-aware bonus: if tired, reward shorter blocks scheduled earlier
        if energy < 0.35:
            for start_min, dur, task_type, priority, name in slots:
                if task_type == "study" and dur <= 60:
                    score += 1.0  # Reward short study blocks when tired
                elif task_type == "study" and dur > 90:
                    score -= 1.5  # Penalize long study blocks when tired

        return score

    def _format_solution(self, solution: dict[str, int]) -> list[dict[str, Any]]:
        out = []
        for t in self._active_tasks():
            name = t["name"]
            if name not in solution:
                continue
            idx = int(solution[name])
            out.append(
                {
                    "task": name,
                    "start": _slot_to_label(idx),
                    "start_minutes": _slot_start_minutes(idx),
                    "duration": int(t.get("duration", 60)),
                    "priority": int(t.get("priority", 5)),
                    "optional": bool(t.get("optional", False)),
                    "type": t.get("type", "general"),
                }
            )
        out.sort(key=lambda x: x["start_minutes"])
        return out

    def _mins_to_time(self, mins: int) -> str:
        h = (mins // 60) % 24
        m = mins % 60
        return f"{h:02d}:{m:02d}"

    def _greedy_fallback(self) -> list[dict[str, Any]]:
        """Greedy scheduling that respects post_break_tasks ordering, soft preferences, and fixed times."""
        active = self._active_tasks()
        break_tasks = [t for t in active if t.get("type") == "break"]
        post_break_names = set(self.post_break_tasks)

        # Separate fixed-time tasks — they go at their exact slot
        fixed = [t for t in active if t.get("fixed_time") and t.get("fixed_start") is not None]
        floating = [t for t in active if t not in fixed]

        # Order floating tasks
        if break_tasks and post_break_names:
            pre_break = [t for t in floating if t["name"] not in post_break_names and t.get("type") != "break"]
            post_break = [t for t in floating if t["name"] in post_break_names]
            brks = [t for t in floating if t.get("type") == "break"]
            ordered = sorted(pre_break, key=lambda t: -t.get("priority", 5)) + brks + sorted(post_break, key=lambda t: t["name"])
        else:
            study = sorted([t for t in floating if t.get("type") == "study"], key=lambda t: -t.get("priority", 5))
            breaks = [t for t in floating if t.get("type") == "break"]
            exercise = [t for t in floating if t.get("type") == "exercise"]
            other = [t for t in floating if t.get("type") not in ("study", "break", "exercise", "sleep")]
            ordered = study + breaks + other + exercise

        schedule = []
        current_time = _cfg.DAY_START_HOUR * 60  # Start at configured day start
        for task in ordered:
            # Soft preference: exercise prefers afternoon
            if task.get("type") == "exercise" and current_time < 15 * 60:
                current_time = max(current_time, 15 * 60)
            # Soft preference: break prefers 11am-3pm
            if task.get("type") == "break" and current_time < 11 * 60:
                current_time = max(current_time, 11 * 60)

            schedule.append(
                {
                    "task": task["name"],
                    "start": self._mins_to_time(current_time),
                    "start_minutes": current_time,
                    "duration": int(task.get("duration", 60)),
                    "priority": int(task.get("priority", 5)),
                    "optional": bool(task.get("optional", False)),
                    "type": task.get("type", "general"),
                }
            )
            current_time += int(task.get("duration", 60)) + 15

        # Insert fixed-time tasks at their exact specified slot
        for ft in fixed:
            ft_start = int(ft["fixed_start"])
            schedule.append({
                "task": ft["name"],
                "start": self._mins_to_time(ft_start),
                "start_minutes": ft_start,
                "duration": int(ft.get("duration", 60)),
                "priority": int(ft.get("priority", 5)),
                "optional": False,
                "type": ft.get("type", "general"),
            })

        # Sort by start time
        schedule.sort(key=lambda s: s["start_minutes"])
        
        for opt in self._optional_skipped():
            # Push to afternoon for exercise tasks
            if opt.get("type") == "exercise" and current_time < 17 * 60:
                current_time = 17 * 60
            schedule.append({
                "task": opt["name"],
                "start": self._mins_to_time(current_time),
                "start_minutes": current_time,
                "duration": int(opt.get("duration", 60)),
                "priority": int(opt.get("priority", 5)),
                "optional": True,
                "type": opt.get("type", "general"),
            })
            current_time += int(opt.get("duration", 60)) + 15
        return schedule

    def solve(self) -> list[dict[str, Any]]:
        self.add_constraints()

        # Get multiple solutions and select the best by soft constraints
        solutions = self.problem.getSolutions()
        if not solutions:
            return self._greedy_fallback()

        # Limit solutions to evaluate (CSP can produce many)
        if len(solutions) > self.max_solutions:
            import random
            random.seed(42)
            solutions = random.sample(solutions, self.max_solutions)

        # Score each solution by soft constraints and pick the best
        best_solution = max(solutions, key=lambda s: self._soft_score(s))
        scheduled = self._format_solution(best_solution)

        # Post-process: verify break ordering for post_break_tasks
        if self.post_break_tasks:
            break_slots = {s["task"]: s["start_minutes"] for s in scheduled if s["type"] == "break"}
            if break_slots:
                break_end = max(v + 20 for v in break_slots.values())
                for slot in scheduled:
                    if slot["task"] in self.post_break_tasks and slot["start_minutes"] < break_end:
                        return self._greedy_fallback()
        
        # Always append optional-skipped tasks so they appear in the UI
        # with a clear [OPTIONAL] flag rather than being silently absent.
        opt_cursor = max([s["start_minutes"] + s["duration"] for s in scheduled]) if scheduled else _cfg.DAY_START_HOUR * 60
        for opt in self._optional_skipped():
            # Push to afternoon for exercise (5 PM natural slot)
            if opt.get("type") == "exercise" and opt_cursor < 17 * 60:
                opt_cursor = 17 * 60
            if opt_cursor + int(opt.get("duration", 60)) > _cfg.DAY_END_HOUR * 60:
                break
            scheduled.append({
                "task": opt["name"],
                "start": self._mins_to_time(opt_cursor),
                "start_minutes": opt_cursor,
                "duration": int(opt.get("duration", 60)),
                "priority": int(opt.get("priority", 5)),
                "optional": True,
                "type": opt.get("type", "exercise"),
            })
            opt_cursor += int(opt.get("duration", 60)) + 15

        return scheduled