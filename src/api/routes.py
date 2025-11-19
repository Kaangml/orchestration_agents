"""FastAPI routes for the orchestration agent."""

from typing import List

from fastapi import APIRouter, HTTPException, status

from src.agents import orchestrator
from src.config.logging_config import get_logger
from src.models import ModelFactory
from src.utils.manager import memory_manager
from .schemas import (
    ChatRequest,
    ChatResponse,
    SessionInfo,
    SessionDetailResponse,
    TaskInfo,
    ErrorResponse,
    HealthResponse,
)

logger = get_logger(__name__)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process a chat message through the orchestration system.

    This is the main endpoint for interacting with the multi-agent system.
    It handles natural language input, task planning, feedback loops, and execution.
    """
    try:
        # Process through orchestrator
        result = await orchestrator.process_user_input(
            session_id=request.session_id or "",
            user_input=request.message,
            is_feedback=request.is_feedback,
        )

        # Get the session to extract session_id
        session_id = request.session_id
        if not session_id:
            # If no session_id was provided, get the last created session
            all_sessions = memory_manager.get_all_session_ids()
            session_id = all_sessions[-1] if all_sessions else "unknown"

        return ChatResponse(
            session_id=session_id,
            message=result.get("message", "Processing complete"),
            requires_user_input=result.get("requires_user_input", False),
            awaiting_feedback=result.get("awaiting_feedback", False),
            task_plan=result.get("task_plan"),
            execution_results=result.get("execution_results"),
        )

    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/sessions", response_model=SessionInfo)
async def create_session():
    """Create a new conversation session."""
    try:
        session = await memory_manager.create_session()
        return SessionInfo(
            session_id=session.session_id,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=len(session.conversation_history),
            task_count=len(session.tasks),
            active=session.active,
        )
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/sessions", response_model=List[SessionInfo])
async def list_sessions():
    """List all sessions."""
    try:
        session_ids = memory_manager.get_all_session_ids()
        sessions = []
        
        for session_id in session_ids:
            session = await memory_manager.get_session(session_id)
            if session:
                sessions.append(
                    SessionInfo(
                        session_id=session.session_id,
                        created_at=session.created_at,
                        updated_at=session.updated_at,
                        message_count=len(session.conversation_history),
                        task_count=len(session.tasks),
                        active=session.active,
                    )
                )
        
        return sessions
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
async def get_session(session_id: str):
    """Get detailed information about a session."""
    try:
        session = await memory_manager.get_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found",
            )

        # Convert tasks to TaskInfo
        task_infos = [
            TaskInfo(
                id=task.id,
                description=task.description,
                state=task.state.value,
                created_at=task.created_at,
                updated_at=task.updated_at,
                has_implementation_plan=task.implementation_plan is not None,
                execution_count=len(task.execution_results),
            )
            for task in session.tasks
        ]

        # Convert conversation history
        conversation = [
            {
                "id": msg.id,
                "role": msg.role.value,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat(),
                "metadata": msg.metadata,
            }
            for msg in session.conversation_history
        ]

        return SessionDetailResponse(
            session_id=session.session_id,
            created_at=session.created_at,
            updated_at=session.updated_at,
            active=session.active,
            conversation_history=conversation,
            tasks=task_infos,
            context=session.context,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session {session_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session."""
    try:
        success = await memory_manager.delete_session(session_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found",
            )
        return {"message": "Session deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        available_providers=ModelFactory.get_available_providers(),
    )
