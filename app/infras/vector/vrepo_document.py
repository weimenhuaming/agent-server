from pymilvus import MilvusClient

from app.infras.vector.vrepo_collection import COLLECTION, FIELD_VECTOR


class DocumentRepo:
    """Milvus 中向量记录的增删改查（按主键 id 对应 MySQL knowledge_chunks.id）。

    只负责记录本身的读写；集合的建表/加载/删除见 CollectionRepo。
    """

    def __init__(self, client: MilvusClient, collection: str = COLLECTION):
        self.client: MilvusClient = client
        self.collection: str = collection

    def upsert(self, rows: list[dict]) -> None:
        """
        按 id 批量写入或更新向量记录
        :param rows: [{"id","vector","question","answer", 可选 section_path/content_type/category}]
        :return: 无
        """
        if not rows:
            return
        payload = []
        for r in rows:
            question = r["question"]
            answer = r["answer"]
            payload.append(
                {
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
            )
        self.client.upsert(self.collection, payload)

    def search(self, vector: list[float], top_k: int) -> list[dict]:
        """
        按向量检索最相近的记录
        :param vector: 查询向量
        :param top_k: 返回条数上限
        :return: [{"id","score","question","answer"}]，按相似度降序
        """
        # 集合含 dense/sparse 两个向量字段，必须显式指定 anns_field，否则 Milvus 报 1100
        res = self.client.search(
            self.collection,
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

    def get_by_ids(self, ids: list[int], output_fields: list[str] | None = None) -> list[dict]:
        """
        根据主键批量查询记录
        :param ids: 主键ID列表
        :param output_fields: 需要返回的字段，默认返回除向量外的全部字段
        :return: 记录列表，不存在的主键会被忽略
        """
        if not ids:
            return []
        output_fields = output_fields or [
            "text",
            "question",
            "answer",
            "section_path",
            "content_type",
            "category",
        ]
        id_list = ", ".join(str(int(i)) for i in ids)
        return self.client.query(
            self.collection, filter=f"id in [{id_list}]", output_fields=output_fields
        )

    def delete_by_ids(self, ids: list[int]) -> None:
        """
        根据主键批量删除记录
        :param ids: 主键ID列表
        :return: 无
        """
        if not ids:
            return
        id_list = ", ".join(str(int(i)) for i in ids)
        self.client.delete(self.collection, filter=f"id in [{id_list}]")

    def delete_by_category(self, category: str) -> None:
        """
        按分类批量删除记录（如整类知识下线）
        :param category: 知识分类
        :return: 无
        """
        self.client.delete(self.collection, filter=f'category == "{category}"')

    def count(self) -> int:
        """
        统计集合内记录数
        :return: 记录条数
        """
        # collection_stats 的 row_count 在数据未 flush 时可能滞后为 0，改用 query + count(*) 拿准数
        res = self.client.query(
            self.collection, filter="id >= 0", output_fields=["count(*)"]
        )
        # 不同版本可能返回 list[dict] 或带 data 包装的对象
        rows = getattr(res, "data", res)
        return int(rows[0]["count(*)"])