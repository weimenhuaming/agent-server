"""
把 data/result/chunks.json 里的知识块写入 MySQL knowledge_chunks（vectorize_status=pending）。

运行：uv run python -m scripts.script_building_db
"""

import asyncio
import json
from pathlib import Path

from services.agent_service.rag.dualwrite import write_pending
from app.infras.db.mysql_client import AsyncSessionLocal
from app.infras.vector.chunks import Chunk

ROOT = Path(__file__).resolve().parents[1]
IN_FILE = ROOT / "data" / "result" / "chunks.json"


async def main() -> None:
    data = json.loads(IN_FILE.read_text(encoding="utf-8"))
    chunks = [Chunk(**item) for item in data]

    # 按 doc_id 分组，每份文档单独写一次（邻居指针只在文档内相连）
    by_doc: dict[str, list[Chunk]] = {}
    for c in chunks:
        by_doc.setdefault(c.doc_id, []).append(c)

    async with AsyncSessionLocal() as db:
        for doc_id, doc_chunks in by_doc.items():
            ids = await write_pending(db, doc_chunks)
            print(f"{doc_id}: {len(ids)} 块")

    print(f"共写入 {len(chunks)} 块")


if __name__ == "__main__":
    asyncio.run(main())