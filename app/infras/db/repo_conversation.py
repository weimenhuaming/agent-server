"""会话表 conversations 的增删改查。"""

import app.infras.db.mysql_client as db
from app.infras.db.models import Conversation


async def create_conversation(user_id: str) -> int:
    """新建会话，返回会话主键。"""
    async with db.async_session() as s:
        conv = Conversation(user_id=user_id)
        s.add(conv)
        await s.commit()
        return conv.id


async def get_conversation(conversation_id: int) -> Conversation | None:
    async with db.async_session() as s:
        return await s.get(Conversation, conversation_id)


async def set_conversation_status(conversation_id: int, status: str) -> None:
    """更新会话状态（进行中 / 已转人工 / 已结束）。"""
    async with db.async_session() as s:
        conv = await s.get(Conversation, conversation_id)
        if conv is not None:
            conv.status = status
            await s.commit()