"""后台首页聚合：每个模块一张卡，依赖没起只影响它自己。"""

import logging

from fastapi import APIRouter
from sqlalchemy import func, select

import app.infras.db.mysqlbase as db
from app.infras.db.models import Conversation, Message, Ticket
from app.infras.vector import milvus_client

logger = logging.getLogger(__name__)
router = APIRouter()


async def _mysql_counts() -> dict | None:
    try:
        async with db.async_session() as s:
            conv = (await s.execute(select(func.count()).select_from(Conversation))).scalar_one()
            msg = (await s.execute(select(func.count()).select_from(Message))).scalar_one()
            ticket = (await s.execute(select(func.count()).select_from(Ticket))).scalar_one()
        return {"conversations": int(conv), "messages": int(msg), "tickets": int(ticket)}
    except Exception:
        logger.exception("读取 MySQL 统计失败")
        return None


async def _kb_counts() -> dict | None:
    try:
        from app.infras.db.models import KnowledgeChunk

        async with db.async_session() as s:
            pending = (
                await s.execute(
                    select(func.count())
                    .select_from(KnowledgeChunk)
                    .where(KnowledgeChunk.vectorize_status == "pending")
                )
            ).scalar_one()
            done = (
                await s.execute(
                    select(func.count())
                    .select_from(KnowledgeChunk)
                    .where(KnowledgeChunk.vectorize_status == "done")
                )
            ).scalar_one()
        return {"pending": int(pending), "done": int(done)}
    except Exception:
        logger.exception("读取知识块统计失败")
        return None


async def _milvus_count() -> int | None:
    try:
        client = milvus_client.get_client()
        if not client.has_collection(milvus_client.COLLECTION):
            return 0
        return milvus_client.count(client)
    except Exception:
        logger.exception("读取 Milvus 统计失败")
        return None


@router.get("/admin/overview")
async def admin_overview():
    mysql = await _mysql_counts()
    kb = await _kb_counts()
    milvus = await _milvus_count()

    # 对话模块
    if mysql is None:
        chat_status, chat_note = "error", "MySQL 读不到"
    elif mysql["conversations"] == 0:
        chat_status, chat_note = "empty", "还没有会话记录"
    else:
        chat_status, chat_note = "ok", f"{mysql['conversations']} 个会话、{mysql['messages']} 条消息"

    # 知识库模块
    if kb is None:
        kb_status, kb_note = "error", "MySQL 读不到"
    elif milvus is None:
        kb_status, kb_note = "error", "Milvus 离线，向量数读不到"
    elif kb["pending"] > 0:
        kb_status, kb_note = "todo", f"{kb['pending']} 块待向量化"
    elif kb["done"] == 0:
        kb_status, kb_note = "empty", "知识库还是空的"
    elif kb["done"] != milvus:
        kb_status, kb_note = "todo", f"MySQL {kb['done']} 块 ≠ Milvus {milvus} 条，需重跑向量化"
    else:
        kb_status, kb_note = "ok", f"{kb['done']} 块已全部向量化，双写一致"

    # 工单模块
    if mysql is None:
        ticket_status, ticket_note = "error", "MySQL 读不到"
    elif mysql["tickets"] == 0:
        ticket_status, ticket_note = "empty", "还没有人工工单"
    else:
        ticket_status, ticket_note = "ok", f"共 {mysql['tickets']} 张工单"

    return {
        "modules": [
            {
                "key": "chat",
                "title": "智能客服对话",
                "status": chat_status,
                "note": chat_note,
                "metrics": mysql or {},
                "entry": "/static/index.html",
                "entry_label": "打开聊天页",
            },
            {
                "key": "kb",
                "title": "知识库",
                "status": kb_status,
                "note": kb_note,
                "metrics": {
                    "pending": kb["pending"] if kb else None,
                    "done": kb["done"] if kb else None,
                    "milvus": milvus,
                },
                "entry": "/kb",
                "entry_label": "进入知识库",
            },
            {
                "key": "tickets",
                "title": "人工工单",
                "status": ticket_status,
                "note": ticket_note,
                "metrics": {"tickets": mysql["tickets"] if mysql else None},
                "entry": None,
                "entry_label": "暂无页面",
            },
        ]
    }