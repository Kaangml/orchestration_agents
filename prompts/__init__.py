"""Utility functions for loading and formatting prompts."""

from pathlib import Path
from typing import Dict, Any

from src.config import settings


def load_prompt_template(template_name: str) -> str:
    """Load a prompt template from file."""
    from .agent_prompts import (
        ORCHESTRATOR_SYSTEM_PROMPT,
        TASK_PLANNER_PROMPT,
        FEEDBACK_REQUEST_PROMPT,
        IMPLEMENTATION_PLANNER_PROMPT,
        EXECUTION_AGENT_PROMPT,
        REFLECTION_PROMPT,
    )

    templates = {
        "orchestrator": ORCHESTRATOR_SYSTEM_PROMPT,
        "task_planner": TASK_PLANNER_PROMPT,
        "feedback_request": FEEDBACK_REQUEST_PROMPT,
        "implementation_planner": IMPLEMENTATION_PLANNER_PROMPT,
        "execution_agent": EXECUTION_AGENT_PROMPT,
        "reflection": REFLECTION_PROMPT,
    }

    return templates.get(template_name, "")


def format_prompt(template_name: str, **kwargs: Any) -> str:
    """Format a prompt template with provided variables."""
    template = load_prompt_template(template_name)
    return template.format(**kwargs)
