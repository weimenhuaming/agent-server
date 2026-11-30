from pymilvus import MilvusClient

from app.infras.vector.vrepo_collection import FIELD_VECTOR

# 默认集合名（历史默认值；集合名以调用方传入为准）
COLLECTION = "knowledge"


class DocumentRepo:
    """
    Milvus 中向量记录的增删改查（按主键 id 对应 MySQL knowledge_chunks.id）。
    只负责记录本身的读写；集合的建表/加载/删除见 CollectionRepo。
    """

    # 默认返回的字段（严格对应 chunks.Chunk，排除 dense 向量本身）
    DEFAULT_FIELDS = [
        "chunk_id",
        "doc_id",
        "chunk_no",
        "question",
        "answer",
        "content_type",
        "created_at",
        "updated_at",
        "status",
        "is_key_clause",
    ]
    # query 单次返回条数上限（Milvus 服务端已限制，分页必须切片，不能一次取全）
    PAGE_SIZE = 50

    def __init__(self, client: MilvusClient, collection: str = COLLECTION):
        self.client: MilvusClient = client
        self.collection: str = collection

    def upsert(self, rows: list[dict]) -> None:
        """
        按 id 批量写入或更新向量记录（字段严格与 chunks.Chunk 对齐）
        :param rows: [{"id","vector","chunk_id","doc_id","chunk_no","question","answer",
                       "content_type","created_at","updated_at","status","is_key_clause"}]
        :return: 无
        """
        if not rows:
            return
        payload = []
        for r in rows:
            # chunk_id 优先用调用方给的；没给就用主键 id 兜底，保证不写空
            chunk_id = r.get("chunk_id") or str(r["id"])
            chunk_no = r.get("chunk_no")
            if chunk_no is None:
                # 兜底：chunk_id 形如 {doc_id}_{chunk_no}，取最后一段
                tail = chunk_id.rsplit("_", 1)[-1]
                chunk_no = int(tail) if tail.isdigit() else 0
            payload.append(
                {
                    "id": r["id"],
                    FIELD_VECTOR: r["vector"],
                    "chunk_id": chunk_id,
                    "doc_id": r.get("doc_id") or "",
                    "chunk_no": int(chunk_no),
                    "question": r["question"],
                    "answer": r["answer"],
                    "content_type": r.get("content_type") or "",
                    "created_at": int(r.get("created_at") or 0),
                    "updated_at": int(r.get("updated_at") or 0),
                    "status": int(r.get("status") or 0),
                    "is_key_clause": int(r.get("is_key_clause") or 0),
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
        output_fields = output_fields or self.DEFAULT_FIELDS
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
        按内容类型批量删除记录（如整类知识下线）
        :param category: 内容类型（Chunk.content_type，如 faq / policy / manual）
        :return: 无
        """
        self.client.delete(self.collection, filter=self._build_filter(category))

    def clear(self) -> int:
        """
        清空集合内的所有向量记录（保留集合本身与索引，可继续 upsert）。
        Milvus 的 delete 表达式不支持无条件删除，也不支持直接删主键，因此按主键分批删。
        :return: 删除前的记录条数
        """
        if not self.client.has_collection(self.collection):
            return 0

        total = self.count()
        # 每批取一批主键再删，避免一次把全部主键塞进 filter 表达式
        last_id = -(2**63)
        while True:
            rows = self.client.query(
                self.collection,
                filter=f"id > {last_id}",
                output_fields=["id"],
                limit=self.PAGE_SIZE,
            )
            rows = getattr(rows, "data", rows)
            if not rows:
                break
            ids = sorted(int(r["id"]) for r in rows)
            self.delete_by_ids(ids)
            last_id = ids[-1]
            if len(ids) < self.PAGE_SIZE:
                break
        return total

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

    def list_docs(self, page: int = 1, page_size: int = 10, category: str | None = None) -> list[dict]:
        """
        分页列出记录（一条记录就是一个切块/文档），可按内容类型过滤。
        :param page: 页码，从 1 开始
        :param page_size: 每页条数
        :param category: 只取该内容类型（Chunk.content_type，如 faq / policy / manual）；None 表示取全部
        :return: 当前页的记录列表，按 id 升序
        """
        if not self.client.has_collection(self.collection):
            return []

        # Milvus query 只支持 limit/offset 且单次有上限，这里按主键游标翻到目标页
        cols = ["id", *self.DEFAULT_FIELDS]
        skip, need = (page - 1) * page_size, page_size
        items: list[dict] = []
        last_id = -(2**63)
        while need > 0:
            rows = self.client.query(
                self.collection,
                filter=self._build_filter(category, f"id > {last_id}"),
                output_fields=cols,
                limit=min(self.PAGE_SIZE, skip + need),
            )
            rows = getattr(rows, "data", rows)
            if not rows:
                break
            rows.sort(key=lambda r: int(r["id"]))
            last_id = int(rows[-1]["id"])
            if skip:
                drop = min(skip, len(rows))
                rows, skip = rows[drop:], skip - drop
            items.extend(rows)
            need -= len(rows)
            if len(rows) < self.PAGE_SIZE:
                break
        return items[:page_size]

    @staticmethod
    def _build_filter(category: str | None, extra: str | None = None) -> str:
        """
        拼 Milvus filter 表达式
        :param category: 内容类型（对应字段 content_type）；None/空串表示不过滤
        :param extra: 附加条件（如主键游标）
        :return: 表达式字符串；两者都为空时返回 ""
        """
        # 转义反斜杠和双引号，避免值把表达式打断
        where = (
            'content_type == "{}"'.format(category.replace("\\", "\\\\").replace('"', '\\"'))
            if category
            else ""
        )
        if where and extra:
            return f"({where}) and {extra}"
        return where or (extra or "")