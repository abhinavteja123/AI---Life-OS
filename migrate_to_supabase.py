"""
migrate_to_supabase.py
======================
One-time script to migrate all existing SQLite data → Supabase PostgreSQL.

Usage:
    python migrate_to_supabase.py

Set SUPABASE_DB_URL environment variable before running:
    set SUPABASE_DB_URL=postgresql://postgres:[PASSWORD]@db.xxxx.supabase.co:5432/postgres

Or hard-code it below for one-time use.
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
SQLITE_PATH = Path(__file__).parent / "ailifeos.db"
SUPABASE_DB_URL = os.getenv("SUPABASE_DB_URL", "")

if not SUPABASE_DB_URL:
    print("❌  Set SUPABASE_DB_URL environment variable first.")
    print("    Example: set SUPABASE_DB_URL=postgresql://postgres:PASSWORD@db.xxxx.supabase.co:5432/postgres")
    raise SystemExit(1)

# ── Connect ───────────────────────────────────────────────────────────────────
try:
    from sqlalchemy import create_engine, text
    supabase_engine = create_engine(SUPABASE_DB_URL, echo=False)
    sqlite_conn = sqlite3.connect(str(SQLITE_PATH))
    sqlite_conn.row_factory = sqlite3.Row
    print(f"✅  Connected to SQLite: {SQLITE_PATH}")
    print(f"✅  Connected to Supabase PostgreSQL")
except Exception as e:
    print(f"❌  Connection failed: {e}")
    raise


def migrate_users():
    rows = sqlite_conn.execute("SELECT id, name, created_at FROM users").fetchall()
    if not rows:
        print("   users: 0 rows (skip)")
        return

    with supabase_engine.begin() as conn:
        for r in rows:
            conn.execute(text("""
                INSERT INTO users (id, name, created_at)
                VALUES (:id, :name, :created_at)
                ON CONFLICT (id) DO NOTHING
            """), {"id": r["id"], "name": r["name"], "created_at": r["created_at"]})
    print(f"   users: {len(rows)} rows migrated ✓")


def migrate_schedules():
    rows = sqlite_conn.execute(
        "SELECT user_id, session_id, input_text, schedule_json, decisions_json, created_at FROM schedules"
    ).fetchall()
    if not rows:
        print("   schedules: 0 rows (skip)")
        return

    with supabase_engine.begin() as conn:
        ok = 0
        skip = 0
        for r in rows:
            try:
                conn.execute(text("""
                    INSERT INTO schedules (user_id, session_id, input_text, schedule_json, decisions_json, created_at)
                    VALUES (:user_id, :session_id, :input_text, :schedule_json, :decisions_json, :created_at)
                    ON CONFLICT (session_id) DO NOTHING
                """), dict(r))
                ok += 1
            except Exception as e:
                skip += 1
                print(f"     skip session {r['session_id']}: {e}")
    print(f"   schedules: {ok} migrated, {skip} skipped ✓")


def migrate_fol_facts():
    rows = sqlite_conn.execute(
        "SELECT user_id, predicate, subject, object, value, session_id, created_at FROM fol_facts"
    ).fetchall()
    if not rows:
        print("   fol_facts: 0 rows (skip)")
        return

    with supabase_engine.begin() as conn:
        for r in rows:
            conn.execute(text("""
                INSERT INTO fol_facts (user_id, predicate, subject, object, value, session_id, created_at)
                VALUES (:user_id, :predicate, :subject, :object, :value, :session_id, :created_at)
            """), dict(r))
    print(f"   fol_facts: {len(rows)} rows migrated ✓")


def migrate_behavior_history():
    rows = sqlite_conn.execute(
        "SELECT user_id, task_name, mood_at_time, energy_at_time, scheduled_duration, actual_duration, outcome, created_at FROM behavior_history"
    ).fetchall()
    if not rows:
        print("   behavior_history: 0 rows (skip)")
        return

    with supabase_engine.begin() as conn:
        for r in rows:
            conn.execute(text("""
                INSERT INTO behavior_history (user_id, task_name, mood_at_time, energy_at_time, scheduled_duration, actual_duration, outcome, created_at)
                VALUES (:user_id, :task_name, :mood_at_time, :energy_at_time, :scheduled_duration, :actual_duration, :outcome, :created_at)
            """), dict(r))
    print(f"   behavior_history: {len(rows)} rows migrated ✓")


def verify():
    with supabase_engine.connect() as conn:
        n_schedules = conn.execute(text("SELECT COUNT(*) FROM schedules")).scalar()
        n_users = conn.execute(text("SELECT COUNT(*) FROM users")).scalar()
        n_facts = conn.execute(text("SELECT COUNT(*) FROM fol_facts")).scalar()
        n_behavior = conn.execute(text("SELECT COUNT(*) FROM behavior_history")).scalar()
    print(f"\n📊  Supabase verification:")
    print(f"   users:            {n_users}")
    print(f"   schedules:        {n_schedules}")
    print(f"   fol_facts:        {n_facts}")
    print(f"   behavior_history: {n_behavior}")


if __name__ == "__main__":
    print("\n🚀  AI Life OS — SQLite → Supabase Migration")
    print("=" * 48)

    print("\n📦  Migrating tables...")
    migrate_users()
    migrate_schedules()
    migrate_fol_facts()
    migrate_behavior_history()

    print("\n✅  Migration complete!")
    verify()

    sqlite_conn.close()
    print("\n💡  Next steps:")
    print("    1. Update .env:  DATABASE_URL=postgresql://...")
    print("    2. Restart backend: python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000")
    print("    3. All NEW schedules will now save to Supabase automatically.")
