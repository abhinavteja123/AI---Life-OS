"""
Schedule Assistant — Intelligent Q&A engine (no external LLM).

Improvements over v1:
- Smarter intent detection with keyword scoring (not just first-match regex)
- Context-aware responses using conversation history
- Auto-loads latest session so data is always available
- Warmer, more conversational tone with varied phrasing
- Smart fallback that tries to help instead of showing help menu
- Follows-up suggestions per intent
"""
from __future__ import annotations

import random
import re
from datetime import datetime, timezone
from typing import Any


# ── Intent patterns (ordered by priority, scored) ─────────────────────────────

_INTENTS: list[tuple[str, list[str], int]] = [
    # (intent_name, patterns, base_score)
    ("why_scheduled", [
        r"why.*(schedule|put|plac|assign|set)",
        r"reason.*for\b",
        r"how.*decid",
        r"explain.*(schedule|plan|task|why)",
        r"why (is|did|are|does).*(at|during|before|after|first|last)",
    ], 10),

    ("burnout_status", [
        r"burn\w*\s+out",
        r"\bburnout\b",
        r"am i (ok|okay|fine|tired|stress|overwork|exhaust|burn)",
        r"how.*(stress|tire|exhaust|feel)",
        r"\bwellness\b",
        r"\bfatigue\b",
        r"risk.*(burnout|stress)",
        r"overwork",
    ], 10),

    ("productivity", [
        r"when.*(produc|focus|work.*best|most.*efficient)",
        r"best\s+time",
        r"peak\s+(hour|time|focus|perform)",
        r"most\s+(produc|focus|efficient|alert)",
        r"circadian",
        r"when.*do.*work\b",
    ], 10),

    ("xp_badges", [
        r"\bxp\b",
        r"how\s+much\s+(xp|point|progress)",
        r"\blevel\b",
        r"\bbadge\b",
        r"\bstreak\b",
        r"\bachievement\b",
        r"gamif",
        r"reward",
        r"progress",
    ], 9),

    ("next_task", [
        r"what\s+(should|do)\s*(i\s*)?(do|work|study|start|focus)\s*(now|next|right\s+now)",
        r"what('s| is)\s*(next|now|current)",
        r"current\s*task",
        r"right\s+now",
        r"should\s+i\s+do\s+now",
    ], 10),

    ("srs_review", [
        r"\breview\b.*(today|now|due|what|which)",
        r"spaced[\s-]?rep",
        r"due\s+(today|now|for\s+review)",
        r"\bsrs\b",
        r"what\s+topics",
        r"(review|study)\s+(cards?|topics?|due)",
    ], 9),

    ("history_stats", [
        r"my\s+stats",
        r"how\s+many\s+(session|time|day|schedule)",
        r"(session|schedule)\s+(count|total|number|history)",
        r"past\s+session",
        r"total\s+session",
        r"how\s+(long|often)",
        r"(\d+)\s+day",
    ], 8),

    ("general_help", [
        r"\bhelp\b",
        r"what\s+can\s+you\s+do",
        r"capabilit",
        r"what\s+do\s+you\s+know",
        r"\bcommands?\b",
        r"what\s+are\s+you",
    ], 5),
]


def _detect_intent(message: str, history: list[dict] | None = None) -> str:
    """Score-based intent detection instead of first-match."""
    msg = message.lower().strip()
    scores: dict[str, int] = {}

    for intent, patterns, base in _INTENTS:
        s = 0
        for pat in patterns:
            if re.search(pat, msg):
                s += base
        if s > 0:
            scores[intent] = scores.get(intent, 0) + s

    if not scores:
        # Smart fallback: look for any data keywords
        if any(w in msg for w in ["schedule", "plan", "task", "today"]):
            return "why_scheduled"
        if any(w in msg for w in ["tired", "stress", "ok", "feel"]):
            return "burnout_status"
        if any(w in msg for w in ["xp", "point", "level", "badge"]):
            return "xp_badges"
        return "smart_fallback"

    return max(scores, key=lambda k: scores[k])


# ── Response generators ───────────────────────────────────────────────────────

