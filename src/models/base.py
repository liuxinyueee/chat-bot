"""Abstract base class for model adapters."""

from abc import ABC, abstractmethod

from langchain_core.language_models.chat_models import BaseChatModel


class BaseModelAdapter(ABC):
    """Abstract adapter for LLM providers.

    Each provider (DeepSeek, OpenAI, Anthropic, etc.) implements this interface
    so the chat engine can work with any model uniformly.
    """

    @abstractmethod
    def create_chat_model(self, model_name: str, streaming: bool = True) -> BaseChatModel:
        """Create and return a LangChain-compatible chat model instance.

        Args:
            model_name: The specific model identifier (e.g. "deepseek-chat").
            streaming: Whether to enable streaming mode.

        Returns:
            A BaseChatModel instance ready for invocation.
        """
        ...

    @abstractmethod
    def supports_streaming(self) -> bool:
        """Return True if this provider supports token-level streaming."""
        ...

    @abstractmethod
    def list_models(self) -> list[str]:
        """Return the list of model names supported by this provider."""
        ...
