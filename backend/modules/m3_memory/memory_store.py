"""
M3 Memory Store — Dual-mode: Supabase REST API (cloud) + SQLite fallback (local).

Priority:
  1. SUPABASE_URL + SUPABASE_SERVICE_KEY → writes to Supabase via HTTPS (port 443, never blocked)
  2. DATABASE_URL → SQLite local fallback (always works)
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from typing import Any

# ── CRITICAL: import config FIRST to load .env before reading env vars ────────
import backend.config  # noqa: F401  — triggers dotenv loading

# ── Supabase REST client (uses HTTPS, no PostgreSQL port needed) ──────────────
_SUPABASE_URL = os.getenv("SUPABASE_URL", os.getenv("VITE_SUPABASE_URL", ""))
_SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY", os.getenv("SUPABASE_ANON_KEY", os.getenv("VITE_SUPABASE_ANON_KEY", "")))
_USE_SUPABASE = bool(_SUPABASE_URL and _SUPABASE_KEY)

if _USE_SUPABASE:
    try:
        from supabase import create_client as _create_sb_client
        _sb = _create_sb_client(_SUPABASE_URL, _SUPABASE_KEY)
        print(f"[M3] Supabase REST client active ({_SUPABASE_URL[:40]}...)")
    except Exception as _e:
        print(f"[M3] Supabase client init failed: {_e} -- falling back to SQLite")
        _USE_SUPABASE = False
        _sb = None
else:
    _sb = None
    print("[M3] Using SQLite local storage (no Supabase env vars found)")

# ── SQLite fallback (SQLAlchemy) ──────────────────────────────────────────────
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.db import SessionLocal, init_db
from backend.database.models_orm import BehaviorHistoryORM, FolFactORM, ScheduleORM, UserORM


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _sb_insert(table: str, data: dict) -> bool:
    """Insert a row via Supabase REST API. Returns True on success."""
    if not _USE_SUPABASE or _sb is None:
        return False
    try:
        _sb.table(table).insert(data).execute()
        return True
    except Exception as e:
        print(f"[M3] Supabase insert to {table} failed: {e}")
        return False


def _sb_select(table: str, user_id: str, limit: int = 200, order_col: str = "id") -> list[dict]:
    """Select rows via Supabase REST API."""
    if not _USE_SUPABASE or _sb is None:
        return []
    try:
        r = (
            _sb.table(table)
            .select("*")
            .eq("user_id", user_id)
            .order(order_col, desc=True)
            .limit(limit)
            .execute()
        )
        return r.data or []
    except Exception as e:
        print(f"[M3] Supabase select from {table} failed: {e}")
        return []


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════════════════════════════════════════════

def ensure_user(session: Session, user_id: str, name: str | None = None) -> None:
    row = session.get(UserORM, user_id)
    if row is None:
        session.add(UserORM(id=user_id, name=name or user_id))
        session.commit()


def new_session_id() -> str:
    return str(uuid.uuid4())


# ── FOL Facts ─────────────────────────────────────────────────────────────────

def save_fol_facts(user_id: str, session_id: str, nlp_result: dict[str, Any]) -> None:
    now = datetime.utcnow().isoformat()
    facts = [
        {"user_id": user_id, "predicate": "sentiment",    "subject": user_id, "object": None, "value": str(nlp_result.get("sentiment")),    "session_id": session_id, "created_at": now},
        {"user_id": user_id, "predicate": "energy_level", "subject": user_id, "object": None, "value": str(nlp_result.get("energy_level")), "session_id": session_id, "created_at": now},
        {"user_id": user_id, "predicate": "intent",       "subject": user_id, "object": None, "value": str(nlp_result.get("intent")),       "session_id": session_id, "created_at": now},
    ]

    if _USE_SUPABASE:
        # Ensure user exists in Supabase
        try:
            _sb.table("users").upsert({"id": user_id, "name": user_id}).execute()
        except Exception:
            pass
        for fact in facts:
            _sb_insert("fol_facts", fact)
    else:
        init_db()
        with SessionLocal() as session:
            ensure_user(session, user_id)
            for f in facts:
                session.add(FolFactORM(
                    user_id=user_id, predicate=f["predicate"], subject=f["subject"],
                    object=f["object"], value=f["value"], session_id=session_id,
                ))
            session.commit()


def load_fol_facts(user_id: str) -> list[dict[str, Any]]:
    if _USE_SUPABASE:
        rows = _sb_select("fol_facts", user_id, limit=200)
        return [{"predicate": r.get("predicate"), "subject": r.get("subject"),
                 "object": r.get("object"), "value": r.get("value"),
                 "session_id": r.get("session_id")} for r in rows]

    init_db()
    with SessionLocal() as session:
        q = select(FolFactORM).where(FolFactORM.user_id == user_id).order_by(FolFactORM.id.desc()).limit(200)
        rows = session.execute(q).scalars().all()
        return [{"predicate": r.predicate, "subject": r.subject, "object": r.object,
                 "value": r.value, "session_id": r.session_id} for r in rows]


# ── Schedules ─────────────────────────────────────────────────────────────────

def save_schedule(
    user_id: str,
    session_id: str,
    input_text: str,
    schedule: list[dict[str, Any]],
    decisions: list[dict[str, Any]],
) -> None:
    now = datetime.utcnow().isoformat()

    if _USE_SUPABASE:
        try:
            _sb.table("users").upsert({"id": user_id, "name": user_id}).execute()
        except Exception:
            pass
        _sb_insert("schedules", {
            "user_id": user_id,
            "session_id": session_id,
            "input_text": input_text,
            "schedule_json": json.dumps(schedule),
            "decisions_json": json.dumps(decisions),
            "created_at": now,
        })
    else:
        init_db()
        with SessionLocal() as session:
            ensure_user(session, user_id)
            session.add(ScheduleORM(
                user_id=user_id,
                session_id=session_id,
                input_text=input_text,
                schedule_json=json.dumps(schedule),
                decisions_json=json.dumps(decisions),
                created_at=datetime.utcnow(),
            ))
            session.commit()


def get_schedules_for_user(user_id: str) -> list[dict[str, Any]]:
    if _USE_SUPABASE:
        rows = _sb_select("schedules", user_id, limit=50)
        return [
            {
                "session_id": r.get("session_id"),
                "input_text": r.get("input_text"),
                "schedule": json.loads(r.get("schedule_json") or "[]"),
                "decisions": json.loads(r.get("decisions_json") or "[]"),
                "created_at": r.get("created_at"),
            }
            for r in rows
        ]

    init_db()
    with SessionLocal() as session:
        q = select(ScheduleORM).where(ScheduleORM.user_id == user_id).order_by(ScheduleORM.id.desc()).limit(50)
        rows = session.execute(q).scalars().all()
        return [
            {
                "session_id": r.session_id,
                "input_text": r.input_text,
                "schedule": json.loads(r.schedule_json or "[]"),
                "decisions": json.loads(r.decisions_json or "[]"),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]


def get_schedule_by_session(session_id: str) -> dict[str, Any] | None:
    if _USE_SUPABASE:
        try:
            r = _sb.table("schedules").select("*").eq("session_id", session_id).limit(1).execute()
            if r.data:
                row = r.data[0]
                return {
                    "session_id": row.get("session_id"),
                    "user_id": row.get("user_id"),
                    "input_text": row.get("input_text"),
                    "schedule": json.loads(row.get("schedule_json") or "[]"),
                    "decisions": json.loads(row.get("decisions_json") or "[]"),
                }
        except Exception as e:
            print(f"[M3] Supabase get_schedule_by_session failed: {e}")
        return None

    init_db()
    with SessionLocal() as session:
        q = select(ScheduleORM).where(ScheduleORM.session_id == session_id).limit(1)
        r = session.execute(q).scalars().first()
        if not r:
            return None
        return {
            "session_id": r.session_id,
            "user_id": r.user_id,
            "input_text": r.input_text,
            "schedule": json.loads(r.schedule_json or "[]"),
            "decisions": json.loads(r.decisions_json or "[]"),
        }


# ── Behavior History ──────────────────────────────────────────────────────────

def load_user_history(user_id: str) -> list[dict[str, Any]]:
    if _USE_SUPABASE:
        rows = _sb_select("behavior_history", user_id, limit=500)
        return [{"task_name": r.get("task_name"), "mood_at_time": r.get("mood_at_time"),
                 "energy_at_time": r.get("energy_at_time"), "scheduled_duration": r.get("scheduled_duration"),
                 "outcome": r.get("outcome")} for r in rows]

    init_db()
    with SessionLocal() as session:
        q = (select(BehaviorHistoryORM)
             .where(BehaviorHistoryORM.user_id == user_id)
             .order_by(BehaviorHistoryORM.id.desc()).limit(500))
        rows = session.execute(q).scalars().all()
        return [{"task_name": r.task_name, "mood_at_time": r.mood_at_time,
                 "energy_at_time": r.energy_at_time, "scheduled_duration": r.scheduled_duration,
                 "outcome": r.outcome} for r in rows]


def record_behavior(
    user_id: str, task_name: str, mood: str, energy: float,
    scheduled_duration: int, outcome: str,
) -> None:
    if _USE_SUPABASE:
        _sb_insert("behavior_history", {
            "user_id": user_id, "task_name": task_name, "mood_at_time": mood,
            "energy_at_time": energy, "scheduled_duration": scheduled_duration,
            "outcome": outcome, "created_at": datetime.utcnow().isoformat(),
        })
    else:
        init_db()
        with SessionLocal() as session:
            ensure_user(session, user_id)
            session.add(BehaviorHistoryORM(
                user_id=user_id, task_name=task_name, mood_at_time=mood,
                energy_at_time=energy, scheduled_duration=scheduled_duration,
                actual_duration=None, outcome=outcome,
            ))
            session.commit()


# ── User Preferences ──────────────────────────────────────────────────────────

DEFAULT_PREFERENCES: dict[str, Any] = {
    "wake_hour": 8,
    "sleep_hour": 23,
    "study_duration": 90,        # minutes per block
    "exercise_duration": 60,     # minutes
    "break_duration": 20,        # minutes
    "break_frequency": 90,       # take break every N minutes
    "peak_energy": "morning",    # morning | afternoon | evening | night
    "lunch_hour": 13,            # auto-block lunch at this hour (0 = disabled)
    "study_strategy": "deep",    # deep | pomodoro
    "pomodoro_work": 25,         # minutes of work per pomodoro
    "pomodoro_break": 5,         # minutes of break per pomodoro
    "hard_tasks_first": True,    # schedule difficult tasks during peak hours
    "max_tasks_per_day": 8,      # cap to avoid overwhelm
    "weekend_relaxed": True,     # gentler scheduling on weekends
    "fixed_tasks": [],           # list of {name, hour, minute, duration}
    "onboarding_done": False,
}


def get_preferences(user_id: str) -> dict[str, Any]:
    """Load user preferences. Returns defaults merged with saved values."""
    saved: dict[str, Any] = {}

    if _USE_SUPABASE and _sb:
        try:
            r = (
                _sb.table("user_preferences")
                .select("*")
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
            if r.data:
                saved = r.data[0]
        except Exception as e:
            print(f"[M3] Supabase get_preferences failed: {e}")

    # Merge: saved values override defaults
    merged = dict(DEFAULT_PREFERENCES)
    for key in DEFAULT_PREFERENCES:
        if key in saved and saved[key] is not None:
            merged[key] = saved[key]
    return merged


def save_preferences(user_id: str, prefs: dict[str, Any]) -> bool:
    """Save user preferences (upsert)."""
    if _USE_SUPABASE and _sb:
        try:
            # Ensure user exists
            _sb.table("users").upsert({"id": user_id, "name": user_id}).execute()
            # Upsert preferences
            row = {"user_id": user_id, **{k: prefs.get(k, v) for k, v in DEFAULT_PREFERENCES.items()}}
            _sb.table("user_preferences").upsert(row, on_conflict="user_id").execute()
            return True
        except Exception as e:
            print(f"[M3] Supabase save_preferences failed: {e}")
            return False
    return False

