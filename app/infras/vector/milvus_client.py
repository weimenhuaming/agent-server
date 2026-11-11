from pymilvus import CollectionSchema, DataType, FieldSchema, MilvusClient

from app.config import settings

COLLECTION = "knowledge"
DIM = 1024

# 现有集合的字段名（dense 存稠密向量；sparse/text 为混合检索预留，本章单路不用）
FIELD_VECTOR = "dense"


def get_client(url: str | None = None) -> MilvusClient:
    return MilvusClient(uri=url or settings.milvus_url)


def ensure_collection(client: MilvusClient) -> None:
    """幂等：已存在则确保加载；不存在则按 schema 建集合 + AUTOINDEX/COSINE 索引 + 加载。

    主键 id = MySQL knowledge_chunks.id（auto_id=False，由我方提供），
    使重跑按 id upsert 幂等。
    """
    if client.has_collection(COLLECTION):
        client.load_collection(COLLECTION)
        return

    schema = CollectionSchema(
        [
            FieldSchema("id", DataType.INT64, is_primary=True, auto_id=False),
            FieldSchema(FIELD_VECTOR, DataType.FLOAT_VECTOR, dim=DIM),
            # text 为混合检索的中文分词字段，本章单路不用，
            # 但与既有集合保持同构，避免 reset 后重建的 schema 与 upsert 不一致
            FieldSchema("text", DataType.VARCHAR, max_length=16384),
            FieldSchema("question", DataType.VARCHAR, max_length=2048),
            FieldSchema("answer", DataType.VARCHAR, max_length=8192),
            FieldSchema("section_path", DataType.VARCHAR, max_length=512),
            FieldSchema("content_type", DataType.VARCHAR, max_length=32),
            FieldSchema("category", DataType.VARCHAR, max_length=255),
        ]
    )
    client.create_collection(COLLECTION, schema=schema)
    index_params = client.prepare_index_params()
    index_params.add_index(
        field_name=FIELD_VECTOR, index_type="AUTOINDEX", metric_type="COSINE"
    )
    client.create_index(COLLECTION, index_params)
    client.load_collection(COLLECTION)


def upsert_vectors(client: MilvusClient, rows: list[dict]) -> None:
    """按 id upsert 向量；rows 的键为 id / vector / question / answer（+ 可选元数据）。"""
    if not rows:
        return
    payload = []
    for r in rows:
        question = r["question"]
        answer = r["answer"]
        item = {
            "id": r["id"],
            FIELD_VECTOR: r["vector"],
            # text 为混合检索的中文分词字段（现有集合必填），本章单路检索不用它，仅写入备用
            "text": f"{question}\n{answer}",
            "question": question,
            "answer": answer,
            "section_path": r.get("section_path") or "",
            "content_type": r.get("content_type") or "",
            "category": r.get("category") or "",
        }
        payload.append(item)
    client.upsert(COLLECTION, payload)


def search(client: MilvusClient, vector: list[float], top_k: int) -> list[dict]:
    # 集合含 dense/sparse 两个向量字段，必须显式指定 anns_field，否则 Milvus 报 1100
    res = client.search(
        COLLECTION,
        data=[vector],
        limit=top_k,
        anns_field=FIELD_VECTOR,
        output_fields=["question", "answer"],
        search_params={"metric_type": "COSINE"},
    )
    return [
        {
            "id": h["id"],
            "score": float(h["distance"]),
            "question": h["entity"]["question"],
            "answer": h["entity"]["answer"],
        }
        for h in res[0]
    ]


def count(client: MilvusClient) -> int:
    """统计集合内实体数。

    注意：collection_stats 的 row_count 在数据未 flush 时可能滞后为 0，
    这里改用 query + count(*) 拿准数。
    """
    res = client.query(
        COLLECTION, filter="id >= 0", output_fields=["count(*)"]
    )
    # 不同版本可能返回 list[dict] 或带 data 包装的对象
    rows = getattr(res, "data", res)
    return int(rows[0]["count(*)"])


def reset(client: MilvusClient) -> None:
    """删集合（清库重建用）。"""
    if client.has_collection(COLLECTION):
        client.drop_collection(COLLECTION)