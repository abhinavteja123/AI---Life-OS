"""
Persistent storage for Gamification (XP/streaks/badges) and SRS (review cards).
Saves to JSON files in the project data directory so state survives restarts.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.config import PROJECT_ROOT

_DATA_DIR = PROJECT_ROOT / "user_data"
_DATA_DIR.mkdir(exist_ok=True)


# ── Gamification ──────────────────────────────────────────────────────────────

def _gam_path(user_id: str) -> Path:
    safe = user_id.replace("/", "_").replace("\\", "_")
    return _DATA_DIR / f"gam_{safe}.json"


def load_gamification(user_id: str) -> dict[str, Any]:
    """Load saved gamification state or return defaults."""
    p = _gam_path(user_id)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "user_id": user_id,
        "total_xp": 0,
        "level": 1,
        "streak_days": 0,
        "badges": [],
        "sessions_count": 0,
        "last_session_date": None,
    }


def save_gamification(user_id: str, state: dict[str, Any]) -> None:
    """Persist gamification state to disk."""
    state["saved_at"] = datetime.utcnow().isoformat()
    _gam_path(user_id).write_text(
        json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# ── SRS Cards ─────────────────────────────────────────────────────────────────

def _srs_path(user_id: str) -> Path:
    safe = user_id.replace("/", "_").replace("\\", "_")
    return _DATA_DIR / f"srs_{safe}.json"


def load_srs_cards(user_id: str) -> dict[str, Any]:
    """Load saved SRS cards dict keyed by topic name."""
    p = _srs_path(user_id)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_srs_cards(user_id: str, cards_data: dict[str, Any]) -> None:
    """Persist SRS cards to disk."""
    _srs_path(user_id).write_text(
        json.dumps(cards_data, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