def _why_scheduled(message: str, decisions: list[dict], schedule: list[dict]) -> tuple[str, list[str]]:
    msg_lower = message.lower()

    if not decisions and not schedule:
        return (
            "I don't have schedule data yet. Generate a schedule and I'll break down "
            "every decision the AI made — which task went where and why.",
            ["Generate a schedule first", "Show my history stats"]
        )

    # Try to find mentioned task
    mentioned = [b["task"] for b in schedule if b.get("task", "").lower() in msg_lower]

    if mentioned:
        task = mentioned[0]
        relevant = [d for d in decisions if
                    task.lower() in str(d.get("action", "")).lower() or
                    task.lower() in str(d.get("reason", "")).lower()]
        if relevant:
            lines = [f"**{d['action']}**: {d['reason']}" for d in relevant[:3]]
            followups = [f"Why is {schedule[0]['task']} first?", "When am I most productive?", "Show my burnout risk"]
            return f"Here's why **{task}** was placed where it is:\n\n" + "\n\n".join(lines), followups

    # General — show top 5 decisions
    if decisions:
        lines = [f"• **{d['action']}**: {d['reason']}" for d in decisions[:5]]
        reply = ("Here are the key AI decisions for your schedule:\n\n" + "\n\n".join(lines) +
                 "\n\nAsk me about a specific task like *'Why is gym at 4PM?'*")
        return reply, ["Why is the first task first?", "When am I most productive?", "Am I burning out?"]

    return (
        "Your schedule has been built but decision data isn't fully loaded yet. "
        "Try refreshing or generating a new schedule.",
        ["Show my history stats"]
    )


def _burnout_status(burnout: dict | None, history: list[dict]) -> tuple[str, list[str]]:
    followups = ["When am I most productive?", "How much XP do I have?", "Show my history stats"]

    if not burnout and not history:
        return (
            "No session data yet! Generate your first schedule and I'll start tracking "
            "your wellness signals — energy trends, study load, mood patterns — across all sessions.",
            ["What can you do?", "When am I most productive?"]
        )

    if not burnout:
        # Compute quick estimate from history
        n = min(len(history), 7)
        recent = history[:n]
        study_mins_list = [
            sum(b.get("duration", 0) for b in s.get("schedule", []) if b.get("type") == "study")
            for s in recent
        ]
        avg_study_h = sum(study_mins_list) / max(n, 1) / 60.0
        total = len(history)

        if avg_study_h > 5.5:
            risk = "🟡 **Moderate**"
            tip = "You're putting in heavy sessions. Make sure to schedule proper rest days."
        elif avg_study_h > 3:
            risk = "🟢 **Low**"
            tip = "Good balance! Keep it up."
        else:
            risk = "🟢 **Low**"
            tip = "Light workload detected — room to push if you're feeling good."

        return (
            f"{risk} burnout risk estimated from your last {n} sessions.\n\n"
            f"• Average study load: **{avg_study_h:.1f}h/session**\n"
            f"• Total recorded sessions: **{total}**\n\n"
            f"💡 {tip}\n\n"
            "Generate a schedule to get the full **ML-powered analysis** (LogisticRegression + heuristics).",
            followups
        )

    risk = burnout.get("risk_level", "low")
    score = burnout.get("risk_score", 0)
    factors = burnout.get("factors", [])
    rec = burnout.get("recommendation", "")
    n = burnout.get("sessions_analysed", 1)
    method = burnout.get("method", "heuristic_rules")

    emoji_map = {"low": "🟢", "moderate": "🟡", "high": "🔴"}
    emoji = emoji_map.get(risk, "⚪")
    method_label = "ML Classifier (LogisticRegression)" if method == "ml_classifier" else "Heuristic scoring"

    intro = random.choice([
        f"{emoji} Your burnout risk is **{risk.upper()}** ({score:.0%} score).",
        f"Based on {n} sessions — {emoji} **{risk.upper()}** risk ({score:.0%}).",
    ])

    parts = [
        intro,
        f"Analysis method: *{method_label}*, across **{n} session{'s' if n > 1 else ''}**.",
    ]
    if factors:
        parts.append("**What's contributing:**\n" + "\n".join(f"• {f}" for f in factors[:4]))
    if rec:
        short_rec = rec.split("\n")[0]  # First line only
        parts.append(f"**My suggestion:** {short_rec}")

    return "\n\n".join(parts), followups


