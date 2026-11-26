"""CLI：把 data/kb/*.md 切块写入 knowledge_chunks(pending)。之后跑 vectorize_kb.py。

运行：uv run python -m scripts.build_kb_script.build
"""

import asyncio

from scripts.build_kb_script import sources
from app.core.rag import dualwrite
from app.infras.db.mysql_client import AsyncSessionLocal
from app.infras.vector import chunks as chunks_mod


async def main() -> None:
    total = 0
    async with AsyncSessionLocal() as db:
        for fname, ctype in sources.SOURCE_TYPES.items():
            path = sources.source_path(fname)
            if not path.exists():
                print(f"  跳过 {fname}（文件不存在）")
                continue
            md = path.read_text(encoding="utf-8")
            # 文件名（去掉 .md）作为 doc_id，便于回源与 chunk_id 追溯
            chunks = chunks_mod.build_chunks(
                md, content_type=ctype, doc_id=path.stem
            )
            ids = await dualwrite.write_pending(db, chunks)
            total += len(ids)
            print(f"  {fname}: {len(ids)} 块")
    print(f"✅ 建库(pending):共 {total} 块。下一步:vectorize")


if __name__ == "__main__":
    asyncio.run(main())