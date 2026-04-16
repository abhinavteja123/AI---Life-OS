-- ============================================================
-- AI Life OS — Supabase Schema
-- Project: uihtedskdpspuiibbqea
--
-- HOW TO USE:
--   1. Go to supabase.com → your project → SQL Editor
--   2. Paste this entire file and click "Run"
-- ============================================================

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id          TEXT PRIMARY KEY,
    name        TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- FOL Facts (M1 NLP output — First-Order Logic predicates)
CREATE TABLE IF NOT EXISTS fol_facts (
    id          BIGSERIAL PRIMARY KEY,
    user_id     TEXT REFERENCES users(id) ON DELETE CASCADE,
    predicate   TEXT,
    subject     TEXT,
    object      TEXT,
    value       TEXT,
    session_id  TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Schedules (M3 Memory — full generated schedule per session)
CREATE TABLE IF NOT EXISTS schedules (
    id              BIGSERIAL PRIMARY KEY,
    user_id         TEXT REFERENCES users(id) ON DELETE CASCADE,
    session_id      TEXT UNIQUE,
    input_text      TEXT,
    schedule_json   TEXT,
    decisions_json  TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Behavior History (M6 RandomForest training data)
CREATE TABLE IF NOT EXISTS behavior_history (
    id                  BIGSERIAL PRIMARY KEY,
    user_id             TEXT,
    task_name           TEXT,
    mood_at_time        TEXT,
    energy_at_time      REAL,
    scheduled_duration  INTEGER,
    actual_duration     INTEGER,
    outcome             TEXT,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for fast per-user queries
CREATE INDEX IF NOT EXISTS idx_schedules_user_id     ON schedules(user_id);
CREATE INDEX IF NOT EXISTS idx_schedules_session_id  ON schedules(session_id);
CREATE INDEX IF NOT EXISTS idx_fol_facts_user_id     ON fol_facts(user_id);
CREATE INDEX IF NOT EXISTS idx_behavior_user_id      ON behavior_history(user_id);
