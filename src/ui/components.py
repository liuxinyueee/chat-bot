"""Reusable UI component builders for the Gradio interface."""

from __future__ import annotations

import gradio as gr


def build_sidebar() -> tuple:
    """Build the left sidebar components.

    Returns:
        (new_session_btn, session_radio, rename_textbox, rename_btn, delete_btn)
    """
    with gr.Column(elem_classes=["sidebar"]):
        gr.Markdown("## 🤖 Chat-Bot")

        new_session_btn = gr.Button(
            "📝 新建会话",
            variant="primary",
            elem_classes=["new-session-btn"],
        )

        gr.Markdown("### 历史会话")

        session_radio = gr.Radio(
            choices=[],
            label="",
            interactive=True,
            elem_classes=["session-list"],
        )

        with gr.Row():
            rename_textbox = gr.Textbox(
                label="重命名标题",
                placeholder="输入新标题",
                scale=3,
                interactive=True,
            )
            rename_btn = gr.Button("✏️ 确认", scale=1, size="sm")

        delete_btn = gr.Button(
            "🗑️ 删除当前会话",
            variant="stop",
            size="sm",
        )

    return new_session_btn, session_radio, rename_textbox, rename_btn, delete_btn


def build_main_area() -> tuple:
    """Build the main chat area components.

    Returns:
        (chatbot, msg_input, send_btn, model_dropdown, role_dropdown)
    """
    with gr.Column(scale=3, elem_classes=["main-area"]):
        chatbot = gr.Chatbot(
            label="对话",
            height=600,
            elem_classes=["chat-window"],
        )

        with gr.Row():
            msg_input = gr.Textbox(
                placeholder="输入消息，按 Enter 发送...",
                label="",
                scale=8,
                container=False,
            )
            send_btn = gr.Button("发送", variant="primary", scale=1)

        with gr.Row():
            model_dropdown = gr.Dropdown(
                choices=[],
                label="模型",
                value=None,
                interactive=True,
                scale=1,
                allow_custom_value=True,
            )
            role_dropdown = gr.Dropdown(
                choices=[],
                label="预设角色",
                value=None,
                interactive=True,
                scale=1,
                allow_custom_value=True,
            )

    return chatbot, msg_input, send_btn, model_dropdown, role_dropdown


# Reusable CSS
APP_CSS = """
.sidebar { padding: 12px; min-width: 240px; }
.main-area { padding: 12px; flex-grow: 1; }
.session-list { max-height: 400px; overflow-y: auto; }
.new-session-btn { margin-bottom: 16px; width: 100%; }
.chat-window { min-height: 500px; }
footer { visibility: hidden; }
"""
