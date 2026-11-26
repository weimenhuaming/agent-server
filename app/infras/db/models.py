from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infras.db.mysql_client import Base


class Conversation(Base):
    """会话表。"""

    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="主键ID"
    )
    user_id: Mapped[str] = mapped_column(String(64), comment="用户唯一标识")
    status: Mapped[str] = mapped_column(
        Enum("进行中", "已转人工", "已结束"),
        server_default="进行中",
        comment="会话状态：进行中 / 已转人工 / 已结束",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        comment="更新时间",
    )


class Message(Base):
    """消息表。assistant 带工具调用时 tool_calls 存 JSON。"""

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="主键ID"
    )
    conversation_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("conversations.id"), comment="所属会话ID"
    )
    role: Mapped[str] = mapped_column(
        Enum("user", "assistant", "tool"),
        comment="消息角色：user / assistant / tool",
    )
    content: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="消息文本内容"
    )
    tool_calls: Mapped[list | None] = mapped_column(
        JSON, nullable=True, comment="assistant 发起的工具调用（JSON）"
    )
    tool_call_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True, comment="tool 消息对应的工具调用ID"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), comment="创建时间"
    )


class KnowledgeChunk(Base):
    """知识块表（MySQL 权威源），字段与 chunks.Chunk 对齐。"""

    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="主键ID"
    )
    chunk_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, comment="块ID = doc_id_chunk_no"
    )
    doc_id: Mapped[str] = mapped_column(
        String(32), index=True, comment="原文档ID，用于回源"
    )
    chunk_no: Mapped[int] = mapped_column(Integer, comment="分块序号")
    questions: Mapped[str] = mapped_column(Text, comment="问题/标题，代表该块回答什么")
    answer: Mapped[str] = mapped_column(Text, comment="正文内容，对应 Chunk.content")
    content_type: Mapped[str] = mapped_column(String(32), comment="内容类型：faq / policy / manual")
    is_key_clause: Mapped[int] = mapped_column(
        Integer, server_default="0", comment="是否关键条款：0 否 / 1 是"
    )
    status: Mapped[int] = mapped_column(
        Integer, server_default="0", comment="状态：0 生效 / 1 下线"
    )
    prev_chunk_id: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True, comment="前一个知识块ID（同一文档内相邻块）"
    )
    next_chunk_id: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True, comment="后一个知识块ID（同一文档内相邻块）"
    )
    vector_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True, comment="向量库中对应的向量ID"
    )
    vectorize_status: Mapped[str] = mapped_column(
        Enum("pending", "done"),
        server_default="pending",
        comment="向量化状态：pending 待向量化 / done 已向量化",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        comment="更新时间",
    )