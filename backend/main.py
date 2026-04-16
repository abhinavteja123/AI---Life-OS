"""
FastAPI entrypoint — AI Life OS API (M1–M7 pipeline).
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.database.db import init_db
from backend.models import FeedbackRequest, HealthResponse, ScheduleRequest
from backend.modules.m3_memory.memory_store import (
    get_schedule_by_session,
    get_schedules_for_user,
    new_session_id,
    record_behavior,
    get_preferences,
    save_preferences,
)
from backend.modules.m4_search_csp.circadian_model import focus_scores, detect_chronotype
from backend.modules.m5_planner.knowledge_graph import KnowledgeGraph
from backend.modules.m5_planner.multi_day_planner import propagate_deadline, summary as md_summary
from backend.modules.m6_learning.burnout_detector import assess_burnout
from backend.modules.m7_gamification.xp_engine import UserGamification, award_xp, BADGE_DEFINITIONS
from backend.modules.m7_gamification.persistence import (
    load_gamification, save_gamification,
    load_srs_cards, save_srs_cards,
)
from backend.modules.m7_srs.spaced_repetition import SpacedRepetitionEngine, ReviewCard
from backend.modules.assistant.schedule_assistant import answer as assistant_answer
from backend.pipeline import run_pipeline

# ── Singletons ────────────────────────────────────────────────────────────────
_knowledge_graph = KnowledgeGraph()
_srs_engines: dict[str, SpacedRepetitionEngine] = {}
_gamification_profiles: dict[str, UserGamification] = {}


def _get_srs(user_id: str) -> SpacedRepetitionEngine:
    """Load SRS engine from persisted JSON on first access per user."""
    if user_id not in _srs_engines:
        engine = SpacedRepetitionEngine()
        saved = load_srs_cards(user_id)
        for topic, card_data in saved.items():
            try:
                card = ReviewCard(
                    topic=card_data["topic"],
                    easiness_factor=float(card_data.get("easiness_factor", 2.5)),
                    interval=float(card_data.get("interval", 1.0)),
                    repetition=int(card_data.get("repetition", 0)),
                    next_review=datetime.fromisoformat(str(card_data.get("next_review", datetime.now().isoformat()))),
                    last_quality=int(card_data.get("last_quality", 3)),
                )
                engine.cards[topic] = card
            except Exception:
                engine.add_topic(topic)
        _srs_engines[user_id] = engine
    return _srs_engines[user_id]


def _get_gam(user_id: str) -> UserGamification:
    """Load gamification profile from persisted JSON on first access per user."""
    if user_id not in _gamification_profiles:
        saved = load_gamification(user_id)
        profile = UserGamification(
            user_id=user_id,
            total_xp=saved.get("total_xp", 0),
            level=saved.get("level", 1),
            streak_days=saved.get("streak_days", 0),
            badges=saved.get("badges", []),
            sessions_count=saved.get("sessions_count", 0),
        )
        _gamification_profiles[user_id] = profile
    return _gamification_profiles[user_id]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="AI Life OS", version="3.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════════════════════════════════
# CORE ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════

@app.post("/api/schedule")
async def create_schedule(request: ScheduleRequest):
    """Main endpoint: natural language in → full schedule + explanations out."""
    sid = new_session_id()

    # Load user preferences to override defaults
    prefs = get_preferences(request.user_id)
    start_h = request.start_hour if request.start_hour is not None else prefs.get("wake_hour", 8)
    end_h = request.end_hour if request.end_hour is not None else prefs.get("sleep_hour", 23)

    try:
        result = await run_pipeline(
            request.text, request.user_id, sid,
            start_hour=start_h,
            end_hour=end_h,
            user_prefs=prefs,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

    # Auto-register studied topics in SRS + persist
    srs = _get_srs(request.user_id)
    for block in result.get("schedule", []):
        if block.get("type") == "study":
            srs.add_topic(block.get("task", "general"))
    save_srs_cards(request.user_id, {
        t: {
            "topic": c.topic,
            "easiness_factor": c.easiness_factor,
            "interval": c.interval,
            "repetition": c.repetition,
            "next_review": c.next_review.isoformat(),
            "last_quality": c.last_quality,
        }
        for t, c in srs.cards.items()
    })

    # Award XP + persist
    gam = _get_gam(request.user_id)
    xp_result = award_xp(gam, result.get("schedule", []))
    xp_result["all_badge_definitions"] = BADGE_DEFINITIONS
    result["gamification"] = xp_result
    save_gamification(request.user_id, {
        "user_id": gam.user_id,
        "total_xp": gam.total_xp,
        "level": gam.level,
        "streak_days": gam.streak_days,
        "badges": gam.badges,
        "sessions_count": gam.sessions_count,
    })

    # Check for prerequisite suggestions
    kg_suggestions = []
    for block in result.get("schedule", []):
        if block.get("type") == "study":
            warmup = _knowledge_graph.suggest_warmup(block.get("task", ""))
            if warmup:
                kg_suggestions.append({
                    "task": block["task"],
                    "prerequisites": warmup,
                })
    result["knowledge_suggestions"] = kg_suggestions

    # ── Burnout: use last 7 real sessions from M3 memory ─────────────────────
    nlp = result.get("nlp_analysis") or {}
    study_mins = sum(
        b.get("duration", 0)
        for b in result.get("schedule", [])
        if b.get("type") == "study"
    )
    # Build session list from M3 history + current session
    recent_sessions = []
    try:
        past = get_schedules_for_user(request.user_id)
        for s in past[:7]:  # last 7 sessions
            sched = s.get("schedule", [])
            s_study_mins = sum(b.get("duration", 0) for b in sched if b.get("type") == "study")
            # Recover energy/sentiment from decisions if available
            decisions = s.get("decisions", [])
            energy = 0.6
            sentiment = "neutral"
            for d in decisions:
                if "energy" in str(d.get("reason", "")).lower():
                    try:
                        energy = float(d.get("energy", 0.6))
                    except Exception:
                        pass
            recent_sessions.append({
                "total_study_minutes": s_study_mins,
                "tasks_planned": len(sched),
                "tasks_completed": 0,
                "energy_level": energy,
                "sentiment": sentiment,
            })
    except Exception:
        pass
    # Always prepend current session
    recent_sessions.insert(0, {
        "total_study_minutes": study_mins,
        "tasks_planned": len(result.get("schedule", [])),
        "tasks_completed": 0,
        "energy_level": float(nlp.get("energy_level", 0.6)),
        "sentiment": nlp.get("sentiment", "neutral"),
    })
    burnout = assess_burnout(recent_sessions=recent_sessions, current_nlp=nlp)
    result["burnout"] = {
        "risk_level": burnout.risk_level,
        "risk_score": burnout.risk_score,
        "factors": burnout.factors,
        "recommendation": burnout.recommendation,
        "method": burnout.method,
        "sessions_analysed": len(recent_sessions),
    }

    # Circadian focus scores
    result["circadian_scores"] = focus_scores()

    # SRS summary
    result["srs_summary"] = srs.summary()

    return result


@app.post("/api/feedback")
async def submit_feedback(feedback: FeedbackRequest):
    """Record completion outcome for M6 learning."""
    row = get_schedule_by_session(feedback.session_id)
    if not row:
        raise HTTPException(status_code=404, detail="session not found")
    uid = row.get("user_id") or "default_user"
    record_behavior(
        uid,
        feedback.task_name,
        mood="neutral",
        energy=0.5,
        scheduled_duration=60,
        outcome=feedback.outcome,
    )
    return {"status": "ok"}


# ── Schedule Assistant ─────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    user_id: str = "default_user"
    session_id: str | None = None
    conversation: list[dict] = []


@app.post("/api/chat")
async def chat(req: ChatRequest):
    """Rule-based schedule assistant v2 — auto-loads data, context-aware."""
    history = []
    try:
        history = get_schedules_for_user(req.user_id)
    except Exception:
        pass

    # Auto-load latest session: prefer explicit session_id, else newest from history
    session_data: dict = {}
    sid = req.session_id or (history[0].get("session_id") if history else None)
    if sid:
        row = get_schedule_by_session(sid)
        if row:
            session_data = row

    # Always attach live gamification + SRS
    gam = _gamification_profiles.get(req.user_id) or _get_gam(req.user_id)
    session_data["gamification"] = {
        "total_xp": gam.total_xp, "level": gam.level,
        "streak_days": gam.streak_days, "all_badges": gam.badges,
        "xp_gained": 0, "breakdown": [], "all_badge_definitions": BADGE_DEFINITIONS,
    }
    srs = _srs_engines.get(req.user_id) or _get_srs(req.user_id)
    session_data["srs_summary"] = srs.summary()

    # Compute burnout from history if not in session_data
    if not session_data.get("burnout") and history:
        from backend.modules.m6_learning.burnout_detector import assess_burnout as _ab
        recent = []
        for s in history[:7]:
            sched = s.get("schedule", [])
            recent.append({
                "total_study_minutes": sum(b.get("duration", 0) for b in sched if b.get("type") == "study"),
                "tasks_planned": len(sched), "tasks_completed": 0,
                "energy_level": 0.6, "sentiment": "neutral",
            })
        if recent:
            bv = _ab(recent)
            session_data["burnout"] = {
                "risk_level": bv.risk_level, "risk_score": bv.risk_score,
                "factors": bv.factors, "recommendation": bv.recommendation,
                "method": bv.method, "sessions_analysed": len(recent),
            }

    result = assistant_answer(
        message=req.message,
        session_data=session_data,
        history=history,
        conversation=req.conversation,
    )
    return result


@app.get("/api/history/{user_id}")
async def get_history(user_id: str):
    return {"schedules": get_schedules_for_user(user_id)}


@app.get("/api/preferences/{user_id}")
async def get_user_preferences(user_id: str):
    """Get user preferences (returns defaults if none saved)."""
    return get_preferences(user_id)


@app.put("/api/preferences/{user_id}")
async def update_user_preferences(user_id: str, prefs: dict):
    """Save/update user preferences."""
    prefs["onboarding_done"] = True
    ok = save_preferences(user_id, prefs)
    if not ok:
        raise HTTPException(status_code=500, detail="Failed to save preferences")
    return {"ok": True, "preferences": get_preferences(user_id)}


@app.get("/api/explain/{session_id}")
async def get_explanation(session_id: str):
    row = get_schedule_by_session(session_id)
    if not row:
        raise HTTPException(status_code=404, detail="session not found")
    return {
        "session_id": session_id,
        "decisions": row.get("decisions", []),
        "input": row.get("input_text"),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# FEATURE ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════

# ── Circadian Rhythm ──────────────────────────────────────────────────────────
@app.get("/api/circadian/{chronotype}")
async def get_circadian(chronotype: str = "neutral"):
    """Get focus scores for all daily time slots."""
    return {
        "chronotype": chronotype,
        "scores": focus_scores(chronotype),
    }


# ── Burnout Assessment ────────────────────────────────────────────────────────
@app.get("/api/burnout/{user_id}")
async def get_burnout(user_id: str):
    """Assess burnout risk from history."""
    history = get_schedules_for_user(user_id)
    sessions = []
    for h in history[-7:]:  # last 7 sessions
        sched = h.get("schedule_json", [])
        study_mins = sum(
            b.get("duration", 0) for b in sched if b.get("type") == "study"
        ) if isinstance(sched, list) else 0
        sessions.append({
            "total_study_minutes": study_mins,
            "tasks_planned": len(sched) if isinstance(sched, list) else 0,
            "tasks_completed": 0,
            "energy_level": 0.5,
            "sentiment": "neutral",
        })
    result = assess_burnout(sessions)
    return {
        "risk_level": result.risk_level,
        "risk_score": result.risk_score,
        "factors": result.factors,
        "recommendation": result.recommendation,
    }


# ── Spaced Repetition ────────────────────────────────────────────────────────
class SRSReviewRequest(BaseModel):
    user_id: str
    topic: str
    quality: int  # 0-5


@app.get("/api/srs/{user_id}")
async def get_srs_status(user_id: str):
    srs = _get_srs(user_id)
    due = srs.get_due_reviews()
    upcoming = srs.get_upcoming_reviews(7)
    return {
        "summary": srs.summary(),
        "due_now": [
            {"topic": c.topic, "ef": c.easiness_factor, "interval": c.interval, "repetition": c.repetition}
            for c in due
        ],
        "upcoming_7d": [
            {"topic": c.topic, "next_review": c.next_review.isoformat(), "interval": c.interval}
            for c in upcoming
        ],
    }


@app.post("/api/srs/review")
async def srs_review(req: SRSReviewRequest):
    srs = _get_srs(req.user_id)
    card = srs.record_review(req.topic, req.quality)
    return {
        "topic": card.topic,
        "new_ef": card.easiness_factor,
        "next_interval_days": card.interval,
        "next_review": card.next_review.isoformat(),
        "repetition": card.repetition,
    }


# ── Gamification ──────────────────────────────────────────────────────────────
@app.get("/api/gamification/{user_id}")
async def get_gamification(user_id: str):
    gam = _get_gam(user_id)
    from backend.modules.m7_gamification.xp_engine import BADGE_DEFINITIONS
    return {
        "total_xp": gam.total_xp,
        "level": gam.level,
        "streak_days": gam.streak_days,
        "badges": gam.badges,
        "badge_definitions": [b for b in BADGE_DEFINITIONS if b["id"] in gam.badges],
        "all_badges": BADGE_DEFINITIONS,
        "sessions_count": gam.sessions_count,
    }


# ── Knowledge Graph ──────────────────────────────────────────────────────────
@app.get("/api/knowledge-graph")
async def get_knowledge_graph():
    return _knowledge_graph.get_graph_data()


class KGMarkKnownRequest(BaseModel):
    topic: str


@app.post("/api/knowledge-graph/mark-known")
async def mark_known(req: KGMarkKnownRequest):
    _knowledge_graph.mark_known(req.topic)
    return {"status": "ok", "topic": req.topic}


# ── Multi-Day Planner ────────────────────────────────────────────────────────
class MultiDayRequest(BaseModel):
    task: str
    total_hours: float
    deadline_days: int


@app.post("/api/multi-day-plan")
async def multi_day_plan(req: MultiDayRequest):
    deadline = datetime.now() + timedelta(days=req.deadline_days)
    plan = propagate_deadline(req.task, req.total_hours, deadline)
    return {
        "plan": plan,
        "summary": md_summary(plan),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# HEALTH
# ═══════════════════════════════════════════════════════════════════════════════

@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        modules=[
            "nlp", "decision", "memory", "astar", "ga", "csp",
            "planner", "learning", "srs", "gamification",
            "circadian", "burnout", "knowledge_graph",
        ],
    )
