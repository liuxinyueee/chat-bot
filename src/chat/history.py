"""Conversation history manager — formats messages for LangChain."""

from __future__ import annotations

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage


class HistoryManager:
    """Manages the in-memory conversation history for a single session."""

    def __init__(self, system_prompt: str = "") -> None:
        self._system_prompt = system_prompt
        self._messages: list[BaseMessage] = []

    @property
    def system_prompt(self) -> str:
        return self._system_prompt

    @system_prompt.setter
    def system_prompt(self, value: str) -> None:
        self._system_prompt = value

    def load_from_db(self, db_messages: list[dict]) -> None:
        """Load messages from DB records into LangChain format."""
        self._messages = []
        for msg in db_messages:
            if msg["role"] == "user":
                self._messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                self._messages.append(AIMessage(content=msg["content"]))
            elif msg["role"] == "system":
                # System messages from DB override the default
                self._system_prompt = msg["content"]

    def add_user_message(self, content: str) -> None:
        """Append a user message."""
        self._messages.append(HumanMessage(content=content))

    def add_assistant_message(self, content: str) -> None:
        """Append an assistant message."""
        self._messages.append(AIMessage(content=content))

    def build_messages(self, system_prompt: str | None = None) -> list[BaseMessage]:
        """Build the full message list for LangChain invocation.

        System prompt (if set) is prepended. If a system_prompt argument
        is given, it overrides the instance default for this call.
        """
        prompt = system_prompt if system_prompt is not None else self._system_prompt
        result: list[BaseMessage] = []
        if prompt:
            result.append(SystemMessage(content=prompt))
        result.extend(self._messages)
        return result

    def to_gradio_format(self) -> list[dict[str, str]]:
        """Convert history to Gradio Chatbot-compatible format.

        Returns:
            List of {"role": "user"|"assistant", "content": "..."} dicts.
        """
        result: list[dict[str, str]] = []
        for msg in self._messages:
            if isinstance(msg, HumanMessage):
                result.append({"role": "user", "content": str(msg.content)})
            elif isinstance(msg, AIMessage):
                result.append({"role": "assistant", "content": str(msg.content)})
        return result

    def clear(self) -> None:
        """Clear all messages (but keep system prompt)."""
        self._messages.clear()

    def __len__(self) -> int:
        return len(self._messages)
