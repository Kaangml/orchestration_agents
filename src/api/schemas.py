"""Pydantic models for API requests and responses."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""

    message: str = Field(..., description="User's message")
    session_id: Optional[str] = Field(None, description="Session ID for conversation continuity")
    is_feedback: bool = Field(False, description="Whether this is feedback to a previous request")


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""

    session_id: str
    message: str
    requires_user_input: bool
    awaiting_feedback: bool = False
    task_plan: Optional[Dict[str, Any]] = None
    execution_results: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SessionInfo(BaseModel):
    """Session information model."""

    session_id: str
    created_at: datetime
    updated_at: datetime
    message_count: int
    task_count: int
    active: bool


class TaskInfo(BaseModel):
    """Task information model."""

    id: str
    description: str
    state: str
    created_at: datetime
    updated_at: datetime
    has_implementation_plan: bool
    execution_count: int


class SessionDetailResponse(BaseModel):
    """Detailed session response."""

    session_id: str
    created_at: datetime
    updated_at: datetime
    active: bool
    conversation_history: List[Dict[str, Any]]
    tasks: List[TaskInfo]
    context: Dict[str, Any]


class ErrorResponse(BaseModel):
    """Error response model."""

    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    available_providers: List[str]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
