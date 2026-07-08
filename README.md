# 🤖 Chat-Bot

基于 **FastAPI + LangChain + Gradio** 的前后端分离智能对话机器人，支持 DeepSeek 模型、流式输出、会话管理和预设角色切换。

---

## 项目架构

```
┌─────────────────────────┐      HTTP/SSE       ┌──────────────────────┐
│   FastAPI Backend :8000  │◄────────────────────│  Gradio Frontend     │
│                         │                      │        :7860         │
│  /api/sessions  (CRUD)  │  ◄── REST JSON ──►  │  侧边栏 / 对话 / 输入 │
│  /api/sessions/{id}/chat│  ◄── SSE Stream ──►  │  (纯 UI, 无业务逻辑)  │
│  /api/models             │                      │                      │
│  /api/roles              │                      └──────────────────────┘
│                         │
│  ┌─────────────────────┐│
│  │ ChatEngine (流式)    ││
│  │ SessionManager (CRUD)││
│  │ SQLite (aiosqlite)   ││
│  │ ModelFactory / Adapter││
│  └─────────────────────┘│
└─────────────────────────┘
```

- **后端 (FastAPI)**：承载全部业务逻辑，REST API + SSE 流式响应，独立部署
- **前端 (Gradio)**：纯展示层，通过 `httpx` 异步调用后端 API，零业务逻辑

---

## 功能清单

| 功能              | 状态 | 说明                                                            |
| ----------------- | ---- | --------------------------------------------------------------- |
| 🌊 流式输出       | ✅   | Token 级实时渲染，SSE (Server-Sent Events)                      |
| 🔄 多轮会话       | ✅   | 完整上下文记忆，支持长对话                                      |
| 🎛️ 模型切换     | ✅   | 支持初始切换 + 中途切换 (deepseek-chat / deepseek-reasoner)     |
| ⚡ 全链路异步     | ✅   | asyncio + FastAPI + LangChain Async API                         |
| 👥 多用户隔离     | ✅   | 基于 X-User-Id Header 的匿名多用户隔离                          |
| 📝 新建会话       | ✅   | 一键创建空白对话                                                |
| 📋 历史会话列表   | ✅   | 侧边栏列表，按时间倒序                                          |
| 🔀 会话切换       | ✅   | 点击历史会话恢复上下文                                          |
| 🏷️ 标题自动生成 | ✅   | 首轮对话后 LLM 自动生成标题（降级为截断策略）                   |
| ✏️ 标题重命名   | ✅   | 手动编辑会话标题                                                |
| 💾 会话持久化     | ✅   | SQLite 存储，重启不丢失                                         |
| 🎭 预设角色       | ✅   | 8 种内置角色（通用/代码/写作/翻译/教学/头脑风暴/陈奕恒/杨博文） |
| 🔁 角色切换       | ✅   | 随时切换 system prompt，不影响历史消息                          |
| 🗑️ 删除会话     | ✅   | 删除会话及所有消息                                              |

---

## 项目结构

```
chat-bot/
├── pyproject.toml              # 项目元数据与依赖
├── .env.example                # 环境变量模板
├── README.md                   # 本文件
├── DESIGN.md                   # 详细设计文档
│
├── src/
│   ├── main.py                 # 入口：同时启动 FastAPI + Gradio
│   ├── config.py               # 配置管理 (环境变量)
│   │
│   ├── api/                    # ── FastAPI 后端 ──
│   │   ├── server.py           # FastAPI 应用工厂 + 生命周期
│   │   ├── schemas.py          # Pydantic 请求/响应模型
│   │   └── routes/
│   │       ├── sessions.py     # 会话 CRUD API
│   │       ├── chat.py         # 聊天 + SSE 流式 API
│   │       └── models.py       # 模型/角色信息 API
│   │
│   ├── models/                 # 模型适配层 (后端使用)
│   │   ├── base.py             # 抽象基类
│   │   ├── deepseek_adapter.py # DeepSeek 适配器
│   │   └── factory.py          # 模型工厂
│   │
│   ├── chat/                   # 对话核心 (后端使用)
│   │   ├── engine.py           # 对话引擎 (LangChain)
│   │   ├── history.py          # 历史管理
│   │   ├── streaming.py        # 流式输出工具
│   │   └── prompts.py          # 预设 Prompt / 角色
│   │
│   ├── session/                # 会话持久化 (后端使用)
│   │   ├── manager.py          # 会话 CRUD + 标题生成
│   │   └── store.py            # SQLite 持久化
│   │
│   ├── ui/                     # ── Gradio 前端 ──
│   │   ├── app.py              # 界面组装 + 事件绑定
│   │   ├── components.py       # UI 组件工厂 + CSS
│   │   ├── event_handlers.py   # 事件处理 (仅调用 API)
│   │   └── api_client.py       # HTTP 客户端 (调用 FastAPI)
│   │
│   └── utils/
│       └── logger.py           # 日志工具
│
└── data/                       # 运行时数据 (自动创建)
    └── chat.db                 # SQLite 数据库
```

