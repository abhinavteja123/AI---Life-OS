"""Pydantic request/response models for FastAPI."""
from typing import Any, Optional

from pydantic import BaseModel, Field


class ScheduleRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Natural language day description")
    user_id: str = Field(default="default_user")
    start_hour: Optional[int] = Field(default=None, ge=0, le=23, description="Custom schedule start hour (0-23)")
    end_hour: Optional[int] = Field(default=None, ge=1, le=24, description="Custom schedule end hour (1-24)")


class FeedbackRequest(BaseModel):
    session_id: str
    task_name: str
    outcome: str = Field(..., pattern="^(completed|skipped|rescheduled)$")


class ScheduleResponse(BaseModel):
    schedule: list[dict[str, Any]]
    detailed_plan: list[dict[str, Any]]
    decisions: list[dict[str, Any]]
    nlp_analysis: dict[str, Any]
    explanation: list[str]
    session_id: str
    module_trace: Optional[dict[str, Any]] = None


class HealthResponse(BaseModel):
    status: str
    modules: list[str]
