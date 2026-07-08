"""Session CRUD API routes."""

from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, Response

from src.api.schemas import (
    MessageResponse,
    ModelSwitchRequest,
    RenameRequest,
    RoleSwitchRequest,
    SessionCreate,
    SessionDetailResponse,
    SessionListItem,
    SessionResponse,
)
from src.chat.prompts import get_role_prompt
from src.session.manager import SessionManager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter(prefix="/api/sessions", tags=["sessions"])

# Shared session manager instance (set by server.py)
_session_mgr: SessionManager | None = None


def get_session_manager() -> SessionManager:
    """Return the global session manager instance."""
    global _session_mgr
    if _session_mgr is None:
        _session_mgr = SessionManager()
    return _session_mgr


async def init_session_manager() -> None:
    """Initialize the session manager (DB setup)."""
    mgr = get_session_manager()
    await mgr.initialize()


# ── Routes ──────────────────────────────────────────────────────

@router.post("", response_model=SessionResponse, status_code=201)
async def create_session(
    body: SessionCreate,
    x_user_id: str = Header(default="anonymous", alias="X-User-Id"),
) -> SessionResponse:
    """Create a new empty chat session."""
    mgr = get_session_manager()
    session = await mgr.create_session(
        user_id=x_user_id,
        model_name=body.model_name,
        system_prompt=body.system_prompt,
        preset_role=body.preset_role,
    )
    return SessionResponse(**session)


@router.get("", response_model=list[SessionListItem])
async def list_sessions(
    x_user_id: str = Header(default="anonymous", alias="X-User-Id"),
) -> list[SessionListItem]:
    """List all sessions for the current user, newest first."""
    mgr = get_session_manager()
    sessions = await mgr.list_sessions(x_user_id)
    return [SessionListItem(**s) for s in sessions]


@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session(session_id: str) -> SessionDetailResponse:
    """Get a session with all its messages."""
    mgr = get_session_manager()
    result = await mgr.load_session(session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return SessionDetailResponse(
        session=SessionResponse(**result["session"]),
        messages=[MessageResponse(**m) for m in result["messages"]],
    )


@router.put("/{session_id}/title", response_model=SessionResponse)
async def rename_session(
    session_id: str,
    body: RenameRequest,
) -> SessionResponse:
    """Rename a session."""
    mgr = get_session_manager()
    await mgr.rename_session(session_id, body.title.strip())
    session = await mgr.store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return SessionResponse(**session)


@router.put("/{session_id}/model", response_model=SessionResponse)
async def switch_model(
    session_id: str,
    body: ModelSwitchRequest,
) -> SessionResponse:
    """Switch the model for an ongoing session."""
    mgr = get_session_manager()
    await mgr.switch_model(session_id, body.model_name)
    session = await mgr.store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return SessionResponse(**session)


@router.put("/{session_id}/role", response_model=SessionResponse)
async def switch_role(
    session_id: str,
    body: RoleSwitchRequest,
) -> SessionResponse:
    """Switch the preset role for a session."""
    mgr = get_session_manager()
    system_prompt = get_role_prompt(body.role_name)
    await mgr.switch_role(session_id, body.role_name, system_prompt)
    session = await mgr.store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return SessionResponse(**session)


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    """Delete a session and all its messages."""
    mgr = get_session_manager()
    await mgr.delete_session(session_id)
    return Response(status_code=204)
