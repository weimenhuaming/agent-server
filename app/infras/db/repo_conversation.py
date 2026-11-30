from sqlalchemy.ext.asyncio import AsyncSession
from app.infras.db.models import Conversation


class ConversationRepo:
    def __init__(self, db: AsyncSession):
        self.db: AsyncSession = db

    async def create(self, user_id: str) -> Conversation:
        conv = Conversation(user_id=user_id)
        self.db.add(conv)
        await self.db.flush()
        return conv

    async def get_by_id(self, conversation_id: int) -> type[Conversation] | None:
        return await self.db.get(Conversation, conversation_id)

    async def update_status(self, conversation_id: int, status: str) -> None:
        conv = await self.get_by_id(conversation_id)
        if conv is not None:
            conv.status = status