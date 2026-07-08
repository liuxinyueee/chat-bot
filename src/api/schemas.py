"""Pydantic schemas for API request/response models."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ── Session ─────────────────────────────────────────────────────

class SessionCreate(BaseModel):
    """Request to create a new session."""
    model_config = {"protected_namespaces": ()}

    model_name: str = "deepseek-chat"
    system_prompt: str = ""
    preset_role: str = ""


class SessionResponse(BaseModel):
    """Session metadata returned by the API."""
    model_config = {"protected_namespaces": ()}

    id: str
    user_id: str
    title: str
    model_name: str
    system_prompt: str
    preset_role: str
    created_at: str
    updated_at: str


class SessionListItem(BaseModel):
    """Brief session info for list display."""
    model_config = {"protected_namespaces": ()}

    id: str
    title: str
    model_name: str
    preset_role: str
    updated_at: str


class RenameRequest(BaseModel):
    """Request to rename a session."""
    title: str = Field(..., min_length=1, max_length=100)


class ModelSwitchRequest(BaseModel):
    """Request to switch model mid-conversation."""
    model_config = {"protected_namespaces": ()}

    model_name: str


class RoleSwitchRequest(BaseModel):
    """Request to switch preset role."""
    role_name: str


# ── Messages ────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    """A single chat message."""
    model_config = {"protected_namespaces": ()}

    id: str
    session_id: str
    role: str
    content: str
    model_name: str
    created_at: str


class SessionDetailResponse(BaseModel):
    """Full session data including messages."""
    session: SessionResponse
    messages: list[MessageResponse]


# ── Chat ────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    """Request to send a chat message."""
    model_config = {"protected_namespaces": ()}

    message: str = Field(..., min_length=1)
    model_name: str = "deepseek-chat"


class ChatStreamChunk(BaseModel):
    """A single token in the streaming response (SSE)."""
    token: str = ""
    done: bool = False
    error: str = ""


# ── Model / Role Info ───────────────────────────────────────────

class ModelInfo(BaseModel):
    """Available model info."""
    models: list[str]


class RoleInfo(BaseModel):
    """Available preset roles."""
    roles: dict[str, str]


# ── Generic ─────────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    """Standard error response."""
    detail: str
