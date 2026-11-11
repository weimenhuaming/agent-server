"""数据访问层。

按表拆分在各模块里：
    conversation  会话 conversations
    message       消息 messages
    ticket        人工工单 tickets
    knowledge     知识块 knowledge_chunks
    staging       挖知识暂存 qa_extraction_staging

所有函数在这里统一导出，调用方写：
    from app.infras.db import repository
    await repository.create_conversation(user_id)

也可以按需只导入某张表的模块：
    from app.infras.db.repository import knowledge
    await knowledge.list_pending_chunks()
"""

from app.infras.db.repository.conversation import (
    create_conversation,
    get_conversation,
    set_conversation_status,
)
from app.infras.db.repository.knowledge import (
    count_chunks_by_content_types,
    count_chunks_by_status,
    insert_knowledge_chunk,
    list_all_questions,
    list_pending_chunks,
    mark_chunk_vectorized,
    set_chunk_neighbors,
)
from app.infras.db.repository.message import (
    append_message,
    list_conversations_with_messages,
    list_messages,
)
from app.infras.db.repository.staging import (
    insert_staging,
    list_staging_by_status,
    set_staging_status,
)
from app.infras.db.repository.ticket import create_ticket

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