"""Tool definitions for agent function calling."""

import asyncio
import json
from typing import Any, Callable, Dict, List, Optional

import httpx

from src.config.logging_config import get_logger

logger = get_logger(__name__)


class ToolRegistry:
    """Registry for managing available tools."""

    def __init__(self):
        self._tools: Dict[str, Callable] = {}
        self._register_default_tools()

    def _register_default_tools(self):
        """Register default available tools."""
        self.register("execute_terminal_command", execute_terminal_command)
        self.register("make_http_request", make_http_request)
        self.register("read_file", read_file)
        self.register("write_file", write_file)

    def register(self, name: str, func: Callable):
        """Register a new tool."""
        self._tools[name] = func
        logger.debug(f"Registered tool: {name}")

    def get_tool(self, name: str) -> Optional[Callable]:
        """Get a tool by name."""
        return self._tools.get(name)

    def get_all_tools(self) -> Dict[str, Callable]:
        """Get all registered tools."""
        return self._tools.copy()

    def get_tool_descriptions(self) -> List[Dict[str, Any]]:
        """Get descriptions of all tools for LLM."""
        descriptions = []
        for name, func in self._tools.items():
            descriptions.append({
                "name": name,
                "description": func.__doc__ or "No description available",
                "parameters": getattr(func, "__annotations__", {}),
            })
        return descriptions


# Tool implementations
async def execute_terminal_command(command: str, timeout: int = 30) -> Dict[str, Any]:
    """Execute a terminal command and return the output.

    Args:
        command: The command to execute
        timeout: Maximum execution time in seconds

    Returns:
        Dictionary with stdout, stderr, and return code
    """
    logger.info(f"Executing command: {command}")
    try:
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        
        stdout, stderr = await asyncio.wait_for(
            process.communicate(), 
            timeout=timeout
        )
        
        return {
            "success": process.returncode == 0,
            "stdout": stdout.decode(),
            "stderr": stderr.decode(),
            "return_code": process.returncode,
        }
    except asyncio.TimeoutError:
        logger.error(f"Command timed out: {command}")
        return {
            "success": False,
            "error": "Command execution timed out",
        }
    except Exception as e:
        logger.error(f"Command execution failed: {e}")
        return {
            "success": False,
            "error": str(e),
        }


async def make_http_request(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    data: Optional[Dict[str, Any]] = None,
    timeout: int = 30,
) -> Dict[str, Any]:
    """Make an HTTP request.

    Args:
        url: The URL to request
        method: HTTP method (GET, POST, etc.)
        headers: Optional headers
        data: Optional request body data
        timeout: Request timeout in seconds

    Returns:
        Dictionary with status, headers, and response body
    """
    logger.info(f"Making {method} request to {url}")
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                json=data,
            )
            
            return {
                "success": True,
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "body": response.text,
            }
    except Exception as e:
        logger.error(f"HTTP request failed: {e}")
        return {
            "success": False,
            "error": str(e),
        }


async def read_file(file_path: str) -> Dict[str, Any]:
    """Read contents of a file.

    Args:
        file_path: Path to the file to read

    Returns:
        Dictionary with file contents or error
    """
    logger.info(f"Reading file: {file_path}")
    try:
        with open(file_path, "r") as f:
            content = f.read()
        return {
            "success": True,
            "content": content,
            "path": file_path,
        }
    except Exception as e:
        logger.error(f"Failed to read file {file_path}: {e}")
        return {
            "success": False,
            "error": str(e),
        }


async def write_file(file_path: str, content: str) -> Dict[str, Any]:
    """Write content to a file.

    Args:
        file_path: Path to the file to write
        content: Content to write

    Returns:
        Dictionary with success status
    """
    logger.info(f"Writing to file: {file_path}")
    try:
        with open(file_path, "w") as f:
            f.write(content)
        return {
            "success": True,
            "path": file_path,
        }
    except Exception as e:
        logger.error(f"Failed to write file {file_path}: {e}")
        return {
            "success": False,
            "error": str(e),
        }


# Global tool registry instance
tool_registry = ToolRegistry()
