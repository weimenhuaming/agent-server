"""应用配置。

所有配置统一从环境变量（以及项目根目录下的 .env 文件）读取，
并经过 pydantic 校验，拿到手的就是强类型的配置对象。

用法::

    from app.config import settings, get_settings

    settings.app_name      # "agent-server"
    get_settings()         # 在 FastAPI 依赖注入中使用
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, NoDecode

# 项目根目录（app/config.py 的上一级的上一级）
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

EnvName = Literal["development", "testing", "production"]


class Settings(BaseSettings):
    """应用配置项。

    每个字段都会按「字段名（不区分大小写）」从环境变量或 .env 中读取，
    例如 ``app_name`` 对应 ``APP_NAME``。
    """

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        env_file_override=False,  # 真实环境变量优先于 .env
        extra="ignore",  # .env 里存在但未声明的变量不报错
        case_sensitive=False,
    )

    # ---------- 应用基础 ----------
    app_name: str = "agent-server"
    app_env: EnvName = "development"
    app_debug: bool = False

    # ---------- 服务监听 ----------
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    # ---------- 大模型 ----------
    llm_provider: str = "deepseek"
    # SecretStr：打印/日志时自动显示为 **********，避免密钥泄露
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    llm_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    llm_timeout: float = Field(default=60.0, gt=0)

    # ---------- 数据库 ----------
    database_url: str = ""

    # ---------- CORS ----------
    # NoDecode：关闭 pydantic-settings 对复杂类型的默认 JSON 解析，
    #           交给下面的 _split_cors_origins 自行处理，兼容逗号分隔的写法。
    # 为空表示允许所有来源（仅适合开发环境）
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    @field_validator("llm_api_key", mode="before")
    @classmethod
    def _empty_secret_to_none(cls, value: object) -> object:
        """把 .env 里的 ``LLM_API_KEY=`` 视作未配置。"""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: Any) -> Any:
        """支持三种写法：

        - JSON 数组：``["http://a.com","http://b.com"]``
        - 逗号分隔：``http://a.com,http://b.com``
        - 空字符串：视为未配置
        """
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return []
            if text.startswith("["):
                return json.loads(text)
            return [item.strip() for item in text.split(",") if item.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def debug(self) -> bool:
        """调试开关：生产环境强制关闭。"""
        return self.app_debug and not self.is_production


@lru_cache
def get_settings() -> Settings:
    """返回进程内唯一的配置实例（结果被缓存）。

    修改了环境变量后如需重新加载，调用 ``get_settings.cache_clear()``。
    """
    return Settings()


settings = get_settings()