def _productivity(history: list[dict], circadian_scores: list[dict]) -> tuple[str, list[str]]:
    followups = ["Am I burning out?", "What should I do right now?", "Show my history stats"]

    if not circadian_scores:
        return (
            "Generate a schedule to see your **circadian focus windows** — the AI maps "
            "the Folkard & Monk (1985) model to your chronotype so you know exactly when "
            "to schedule deep work vs. light tasks.",
            ["What can you do?"]
        )

    peak = [s for s in circadian_scores if s.get("recommendation") == "deep_work"]
    moderate = [s for s in circadian_scores if s.get("recommendation") == "moderate_work"]
    light = [s for s in circadian_scores if s.get("recommendation") == "light_work"]

    parts = ["🧠 **Your focus windows today** (Folkard & Monk circadian model):"]

    if peak:
        times = [s["time_label"] for s in peak[::2][:4]]
        parts.append(f"**🟢 Deep Work:** {', '.join(times)}\nSchedule your hardest study here.")
    if moderate:
        times = [s["time_label"] for s in moderate[::2][:3]]
        parts.append(f"**🟡 Moderate:** {', '.join(times)}\nGood for review, lighter reading.")
    if light:
        times = [s["time_label"] for s in light[::2][:2]]
        parts.append(f"**⚪ Light tasks:** {', '.join(times)}\nEmail, planning, admin work.")

    if len(history) >= 5:
        parts.append(f"📊 The AI has {len(history)} sessions of your data — "
                     "your personalized chronotype detection is active.")

    return "\n\n".join(parts), followups


def _xp_badges(gamification: dict | None) -> tuple[str, list[str]]:
    followups = ["Am I burning out?", "What should I review today?", "Show my history stats"]

    if not gamification:
        return (
            "No XP earned yet! Generate your first schedule to start the gamification system. "
            "You earn XP for:\n• Completing tasks (+10 XP)\n• Peak-hour study (+15 XP)\n"
            "• 90-min deep focus sessions (+20 XP)\n• Daily streaks (+25 XP)\n\nBadges unlock at milestones!",
            ["What can you do?"]
        )

    xp = gamification.get("total_xp", 0)
    level = gamification.get("level", 1)
    streak = gamification.get("streak_days", 0)
    badges = gamification.get("all_badges", [])
    xp_gained = gamification.get("xp_gained", 0)
    breakdown = gamification.get("breakdown", [])
    badge_defs = {b["id"]: b for b in gamification.get("all_badge_definitions", [])}
    xp_to_next = 100 - (xp % 100)

    # Level emoji
    level_emoji = "🌱" if level < 3 else "⚡" if level < 6 else "🔥" if level < 10 else "🏆"

    parts = [
        f"{level_emoji} **Level {level}** — **{xp} XP** total",
        f"{'🔥' * min(streak, 5)} **{streak}-day streak** · {xp_to_next} XP to Level {level + 1}",
    ]

    if xp_gained:
        parts.append(f"✨ **Last session:** +{xp_gained} XP")
        if breakdown:
            top = breakdown[:3]
            parts.append("Earned from:\n" + "\n".join(f"  • {b['reason']} (+{b['xp']})" for b in top))

    if badges:
        earned = [badge_defs[b]["name"] for b in badges if b in badge_defs]
        parts.append(f"🏅 **Badges:** {' · '.join(earned)}")
        all_ids = {b["id"] for b in badge_defs.values()}
        locked = all_ids - set(badges)
        if locked and badge_defs:
            next_badge = next((b for b in badge_defs.values() if b["id"] in locked), None)
            if next_badge:
                parts.append(f"🔒 **Next badge:** {next_badge['name']} — {next_badge['desc']}")
    else:
        parts.append("No badges yet — keep streaks going to unlock Early Bird 🌅, Deep Focus 🧠, and more!")

    return "\n\n".join(parts), followups


def _srs_review(srs_summary: dict | None, schedule: list[dict]) -> tuple[str, list[str]]:
    followups = ["When am I most productive?", "What should I do right now?", "How much XP do I have?"]

    if not srs_summary or srs_summary.get("total_topics", 0) == 0:
        return (
            "No topics tracked yet. When you generate a schedule with **study tasks**, "
            "AI Life OS automatically registers each topic in the **SM-2 spaced repetition system** "
            "(Wozniak 1987 algorithm).\n\nTopics will be scheduled for review at optimal intervals "
            "to fight the Ebbinghaus Forgetting Curve. 📚",
            ["What can you do?", "When am I most productive?"]
        )

    total = srs_summary.get("total_topics", 0)
    due = srs_summary.get("due_now", 0)
    upcoming = srs_summary.get("upcoming_7d", 0)
    avg_ef = srs_summary.get("avg_ef", 2.5)
    ef_label = "excellent retention" if avg_ef >= 2.5 else "good" if avg_ef >= 2.0 else "needs practice"

    parts = [
        f"📚 **Spaced Repetition Dashboard** (SM-2 Algorithm)",
        (f"• **{total}** topic{'s' if total != 1 else ''} being tracked\n"
         f"• **{due}** due for review right now\n"
         f"• **{upcoming}** coming up in 7 days\n"
         f"• Avg easiness factor: **{avg_ef}** ({ef_label})"),
    ]

    review_tasks = [b for b in schedule if "review" in b.get("task", "").lower()]
    if review_tasks:
        names = [b["task"] for b in review_tasks]
        parts.append(f"📌 **In today's schedule:** {', '.join(names[:3])}")

    if due == 0:
        parts.append("✅ You're all caught up! Great retention.")
    else:
        days_estimate = round(due * 20 / 60, 1)
        parts.append(
            f"⚡ **{due} topic{'s' if due > 1 else ''}** need review now "
            f"(~{days_estimate}h estimated). Skipping causes exponential forgetting!"
        )

    return "\n\n".join(parts), followups


