-- SQLite schema (reference). See db.py for SQLAlchemy models.

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fol_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    predicate TEXT,
    subject TEXT,
    object TEXT,
    value TEXT,
    session_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS behavior_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    task_name TEXT,
    mood_at_time TEXT,
    energy_at_time REAL,
    scheduled_duration INTEGER,
    actual_duration INTEGER,
    outcome TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    session_id TEXT,
    input_text TEXT,
    schedule_json TEXT,
    decisions_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
