"""Base agent class and specialized agent implementations."""

from abc import ABC, abstractmethod
import json
from typing import Any, Dict, List, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from src.config.logging_config import get_logger
from src.models import ModelFactory
from src.utils.session import Session, MessageRole, Task, TaskState
from prompts import format_prompt

logger = get_logger(__name__)


class BaseAgent(ABC):
    """Base class for all agents."""

    def __init__(
        self,
        name: str,
        model: Optional[BaseChatModel] = None,
        system_prompt: Optional[str] = None,
    ):
        self.name = name
        self.model = model or ModelFactory.create_model()
        self.system_prompt = system_prompt
        logger.info(f"Initialized agent: {name}")

    @abstractmethod
    async def process(self, session: Session, **kwargs) -> Dict[str, Any]:
        """Process the session and return results."""
        pass

    async def _invoke_model(self, messages: List[Any]) -> str:
        """Invoke the language model with messages."""
        try:
            response = await self.model.ainvoke(messages)
            return response.content
        except Exception as e:
            logger.error(f"Model invocation failed in {self.name}: {e}")
            raise

    def _build_messages(self, user_input: str, context: Optional[str] = None) -> List[Any]:
        """Build message list for model invocation."""
        messages = []
        if self.system_prompt:
            messages.append(SystemMessage(content=self.system_prompt))
        
        if context:
            messages.append(HumanMessage(content=f"Context: {context}"))
        
        messages.append(HumanMessage(content=user_input))
        return messages


class TaskPlannerAgent(BaseAgent):
    """Agent responsible for planning tasks from natural language input."""

    def __init__(self, model: Optional[BaseChatModel] = None):
        system_prompt = format_prompt("orchestrator")
        super().__init__("TaskPlanner", model, system_prompt)

    async def process(self, session: Session, user_input: str) -> Dict[str, Any]:
        """Extract and plan tasks from user input."""
        logger.info(f"Planning tasks for input: {user_input[:100]}...")

        # Build context from session history
        context = self._build_context(session)
        
        # Format the task planning prompt
        prompt = format_prompt(
            "task_planner",
            user_input=user_input,
            context=context,
        )

        # Get response from model
        response = await self._invoke_model([HumanMessage(content=prompt)])

        # Parse the response
        try:
            task_plan = self._parse_task_plan(response)
            return {
                "success": True,
                "task_plan": task_plan,
                "raw_response": response,
            }
        except Exception as e:
            logger.error(f"Failed to parse task plan: {e}")
            return {
                "success": False,
                "error": str(e),
                "raw_response": response,
            }

    def _build_context(self, session: Session) -> str:
        """Build context string from session."""
        context_parts = []
        
        # Add recent conversation history
        recent_messages = session.conversation_history[-5:]
        for msg in recent_messages:
            context_parts.append(f"{msg.role}: {msg.content[:200]}")
        
        # Add current tasks
        if session.tasks:
            context_parts.append(f"\nCurrent tasks: {len(session.tasks)}")
        
        return "\n".join(context_parts)

    def _parse_task_plan(self, response: str) -> Dict[str, Any]:
        """Parse task plan from model response."""
        # Try to extract JSON from response
        try:
            # Look for JSON in the response
            start = response.find("{")
            end = response.rfind("}") + 1
            if start != -1 and end > start:
                json_str = response[start:end]
                return json.loads(json_str)
            else:
                # Fallback: create a simple task
                return {
                    "tasks": [{
                        "id": "task_1",
                        "description": response,
                        "dependencies": [],
                        "estimated_complexity": "medium",
                        "requires_feedback": True,
                    }],
                    "overall_plan": response[:200],
                }
        except json.JSONDecodeError:
            # If JSON parsing fails, create a simple task
            return {
                "tasks": [{
                    "id": "task_1",
                    "description": response,
                    "dependencies": [],
                    "estimated_complexity": "medium",
                    "requires_feedback": True,
                }],
                "overall_plan": response[:200],
            }


class FeedbackAgent(BaseAgent):
    """Agent responsible for generating feedback requests."""

    def __init__(self, model: Optional[BaseChatModel] = None):
        super().__init__("FeedbackAgent", model)

    async def process(self, session: Session, task_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a feedback request based on the task plan."""
        logger.info("Generating feedback request")

        context = self._build_context(session)
        prompt = format_prompt(
            "feedback_request",
            task_plan=json.dumps(task_plan, indent=2),
            context=context,
        )

        response = await self._invoke_model([HumanMessage(content=prompt)])

        return {
            "success": True,
            "feedback_request": response,
        }

    def _build_context(self, session: Session) -> str:
        """Build context from session."""
        return f"Session has {len(session.conversation_history)} messages and {len(session.tasks)} tasks"


class ImplementationPlannerAgent(BaseAgent):
    """Agent responsible for creating detailed implementation plans."""

    def __init__(self, model: Optional[BaseChatModel] = None):
        super().__init__("ImplementationPlanner", model)

    async def process(
        self,
        session: Session,
        task: Task,
        user_feedback: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create an implementation plan for a task."""
        logger.info(f"Creating implementation plan for task: {task.id}")

        context = self._build_context(session)
        prompt = format_prompt(
            "implementation_planner",
            task_description=task.description,
            feedback=user_feedback or "No specific feedback provided",
            context=context,
        )

        response = await self._invoke_model([HumanMessage(content=prompt)])

        return {
            "success": True,
            "implementation_plan": response,
        }

    def _build_context(self, session: Session) -> str:
        """Build context from session."""
        return f"Session context with {len(session.tasks)} tasks"


class ExecutionAgent(BaseAgent):
    """Agent responsible for executing implementation plans."""

    def __init__(self, model: Optional[BaseChatModel] = None):
        from src.tools import tool_registry
        super().__init__("ExecutionAgent", model)
        self.tool_registry = tool_registry

    async def process(
        self,
        session: Session,
        implementation_plan: str,
    ) -> Dict[str, Any]:
        """Execute the implementation plan."""
        logger.info("Executing implementation plan")

        # Get available tools
        tool_descriptions = self.tool_registry.get_tool_descriptions()
        
        context = self._build_context(session)
        prompt = format_prompt(
            "execution_agent",
            implementation_plan=implementation_plan,
            available_tools=json.dumps(tool_descriptions, indent=2),
            context=context,
        )

        response = await self._invoke_model([HumanMessage(content=prompt)])

        # Parse execution steps from response
        execution_results = {
            "success": True,
            "execution_log": response,
            "steps": [],
        }

        return execution_results

    def _build_context(self, session: Session) -> str:
        """Build context from session."""
        return f"Executing in session {session.session_id}"