---

### 环境准备
本项目使用 `uv` 管理依赖，请确保已安装 `uv`：

```bash
# 安装 uv（如未安装）
pip install uv
```

## 快速开始

### 1. 环境要求

- Python >= 3.12
- uv (包管理工具)
- DeepSeek API Key (https://platform.deepseek.com)


### 2. 创建并激活虚拟环境
```bash
uv venv

# 激活虚拟环境（Windows）
.venv\Scripts\activate

# 激活虚拟环境（macOS/Linux）
source .venv/bin/activate
```

### 3. 安装依赖（从 pyproject.toml 自动读取）
```bash
uv sync
```
### 4. 配置环境变量
```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env，填入你的 DeepSeek API Key
# DEEPSEEK_API_KEY=sk-your-actual-key
```

### 5. 启动

```bash
# 一键启动 (FastAPI :8000 + Gradio :7860)
uv run python -m src.main
```

启动后：

- **API 文档**: 访问 **http://127.0.0.1:8000/docs** (Swagger UI)
- **聊天界面**: 访问 **http://127.0.0.1:7860** (Gradio UI)

### 6. 修改监听地址/端口

在 `.env` 中设置：

```env
APP_HOST=0.0.0.0    # 允许外部访问
APP_PORT=7860       # Gradio 前端端口
```

API 后端默认运行在 **端口 8000**。

---

## API 接口一览

| 方法       | 路径                         | 说明                  |
| ---------- | ---------------------------- | --------------------- |
| `GET`    | `/api/health`              | 健康检查              |
| `GET`    | `/api/models`              | 可用模型列表          |
| `GET`    | `/api/roles`               | 预设角色列表          |
| `POST`   | `/api/sessions`            | 创建新会话            |
| `GET`    | `/api/sessions`            | 列出用户会话          |
| `GET`    | `/api/sessions/{id}`       | 获取会话详情 (含消息) |
| `PUT`    | `/api/sessions/{id}/title` | 重命名会话            |
| `PUT`    | `/api/sessions/{id}/model` | 切换模型              |
| `PUT`    | `/api/sessions/{id}/role`  | 切换预设角色          |
| `POST`   | `/api/sessions/{id}/chat`  | 发送消息 (SSE 流式)   |
| `DELETE` | `/api/sessions/{id}`       | 删除会话              |

访问 **http://127.0.0.1:8000/docs** 可在线测试全部接口。

---

## 使用指南

### 基本对话

1. 页面加载后自动创建或加载最近会话
2. 在底部输入框输入消息，按 **Enter** 或点击 **发送**
3. 回复通过 SSE 流式逐字显示

### 模型切换

- **初始切换**：新会话默认使用 `deepseek-chat`，可通过下拉菜单选择
- **中途切换**：对话过程中随时切换模型，后续消息使用新模型

### 会话管理

| 操作     | 方法                                            |
| -------- | ----------------------------------------------- |
| 新建会话 | 点击侧边栏**📝 新建会话**                 |
| 切换会话 | 点击侧边栏历史列表中的会话                      |
| 重命名   | 在输入框中输入新标题 → 点击**✏️ 确认** |
| 删除     | 点击**🗑️ 删除当前会话**                 |

### 预设角色

- 从底部 **预设角色** 下拉菜单选择角色
- 切换后立即生效，不影响已有历史消息
- 内置 8 种角色：通用助手、代码专家、写作助手、翻译官、学习导师、头脑风暴、陈奕恒、杨博文

---

## 支持模型

| 模型                  | 说明                  |
| --------------------- | --------------------- |
| `deepseek-chat`     | DeepSeek-V3，通用对话 |
| `deepseek-reasoner` | DeepSeek-R1，深度推理 |

通过 OpenAI 兼容 API 接入，可在 `src/models/` 中扩展其他 Provider。

---

## 技术栈

| 层       | 技术                         | 说明                    |
| -------- | ---------------------------- | ----------------------- |
| API 框架 | FastAPI + Uvicorn            | REST + SSE 流式         |
| LLM 框架 | LangChain + langchain-openai | 统一模型调用            |
| 前端     | Gradio 6.x (Blocks)          | 纯 UI，无业务逻辑       |
| 异步     | asyncio 全链路               | API → ChatEngine → DB |
| 存储     | SQLite + aiosqlite           | WAL 模式，轻量零配置    |
| HTTP     | httpx (async)                | 前端 → 后端通信        |

---

## 扩展计划

- [ ] 用户认证 (JWT / Session)
- [ ] 消息重新生成 / 编辑
- [ ] 导出会话 (Markdown / JSON)
- [ ] 更多模型 Provider (Anthropic, 千问, etc.)
- [ ] 工具调用 (Function Calling)
- [ ] Docker 部署支持
