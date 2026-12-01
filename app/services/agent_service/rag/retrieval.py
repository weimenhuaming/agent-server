"""在线检索：问题向量化 → Milvus Top-K → 阈值过滤。"""

from core.config import settings
from services.agent_service.rag import embedding
from app.infras.vector import milvus_client
from app.infras.vector.vrepo_document import DocumentRepo


async def search_knowledge(
    query: str,
    top_k: int | None = None,
    min_score: float | None = None,
    client=None,
    collection: str = "knowledge",
) -> list[dict]:
    """语义检索知识库，返回 [{"id","score","question","answer"}]，已按 min_score 过滤。"""
    top_k = top_k or settings.retrieval_top_k
    min_score = settings.retrieval_min_score if min_score is None else min_score

    # embedding化
    vector = await embedding.embed_query(query)

    # 拿到client
    client = client or milvus_client.get_client()

    # 检索
    hits = DocumentRepo(client).search(collection, vector, top_k)

    return [h for h in hits if h["score"] >= min_score]