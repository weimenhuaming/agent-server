from __future__ import annotations

from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import AsyncSession
from app.infras.db.repo_message import MessageRepo
from services.agent_service.trace import _prepare_turn, _text


class ConversationNotFound(Exception):
    pass

async def chat(db: AsyncSession, user_id, message, conversation_id, model=None) -> AsyncIterator[dict]:
    conversation_id, messages, ai, runs = await _prepare_turn(
        db, user_id, message, conversation_id, model
    )

    if not ai.tool_calls:
        yield {"type": "delta", "text": _text(ai)}
        yield {"type": "done", "conversation_id": conversation_id}
        return

    for tc in ai.tool_calls:
        yield {"type": "tool", "name": tc.get("name") or ""}

    chunks: list[str] = []
    async for chunk in model.astream(
        [*messages, ai, *(r.tool_message for r in runs)]
    ):
        text = chunk.content if isinstance(chunk.content, str) else _text(chunk)
        if not text:
            continue
        chunks.append(text)
        yield {"type": "delta", "text": text}

    await MessageRepo(db).create(
        conversation_id, "assistant", content="".join(chunks)
    )

    await db.commit()
    yield {"type": "done", "conversation_id": conversation_id}