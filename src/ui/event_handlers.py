"""Event handler functions for the Gradio UI.

All handlers are thin wrappers — they call the FastAPI backend via
APIClient, then transform responses into Gradio-compatible updates.
Business logic lives exclusively in the API layer.
"""

from __future__ import annotations

import traceback
from typing import Optional

import gradio as gr

from src.ui.api_client import APIClient
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

# ── Gradio 6.x: dropdown/radio values must be in choice tuples ──
_FALLBACK_MODEL = "deepseek-chat"
_FALLBACK_ROLE = "通用助手"
_EMPTY_RADIO = gr.Radio(choices=[], value=None)

# Shared API client (initialised by create_app)
_api: Optional[APIClient] = None


def init_api_client(base_url: str) -> APIClient:
    """Create and store the global API client."""
    global _api
    _api = APIClient(base_url=base_url)
    return _api


def get_api() -> APIClient:
    """Return the global API client."""
    assert _api is not None, "APIClient not initialised — call init_api_client() first"
    return _api


# ── Helpers ──────────────────────────────────────────────────────

def _log_error(context: str, exc: Exception) -> None:
    logger.error("%s: %s\n%s", context, exc, traceback.format_exc())


async def _build_session_radio(user_id: str):
    """Fetch session list and return a gr.Radio update."""
    try:
        sessions = await get_api().list_sessions(user_id)
    except Exception as exc:
        _log_error("list_sessions", exc)
        return _EMPTY_RADIO

    if not sessions:
        return _EMPTY_RADIO

    choices = [(s["title"], s["id"]) for s in sessions]
    return gr.Radio(choices=choices, value=sessions[0]["id"])


# ── Page Load ────────────────────────────────────────────────────

async def handle_page_load(request: gr.Request) -> tuple:
    """Called once per browser tab. Load or create initial session."""
    api = get_api()
    user_id = request.session_hash

    try:
        sessions = await api.list_sessions(user_id)
    except Exception as exc:
        _log_error("page_load: list_sessions", exc)
        return ("", [], _EMPTY_RADIO, _FALLBACK_MODEL, _FALLBACK_ROLE)

    if sessions:
        try:
            sid = sessions[0]["id"]
            detail = await api.get_session(sid)
            chatbot_data = [
                {"role": m["role"], "content": m["content"]}
                for m in detail["messages"]
                if m["role"] in ("user", "assistant")
            ]
            radio = await _build_session_radio(user_id)
            return (
                sid,
                chatbot_data,
                radio,
                detail["session"]["model_name"],
                detail["session"].get("preset_role", _FALLBACK_ROLE),
            )
        except Exception as exc:
            _log_error("page_load: load_session", exc)

    # Create fresh session
    try:
        s = await api.create_session(user_id=user_id)
        radio = await _build_session_radio(user_id)
        return (s["id"], [], radio, s["model_name"], _FALLBACK_ROLE)
    except Exception as exc:
        _log_error("page_load: create_session", exc)
        return ("", [], _EMPTY_RADIO, _FALLBACK_MODEL, _FALLBACK_ROLE)


# ── New Session ──────────────────────────────────────────────────

async def handle_new_session(request: gr.Request) -> tuple:
    """Create a blank session."""
    api = get_api()
    user_id = request.session_hash

    try:
        s = await api.create_session(user_id=user_id)
        radio = await _build_session_radio(user_id)
        return (s["id"], [], radio, s["model_name"], s.get("preset_role", _FALLBACK_ROLE))
    except Exception as exc:
        _log_error("new_session", exc)
        return ("", [], _EMPTY_RADIO, _FALLBACK_MODEL, _FALLBACK_ROLE)


# ── Select Session ───────────────────────────────────────────────

async def handle_select_session(session_id: str, request: gr.Request) -> tuple:
    """Load a session when clicked in the sidebar."""
    if not session_id:
        return ("", [], gr.Radio(), _FALLBACK_MODEL, _FALLBACK_ROLE)

    api = get_api()
    try:
        detail = await api.get_session(session_id)
    except Exception as exc:
        _log_error("select_session", exc)
        return (session_id, [], gr.Radio(), _FALLBACK_MODEL, _FALLBACK_ROLE)

    chatbot_data = [
        {"role": m["role"], "content": m["content"]}
        for m in detail["messages"]
        if m["role"] in ("user", "assistant")
    ]

    return (
        session_id,
        chatbot_data,
        gr.Radio(),  # unchanged
        detail["session"]["model_name"],
        detail["session"].get("preset_role", _FALLBACK_ROLE),
    )


# ── Send Message (streaming) ─────────────────────────────────────

