"""Application configuration and settings management."""

from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Keys
    gemini_api_key: str
    openai_api_key: Optional[str] = None

    # Model Configuration
    default_model_provider: str = "gemini"
    default_model_name: str = "gemini-2.5-pro"

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    environment: str = "development"

    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/app.log"

    # Memory & Storage
    session_storage_path: str = "data/sessions"
    max_conversation_history: int = 50

    # Computed paths
    @property
    def project_root(self) -> Path:
        """Get the project root directory."""
        return Path(__file__).parent.parent.parent

    @property
    def prompts_dir(self) -> Path:
        """Get the prompts directory."""
        return self.project_root / "prompts"

    @property
    def session_storage_dir(self) -> Path:
        """Get the session storage directory."""
        return self.project_root / self.session_storage_path

    @property
    def logs_dir(self) -> Path:
        """Get the logs directory."""
        return self.project_root / "logs"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


settings = Settings()
