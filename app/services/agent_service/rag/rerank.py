"""重排：把召回的候选文档交给上游 reranker 精排。"""

import httpx

from app.core.config import settings


async def rerank(
    query: str, documents: list[str], top_n: int | None = None
) -> list[tuple[int, float]]:
    """
    对候选文档按与 query 的相关性重排
    :param query: 用户原始问题
    :param documents: 待重排的正文列表
    :param top_n: 返回条数上限，None 表示全部
    :return: [(原下标, 相关性分数)]，按分数降序
    """
    if not documents:
        return []

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{settings.embed_base_url}/rerank",
            headers={"Authorization": f"Bearer {settings.embed_api_key}"},
            json={
                "model": settings.rerank_model,
                "query": query,
                "documents": documents,
                "top_n": top_n or len(documents),
                "return_documents": False,
            },
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])

    ranked = [(int(r["index"]), float(r["relevance_score"])) for r in results]
    ranked.sort(key=lambda x: x[1], reverse=True)
    return ranked[:top_n] if top_n else ranked