async def handle_send_message(
    message: str,
    history: list[dict],
    session_id: str,
    model_name: str,
    request: gr.Request,
):
    """Send a message and stream the response token-by-token via SSE."""
    if not message or not message.strip():
        yield history, "", session_id
        return

    api = get_api()
    user_id = request.session_hash

    # Auto-create session if needed
    if not session_id:
        try:
            s = await api.create_session(user_id=user_id, model_name=model_name)
            session_id = s["id"]
        except Exception as exc:
            _log_error("send: auto-create session", exc)
            history.append({"role": "assistant", "content": f"❌ 创建会话失败：{exc}"})
            yield history, "", ""
            return

    # Append user message + assistant placeholder
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": ""})

    # Stream from API
    full_response = ""
    try:
        async for chunk in api.stream_chat(
            session_id=session_id,
            message=message,
            model_name=model_name,
            user_id=user_id,
        ):
            if chunk.get("error"):
                if not full_response:
                    full_response = f"❌ {chunk['error']}"
                history[-1]["content"] = full_response
                yield history, "", session_id
                return

            if chunk.get("done"):
                break

            token = chunk.get("token", "")
            full_response += token
            history[-1]["content"] = full_response
            yield history, "", session_id

    except Exception as exc:
        _log_error("send: stream", exc)
        if not full_response:
            history[-1]["content"] = f"❌ API 连接失败，请确认后端已启动：{exc}"
        yield history, "", session_id
        return

    yield history, "", session_id


# ── Model Switch ─────────────────────────────────────────────────

async def handle_model_switch(
    model_name: str,
    session_id: str,
    request: gr.Request,
) -> tuple:
    """Switch model mid-conversation."""
    if not session_id or not model_name:
        return (session_id, gr.Radio())

    api = get_api()
    try:
        await api.switch_model(session_id, model_name)
    except Exception as exc:
        _log_error("model_switch", exc)

    radio = await _build_session_radio(request.session_hash)
    return (session_id, radio)


# ── Role Switch ──────────────────────────────────────────────────

async def handle_role_switch(
    role_name: str,
    session_id: str,
    request: gr.Request,
) -> tuple:
    """Switch preset role."""
    if not role_name:
        return (session_id, gr.Radio())

    api = get_api()
    user_id = request.session_hash

    try:
        if session_id:
            await api.switch_role(session_id, role_name)
        else:
            s = await api.create_session(user_id=user_id, preset_role=role_name)
            session_id = s["id"]
    except Exception as exc:
        _log_error("role_switch", exc)

    radio = await _build_session_radio(user_id)
    return (session_id, radio)


# ── Rename ───────────────────────────────────────────────────────

async def handle_rename_session(
    new_title: str,
    session_id: str,
    request: gr.Request,
) -> tuple:
    """Rename a session."""
    if not session_id or not new_title or not new_title.strip():
        return (session_id, gr.Radio(), "")

    api = get_api()
    try:
        await api.rename_session(session_id, new_title.strip())
    except Exception as exc:
        _log_error("rename", exc)

    radio = await _build_session_radio(request.session_hash)
    return (session_id, radio, "")


# ── Delete ───────────────────────────────────────────────────────

async def handle_delete_session(
    session_id: str,
    request: gr.Request,
) -> tuple:
    """Delete a session and switch to the next available one."""
    if not session_id:
        return ("", [], _EMPTY_RADIO, _FALLBACK_MODEL, _FALLBACK_ROLE)

    api = get_api()
    user_id = request.session_hash

    try:
        await api.delete_session(session_id)
    except Exception as exc:
        _log_error("delete", exc)

    # Switch to next available session
    try:
        sessions = await api.list_sessions(user_id)
    except Exception:
        sessions = []

    if sessions:
        try:
            new_id = sessions[0]["id"]
            detail = await api.get_session(new_id)
            chatbot_data = [
                {"role": m["role"], "content": m["content"]}
                for m in detail["messages"]
                if m["role"] in ("user", "assistant")
            ]
            radio = await _build_session_radio(user_id)
            return (
                new_id,
                chatbot_data,
                radio,
                detail["session"]["model_name"],
                detail["session"].get("preset_role", _FALLBACK_ROLE),
            )
        except Exception as exc:
            _log_error("delete: load next session", exc)

    # No sessions left — create one
    try:
        s = await api.create_session(user_id=user_id)
        radio = await _build_session_radio(user_id)
        return (s["id"], [], radio, s["model_name"], _FALLBACK_ROLE)
    except Exception as exc:
        _log_error("delete: create fallback", exc)
        return ("", [], _EMPTY_RADIO, _FALLBACK_MODEL, _FALLBACK_ROLE)
