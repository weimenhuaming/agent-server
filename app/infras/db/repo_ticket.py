"""人工工单表 tickets 的增删改查。"""

from datetime import datetime

import app.infras.db.mysql_client as db
from app.infras.db.models import Conversation, Ticket

_TICKET_SEQ = 0


def _gen_ticket_no() -> str:
    global _TICKET_SEQ
    _TICKET_SEQ += 1
    return f"T{datetime.now():%Y%m%d%H%M%S}{_TICKET_SEQ:03d}"


async def create_ticket(
    conversation_id: int, description: str, ticket_type: str
) -> str:
    """建人工工单，并把会话状态置为「已转人工」。"""
    ticket_no = _gen_ticket_no()
    async with db.async_session() as s:
        s.add(
            Ticket(
                ticket_no=ticket_no,
                conversation_id=conversation_id,
                description=description,
                ticket_type=ticket_type,
            )
        )
        conv = await s.get(Conversation, conversation_id)
        if conv is not None:
            conv.status = "已转人工"
        await s.commit()
    return ticket_no