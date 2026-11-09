from __future__ import annotations
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict



class Settings(BaseSettings):
    """应用配置项。

    每个字段都会按「字段名（不区分大小写）」从环境变量或 .env 中读取，
    例如 ``app_name`` 对应 ``APP_NAME``。
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # .env 里存在但未声明的变量不报错
        case_sensitive=False,
    )

    # ---------- 应用基础 ----------
    app_name: str = "agent-server"

    # ---------- 服务监听 ----------
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    # ---------- 大模型 ----------
    llm_provider: str = "deepseek"
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    llm_token_budget: str = "2000"


settings = Settings()