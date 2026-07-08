"""Chat engine — the core conversational logic."""

from __future__ import annotations

from typing import AsyncIterator

from src.chat.history import HistoryManager
from src.chat.streaming import astream_tokens
from src.models.factory import create_chat_model
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class ChatEngine:
    """Orchestrates conversation with streaming support.

    Each session gets its own HistoryManager for message state.
    """

    def __init__(self) -> None:
        # Per-session state: session_id → HistoryManager
        self._histories: dict[str, HistoryManager] = {}

    def get_or_create_history(
        self,
        session_id: str,
        system_prompt: str = "",
    ) -> HistoryManager:
        """Return the HistoryManager for a session, creating it if needed."""
        if session_id not in self._histories:
            self._histories[session_id] = HistoryManager(system_prompt)
        elif system_prompt:
            # Role switch mid-session: update cached prompt
            self._histories[session_id].system_prompt = system_prompt
        return self._histories[session_id]

    def load_history_from_db(self, session_id: str, db_messages: list[dict]) -> HistoryManager:
        """Load session history from DB records into the engine."""
        history = HistoryManager()
        history.load_from_db(db_messages)
        self._histories[session_id] = history
        return history

    def remove_history(self, session_id: str) -> None:
        """Remove cached history for a session."""
        self._histories.pop(session_id, None)

    async def stream_chat(
        self,
        message: str,
        session_id: str,
        model_name: str,
        system_prompt: str = "",
    ) -> AsyncIterator[str]:
        """Stream a chat response token-by-token.

        Args:
            message: The new user message.
            session_id: The active session ID.
            model_name: The model to use for this response.
            system_prompt: Optional system prompt override.

        Yields:
            String tokens from the model response.
        """
        history = self.get_or_create_history(session_id, system_prompt)

        # Persist the user message in memory
        history.add_user_message(message)

        # Build full message context (pass system_prompt to override cached)
        messages = history.build_messages(system_prompt)

        # Create the model with streaming enabled
        llm = create_chat_model(model_name, streaming=True)

        # Stream response tokens
        full_response = ""
        async for token in astream_tokens(llm, messages):
            full_response += token
            yield token

        # Persist the assistant response in memory
        history.add_assistant_message(full_response)

        logger.debug(
            "Chat response: model=%s, input_len=%d, output_len=%d",
            model_name, len(message), len(full_response),
        )

    async def chat(
        self,
        message: str,
        session_id: str,
        model_name: str,
        system_prompt: str = "",
    ) -> str:
        """Non-streaming chat — returns the complete response.

        Args:
            message: The new user message.
            session_id: The active session ID.
            model_name: The model to use.
            system_prompt: Optional system prompt override.

        Returns:
            The complete assistant response as a string.
        """
        history = self.get_or_create_history(session_id, system_prompt)
        history.add_user_message(message)

        messages = history.build_messages(system_prompt)
        llm = create_chat_model(model_name, streaming=False)
        response = await llm.ainvoke(messages)
        content = str(response.content)

        history.add_assistant_message(content)
        return content

    def get_gradio_history(self, session_id: str) -> list[dict[str, str]]:
        """Return messages in Gradio Chatbot format."""
        history = self._histories.get(session_id)
        if history is None:
            return []
        return history.to_gradio_format()

    def update_system_prompt(self, session_id: str, system_prompt: str) -> None:
        """Update system prompt for a session."""
        history = self._histories.get(session_id)
        if history is not None:
            history.system_prompt = system_prompt
