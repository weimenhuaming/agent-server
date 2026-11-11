"""
提取 QA：从历史客服对话中抽取可复用的问答对。

本模块只做「抽取」这一件事：
    历史对话文本 → LLM 结构化抽取 → list[QaPair]

不写数据库、不去重、不向量化。要落库请用 scripts/build_qa_memory_script/mining.py。

单独跑（会打印抽取结果，方便调 prompt）：
    uv run python -m scripts.build_qa_memory_script.extract_qa
"""

import asyncio
import sys

from pydantic import BaseModel, Field

from app.core.llm.llm import get_chat_model
from app.core.prompts.prompt import MINING_PROMPT
from app.infras.db import repository


class QaPair(BaseModel):
    """一条可复用的问答对。"""

    question: str = Field(description="通用问法,去掉具体订单号/人名")
    answer: str = Field(description="客服原答,不编造")


class QaExtraction(BaseModel):
    """一次抽取的结果，可能为空。"""

    pairs: list[QaPair] = Field(default_factory=list, description="抽出的问答对,可为空")


async def extract_qa(conversation_texts: list[str], model=None) -> list[QaPair]:
    """从若干段对话文本里抽取可复用的问答对。

    Args:
        conversation_texts: 每段是一组对话（user/assistant 行拼成）
        model: 可选，测试时注入假模型
    """
    model = model or get_chat_model()
    chain = MINING_PROMPT | model.with_structured_output(QaExtraction)
    result: QaExtraction = await chain.ainvoke(
        {"conversations": "\n---\n".join(conversation_texts)}
    )
    return result.pairs


async def load_conversation_texts() -> list[tuple[str, str]]:
    """从数据库读历史对话，返回 [(source_ref, 对话文本)]。"""
    convs = await repository.list_conversations_with_messages()
    out: list[tuple[str, str]] = []
    for conv_id, msgs in convs:
        lines = [f"{m.role}: {m.content}" for m in msgs if m.content]
        if lines:
            out.append((f"conv:{conv_id}", "\n".join(lines)))
    return out


async def main() -> None:
    """命令行：读库里的对话，抽取并打印，不写库。"""
    sources = await load_conversation_texts()
    print(f"读取到 {len(sources)} 组对话\n")

    if not sources:
        print("没有历史对话可抽取。")
        return

    pairs = await extract_qa([t for _, t in sources])

    if not pairs:
        print("没有抽到可复用的问答对。")
        return

    print(f"抽取到 {len(pairs)} 对：\n")
    for i, p in enumerate(pairs, 1):
        print(f"  [{i}] Q: {p.question}")
        print(f"      A: {p.answer}\n")


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))