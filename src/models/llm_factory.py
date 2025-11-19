"""LLM model factory for multiple providers."""

from typing import Optional

from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from src.config import settings
from src.config.logging_config import get_logger

logger = get_logger(__name__)


class ModelFactory:
    """Factory for creating LLM instances from different providers."""

    @staticmethod
    def create_model(
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: float = 0.7,
        **kwargs,
    ) -> BaseChatModel:
        """Create a language model instance.

        Args:
            provider: Model provider (gemini, openai). Defaults to settings.
            model_name: Specific model name. Defaults to settings.
            temperature: Temperature for generation.
            **kwargs: Additional model-specific parameters.

        Returns:
            BaseChatModel instance.
        """
        provider = provider or settings.default_model_provider
        model_name = model_name or settings.default_model_name

        logger.info(f"Creating model: {provider}/{model_name}")

        if provider.lower() == "gemini":
            return ChatGoogleGenerativeAI(
                model=model_name,
                google_api_key=settings.gemini_api_key,
                temperature=temperature,
                convert_system_message_to_human=True,
                **kwargs,
            )
        elif provider.lower() == "openai":
            if not settings.openai_api_key:
                raise ValueError("OpenAI API key not configured")
            return ChatOpenAI(
                model=model_name,
                api_key=settings.openai_api_key,
                temperature=temperature,
                **kwargs,
            )
        else:
            raise ValueError(f"Unsupported model provider: {provider}")

    @staticmethod
    def get_available_providers() -> list[str]:
        """Get list of available model providers."""
        providers = ["gemini"]
        if settings.openai_api_key:
            providers.append("openai")
        return providers
