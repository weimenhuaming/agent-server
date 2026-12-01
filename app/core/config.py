from __future__ import annotations
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # 项目根目录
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

    # ---------- 数据库 ----------
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "agent_server"

    # ---------- 向量化（Embedding） ----------
    embed_base_url: str = "https://api.siliconflow.cn/v1"
    embed_api_key: str
    embed_model: str = "bge-m3"

    # ---------- 向量库（Milvus） ----------
    milvus_uri: str = "http://localhost:19530"
    milvus_collection_name: str = "knowledge"
    retrieval_top_k: int = 3
    retrieval_min_score: float = 0.4

    # ---------- 混合检索 + 重排 ----------
    rerank_model: str = "BAAI/bge-reranker-v2-m3"
    recall_top_k: int = 50  # dense/BM25 各召回 Top-50
    rerank_top_k: int = 10  # 精排出 Top-10
    rerank_min_score: float = 0.3  # 重排最高分低于此 → 检索证据低，拒答

    @property
    def database_url(self) -> str:
        """异步连接串，驱动用 asyncmy（MySQL）。"""
        return (
            f"mysql+asyncmy://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )


settings = Settings()