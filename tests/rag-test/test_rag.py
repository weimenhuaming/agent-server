"""search_knowledge 的测试：连真实 Milvus（集合 knowledge）+ 真实 embedding。

运行：uv run pytest tests/rag-test/test_rag.py -v -s
"""

from services.agent_service.rag import retrieval


async def test_search_knowledge_filters_by_min_score():
    """只返回 score >= min_score 的命中。"""
    hits = await retrieval.search_knowledge("退货", min_score=0.4)

    print(f"\n命中 {len(hits)} 条：")
    for h in hits:
        print(f"  [id={h['id']}] 准确率={h['score']:.2%}")
        print(f"       问题: {h['question']}")
        print(f"       回答: {h['answer']}")

    assert hits, "库里查不到相关内容"
    # 阈值过滤生效：返回的分数都不低于 min_score
    assert all(h["score"] >= 0.4 for h in hits)