"""数据访问层统一出口。

按表拆分在各自模块里：
    conversation_repo  会话 conversations
    message_repo       消息 messages
    ticket_repo        人工工单 tickets
    knowledge_repo     知识块 knowledge_chunks
    staging_repo       挖知识暂存 qa_extraction_staging

这里把所有函数重新导出，调用方仍可 `from app.infras.db import repository`
后用 `repository.create_conversation(...)` 这样访问。
"""

from app.infras.db.conversation_repo import (
    create_conversation,
    get_conversation,
    set_conversation_status,
)
from app.infras.db.knowledge_repo import (
    count_chunks_by_content_types,
    count_chunks_by_status,
    insert_knowledge_chunk,
    list_all_questions,
    list_pending_chunks,
    mark_chunk_vectorized,
    set_chunk_neighbors,
)
from app.infras.db.message_repo import (
    append_message,
    list_conversations_with_messages,
    list_messages,
)
from app.infras.db.staging_repo import (
    insert_staging,
    list_staging_by_status,
    set_staging_status,
)
from app.infras.db.ticket_repo import create_ticket

__all__ = [
    # 会话
    "create_conversation",
    "get_conversation",
    "set_conversation_status",
    # 消息
    "append_message",
    "list_messages",
    "list_conversations_with_messages",
    # 工单
    "create_ticket",
    # 知识块
    "insert_knowledge_chunk",
    "list_pending_chunks",
    "mark_chunk_vectorized",
    "set_chunk_neighbors",
    "count_chunks_by_status",
    "list_all_questions",
    "count_chunks_by_content_types",
    # 暂存表
    "insert_staging",
    "list_staging_by_status",
    "set_staging_status",
]