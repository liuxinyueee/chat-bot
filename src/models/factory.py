"""Model factory — resolves model names to adapters."""

from functools import lru_cache

from src.models.base import BaseModelAdapter
from src.models.deepseek_adapter import DeepSeekAdapter

# Registry of known adapters
_ADAPTER_REGISTRY: dict[str, type[BaseModelAdapter]] = {
    DeepSeekAdapter.PROVIDER: DeepSeekAdapter,
}


def _resolve_provider(model_name: str) -> str:
    """Map a model name to its provider key."""
    if model_name.startswith("deepseek"):
        return "deepseek"
    # Default fallback: try deepseek adapter for unknown models
    return "deepseek"


@lru_cache(maxsize=4)
def get_adapter(model_name: str) -> BaseModelAdapter:
    """Return the appropriate adapter for the given model name.

    Adapters are cached to avoid repeated initialization.
    """
    provider = _resolve_provider(model_name)
    adapter_cls = _ADAPTER_REGISTRY.get(provider)
    if adapter_cls is None:
        raise ValueError(f"No adapter registered for provider: {provider}")
    return adapter_cls()


def create_chat_model(model_name: str, streaming: bool = True):
    """Convenience function: create a chat model from a model name."""
    adapter = get_adapter(model_name)
    return adapter.create_chat_model(model_name, streaming=streaming)


def get_available_models() -> list[str]:
    """Return all available model names across all registered adapters."""
    models: list[str] = []
    for adapter_cls in _ADAPTER_REGISTRY.values():
        adapter = adapter_cls()
        models.extend(adapter.list_models())
    return models
