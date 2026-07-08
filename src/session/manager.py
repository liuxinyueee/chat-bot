"""High-level session management operations."""

from __future__ import annotations

from src.config import get_settings
from src.session.store import SessionStore
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class SessionManager:
    """Manages session lifecycle: create, load, list, rename, delete.

    Wraps SessionStore with application-level logic like auto-titling.
    """

    def __init__(self, store: SessionStore | None = None) -> None:
        self.store = store or SessionStore()
        self._settings = get_settings()

    async def initialize(self) -> None:
        """Ensure the underlying store is initialized."""
        await self.store.initialize()

    async def create_session(
        self,
        user_id: str,
        model_name: str = "",
        system_prompt: str = "",
        preset_role: str = "",
    ) -> dict:
        """Create a new empty session.

        Returns:
            dict with id, title, model_name, etc.
        """
        model_name = model_name or self._settings.DEFAULT_MODEL
        session_id = await self.store.create_session(
            user_id=user_id,
            model_name=model_name,
            system_prompt=system_prompt,
            preset_role=preset_role,
        )
        session = await self.store.get_session(session_id)
        logger.info("Created session %s", session_id)
        return session  # type: ignore[return-value]

    async def load_session(self, session_id: str) -> dict | None:
        """Load a session with all its messages.

        Returns:
            dict with keys: session (metadata), messages (list).
        """
        session = await self.store.get_session(session_id)
        if session is None:
            logger.warning("Session %s not found", session_id)
            return None
        messages = await self.store.get_messages(session_id)
        return {"session": session, "messages": messages}

    async def list_sessions(self, user_id: str) -> list[dict]:
        """List all sessions for a user."""
        return await self.store.list_sessions(user_id)

    async def rename_session(self, session_id: str, title: str) -> None:
        """Rename a session."""
        await self.store.update_session_title(session_id, title.strip())

    async def switch_model(self, session_id: str, model_name: str) -> None:
        """Switch the model for an ongoing session (mid-conversation)."""
        await self.store.update_session_model(session_id, model_name)
        logger.info("Session %s switched to model %s", session_id, model_name)

    async def switch_role(self, session_id: str, preset_role: str, system_prompt: str) -> None:
        """Switch the preset role and system prompt."""
        await self.store.update_session_role(session_id, preset_role, system_prompt)

    async def delete_session(self, session_id: str) -> None:
        """Delete a session and its messages."""
        await self.store.delete_session(session_id)
        logger.info("Deleted session %s", session_id)

    async def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        model_name: str,
    ) -> None:
        """Save a message to a session."""
        await self.store.add_message(session_id, role, content, model_name)

    async def auto_generate_title(
        self,
        session_id: str,
        user_message: str,
        title_model=None,
    ) -> str | None:
        """Generate a session title from the first user message.

        Uses a lightweight LLM call; falls back to truncation.
        """
        session = await self.store.get_session(session_id)
        if session is None:
            return None

        # Don't regenerate if already has a real title
        if session["title"] != "新对话":
            return session["title"]

        try:
            if title_model is not None:
                # Async LLM call to generate title
                from langchain_core.messages import HumanMessage, SystemMessage

                prompt = SystemMessage(
                    content="你是一个标题生成器。根据用户的输入，生成一个简短的对话标题（不超过20个字）。只输出标题本身，不要加引号或其他内容。"
                )
                user_msg = HumanMessage(content=user_message)
                response = await title_model.ainvoke([prompt, user_msg])
                title = str(response.content).strip()[:50]
            else:
                # Fallback: truncate the first message
                title = user_message.strip()[:30]
                if len(user_message) > 30:
                    title += "…"

            await self.store.update_session_title(session_id, title)
            logger.debug("Auto-titled session %s → %s", session_id, title)
            return title
        except Exception as exc:
            logger.warning("Failed to auto-generate title: %s", exc)
            return None

    async def close(self) -> None:
        """Clean up resources."""
        await self.store.close()
