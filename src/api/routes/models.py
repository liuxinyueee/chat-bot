"""Model and role info API routes."""

from __future__ import annotations

from fastapi import APIRouter

from src.api.schemas import ModelInfo, RoleInfo
from src.chat.prompts import get_preset_roles
from src.models.factory import get_available_models

router = APIRouter(prefix="/api", tags=["info"])


@router.get("/models", response_model=ModelInfo)
async def list_models() -> ModelInfo:
    """Return all available model names."""
    return ModelInfo(models=get_available_models())


@router.get("/roles", response_model=RoleInfo)
async def list_roles() -> RoleInfo:
    """Return all preset roles with their system prompts."""
    return RoleInfo(roles=get_preset_roles())
