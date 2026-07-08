"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from functools import lru_cache

from dotenv import load_dotenv

# Load .env from project root
_project_root = Path(__file__).resolve().parent.parent
load_dotenv(_project_root / ".env")


class Settings:
    """Application settings with environment variable fallback."""

    # DeepSeek
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

    # App
    APP_HOST: str = os.getenv("APP_HOST", "127.0.0.1")
    APP_PORT: int = int(os.getenv("APP_PORT", "7860"))

    # Data
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", str(_project_root / "data")))
    DB_PATH: Path = DATA_DIR / "chat.db"

    # Supported DeepSeek models
    AVAILABLE_MODELS: list[str] = [
        "deepseek-chat",      # DeepSeek-V3
        "deepseek-reasoner",  # DeepSeek-R1
    ]

    DEFAULT_MODEL: str = "deepseek-chat"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    settings = Settings()
    # Ensure data directory exists
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    return settings
