"""
M7 · Gamification / XP Engine.

Maintains a per-user XP / level / badge system:
  - XP for completing tasks, studying during peak hours, streaks
  - Badges for achievements: "Early Bird", "Deep Focus", "7-Day Streak", etc.
  - Levels: every 100 XP = 1 level up
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# ── XP Rewards ────────────────────────────────────────────────────────────────
XP_TABLE = {
    "task_completed":         10,
    "peak_hour_study":        15,    # studied during circadian peak
    "long_focus_session":     20,    # 90+ min session completed
    "break_taken":             5,    # self-care reward
    "all_tasks_done":         50,    # 100% day completion
    "streak_day":             25,    # consecutive day bonus
    "review_srs":             10,    # spaced repetition review
}

# ── Badges ────────────────────────────────────────────────────────────────────
BADGE_DEFINITIONS: list[dict[str, Any]] = [
    {"id": "early_bird",    "name": "Early Bird 🌅",     "desc": "Studied before 9am",              "condition": "first_task_before_9am"},
    {"id": "deep_focus",    "name": "Deep Focus 🧠",     "desc": "Completed a 90+ min session",     "condition": "session_90min"},
    {"id": "streak_3",      "name": "3-Day Streak 🔥",   "desc": "Used AI Life OS 3 days in a row", "condition": "streak_3"},
    {"id": "streak_7",      "name": "7-Day Streak 🔥🔥", "desc": "7-day streak!",                   "condition": "streak_7"},
    {"id": "perfect_day",   "name": "Perfect Day ⭐",    "desc": "Completed 100% of planned tasks", "condition": "all_tasks_done"},
    {"id": "night_owl",     "name": "Night Owl 🦉",      "desc": "Studied after 10pm",              "condition": "study_after_10pm"},
    {"id": "balanced",      "name": "Balanced Life ⚖️",  "desc": "Had study + exercise + break",    "condition": "all_types_present"},
    {"id": "level_5",       "name": "Rising Star ⬆️",    "desc": "Reached Level 5",                 "condition": "level_5"},
    {"id": "level_10",      "name": "Productivity Pro 🏆","desc": "Reached Level 10",               "condition": "level_10"},
]


@dataclass
class UserGamification:
    user_id: str
    total_xp: int = 0
    level: int = 1
    streak_days: int = 0
    badges: list[str] = field(default_factory=list)
    sessions_count: int = 0


def calculate_level(xp: int) -> int:
    """Level = floor(xp / 100) + 1."""
    return max(1, xp // 100 + 1)


def award_xp(
    profile: UserGamification,
    schedule_blocks: list[dict[str, Any]],
    completed_tasks: list[str] | None = None,
) -> dict[str, Any]:
    """
    Calculate XP earned from a schedule session.
    Returns XP breakdown and any new badges.
    """
    xp_gained = 0
    breakdown: list[dict[str, Any]] = []
    new_badges: list[str] = []

    completed = set(completed_tasks or [])
    all_task_names = {b.get("task", "") for b in schedule_blocks if b.get("type") != "sleep"}

    # Base XP for using the system
    profile.sessions_count += 1

    # Task completion XP
    for block in schedule_blocks:
        task_name = block.get("task", "")
        task_type = block.get("type", "general")
        duration = block.get("duration", 0)
        start_mins = block.get("start_minutes", 0)
        start_hour = start_mins / 60.0 if start_mins else 0

        if task_name in completed or not completed:
            # If no completion data, assume all completed (demo-friendly)
            xp_gained += XP_TABLE["task_completed"]
            breakdown.append({"reason": f"Completed: {task_name}", "xp": XP_TABLE["task_completed"]})

            # Peak hour study bonus
            if task_type == "study" and 9 <= start_hour <= 12:
                xp_gained += XP_TABLE["peak_hour_study"]
                breakdown.append({"reason": f"Peak hour study: {task_name}", "xp": XP_TABLE["peak_hour_study"]})

            # Long focus session
            if duration >= 90:
                xp_gained += XP_TABLE["long_focus_session"]
                breakdown.append({"reason": f"Deep focus: {task_name} ({duration}min)", "xp": XP_TABLE["long_focus_session"]})

                if "deep_focus" not in profile.badges:
                    profile.badges.append("deep_focus")
                    new_badges.append("deep_focus")

            # Early bird
            if task_type == "study" and start_hour < 9:
                if "early_bird" not in profile.badges:
                    profile.badges.append("early_bird")
                    new_badges.append("early_bird")

            # Night owl
            if task_type == "study" and start_hour >= 22:
                if "night_owl" not in profile.badges:
                    profile.badges.append("night_owl")
                    new_badges.append("night_owl")

        # Break taken
        if task_type == "break":
            xp_gained += XP_TABLE["break_taken"]
            breakdown.append({"reason": "Self-care break", "xp": XP_TABLE["break_taken"]})

    # All tasks completed bonus
    if completed and completed >= all_task_names and len(all_task_names) >= 3:
        xp_gained += XP_TABLE["all_tasks_done"]
        breakdown.append({"reason": "Perfect day — all tasks done!", "xp": XP_TABLE["all_tasks_done"]})
        if "perfect_day" not in profile.badges:
            profile.badges.append("perfect_day")
            new_badges.append("perfect_day")

    # Balanced life badge
    types_present = {b.get("type") for b in schedule_blocks}
    if {"study", "exercise", "break"}.issubset(types_present):
        if "balanced" not in profile.badges:
            profile.badges.append("balanced")
            new_badges.append("balanced")

    # Streak
    profile.streak_days += 1
    if profile.streak_days >= 3 and "streak_3" not in profile.badges:
        profile.badges.append("streak_3")
        new_badges.append("streak_3")
        xp_gained += XP_TABLE["streak_day"]
    if profile.streak_days >= 7 and "streak_7" not in profile.badges:
        profile.badges.append("streak_7")
        new_badges.append("streak_7")
        xp_gained += XP_TABLE["streak_day"] * 2

    # Update totals
    profile.total_xp += xp_gained
    profile.level = calculate_level(profile.total_xp)

    # Level badges
    if profile.level >= 5 and "level_5" not in profile.badges:
        profile.badges.append("level_5")
        new_badges.append("level_5")
    if profile.level >= 10 and "level_10" not in profile.badges:
        profile.badges.append("level_10")
        new_badges.append("level_10")

    return {
        "xp_gained": xp_gained,
        "total_xp": profile.total_xp,
        "level": profile.level,
        "streak_days": profile.streak_days,
        "breakdown": breakdown,
        "new_badges": new_badges,
        "all_badges": profile.badges,
        "badge_definitions": [
            b for b in BADGE_DEFINITIONS if b["id"] in profile.badges
        ],
    }
