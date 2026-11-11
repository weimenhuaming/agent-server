"""
双写chunk
1.数据源 → MySQL 写 pending(如果向量化成功则为done)
2.向量化 → Milvus

"""

from collections.abc import Iterator

from app.core.rag import embedding
from app.infras.db import repository
from app.infras.vector import milvus_client
from scripts.chunk_script.chunk import Chunk


async def write_pending(chunks: list[Chunk]) -> list[int]:
    """按顺序把一份文档的 chunks 写入 MySQL（status=pending），并连好 prev/next 指针。"""
    ids: list[int] = []
    for c in chunks:
        cid = await repository.insert_knowledge_chunk(
            c.category,
            c.questions,
            c.answer,
            section_path=c.section_path,
            content_type=c.content_type,
            is_key_clause=c.is_key_clause,
        )
        ids.append(cid)

    for i, cid in enumerate(ids):
        prev_id = ids[i - 1] if i > 0 else None
        next_id = ids[i + 1] if i < len(ids) - 1 else None
        await repository.set_chunk_neighbors(cid, prev_id, next_id)
    return ids


def _batches(items: list, size: int) -> Iterator[list]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


async def vectorize_pending(client, batch_size: int = 64) -> int:
    """
    幂等可重跑：取 pending → 拼文本向量化 → Milvus upsert(PK=id) → 标 done。
    崩在任意批，重跑只捡剩余 pending；Milvus 按 id upsert，天然无重。
    """
    pending = await repository.list_pending_chunks()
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
            await repository.mark_chunk_vectorized(r.id, str(r.id))
        done += len(batch)
    return done