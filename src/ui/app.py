"""Gradio Blocks app assembly and event binding.

All component building and event wiring must happen inside the
``with gr.Blocks()`` context manager.

The UI is a pure frontend — it calls the FastAPI backend for all
business logic. The API base URL is passed in at construction time.
"""

from __future__ import annotations

import gradio as gr

from src.chat.prompts import get_role_names
from src.models.factory import get_available_models
from src.ui.components import build_main_area, build_sidebar
from src.ui.event_handlers import (
    handle_delete_session,
    handle_model_switch,
    handle_new_session,
    handle_page_load,
    handle_rename_session,
    handle_role_switch,
    handle_select_session,
    handle_send_message,
    init_api_client,
)
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def create_app(api_base_url: str = "http://127.0.0.1:8000") -> gr.Blocks:
    """Build and wire up the complete Gradio application.

    Args:
        api_base_url: Base URL of the FastAPI backend.

    Returns:
        A fully configured gr.Blocks instance ready for launch.
    """
    # Init the shared API client so handlers can reach the backend
    init_api_client(api_base_url)
    logger.info("API client → %s", api_base_url)

    with gr.Blocks(title="Chat-Bot", fill_width=True) as app:

        # ── Hidden state ──────────────────────────────────────────
        session_id_state = gr.State(value="")
        model_state = gr.State(value="deepseek-chat")

        # ── Layout ────────────────────────────────────────────────
        with gr.Row(equal_height=False):
            with gr.Column(scale=1):
                (
                    new_session_btn,
                    session_radio,
                    rename_textbox,
                    rename_btn,
                    delete_btn,
                ) = build_sidebar()

            with gr.Column(scale=3):
                (
                    chatbot,
                    msg_input,
                    send_btn,
                    model_dropdown,
                    role_dropdown,
                ) = build_main_area()

        # ── Populate dropdowns ────────────────────────────────────
        available_models = get_available_models()
        default_model = available_models[0] if available_models else "deepseek-chat"
        model_dropdown.choices = [(m, m) for m in available_models]
        model_dropdown.value = default_model

        role_names = get_role_names()
        role_dropdown.choices = [(r, r) for r in role_names]
        role_dropdown.value = role_names[0] if role_names else "通用助手"

        # ── Page Load ─────────────────────────────────────────────
        app.load(
            fn=handle_page_load,
            outputs=[
                session_id_state,
                chatbot,
                session_radio,
                model_dropdown,
                role_dropdown,
            ],
        )

        # ── New Session ───────────────────────────────────────────
        new_session_btn.click(
            fn=handle_new_session,
            outputs=[
                session_id_state,
                chatbot,
                session_radio,
                model_dropdown,
                role_dropdown,
            ],
        )

        # ── Select Session ────────────────────────────────────────
        session_radio.change(
            fn=handle_select_session,
            inputs=[session_radio],
            outputs=[
                session_id_state,
                chatbot,
                session_radio,
                model_dropdown,
                role_dropdown,
            ],
        )

        # ── Send Message (Enter + button) ─────────────────────────
        send_inputs = [msg_input, chatbot, session_id_state, model_dropdown]
        send_outputs = [chatbot, msg_input, session_id_state]

        msg_input.submit(fn=handle_send_message, inputs=send_inputs, outputs=send_outputs)
        send_btn.click(fn=handle_send_message, inputs=send_inputs, outputs=send_outputs)

        # ── Model Switch ──────────────────────────────────────────
        model_dropdown.change(
            fn=handle_model_switch,
            inputs=[model_dropdown, session_id_state],
            outputs=[session_id_state, session_radio],
        )

        # ── Role Switch ───────────────────────────────────────────
        role_dropdown.change(
            fn=handle_role_switch,
            inputs=[role_dropdown, session_id_state],
            outputs=[session_id_state, session_radio],
        )

        # ── Rename ────────────────────────────────────────────────
        rename_btn.click(
            fn=handle_rename_session,
            inputs=[rename_textbox, session_id_state],
            outputs=[session_id_state, session_radio, rename_textbox],
        )

        # ── Delete ────────────────────────────────────────────────
        delete_btn.click(
            fn=handle_delete_session,
            inputs=[session_id_state],
            outputs=[
                session_id_state,
                chatbot,
                session_radio,
                model_dropdown,
                role_dropdown,
            ],
        )

        logger.info("App assembled successfully")

    return app
