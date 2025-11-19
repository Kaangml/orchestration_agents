"""Memory manager for session and conversation persistence."""

import json
from pathlib import Path
from typing import Dict, Optional

import aiofiles

from src.config import settings
from src.config.logging_config import get_logger
from .session import Session

logger = get_logger(__name__)


class MemoryManager:
    """Manages session storage and retrieval."""

    def __init__(self):
        self.storage_path = settings.session_storage_dir
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._sessions_cache: Dict[str, Session] = {}

    def _get_session_file(self, session_id: str) -> Path:
        """Get the file path for a session."""
        return self.storage_path / f"{session_id}.json"

    async def create_session(self) -> Session:
        """Create a new session."""
        session = Session()
        self._sessions_cache[session.session_id] = session
        await self.save_session(session)
        logger.info(f"Created new session: {session.session_id}")
        return session

    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get a session by ID."""
        # Check cache first
        if session_id in self._sessions_cache:
            return self._sessions_cache[session_id]

        # Load from disk
        session_file = self._get_session_file(session_id)
        if not session_file.exists():
            logger.warning(f"Session not found: {session_id}")
            return None

        try:
            async with aiofiles.open(session_file, "r") as f:
                content = await f.read()
                session_data = json.loads(content)
                session = Session(**session_data)
                self._sessions_cache[session_id] = session
                logger.info(f"Loaded session from disk: {session_id}")
                return session
        except Exception as e:
            logger.error(f"Error loading session {session_id}: {e}")
            return None

    async def save_session(self, session: Session) -> None:
        """Save a session to disk."""
        session_file = self._get_session_file(session.session_id)
        try:
            async with aiofiles.open(session_file, "w") as f:
                # Convert to dict and handle datetime serialization
                session_dict = session.model_dump(mode="json")
                await f.write(json.dumps(session_dict, indent=2))
            self._sessions_cache[session.session_id] = session
            logger.debug(f"Saved session: {session.session_id}")
        except Exception as e:
            logger.error(f"Error saving session {session.session_id}: {e}")
            raise

    async def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        session_file = self._get_session_file(session_id)
        try:
            if session_file.exists():
                session_file.unlink()
            if session_id in self._sessions_cache:
                del self._sessions_cache[session_id]
            logger.info(f"Deleted session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
            return False

    def get_all_session_ids(self) -> list[str]:
        """Get all session IDs."""
        return [f.stem for f in self.storage_path.glob("*.json")]

    async def cleanup_inactive_sessions(self, max_age_days: int = 7) -> int:
        """Clean up old inactive sessions."""
        from datetime import datetime, timedelta

        cutoff = datetime.utcnow() - timedelta(days=max_age_days)
        deleted_count = 0

        for session_file in self.storage_path.glob("*.json"):
            try:
                async with aiofiles.open(session_file, "r") as f:
                    content = await f.read()
                    session_data = json.loads(content)
                    updated_at = datetime.fromisoformat(session_data["updated_at"])

                    if updated_at < cutoff:
                        session_file.unlink()
                        session_id = session_file.stem
                        if session_id in self._sessions_cache:
                            del self._sessions_cache[session_id]
                        deleted_count += 1
            except Exception as e:
                logger.error(f"Error processing {session_file}: {e}")

        logger.info(f"Cleaned up {deleted_count} inactive sessions")
        return deleted_count


# Global memory manager instance
memory_manager = MemoryManager()
