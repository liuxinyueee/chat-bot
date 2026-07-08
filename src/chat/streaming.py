"""Streaming utilities for token-by-token output."""

from __future__ import annotations

import asyncio
from typing import AsyncIterator

from langchain_core.messages import BaseMessage

from src.utils.logger import setup_logger

logger = setup_logger(__name__)


async def astream_tokens(
    llm,
    messages: list[BaseMessage],
) -> AsyncIterator[str]:
    """Stream tokens from a LangChain chat model asynchronously.

    Args:
        llm: A LangChain BaseChatModel with streaming enabled.
        messages: The message list to send.

    Yields:
        Individual content tokens as they arrive.
    """
    full_content = ""
    try:
        async for chunk in llm.astream(messages):
            if chunk.content:
                full_content += str(chunk.content)
                yield str(chunk.content)
    except asyncio.CancelledError:
        logger.info("Stream cancelled after %d chars", len(full_content))
        raise
    except Exception as exc:
        logger.error("Stream error: %s", exc)
        if full_content:
            yield ""  # signal partial completion
        raise
    else:
        logger.debug("Stream completed: %d chars", len(full_content))
