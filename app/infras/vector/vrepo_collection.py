from pymilvus import CollectionSchema, DataType, FieldSchema, MilvusClient


COLLECTION = "knowledge"
DIM = 1024

# 现有集合的字段名（dense 存稠密向量；sparse/text 为混合检索预留，本章单路不用）
FIELD_VECTOR = "dense"


class CollectionRepo:
    """
    Milvus 集合本身的增删改查（建集合 / 建索引 / 加载 / 释放 / 删除）。
    只管集合结构，向量记录的写入与检索见 DocumentRepo。
    主键 id = MySQL knowledge_chunks.id（auto_id=False，由我方提供），
    使重跑按 id upsert 幂等。
    """

    def __init__(self, client: MilvusClient, collection: str = COLLECTION):
        self.client: MilvusClient = client
        self.collection: str = collection

    def exists(self) -> bool:
        """
        判断集合是否存在
        :return: 存在返回True，否则返回False
        """
        return self.client.has_collection(self.collection)

    def create(self) -> None:
        """
        创建集合：若已存在则确保加载，不存在则建 schema + AUTOINDEX/COSINE 索引 + 加载
        :return: 无
        """
        if self.exists():
            self.client.load_collection(self.collection)
            return

        # 字段严格与 chunks.Chunk 对齐（一个切块 = 向量库里的一条文档）
        # 仅额外保留 id（主键，对应 MySQL knowledge_chunks.id）与 dense（向量本身）
        schema = CollectionSchema(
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
        self.client.create_collection(self.collection, schema=schema)
        self.create_index()

    def create_index(self) -> None:
        """
        为稠密向量字段建 AUTOINDEX 索引并加载集合
        :return: 无
        """
        index_params = self.client.prepare_index_params()
        index_params.add_index(
            field_name=FIELD_VECTOR, index_type="AUTOINDEX", metric_type="COSINE"
        )
        self.client.create_index(self.collection, index_params)
        self.client.load_collection(self.collection)

    def load(self) -> None:
        """
        加载集合到内存（检索前必须已加载）
        :return: 无
        """
        self.client.load_collection(self.collection)

    def release(self) -> None:
        """
        释放集合内存
        :return: 无
        """
        if self.exists():
            self.client.release_collection(self.collection)

    def drop(self) -> None:
        """
        删除集合（清库重建用）
        :return: 无
        """
        if self.exists():
            self.client.drop_collection(self.collection)