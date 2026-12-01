from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession
import asyncio

from services.agent_service.llm.llm import get_chat_model
from core.config import settings
from services.agent_service.memory.memory import trim_history
from services.agent_service.llm.prompt import AGENT_SYSTEM
from services.agent_service.tools.infra import ToolRun, execute_tool_call
from services.agent_service.tools.registry import get_all_tools
from app.infras.db.models import Message
from app.infras.db.repo_conversation import ConversationRepo
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from app.infras.db.repo_message import MessageRepo

@dataclass
class AgentResult:
    conversation_id: int
    answer: str
    tool_calls: list[dict]
    tool_runs: list[ToolRun]

def _text(msg: AIMessage) -> str:
    if isinstance(msg.content, str):
        return msg.content
    # content 为分块 list 时拼接文本片段
    return "".join(p.get("text", "") for p in msg.content if isinstance(p, dict))



def _build_history(rows: list[Message]) -> list[BaseMessage]:
    """跨轮上下文:只回放 user 与「content 非空且无 tool_calls」的 assistant。

    带 tool_calls 的 assistant 常夹带 preamble,不跨轮回放,避免污染续接。
    """
    out: list[BaseMessage] = [SystemMessage(AGENT_SYSTEM)]
    for m in rows:
        if m.role == "user":
            out.append(HumanMessage(m.content or ""))
        elif m.role == "assistant" and m.content and not m.tool_calls:
            out.append(AIMessage(m.content))
    return trim_history(out, max_tokens=int(settings.llm_token_budget))


async def _prepare_turn(
    db: AsyncSession, user_id, message, conversation_id, model
) -> tuple[int, list[BaseMessage], AIMessage, list[ToolRun]]:
    """
    共享编排前半段。
    会话身份 → 落 user → 组装历史 → turn1 bind_tools 定工具 → 落 assistant →
    有工具则并行执行并落 tool。返回 (cid, messages, ai, runs)。
    """
    conv_repo = ConversationRepo(db)
    msg_repo = MessageRepo(db)

    # 延迟导入：agent 也 import 本模块，放函数内避免循环导入
    from services.agent_service.agent import ConversationNotFound

    if conversation_id is None:
        conv = await conv_repo.create(user_id)
        await db.commit()
        conversation_id = conv.id
    elif await conv_repo.get_by_id(conversation_id) is None:
        raise ConversationNotFound(conversation_id)

    await msg_repo.create(conversation_id, "user", content=message)
    await db.commit()

    rows = await msg_repo.list_by_conversation(conversation_id)
    messages = _build_history(rows)

    ai: AIMessage = await model.bind_tools(get_all_tools()).ainvoke(messages)
    await msg_repo.create(
        conversation_id,
        "assistant",
        content=_text(ai) or None,
        tool_calls=ai.tool_calls or None,
    )
    await db.commit()

    runs: list[ToolRun] = []
    if ai.tool_calls:
        runs = list(
            await asyncio.gather(
                *(execute_tool_call(tc, conversation_id) for tc in ai.tool_calls)
            )
        )
        for r in runs:
            await msg_repo.create(
                conversation_id,
                "tool",
                content=r.tool_message.content,
                tool_call_id=r.tool_call_id,
            )
        await db.commit()
    return conversation_id, messages, ai, runs

async def run_agent_turn(
    db: AsyncSession, user_id, message, conversation_id, model=None
) -> AgentResult:
    """非流式出口:一次性返回工具轨迹 + 最终回答(供 /api/agent、eval、单测)。"""
    model = model or get_chat_model()
    conversation_id, messages, ai, runs = await _prepare_turn(
        db, user_id, message, conversation_id, model
    )
    if not ai.tool_calls:
        return AgentResult(conversation_id, _text(ai), [], [])

    # 收敛:不 bind_tools,强制单轮
    final: AIMessage = await model.ainvoke(
        [*messages, ai, *(r.tool_message for r in runs)]
    )
    await MessageRepo(db).create(conversation_id, "assistant", content=_text(final))
    await db.commit()
    return AgentResult(conversation_id, _text(final), ai.tool_calls, runs)