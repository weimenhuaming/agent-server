"""CLI:把 knowledge_chunks 里 pending 的块向量化写入 Milvus(幂等可重跑)。

运行:uv run python -m scripts.build_kb_script.vectorize
"""

import asyncio

from app.core.rag import dualwrite
from app.infras.db.mysql_client import AsyncSessionLocal
from app.infras.vector import milvus_client


async def main() -> None:
    client = milvus_client.get_client()
    milvus_client.ensure_collection(client)
    async with AsyncSessionLocal() as db:
        n = await dualwrite.vectorize_pending(db, client)
    print(f"✅ 本次向量化 {n} 块;Milvus 现有 {milvus_client.count(client)} 条")


if __name__ == "__main__":
    asyncio.run(main())