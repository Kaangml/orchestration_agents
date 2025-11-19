"""Session and conversation message models."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    """Message role enumeration."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class ConversationMessage(BaseModel):
    """A single message in a conversation."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True


class TaskState(str, Enum):
    """Task state enumeration."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    AWAITING_FEEDBACK = "awaiting_feedback"
    PLANNING = "planning"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(BaseModel):
    """A task extracted from user input."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    description: str
    state: TaskState = TaskState.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    implementation_plan: Optional[str] = None
    execution_results: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Session(BaseModel):
    """A conversation session with full state."""

    session_id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    conversation_history: List[ConversationMessage] = Field(default_factory=list)
    tasks: List[Task] = Field(default_factory=list)
    context: Dict[str, Any] = Field(default_factory=dict)
    active: bool = True

    def add_message(self, role: MessageRole, content: str, metadata: Optional[Dict] = None) -> None:
        """Add a message to the conversation history."""
        message = ConversationMessage(
            role=role,
            content=content,
            metadata=metadata or {},
        )
        self.conversation_history.append(message)
        self.updated_at = datetime.utcnow()

    def add_task(self, task: Task) -> None:
        """Add a task to the session."""
        self.tasks.append(task)
        self.updated_at = datetime.utcnow()

    def get_current_task(self) -> Optional[Task]:
        """Get the currently active task."""
        for task in reversed(self.tasks):
            if task.state not in [TaskState.COMPLETED, TaskState.FAILED]:
                return task
        return None

    def update_task(self, task_id: str, **kwargs) -> None:
        """Update task properties."""
        for task in self.tasks:
            if task.id == task_id:
                for key, value in kwargs.items():
                    setattr(task, key, value)
                task.updated_at = datetime.utcnow()
                self.updated_at = datetime.utcnow()
                break
