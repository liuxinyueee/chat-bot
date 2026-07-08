"""SQLite-based persistent storage for sessions and messages."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import aiosqlite

from src.config import get_settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

DB_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '新对话',
    model_name TEXT NOT NULL,
    system_prompt TEXT DEFAULT '',
    preset_role TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    model_name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_user
    ON sessions(user_id, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_messages_session
    ON messages(session_id, created_at ASC);
"""


def _now() -> str:
    """Return current UTC time as ISO string."""
    return datetime.now(timezone.utc).isoformat()


def _uid() -> str:
    """Generate a short unique ID."""
    return uuid.uuid4().hex[:12]


class SessionStore:
    """Async SQLite store for sessions and messages."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        settings = get_settings()
        self.db_path = str(db_path or settings.DB_PATH)
        self._initialized = False

    async def initialize(self) -> None:
        """Create tables and indexes if they don't exist."""
        if self._initialized:
            return
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("PRAGMA journal_mode=WAL")
            await db.execute("PRAGMA foreign_keys=ON")
            await db.executescript(DB_SCHEMA)
            await db.commit()
        self._initialized = True
        logger.info("Database initialized at %s", self.db_path)

    # ── Session CRUD ──────────────────────────────────────────────

    async def create_session(
        self,
        user_id: str,
        model_name: str,
        system_prompt: str = "",
        preset_role: str = "",
        title: str = "新对话",
    ) -> str:
        """Create a new session and return its ID."""
        session_id = _uid()
        now = _now()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """INSERT INTO sessions (id, user_id, title, model_name,
                   system_prompt, preset_role, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (session_id, user_id, title, model_name, system_prompt,
                 preset_role, now, now),
            )
            await db.commit()
        logger.debug("Created session %s for user %s", session_id, user_id)
        return session_id

    async def get_session(self, session_id: str) -> Optional[dict]:
        """Get session metadata by ID."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM sessions WHERE id = ?", (session_id,)
            )
            row = await cursor.fetchone()
        return dict(row) if row else None

    async def list_sessions(self, user_id: str) -> list[dict]:
        """List all sessions for a user, newest first."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM sessions WHERE user_id = ? ORDER BY updated_at DESC",
                (user_id,),
            )
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def update_session_title(self, session_id: str, title: str) -> None:
        """Rename a session."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE sessions SET title = ?, updated_at = ? WHERE id = ?",
                (title, _now(), session_id),
            )
            await db.commit()

    async def update_session_model(self, session_id: str, model_name: str) -> None:
        """Change the model for a session (mid-conversation switch)."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE sessions SET model_name = ?, updated_at = ? WHERE id = ?",
                (model_name, _now(), session_id),
            )
            await db.commit()

    async def update_session_role(self, session_id: str, preset_role: str, system_prompt: str) -> None:
        """Update the preset role and system prompt for a session."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE sessions SET preset_role = ?, system_prompt = ?, updated_at = ? WHERE id = ?",
                (preset_role, system_prompt, _now(), session_id),
            )
            await db.commit()

    async def delete_session(self, session_id: str) -> None:
        """Delete a session and its messages (CASCADE)."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            await db.commit()

    async def touch_session(self, session_id: str) -> None:
        """Update the updated_at timestamp."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE sessions SET updated_at = ? WHERE id = ?",
                (_now(), session_id),
            )
            await db.commit()

    # ── Message CRUD ──────────────────────────────────────────────

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        model_name: str,
    ) -> str:
        """Append a message to a session and return its ID."""
        msg_id = _uid()
        now = _now()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """INSERT INTO messages (id, session_id, role, content, model_name, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (msg_id, session_id, role, content, model_name, now),
            )
            await db.commit()
        # Touch session timestamp
        await self.touch_session(session_id)
        return msg_id

    async def get_messages(self, session_id: str) -> list[dict]:
        """Get all messages for a session, ordered by creation time."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC",
                (session_id,),
            )
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def clear_messages(self, session_id: str) -> None:
        """Delete all messages in a session."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            await db.commit()

    # ── Lifecycle ─────────────────────────────────────────────────

    async def close(self) -> None:
        """No-op for SQLite (connections are per-operation)."""
        pass
