"""Entry point — starts both the FastAPI backend and the Gradio frontend.

The FastAPI server handles all business logic (chat, sessions, models).
The Gradio server is a pure UI that calls the API.

    uv run python -m src.main
"""

from __future__ import annotations

import asyncio
import threading

import gradio as gr
import uvicorn

from src.api.server import create_api_app
from src.config import get_settings
from src.ui.app import create_app as create_ui_app
from src.ui.components import APP_CSS
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def _run_api(host: str, port: int) -> None:
    """Run the FastAPI server (blocking, in a daemon thread)."""
    api_app = create_api_app()
    uvicorn.run(api_app, host=host, port=port, log_level="info")


def main() -> None:
    """Start both API server and Gradio UI."""
    settings = get_settings()

    # API server listens on a separate port
    api_port = 8000
    api_host = settings.APP_HOST

    logger.info("Starting API server on %s:%d ...", api_host, api_port)
    api_thread = threading.Thread(
        target=_run_api,
        args=(api_host, api_port),
        daemon=True,
    )
    api_thread.start()

    # Brief pause to let the API server bind before Gradio starts
    import time
    time.sleep(1.0)

    # Gradio UI (frontend only — calls API internally)
    api_base_url = f"http://{api_host}:{api_port}"
    logger.info("Starting Gradio UI on %s:%d ...", settings.APP_HOST, settings.APP_PORT)
    logger.info("API backend at %s", api_base_url)

    ui_app = create_ui_app(api_base_url=api_base_url)

    ui_app.queue(
        default_concurrency_limit=10,
        max_size=100,
    ).launch(
        server_name=settings.APP_HOST,
        server_port=settings.APP_PORT,
        share=False,
        theme=gr.themes.Soft(),
        css=APP_CSS,
    )


if __name__ == "__main__":
    main()
