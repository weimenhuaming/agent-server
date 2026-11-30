from pymilvus import MilvusClient

from app.infras.vector.vrepo_document import DocumentRepo

DEFAULT_PAGE_SIZE = 10


class KnowledgeService:
    """知识库文档服务。"""

    def __init__(self, db: MilvusClient):
        self.doc_repo = DocumentRepo(db)

    async def list_documents(
        self,
        collection: str,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
        category: str | None = None,
    ):
        return self.doc_repo.list(collection, page, page_size, category)