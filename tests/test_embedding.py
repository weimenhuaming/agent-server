"""Embedding 冒烟测试。

调用 .env 里配置的 embedding 上游（默认硅基流动 BAAI/bge-m3），
验证 Key、地址、模型名三项配置确实可用。

运行：uv run pytest tests/test_embedding.py -v -s
"""

from openai import OpenAI

from core.config import settings


def test_embedding_smoke():
    """跑通一次真实 embedding 请求，检查返回向量维度与格式。"""
    client = OpenAI(
        base_url=settings.embed_base_url,
        api_key=settings.embed_api_key,
    )

    resp = client.embeddings.create(
        model=settings.embed_model,
        input="退货政策是什么",
    )

    vector = resp.data[0].embedding

    print(f"\n模型: {settings.embed_model}")
    print(f"维度: {len(vector)}")

    assert len(vector) > 0, "返回了空向量"
    assert all(isinstance(x, float) for x in vector), "向量里含非浮点数"
    # bge-m3 输出 1024 维
    assert len(vector) == 1024, f"维度不符，期望 1024，实际 {len(vector)}"