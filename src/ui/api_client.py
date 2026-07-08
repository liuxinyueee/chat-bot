"""Async HTTP client for the Chat-Bot FastAPI backend."""

from __future__ import annotations

import json
from typing import AsyncIterator, Optional

import httpx

from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class APIClient:
    """Thin async HTTP wrapper around the Chat-Bot REST API."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000") -> None:
        self.base_url = base_url.rstrip("/")
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Lazy-init the httpx client."""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(120.0))
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    def _headers(self, user_id: str) -> dict:
        return {"X-User-Id": user_id}

    # ── Session CRUD ──────────────────────────────────────────

    async def create_session(
        self,
        user_id: str,
        model_name: str = "deepseek-chat",
        system_prompt: str = "",
        preset_role: str = "",
    ) -> dict:
        """POST /api/sessions — create a new session."""
        client = await self._get_client()
        resp = await client.post(
            f"{self.base_url}/api/sessions",
            json={
                "model_name": model_name,
                "system_prompt": system_prompt,
                "preset_role": preset_role,
            },
            headers=self._headers(user_id),
        )
        resp.raise_for_status()
        return resp.json()

    async def list_sessions(self, user_id: str) -> list[dict]:
        """GET /api/sessions — list user's sessions."""
        client = await self._get_client()
        resp = await client.get(
            f"{self.base_url}/api/sessions",
            headers=self._headers(user_id),
        )
        resp.raise_for_status()
        return resp.json()

    async def get_session(self, session_id: str) -> dict:
        """GET /api/sessions/{id} — get session with messages."""
        client = await self._get_client()
        resp = await client.get(f"{self.base_url}/api/sessions/{session_id}")
        resp.raise_for_status()
        return resp.json()

    async def rename_session(self, session_id: str, title: str) -> dict:
        """PUT /api/sessions/{id}/title — rename session."""
        client = await self._get_client()
        resp = await client.put(
            f"{self.base_url}/api/sessions/{session_id}/title",
            json={"title": title},
        )
        resp.raise_for_status()
        return resp.json()

    async def switch_model(self, session_id: str, model_name: str) -> dict:
        """PUT /api/sessions/{id}/model — switch model."""
        client = await self._get_client()
        resp = await client.put(
            f"{self.base_url}/api/sessions/{session_id}/model",
            json={"model_name": model_name},
        )
        resp.raise_for_status()
        return resp.json()

    async def switch_role(self, session_id: str, role_name: str) -> dict:
        """PUT /api/sessions/{id}/role — switch preset role."""
        client = await self._get_client()
        resp = await client.put(
            f"{self.base_url}/api/sessions/{session_id}/role",
            json={"role_name": role_name},
        )
        resp.raise_for_status()
        return resp.json()

    async def delete_session(self, session_id: str) -> None:
        """DELETE /api/sessions/{id} — delete session."""
        client = await self._get_client()
        resp = await client.delete(f"{self.base_url}/api/sessions/{session_id}")
        resp.raise_for_status()

    # ── Chat (SSE streaming) ──────────────────────────────────

    async def stream_chat(
        self,
        session_id: str,
        message: str,
        model_name: str,
        user_id: str,
    ) -> AsyncIterator[dict]:
        """POST /api/sessions/{id}/chat — stream tokens via SSE.

        Yields dicts: {"token": "..."} or {"done": True} or {"error": "..."}
        """
        client = await self._get_client()
        async with client.stream(
            "POST",
            f"{self.base_url}/api/sessions/{session_id}/chat",
            json={"message": message, "model_name": model_name},
            headers=self._headers(user_id),
            timeout=httpx.Timeout(300.0, connect=10.0),
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    try:
                        yield json.loads(line[6:])
                    except json.JSONDecodeError:
                        continue

    # ── Info ──────────────────────────────────────────────────

    async def get_models(self) -> list[str]:
        """GET /api/models — list available models."""
        client = await self._get_client()
        resp = await client.get(f"{self.base_url}/api/models")
        resp.raise_for_status()
        return resp.json()["models"]

    async def get_roles(self) -> dict[str, str]:
        """GET /api/roles — list preset roles."""
        client = await self._get_client()
        resp = await client.get(f"{self.base_url}/api/roles")
        resp.raise_for_status()
        return resp.json()["roles"]