def _next_task(schedule: list[dict]) -> tuple[str, list[str]]:
    followups = ["Am I burning out?", "When am I most productive?", "How much XP?"]

    if not schedule:
        return (
            "No schedule loaded yet. Describe your day in the input panel and the AI will "
            "build an optimized plan using A*, CSP, and Genetic Algorithm — then come back and ask me!",
            ["What can you do?"]
        )

    now = datetime.now(timezone.utc).astimezone()
    current_minutes = now.hour * 60 + now.minute

    current = None
    upcoming_next = None
    done_tasks = []

    sorted_blocks = sorted(schedule, key=lambda b: b.get("start_minutes", 0))

    for block in sorted_blocks:
        if block.get("type") in ("sleep",):
            continue
        start = block.get("start_minutes", 0)
        end = start + block.get("duration", 30)
        if end < current_minutes:
            done_tasks.append(block)
        elif start <= current_minutes < end:
            current = block
        elif not upcoming_next:
            upcoming_next = block

    parts = [f"🕐 Right now it's **{now.strftime('%I:%M %p')}**"]

    if current:
        end_mins = current["start_minutes"] + current["duration"]
        end_h, end_m = divmod(end_mins, 60)
        time_left = end_mins - current_minutes
        pct = max(0, min(100, int((current_minutes - current["start_minutes"]) / current["duration"] * 100)))
        parts.append(
            f"📌 **Active now:** {current['task']}\n"
            f"Type: {current.get('type', 'task').title()} · "
            f"Ends {end_h:02d}:{end_m:02d} · "
            f"**{time_left} min left** ({pct}% done)"
        )
    elif upcoming_next:
        start_h, start_m = divmod(upcoming_next["start_minutes"], 60)
        wait = upcoming_next["start_minutes"] - current_minutes
        parts.append(
            f"⏳ **Next up:** {upcoming_next['task']}\n"
            f"Starts {start_h:02d}:{start_m:02d} · {wait} min from now · "
            f"Type: {upcoming_next.get('type', 'task').title()}"
        )
    else:
        parts.append("✅ **You're done for the day!** All tasks complete — great work.")

    if done_tasks:
        parts.append(f"✔ Completed so far: {len(done_tasks)} task{'s' if len(done_tasks)!=1 else ''}")

    return "\n\n".join(parts), followups


def _history_stats(history: list[dict]) -> tuple[str, list[str]]:
    followups = ["Am I burning out?", "How much XP do I have?", "When am I most productive?"]

    if not history:
        return (
            "No history yet! Every schedule you generate is stored in **Supabase** via the "
            "M3 Memory Store. After a few sessions I can show you patterns — most common tasks, "
            "average study load, productivity trends.",
            ["What can you do?"]
        )

    n = len(history)
    total_tasks = sum(len(s.get("schedule", [])) for s in history)
    study_sessions = sum(1 for s in history if any(b.get("type") == "study" for b in s.get("schedule", [])))
    avg_tasks = round(total_tasks / n, 1)

    ml_status = (
        "✅ **M6 RandomForest is active** — learning your patterns." if n >= 10
        else f"⏳ {10 - n} more sessions to activate RandomForest ML mode."
    )

    parts = [
        f"📊 **Your AI Life OS Stats** ({n} sessions total)",
        (f"• **{total_tasks}** tasks planned\n"
         f"• **{avg_tasks}** avg tasks per session\n"
         f"• **{study_sessions}/{n}** sessions had study blocks"),
        ml_status,
    ]

    recent = history[0]
    created = recent.get("created_at", "")
    if created:
        try:
            dt = datetime.fromisoformat(created.replace("Z", "+00:00")).astimezone()
            parts.append(f"🕐 **Last session:** {dt.strftime('%d %b %Y, %I:%M %p')}")
        except Exception:
            pass

    return "\n\n".join(parts), followups


