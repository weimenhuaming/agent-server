from pymilvus import MilvusClient

from app.infras.vector import milvus_client
from app.infras.vector.vrepo_document import DocumentRepo

DEFAULT_PAGE_SIZE = 10


class DocumentService:
    def __init__(self, client: MilvusClient | None = None):
        self.client: MilvusClient = client or milvus_client.get_client()
        self.repo = DocumentRepo(self.client)

    async def list(
        self,
        collection: str,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
        category: str | None = None,
    ) -> list[dict]:
        return self.repo.list(collection, page, page_size, category)

    async def delete(self, collection: str, id: int) -> None:
        self.repo.delete(collection, id)

    async def clear(self, collection: str) -> int:
        return self.repo.clear(collection)

    async def count(self, collection: str) -> int:
        return self.repo.count(collection)