"""Milvus 连通性冒烟测试。

连接地址来自 .env 的 VECTOR_DB_URI（指向 app/config.py 的 settings.milvus_uri）。

运行：uv run pytest tests/test_milvus.py -v -s
"""

from pymilvus import MilvusClient

from app.config import settings


def test_milvus_connect():
    """能建立连接并读到服务端状态就算通。"""
    print(f"\n连接地址: {settings.milvus_url}")

    client = MilvusClient(uri=settings.milvus_url)
    try:
        collections = client.list_collections()
        print(f"现有集合: {collections}")

        assert isinstance(collections, list), "list_collections 未返回列表"
    finally:
        client.close()