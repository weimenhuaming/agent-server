"""在线检索：按策略走 dense / BM25 / 混合召回，可选重排。"""

from app.core.config import settings
from app.infras.vector import milvus_client
from app.infras.vector.vrepo_search import DocSearchRepo
from app.services.agent_service.rag import embedding, rerank

STRATEGIES = ("vector", "bm25", "hybrid", "hybrid_rerank")


async def search_knowledge(
    query: str,
    strategy: str = "hybrid_rerank",
    top_k: int | None = None,
    category: str | None = None,
    client=None,
    collection: str = "knowledge",
    bm25_text: str | None = None,
) -> list[dict]:
    """
    检索知识库
    :param query: 用户问题（dense 用它的向量）
    :param strategy: vector / bm25 / hybrid / hybrid_rerank
    :param top_k: 返回条数上限
    :param category: 只在该内容类型内检索
    :param client: 可注入的 MilvusClient
    :param collection: 集合名
    :param bm25_text: BM25 检索文本，默认同 query
    :return: [{"id","score","question","answer","chunk_id","doc_id","content_type"[,"rerank_score"]}]
    """
    if strategy not in STRATEGIES:
        raise ValueError(f"未知检索策略：{strategy}，可选 {STRATEGIES}")

    top_k = top_k or settings.rerank_top_k
    bt = bm25_text or query
    client = client or milvus_client.get_client()
    repo = DocSearchRepo(client)

    if strategy == "bm25":
        return await milvus_client.acall(repo.bm25, collection, bt, top_k, category)

    vector = await embedding.embed_query(query)

    if strategy == "vector":
        return await milvus_client.acall(repo.dense, collection, vector, top_k, category)

    # hybrid / hybrid_rerank：先双路召回
    hits = await milvus_client.acall(
        repo.hybrid, collection, vector, bt, settings.recall_top_k,
        settings.recall_top_k, category,
    )
    if strategy == "hybrid":
        return hits[:top_k]

    # hybrid_rerank：对召回结果精排（rerank 走上游 async，不进 Milvus 线程）
    docs = [f"{h['question']} {h['answer']}" for h in hits]
    ranked = await rerank.rerank(query, docs, top_n=top_k)
    out = []
    for idx, score in ranked:
        h = dict(hits[idx])
        h["rerank_score"] = score
        out.append(h)
    return out