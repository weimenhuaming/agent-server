from pymilvus import AnnSearchRequest, MilvusClient, RRFRanker

from app.infras.vector.vrepo_collection import FIELD_SPARSE, FIELD_VECTOR


class DocSearchRepo:
    """Milvus 检索：dense 向量 / BM25 关键词 / 混合检索。"""

    # 检索时返回的字段（question/answer 供拼重排文本）
    SEARCH_FIELDS = ["chunk_id", "doc_id", "question", "answer", "content_type"]

    def __init__(self, client: MilvusClient):
        self.client: MilvusClient = client

    def dense(self, collection: str,
              vector: list[float],
              top_k: int,
              content_type: str | None = None,
              ) -> list[dict]:
        """dense 向量检索"""
        res = self.client.search(
            collection,
            data=[vector],
            limit=top_k,
            anns_field=FIELD_VECTOR,
            output_fields=self.SEARCH_FIELDS,
            search_params={"metric_type": "COSINE"},
            filter=self._cat_expr(content_type),
        )
        return [self._hit(h) for h in res[0]]

    def bm25(self, collection: str,
             text: str,
             top_k: int,
             content_type: str | None = None,
             ) -> list[dict]:
        """BM25 关键词检索"""
        res = self.client.search(
            collection,
            data=[text],
            limit=top_k,
            anns_field=FIELD_SPARSE,
            output_fields=self.SEARCH_FIELDS,
            search_params={"metric_type": "BM25"},
            filter=self._cat_expr(content_type),
        )
        return [self._hit(h) for h in res[0]]

    def hybrid(self, collection: str,
               vector: list[float],
               text: str,
               top_k: int,
               recall: int = 50,
               content_type: str | None = None,
               ) -> list[dict]:
        """dense + BM25 双路召回，RRF 融合"""
        expr = self._cat_expr(content_type)
        reqs = [
            AnnSearchRequest(
                data=[vector], anns_field=FIELD_VECTOR,
                param={"metric_type": "COSINE"}, limit=recall, expr=expr,
            ),
            AnnSearchRequest(
                data=[text], anns_field=FIELD_SPARSE,
                param={"metric_type": "BM25"}, limit=recall, expr=expr,
            ),
        ]
        res = self.client.hybrid_search(
            collection, reqs=reqs, ranker=RRFRanker(), limit=top_k,
            output_fields=self.SEARCH_FIELDS,
        )
        return [self._hit(h) for h in res[0]]

    @staticmethod
    def _hit(h: dict) -> dict:
        e = h["entity"]
        return {
            "id": h["id"],
            "score": float(h["distance"]),
            "chunk_id": e.get("chunk_id", ""),
            "doc_id": e.get("doc_id", ""),
            "question": e.get("question", ""),
            "answer": e.get("answer", ""),
            "content_type": e.get("content_type", ""),
        }

    @staticmethod
    def _cat_expr(content_type: str | None) -> str:
        if not content_type:
            return ""
        safe = content_type.replace("\\", "\\\\").replace('"', '\\"')
        return f'content_type == "{safe}"'