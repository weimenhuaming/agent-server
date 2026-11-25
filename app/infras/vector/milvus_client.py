from pymilvus import CollectionSchema, DataType, FieldSchema, MilvusClient

from app.config import settings


def get_client(uri: str | None = None) -> MilvusClient:
    return MilvusClient(uri=uri or settings.milvus_uri)

