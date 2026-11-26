"""
从历史对话构建 QA 记忆的全流程。

    extract_qa() → staging(extracted) → 去重 → knowledge_chunks(pending)

之后跑 build_kb_script.vectorize 补向量。

运行：uv run python -m scripts.build_qa_memory_script.mining
"""

import asyncio
import time

from app.core.rag import dualwrite
from app.infras.db.mysql_client import AsyncSessionLocal
from app.infras.db.repo_knowledge import KnowledgeRepo
from app.infras.vector.chunks import Chunk
from scripts.build_qa_memory_script import dedup, extract_qa


async def mine(db, batch_size: int = 20, model=None) -> dict:
    """挖知识全流程：分批抽取写暂存 → 整体去重 → kept 写 knowledge_chunks(pending)。"""
    sources = await extract_qa.load_conversation_texts()
    batch_no = f"mine-{len(sources)}"

    # 1) 分批抽取 → 写 staging(extracted)
    for start in range(0, len(sources), batch_size):
        batch = sources[start : start + batch_size]
        pairs = await extract_qa.extract_qa([t for _, t in batch], model=model)
        for p in pairs:
            await repository.insert_staging(batch_no, batch[0][0], p.question, p.answer)

    # 2) 整体去重(staging 内 + 对已有 knowledge)
    staged = await repository.list_staging_by_status("extracted")
    existing = await KnowledgeRepo(db).list_all_questions()
    kept, discarded = dedup.dedupe(staged, existing)
    await repository.set_staging_status([s.id for s in kept], "kept")
    await repository.set_staging_status([s.id for s in discarded], "discarded")

    # 3) kept 写 knowledge_chunks(pending)，之后跑 vectorize 补向量
    now = int(time.time())
    chunks = [
        Chunk(
            chunk_id=f"{batch_no}_{i + 1}",
            doc_id=batch_no,
            chunk_no=str(i + 1),
            questions=s.question,
            content=s.answer,
            content_type="mined",
            created_at=now,
            updated_at=now,
            status=0,
            is_key_clause=0,
            section_path="mined",
            category="历史对话",
        )
        for i, s in enumerate(kept)
    ]
    if chunks:
        await dualwrite.write_pending(db, chunks)

    return {
        "sources": len(sources),
        "extracted": len(staged),
        "kept": len(kept),
        "discarded": len(discarded),
    }


async def main() -> None:
    async with AsyncSessionLocal() as db:
        stats = await mine(db)
    print(f"✅ 挖知识:{stats}")


if __name__ == "__main__":
    asyncio.run(main())