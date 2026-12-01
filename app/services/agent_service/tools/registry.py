"""
工具注册中心
作用 : 对项目中Ai可调用的工具做集中的登记和统一管理的地方

通过 dict 对工具做映射，后续通过get_tool函数做查询
"""

from langchain_core.tools import BaseTool

from services.agent_service.tools.business import (
    create_ticket,
    query_faq,
    query_logistics,
    query_order,
    query_product,
)

# 工具列表
_ALL: list[BaseTool] = [
    query_order,
    query_product,
    query_logistics,
    query_faq,
    create_ticket
]

# 将工具注册到map中，做映射
_BY_NAME: dict[str, BaseTool] = {t.name: t for t in _ALL}

NO_RETRY: set[str] = {"create_ticket"}  # 写类工具不自动重试
INJECT_CONVERSATION: set[str] = {"create_ticket"}  # 需注入会话主键的工具


def get_all_tools() -> list[BaseTool]:
    return _ALL


def get_tool(name: str) -> BaseTool | None:
    return _BY_NAME.get(name)