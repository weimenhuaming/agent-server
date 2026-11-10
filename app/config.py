from __future__ import annotations
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",  # .env 里存在但未声明的变量不报错
        case_sensitive=False,
    )

    # ---------- 应用基础 ----------
    app_name: str = "agent-server"

    # ---------- 服务监听 ----------
    host: str = "127.0.0.1"
    port: int = 8000

    # ---------- 大模型 ----------
    llm_provider: str = "deepseek"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    llm_token_budget: str = "2000"


settings = Settings()