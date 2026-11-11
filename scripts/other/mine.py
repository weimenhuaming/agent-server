"""CLI(可重跑 job):从历史对话挖 QA → 暂存表 → 去重 → 写 knowledge_chunks(pending)。

之后跑 vectorize 向量化。
运行:uv run python -m scripts.build_kb_script.mine
"""

import asyncio

from app.core.rag import mining


async def main() -> None:
    stats = await mining.mine()
    print(f"✅ 挖知识:{stats}")


if __name__ == "__main__":
    asyncio.run(main())