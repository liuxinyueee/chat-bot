"""Chat API routes with SSE streaming."""

from __future__ import annotations

import json

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse

from src.api.schemas import ChatRequest
from src.chat.engine import ChatEngine
from src.session.manager import SessionManager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter(prefix="/api/sessions", tags=["chat"])

# Shared instances (set by server.py)
_chat_engine: ChatEngine | None = None
_session_mgr: SessionManager | None = None


def get_chat_engine() -> ChatEngine:
    """Return the global chat engine instance."""
    global _chat_engine
    if _chat_engine is None:
        _chat_engine = ChatEngine()
    return _chat_engine


def get_session_manager() -> SessionManager:
    """Return the global session manager instance."""
    global _session_mgr
    if _session_mgr is None:
        _session_mgr = SessionManager()
    return _session_mgr


# ── SSE helper ──────────────────────────────────────────────────

def _sse_event(data: dict) -> str:
    """Format a dict as an SSE data line."""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


# ── Routes ──────────────────────────────────────────────────────

@router.post("/{session_id}/chat")
async def chat_stream(
    session_id: str,
    body: ChatRequest,
    x_user_id: str = Header(default="anonymous", alias="X-User-Id"),
):
    """Send a message and stream the response via SSE.

    Returns a text/event-stream with JSON chunks:
        {"token": "some text"}  — partial token
        {"done": true}          — streaming complete
        {"error": "message"}    — error occurred
    """
    mgr = get_session_manager()
    engine = get_chat_engine()

    # Verify session exists
    session = await mgr.store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    # Get current system prompt
    system_prompt = session.get("system_prompt", "")

    async def event_generator():
        full_response = ""
        try:
            async for token in engine.stream_chat(
                message=body.message,
                session_id=session_id,
                model_name=body.model_name,
                system_prompt=system_prompt,
            ):
                full_response += token
                yield _sse_event({"token": token})

            # Persist messages after successful completion
            try:
                await mgr.append_message(
                    session_id=session_id,
                    role="user",
                    content=body.message,
                    model_name=body.model_name,
                )
                await mgr.append_message(
                    session_id=session_id,
                    role="assistant",
                    content=full_response,
                    model_name=body.model_name,
                )

                # Auto-generate title on first exchange
                if session["title"] == "新对话":
                    await mgr.auto_generate_title(
                        session_id=session_id,
                        user_message=body.message,
                    )
            except Exception as exc:
                logger.error("Failed to persist messages: %s", exc)

            yield _sse_event({"done": True})

        except Exception as exc:
            logger.error("Chat streaming error: %s", exc)
            yield _sse_event({"error": str(exc), "done": True})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