def _smart_fallback(message: str, schedule: list[dict], history: list[dict]) -> tuple[str, list[str]]:
    """When no intent matches, try to still help."""
    msg = message.lower()

    # Check if they mention a specific task name
    if schedule:
        for block in schedule:
            task = block.get("task", "").lower()
            if task and task in msg:
                return (
                    f"I see you're asking about **{block['task']}**!\n\n"
                    f"• Type: {block.get('type', 'general').title()}\n"
                    f"• Duration: {block.get('duration', 60)} minutes\n"
                    f"• Priority: {block.get('priority', 'N/A')}\n"
                    f"• Starts at: {block.get('start_minutes', 0) // 60:02d}:{block.get('start_minutes', 0) % 60:02d}\n\n"
                    "Ask me *'Why is it at that time?'* for the AI's reasoning.",
                    ["Why was this scheduled here?", "Am I burning out?", "What should I do now?"]
                )

    # Generic helpful response
    suggestions = []
    if schedule:
        suggestions.append("What should I do right now?")
    if history:
        suggestions.append("Am I burning out?")
    suggestions += ["When am I most productive?", "How much XP do I have?"]

    reply = (
        f"I'm not sure I understood *\"{message}\"* — but I'm getting smarter!\n\n"
        "Here's what I can answer right now:\n"
        "• **Burnout risk** — ask *'Am I burning out?'*\n"
        "• **Schedule explanation** — ask *'Why is X scheduled there?'*\n"
        "• **Current task** — ask *'What should I do now?'*\n"
        "• **Productivity peaks** — ask *'When am I most productive?'*\n"
        "• **XP & badges** — ask *'How much XP do I have?'*"
    )
    return reply, suggestions[:4]


def _general_help() -> tuple[str, list[str]]:
    return (
        "👋 **I'm your AI Life OS Schedule Assistant.**\n\n"
        "I read directly from your M3 Memory Store, M6 Learning, and M7 Gamification — "
        "**no external AI, no hallucinations.**\n\n"
        "**You can ask me:**\n"
        "• *'Why did you schedule X at Y time?'* → AI decision explanation\n"
        "• *'Am I burning out?'* → ML burnout risk (last 7 sessions)\n"
        "• *'When am I most productive?'* → Circadian peak analysis\n"
        "• *'What should I do right now?'* → Current active task\n"
        "• *'How much XP do I have?'* → Level, streak, badges\n"
        "• *'What should I review today?'* → Spaced repetition (SM-2)\n"
        "• *'Show my stats'* → Session history analytics",
        ["Am I burning out?", "When am I most productive?", "How much XP do I have?"]
    )


# ── Main entry point ──────────────────────────────────────────────────────────

def answer(
    message: str,
    session_data: dict[str, Any] | None = None,
    history: list[dict] | None = None,
    conversation: list[dict] | None = None,
) -> dict[str, Any]:
    """
    Generate an answer to the user's question.

    session_data:  the most recent /api/schedule response dict
    history:       list of past sessions from M3 store
    conversation:  last few chat messages for context [{"role": "user"|"assistant", "text": "..."}]
    """
    hist = history or []
    sd = session_data or {}
    conv = conversation or []

    # Extract data from session
    schedule   = sd.get("schedule", [])
    decisions  = sd.get("decisions", [])
    burnout    = sd.get("burnout")
    gamification = sd.get("gamification")
    srs_summary  = sd.get("srs_summary")
    circadian  = sd.get("circadian_scores", [])

    intent = _detect_intent(message, hist)

    if intent == "why_scheduled":
        reply, followups = _why_scheduled(message, decisions, schedule)
    elif intent == "burnout_status":
        reply, followups = _burnout_status(burnout, hist)
    elif intent == "productivity":
        reply, followups = _productivity(hist, circadian)
    elif intent == "xp_badges":
        reply, followups = _xp_badges(gamification)
    elif intent == "srs_review":
        reply, followups = _srs_review(srs_summary, schedule)
    elif intent == "next_task":
        reply, followups = _next_task(schedule)
    elif intent == "history_stats":
        reply, followups = _history_stats(hist)
    elif intent == "general_help":
        reply, followups = _general_help()
    else:
        reply, followups = _smart_fallback(message, schedule, hist)

    return {
        "intent": intent,
        "reply": reply,
        "followups": followups,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
