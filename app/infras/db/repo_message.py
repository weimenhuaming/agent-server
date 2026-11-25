from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.infras.db.models import Conversation, Message


class MessageRepo:
    def __init__(self, db: AsyncSession):
        self.db: AsyncSession = db

    async def create(
        self,
        conversation_id: int,
        role: str,
        content: str | None = None,
        tool_calls: list | None = None,
        tool_call_id: str | None = None,
    ) -> Message:
        """
        创建消息记录
        :param conversation_id: 所属会话主键ID
        :param role: 消息角色（user / assistant / tool）
        :param content: 消息文本内容
        :param tool_calls: assistant 发起的工具调用（JSON）
        :param tool_call_id: tool 消息对应的工具调用ID
        :return: 已填充自增主键的消息实体对象
        """
        msg = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            tool_calls=tool_calls,
            tool_call_id=tool_call_id,
        )
        self.db.add(msg)
        await self.db.flush()
        return msg

    async def list_by_conversation(self, conversation_id: int) -> list[Message]:
        """
        按写入顺序列出某会话的全部消息
        :param conversation_id: 会话主键ID
        :return: 消息实体列表，按ID升序
        """
        result = await self.db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id)
        )
        return list(result.scalars())

    async def list_conversations_with_messages(
        self,
    ) -> list[tuple[int, list[Message]]]:
        """
        列出所有会话及其消息
        :return: [(会话ID, 该会话消息列表)]，供对话挖知识读取语料
        """
        conv_ids = list(
            (
                await self.db.execute(
                    select(Conversation.id).order_by(Conversation.id)
                )
            ).scalars()
        )
        out: list[tuple[int, list[Message]]] = []
        for cid in conv_ids:
            out.append((cid, await self.list_by_conversation(cid)))
        return out