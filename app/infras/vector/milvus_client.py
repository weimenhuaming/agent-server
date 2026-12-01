from pymilvus import MilvusClient

from core.config import settings


def get_client(uri: str | None = None) -> MilvusClient:
    return MilvusClient(uri=uri or settings.milvus_uri)


async def init_kb() -> None:
    from services.kb_service.collection_svc import CollectionService

    svc = CollectionService(get_client(uri=settings.milvus_uri))
    await svc.create(settings.milvus_collection_name)