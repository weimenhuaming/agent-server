from pymilvus import (
    CollectionSchema,
    DataType,
    FieldSchema,
    Function,
    FunctionType,
    MilvusClient,
)


DIM = 1024

# 稠密向量字段名
FIELD_VECTOR = "dense"
# 混合检索：BM25 分词字段与稀疏向量字段
FIELD_TEXT = "text"
FIELD_SPARSE = "sparse"
BM25_FUNCTION = "text_bm25"


def build_schema() -> CollectionSchema:
    """
    构造集合 schema：标量字段与 chunks.Chunk 对齐，
    额外加 dense（稠密向量）、text（中文分词）+ sparse（BM25 稀疏向量）支撑混合检索。
    :return: CollectionSchema 对象
    """
    return CollectionSchema(
        [
            FieldSchema("id", DataType.INT64, is_primary=True, auto_id=False),  # = MySQL knowledge_chunks.id
            FieldSchema(FIELD_VECTOR, DataType.FLOAT_VECTOR, dim=DIM),
            # text = question + answer 拼接，供 BM25 分词；恒长于 answer(8192)，放宽到 16384
            # 分词器用 jieba（Milvus Lite 与 Standalone 都支持；"chinese" 仅 Standalone 可用）
            FieldSchema(
                FIELD_TEXT,
                DataType.VARCHAR,
                max_length=16384,
                enable_analyzer=True,
                analyzer_params={"type": "jieba"},
            ),
            FieldSchema(FIELD_SPARSE, DataType.SPARSE_FLOAT_VECTOR),
            FieldSchema("chunk_id", DataType.VARCHAR, max_length=64),  # {doc_id}_{chunk_no}
            FieldSchema("doc_id", DataType.VARCHAR, max_length=32),  # 原文档ID，用于回源
            FieldSchema("chunk_no", DataType.INT64),  # 文档内分块序号
            FieldSchema("question", DataType.VARCHAR, max_length=2048),  # 对应 Chunk.questions
            FieldSchema("answer", DataType.VARCHAR, max_length=8192),  # 对应 Chunk.content
            FieldSchema("content_type", DataType.VARCHAR, max_length=32),
            FieldSchema("created_at", DataType.INT64),
            FieldSchema("updated_at", DataType.INT64),
            FieldSchema("status", DataType.INT64),  # 0 生效 / 1 下线
            FieldSchema("is_key_clause", DataType.INT64),  # 0 否 / 1 是
        ],
        functions=[
            Function(
                name=BM25_FUNCTION,
                input_field_names=[FIELD_TEXT],
                output_field_names=[FIELD_SPARSE],
                function_type=FunctionType.BM25,
            )
        ],
    )


class CollectionRepo:
    def __init__(self, client: MilvusClient):
        self.client: MilvusClient = client

    def exists(self, collection: str) -> bool:
        return self.client.has_collection(collection)

    def list(self) -> list[str]:
        return sorted(self.client.list_collections())

    def create(self, collection: str) -> None:
        if self.exists(collection):
            self.client.load_collection(collection)
            return

        self.client.create_collection(collection, schema=build_schema())
        self.create_index(collection)

    def create_index(self, collection: str) -> None:
        """
        稠密字段建 AUTOINDEX/COSINE
        稀疏字段建 SPARSE_INVERTED_INDEX/BM25
        """
        index_params = self.client.prepare_index_params()
        index_params.add_index(
            field_name=FIELD_VECTOR, index_type="AUTOINDEX", metric_type="COSINE"
        )
        index_params.add_index(
            field_name=FIELD_SPARSE, index_type="SPARSE_INVERTED_INDEX", metric_type="BM25"
        )
        self.client.create_index(collection, index_params)
        self.client.load_collection(collection)

    def drop(self, collection: str) -> None:
        if self.exists(collection):
            self.client.drop_collection(collection)