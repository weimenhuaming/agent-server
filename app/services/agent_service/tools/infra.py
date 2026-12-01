"""
 todo 后续把这个文件给成engine（本质是工具引擎，负责调用工具）

"""

import asyncio
import json
import logging
from dataclasses import dataclass

from langchain_core.messages import ToolMessage

from services.agent_service.tools import registry

logger = logging.getLogger(__name__)


# ToolRun 工具对象
@dataclass
@dataclass
class ToolRun:
    tool_call_id: str           # 对应哪次 tool_call
    name: str                   # 工具名
    ok: bool                    # 成功/失败
    tool_message: ToolMessage   # 要回灌给模型的消息


def _error_run(tc_id: str, name: str, msg: str) -> ToolRun:
    return ToolRun(
        tool_call_id=tc_id,
        name=name,
        ok=False,
        tool_message=ToolMessage(
            content=f"工具执行失败:{msg}", tool_call_id=tc_id, name=name, status="error"
        ),
    )

# execute_tool_call 执行器函数
async def execute_tool_call(
    tool_call: dict, conversation_id: int, timeout: float = 5.0, max_retries: int = 2
) -> ToolRun:
    """执行单个工具调用：超时保护 + 失败重试 + 错误回灌（不抛异常）。"""
    name = tool_call["name"]
    tc_id = tool_call["id"]
    args = dict(tool_call.get("args") or {})

    tool = registry.get_tool(name)
    if tool is None:
        return _error_run(tc_id, name, f"未知工具 {name}")

    # 系统注入会话主键，模型看不到该参数
    if name in registry.INJECT_CONVERSATION:
        args["conversation_id"] = conversation_id

    retries = 0 if name in registry.NO_RETRY else max_retries
    attempt = 0
    while True:
        try:
            result = await asyncio.wait_for(tool.ainvoke(args), timeout=timeout)
            content = json.dumps(result, ensure_ascii=False, default=str)
            return ToolRun(
                tool_call_id=tc_id,
                name=name,
                ok=True,
                tool_message=ToolMessage(content=content, tool_call_id=tc_id, name=name),
            )
        except Exception as e:  # noqa: BLE001 - 统一兜底转错误回灌
            attempt += 1
            if attempt > retries:
                logger.exception("工具执行失败 name=%s", name)
                return _error_run(tc_id, name, type(e).__name__)
            await asyncio.sleep(0.2 * attempt)