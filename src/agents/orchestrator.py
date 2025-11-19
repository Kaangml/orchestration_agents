"""Orchestrator agent that coordinates all other agents."""

from typing import Any, Dict, Optional

from src.config.logging_config import get_logger
from src.utils.session import Session, MessageRole, Task, TaskState
from src.utils.manager import memory_manager
from .base import (
    TaskPlannerAgent,
    FeedbackAgent,
    ImplementationPlannerAgent,
    ExecutionAgent,
)

logger = get_logger(__name__)


class OrchestratorAgent:
    """Main orchestrator that coordinates the multi-agent workflow."""

    def __init__(self):
        self.task_planner = TaskPlannerAgent()
        self.feedback_agent = FeedbackAgent()
        self.implementation_planner = ImplementationPlannerAgent()
        self.execution_agent = ExecutionAgent()
        logger.info("Orchestrator initialized with all agents")

    async def process_user_input(
        self,
        session_id: str,
        user_input: str,
        is_feedback: bool = False,
    ) -> Dict[str, Any]:
        """Process user input through the agent workflow.

        Args:
            session_id: The session ID
            user_input: User's natural language input
            is_feedback: Whether this is feedback to a previous request

        Returns:
            Response dictionary with next action and data
        """
        # Load or create session
        session = await memory_manager.get_session(session_id)
        if not session:
            session = await memory_manager.create_session()
            session.session_id = session_id

        # Add user message to history
        session.add_message(MessageRole.USER, user_input)

        try:
            # Get current task if any
            current_task = session.get_current_task()

            if is_feedback and current_task:
                # User is providing feedback to our request
                response = await self._handle_feedback(session, current_task, user_input)
            elif current_task and current_task.state == TaskState.AWAITING_FEEDBACK:
                # We're waiting for feedback, treat input as feedback
                response = await self._handle_feedback(session, current_task, user_input)
            else:
                # New task request
                response = await self._handle_new_task(session, user_input)

            # Save session
            await memory_manager.save_session(session)

            return response

        except Exception as e:
            logger.error(f"Error processing user input: {e}")
            session.add_message(
                MessageRole.ASSISTANT,
                f"An error occurred: {str(e)}",
            )
            await memory_manager.save_session(session)
            return {
                "success": False,
                "error": str(e),
                "requires_user_input": True,
            }

    async def _handle_new_task(
        self,
        session: Session,
        user_input: str,
    ) -> Dict[str, Any]:
        """Handle a new task request."""
        logger.info("Handling new task request")

        # Step 1: Plan the task
        plan_result = await self.task_planner.process(session, user_input)
        
        if not plan_result["success"]:
            return {
                "success": False,
                "error": "Failed to plan task",
                "requires_user_input": True,
            }

        task_plan = plan_result["task_plan"]

        # Create tasks from plan
        for task_data in task_plan.get("tasks", []):
            task = Task(
                description=task_data["description"],
                state=TaskState.PENDING,
                metadata={
                    "complexity": task_data.get("estimated_complexity", "medium"),
                    "dependencies": task_data.get("dependencies", []),
                },
            )
            session.add_task(task)

        # Step 2: Check if feedback is required
        first_task = session.tasks[-1] if session.tasks else None
        if first_task and task_plan.get("tasks", [{}])[0].get("requires_feedback", True):
            # Generate feedback request
            feedback_result = await self.feedback_agent.process(session, task_plan)
            feedback_message = feedback_result["feedback_request"]

            # Update task state
            session.update_task(first_task.id, state=TaskState.AWAITING_FEEDBACK)

            # Add assistant message
            session.add_message(MessageRole.ASSISTANT, feedback_message)

            return {
                "success": True,
                "message": feedback_message,
                "requires_user_input": True,
                "awaiting_feedback": True,
                "task_plan": task_plan,
            }
        else:
            # Proceed directly to implementation
            return await self._proceed_to_implementation(session, first_task)

    async def _handle_feedback(
        self,
        session: Session,
        task: Task,
        user_feedback: str,
    ) -> Dict[str, Any]:
        """Handle user feedback and proceed with implementation."""
        logger.info(f"Handling feedback for task: {task.id}")

        # Check if user approved or wants changes
        feedback_lower = user_feedback.lower()
        
        if any(word in feedback_lower for word in ["no", "stop", "cancel", "reject"]):
            # User rejected the plan
            session.update_task(task.id, state=TaskState.FAILED)
            message = "Task cancelled as requested. How else can I help you?"
            session.add_message(MessageRole.ASSISTANT, message)
            
            return {
                "success": True,
                "message": message,
                "requires_user_input": True,
                "task_cancelled": True,
            }

        # User approved or provided modifications
        session.update_task(task.id, state=TaskState.IN_PROGRESS)
        
        return await self._proceed_to_implementation(session, task, user_feedback)

    async def _proceed_to_implementation(
        self,
        session: Session,
        task: Task,
        user_feedback: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Proceed with implementation planning and execution."""
        logger.info(f"Proceeding to implementation for task: {task.id}")

        # Step 3: Create implementation plan
        session.update_task(task.id, state=TaskState.PLANNING)
        
        impl_result = await self.implementation_planner.process(
            session, task, user_feedback
        )
        
        if not impl_result["success"]:
            session.update_task(task.id, state=TaskState.FAILED)
            return {
                "success": False,
                "error": "Failed to create implementation plan",
                "requires_user_input": True,
            }

        implementation_plan = impl_result["implementation_plan"]
        session.update_task(task.id, implementation_plan=implementation_plan)

        # Step 4: Execute the plan
        session.update_task(task.id, state=TaskState.EXECUTING)
        
        exec_result = await self.execution_agent.process(session, implementation_plan)

        if exec_result["success"]:
            session.update_task(
                task.id,
                state=TaskState.COMPLETED,
                execution_results=[exec_result],
            )
            
            message = f"Task completed successfully!\n\n{exec_result['execution_log']}"
            session.add_message(MessageRole.ASSISTANT, message)

            return {
                "success": True,
                "message": message,
                "requires_user_input": False,
                "execution_results": exec_result,
            }
        else:
            session.update_task(task.id, state=TaskState.FAILED)
            message = f"Task execution encountered issues:\n\n{exec_result.get('error', 'Unknown error')}"
            session.add_message(MessageRole.ASSISTANT, message)

            return {
                "success": False,
                "message": message,
                "requires_user_input": True,
                "execution_results": exec_result,
            }


# Global orchestrator instance
orchestrator = OrchestratorAgent()
