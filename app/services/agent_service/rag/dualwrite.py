"""
双写chunk
1.数据源 → MySQL 写 pending(如果向量化成功则为done)
2.向量化 → Milvus

"""

from collections.abc import Iterator

from sqlalchemy.ext.asyncio import AsyncSession

from services.agent_service.rag import embedding
from app.infras.db.repo_knowledge import KnowledgeRepo
from app.infras.vector.chunks import Chunk
from app.infras.vector.vrepo_document import DocumentRepo


async def write_pending(db: AsyncSession, chunks: list[Chunk]) -> list[int]:
    """按顺序把一份文档的 chunks 写入 MySQL（status=pending），并连好 prev/next 指针。"""
    repo = KnowledgeRepo(db)
    ids: list[int] = []
    for c in chunks:
        chunk = await repo.create(
            chunk_id=c.chunk_id,
            doc_id=c.doc_id,
            chunk_no=int(c.chunk_no),
            questions=c.questions,
            answer=c.content,
            content_type=c.content_type,
            is_key_clause=c.is_key_clause,
            status=c.status,
        )
        ids.append(chunk.id)

    for i, cid in enumerate(ids):
        prev_id = ids[i - 1] if i > 0 else None
        next_id = ids[i + 1] if i < len(ids) - 1 else None
        await repo.set_neighbors(cid, prev_id, next_id)
    await db.commit()
    return ids


async def vectorize_pending(
    db: AsyncSession, client, collection: str = "knowledge", batch_size: int = 64
) -> int:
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
        # 向量化文本 = questions + answer 拼接
        texts = [f"{r.questions}\n{r.answer}" for r in batch]
        vectors = await embedding.embed_texts(texts)
        rows = [
            {
                "id": r.id,
                "vector": v,
                "chunk_id": r.chunk_id,
                "doc_id": r.doc_id,
                "chunk_no": r.chunk_no,
                "question": r.questions,
                "answer": r.answer,
                "content_type": r.content_type,
                "status": r.status,
                "is_key_clause": r.is_key_clause,
                "created_at": int(r.created_at.timestamp()) if r.created_at else 0,
                "updated_at": int(r.updated_at.timestamp()) if r.updated_at else 0,
            }
            for r, v in zip(batch, vectors)
        ]
        DocumentRepo(client).upsert(collection, rows)
        for r in batch:
            await repo.mark_vectorized(r.id, str(r.id))
        # 每批提交一次：Milvus 已 upsert，状态落库后可安全重跑
        await db.commit()
        done += len(batch)
    return done