from pymilvus import MilvusClient

from app.infras.vector.vrepo_collection import FIELD_VECTOR


class DocumentRepo:
    """Milvus 中向量记录（切块）的增删改查。"""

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

    PAGE_SIZE = 50

    def __init__(self, client: MilvusClient):
        self.client: MilvusClient = client

    def upsert(self, collection: str, rows: list[dict]) -> None:
        if not rows:
            return
        payload = []
        for r in rows:
            chunk_id = r.get("chunk_id") or str(r["id"])
            chunk_no = r.get("chunk_no")
            if chunk_no is None:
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
        self.client.upsert(collection, payload)

    def search(self, collection: str, vector: list[float], top_k: int) -> list[dict]:
        res = self.client.search(
            collection,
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

    def delete(self, collection: str, id: int) -> None:
        self.client.delete(collection, filter=f"id == {int(id)}")

    def clear(self, collection: str) -> int:
        if not self.client.has_collection(collection):
            return 0

        total = self.count(collection)
        last_id = -(2**63)
        while True:
            rows = self.client.query(
                collection,
                filter=f"id > {last_id}",
                output_fields=["id"],
                limit=self.PAGE_SIZE,
            )
            rows = getattr(rows, "data", rows)
            if not rows:
                break
            ids = sorted(int(r["id"]) for r in rows)
            self.client.delete(collection, filter=f"id in [{', '.join(map(str, ids))}]")
            last_id = ids[-1]
            if len(ids) < self.PAGE_SIZE:
                break
        return total

    def count(self, collection: str) -> int:
        if not self.client.has_collection(collection):
            return 0
        res = self.client.query(collection, filter="id >= 0", output_fields=["count(*)"])
        rows = getattr(res, "data", res)
        return int(rows[0]["count(*)"])

    def list(self, collection: str, page: int = 1, page_size: int = 10, category: str | None = None) -> list[dict]:
        if not self.client.has_collection(collection):
            return []

        cols = ["id", *self.DEFAULT_FIELDS]
        skip, need = (page - 1) * page_size, page_size
        items: list[dict] = []
        last_id = -(2**63)
        while need > 0:
            rows = self.client.query(
                collection,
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
        where = (
            'content_type == "{}"'.format(category.replace("\\", "\\\\").replace('"', '\\"'))
            if category
            else ""
        )
        if where and extra:
            return f"({where}) and {extra}"
        return where or (extra or "")