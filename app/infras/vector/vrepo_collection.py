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