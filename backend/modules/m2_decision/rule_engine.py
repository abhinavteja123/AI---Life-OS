"""
M2 · Experta forward chaining (Unit 3: RETE / working memory).
Each rule includes FOL reading in comments — examiners can map to syllabus.
"""
from __future__ import annotations

from typing import Any

from experta import Fact, KnowledgeEngine, Rule, MATCH, P

from backend.config import (
    LOW_ENERGY_THRESHOLD,
    MANDATORY_BREAK_MINUTES,
    OVERLOAD_HOURS_TRIGGER_CSP,
    STRESSED_TASK_LIMIT,
    TIRED_WORKLOAD_CAP_HOURS,
)


class UserState(Fact):
    """Unary/binary predicates about the user: tired(user), energy(user, v)."""

    pass


class Task(Fact):
    """task(name, deadline, priority, duration, optional, type, total_hours, count)."""

    pass


class WorkloadFact(Fact):
    """Aggregate: total_hours, task_count — for global constraints."""

    pass


class Decision(Fact):
    """Inferred actions from rules."""

    pass


class LifeOSRules(KnowledgeEngine):
    """Forward chaining rules over UserState and Task facts."""

    @Rule(
        UserState(sentiment="tired"),
        Task(
            deadline=P(lambda d: d in ("tomorrow", "today", "this week")),
            name=MATCH.t,
        ),
    )
    def tired_with_upcoming_deadline(self, t):
        # FOL: tired(user) ∧ deadline_soon(task) → raise_priority(task) ∧ reduce_workload
        self.declare(
            Decision(
                action="raise_priority",
                target=t,
                reason="User is tired but has a near deadline — maximize focus on that task",
            )
        )
        self.declare(
            Decision(
                action="reduce_total_hours",
                value=TIRED_WORKLOAD_CAP_HOURS,
                reason="Tired state: cap scheduled work hours",
            )
        )

    @Rule(
        UserState(energy_level=P(lambda e: e is not None and e < LOW_ENERGY_THRESHOLD)),
        salience=10,
    )
    def low_energy_mandatory_break(self):
        # FOL: energy_low(user) → insert_break(mandatory=True)
        self.declare(
            Decision(
                action="insert_break",
                duration=MANDATORY_BREAK_MINUTES,
                mandatory=True,
                reason="Energy below threshold — mandatory short break",
            )
        )

    @Rule(
        UserState(sentiment="tired"),
        Task(name=P(lambda n: n is not None and "gym" in str(n).lower())),
    )
    def tired_gym_optional(self):
        # FOL: tired(user) ∧ planned(gym) → set_optional(gym)
        self.declare(
            Decision(
                action="set_optional",
                target="gym",
                reason="User is tired — exercise block demoted to optional",
            )
        )

    @Rule(WorkloadFact(total_hours=P(lambda h: h is not None and h > OVERLOAD_HOURS_TRIGGER_CSP)))
    def overloaded_trigger_csp(self):
        # FOL: total_workload > 6hrs → trigger_csp_solver
        self.declare(
            Decision(
                action="trigger_csp",
                reason="Task load exceeds daily cap — CSP used to fit feasible schedule",
            )
        )

    @Rule(
        UserState(sentiment="stressed"),
        WorkloadFact(task_count=P(lambda c: c is not None and c > STRESSED_TASK_LIMIT)),
    )
    def stressed_reduce_tasks(self):
        # FOL: stressed(user) ∧ task_count > 4 → limit_tasks(4)
        self.declare(
            Decision(
                action="limit_task_count",
                value=STRESSED_TASK_LIMIT,
                reason="Stressed with many tasks — limit to most critical items",
            )
        )


def _decision_to_dict(fact: Decision) -> dict[str, Any]:
    return {k: fact[k] for k in fact.keys() if k != "__factid__"}


def run_rules(
    nlp_result: dict[str, Any],
    tasks: list[dict[str, Any]],
    fol_rows: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Execute Experta rules on facts derived from NLP + tasks.
    Returns list of Decision dicts (serializable).
    """
    fol_rows = fol_rows or []
    _ = fol_rows  # reserved for future: hydrate from DB predicates
    engine = LifeOSRules()
    engine.reset()

    er = float(nlp_result.get("energy_level") or 0.5)
    se = str(nlp_result.get("sentiment") or "neutral")
    engine.declare(UserState(sentiment=se, energy_level=er))

    total_minutes = sum(int(t.get("duration", 60)) for t in tasks)
    total_hours = total_minutes / 60.0
    engine.declare(WorkloadFact(total_hours=total_hours, task_count=len(tasks)))

    for t in tasks:
        engine.declare(
            Task(
                name=t.get("name", "task"),
                deadline=str(t.get("deadline", "none")),
                priority=int(t.get("priority", 5)),
                duration=int(t.get("duration", 60)),
                optional=bool(t.get("optional", False)),
                type=str(t.get("type", "general")),
                total_hours=total_hours,
                task_count=len(tasks),
            )
        )

    engine.run()

    out: list[dict[str, Any]] = []
    for fact in engine.facts.values():
        if isinstance(fact, Decision):
            out.append(_decision_to_dict(fact))
    return out
