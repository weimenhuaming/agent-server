from sqlalchemy.ext.asyncio import AsyncSession
from app.infras.db.models import Conversation


class ConversationRepo:
    def __init__(self, db: AsyncSession):
        self.db: AsyncSession = db

    async def create(self, user_id: str) -> Conversation:
        """
        创建会话记录
        :param user_id: 用户唯一标识
        :return: 已填充自增主键的会话实体对象
        """
        conv = Conversation(user_id=user_id)
        self.db.add(conv)
        await self.db.flush()
        return conv

    async def get_by_id(self, conversation_id: int) -> type[Conversation] | None:
        """
        根据会话ID查询会话
        :param conversation_id: 会话主键ID
        :return: 会话实体对象，不存在则返回None
        """
        return await self.db.get(Conversation, conversation_id)

    async def update_status(self, conversation_id: int, status: str) -> None:
        """
        更新会话状态
        :param conversation_id: 会话主键ID
        :param status: 会话状态（进行中 / 已转人工 / 已结束）
        :return: 无
        """
        conv = await self.get_by_id(conversation_id)
        if conv is not None:
            conv.status = status