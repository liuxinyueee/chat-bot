"""DeepSeek model adapter via OpenAI-compatible API."""

from langchain_openai import ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel

from src.config import get_settings
from src.models.base import BaseModelAdapter


class DeepSeekAdapter(BaseModelAdapter):
    """Adapter for DeepSeek models using the OpenAI-compatible API endpoint.

    Supported models:
        - deepseek-chat      (DeepSeek-V3, general-purpose)
        - deepseek-reasoner  (DeepSeek-R1, reasoning-focused)
    """

    PROVIDER = "deepseek"

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.DEEPSEEK_API_KEY
        self.base_url = settings.DEEPSEEK_BASE_URL
        self._models = settings.AVAILABLE_MODELS

    def create_chat_model(
        self,
        model_name: str = "deepseek-chat",
        streaming: bool = True,
    ) -> BaseChatModel:
        """Create a ChatOpenAI instance pointed at DeepSeek's API."""
        if model_name not in self._models:
            raise ValueError(
                f"Unknown DeepSeek model: {model_name}. Available: {self._models}"
            )

        return ChatOpenAI(
            model=model_name,
            api_key=self.api_key,
            base_url=self.base_url,
            streaming=streaming,
            temperature=0.7,
            max_tokens=4096,
        )

    def supports_streaming(self) -> bool:
        return True

    def list_models(self) -> list[str]:
        return list(self._models)
