from pymilvus import CollectionSchema, DataType, FieldSchema, MilvusClient


DIM = 1024

# 稠密向量字段名（sparse/text 为混合检索预留，本章单路不用）
FIELD_VECTOR = "dense"


def build_schema() -> CollectionSchema:
    """
    构造集合 schema：字段严格与 chunks.Chunk 对齐（一个切块 = 向量库里的一条文档）
    仅额外保留 id（主键，对应 MySQL knowledge_chunks.id）与 dense（向量本身）
    :return: CollectionSchema 对象
    """
    return CollectionSchema(
        [
            FieldSchema("id", DataType.INT64, is_primary=True, auto_id=False),  # = MySQL knowledge_chunks.id
            FieldSchema(FIELD_VECTOR, DataType.FLOAT_VECTOR, dim=DIM),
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
        ]
    )


class CollectionRepo:
    """
    Milvus 集合本身的操作（建集合 / 建索引 / 加载 / 释放 / 删除）。
    只管集合结构，向量记录的写入与检索见 DocumentRepo。
    集合名由各方法传入，一个 repo 实例可操作任意集合。
    主键 id = MySQL knowledge_chunks.id（auto_id=False，由我方提供），
    使重跑按 id upsert 幂等。
    """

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
        为稠密向量字段建 AUTOINDEX 索引并加载集合
        :param collection: 集合名
        :return: 无
        """
        index_params = self.client.prepare_index_params()
        index_params.add_index(
            field_name=FIELD_VECTOR, index_type="AUTOINDEX", metric_type="COSINE"
        )
        self.client.create_index(collection, index_params)
        self.client.load_collection(collection)

    def drop(self, collection: str) -> None:
        if self.exists(collection):
            self.client.drop_collection(collection)