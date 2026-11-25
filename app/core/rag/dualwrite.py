"""
双写chunk
1.数据源 → MySQL 写 pending(如果向量化成功则为done)
2.向量化 → Milvus

"""

from collections.abc import Iterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rag import embedding
from app.infras.db.repo_knowledge import KnowledgeRepo
from app.infras.vector import milvus_client
from scripts.chunk_script.chunk import Chunk


async def write_pending(db: AsyncSession, chunks: list[Chunk]) -> list[int]:
    """按顺序把一份文档的 chunks 写入 MySQL（status=pending），并连好 prev/next 指针。"""
    repo = KnowledgeRepo(db)
    ids: list[int] = []
    for c in chunks:
        chunk = await repo.create(
            c.category,
            c.questions,
            c.answer,
            section_path=c.section_path,
            content_type=c.content_type,
            is_key_clause=c.is_key_clause,
        )
        ids.append(chunk.id)

    for i, cid in enumerate(ids):
        prev_id = ids[i - 1] if i > 0 else None
        next_id = ids[i + 1] if i < len(ids) - 1 else None
        await repo.set_neighbors(cid, prev_id, next_id)
    await db.commit()
    return ids


async def vectorize_pending(db: AsyncSession, client, batch_size: int = 64) -> int:
    """
    幂等可重跑：取 pending → 拼文本向量化 → Milvus upsert(PK=id) → 标 done。
    崩在任意批，重跑只捡剩余 pending；Milvus 按 id upsert，天然无重。
    """

    def _batches(items: list, size: int) -> Iterator[list]:
        for i in range(0, len(items), size):
            yield items[i: i + size]

    repo = KnowledgeRepo(db)
    pending = await repo.list_pending()
    done = 0
    for batch in _batches(pending, batch_size):
        # 向量化文本 = category + questions + answer 三格拼接
        texts = [f"{r.category}\n{r.questions}\n{r.answer}" for r in batch]
        vectors = await embedding.embed_texts(texts)
        rows = [
            {
                "id": r.id,
                "vector": v,
                "question": r.questions,
                "answer": r.answer,
                "section_path": r.section_path,
                "content_type": r.content_type,
                "category": r.category,
            }
            for r, v in zip(batch, vectors)
        ]
        milvus_client.upsert_vectors(client, rows)
        for r in batch:
            await repo.mark_vectorized(r.id, str(r.id))
        # 每批提交一次：Milvus 已 upsert，状态落库后可安全重跑
        await db.commit()
        done += len(batch)
    return done