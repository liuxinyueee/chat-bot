"""FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import chat, models, sessions
from src.utils.logger import setup_logger

logger = setup_logger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown logic."""
    # Startup: initialize DB
    logger.info("Initializing database...")
    await sessions.init_session_manager()
    logger.info("API server ready")
    yield
    # Shutdown (nothing to do for SQLite)
    logger.info("API server shutting down")


def create_api_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        A FastAPI instance with all routes registered.
    """
    app = FastAPI(
        title="Chat-Bot API",
        description="REST API for the multi-model chat bot with streaming support",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS — allow Gradio UI (different port) to call the API
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register route modules
    app.include_router(sessions.router)
    app.include_router(chat.router)
    app.include_router(models.router)

    # Health check
    @app.get("/api/health")
    async def health():
        return {"status": "ok"}

    logger.info("API routes registered")
    return app
