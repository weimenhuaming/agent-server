"""消息表 messages 的增删改查。"""

from sqlalchemy import select

import app.infras.db.mysql_client as db
from app.infras.db.models import Conversation, Message


async def append_message(
    conversation_id: int,
    role: str,
    content: str | None = None,
    tool_calls: list | None = None,
    tool_call_id: str | None = None,
) -> int:
    """追加一条消息，返回消息主键。"""
    async with db.async_session() as s:
        msg = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            tool_calls=tool_calls,
            tool_call_id=tool_call_id,
        )
        s.add(msg)
        await s.commit()
        return msg.id


async def list_messages(conversation_id: int) -> list[Message]:
    """按写入顺序列出某会话的全部消息。"""
    async with db.async_session() as s:
        result = await s.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id)
        )
        return list(result.scalars())


async def list_conversations_with_messages() -> list[tuple[int, list[Message]]]:
    """返回 [(会话 id, 消息列表)]，供对话挖知识读取语料。"""
    async with db.async_session() as s:
        conv_ids = list(
            (await s.execute(select(Conversation.id).order_by(Conversation.id))).scalars()
        )
        out: list[tuple[int, list[Message]]] = []
        for cid in conv_ids:
            msgs = list(
                (
                    await s.execute(
                        select(Message)
                        .where(Message.conversation_id == cid)
                        .order_by(Message.id)
                    )
                ).scalars()
            )
            out.append((cid, msgs))
        return out