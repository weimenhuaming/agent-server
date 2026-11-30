from app.infras.vector import milvus_client
from app.infras.vector.vrepo_document import DocumentRepo

DEFAULT_PAGE_SIZE = 10


class KnowledgeService:
    """知识库文档服务。"""

    def __init__(self, db):
        self.doc_repo = DocumentRepo(db)

    async def list_documents(self, page: int, page_size: int, category: str | None):
        """分页列出向量库中的所有文档（切块），可按分类过滤。"""
        offset = (page - 1) * page_size

        return await self.doc_repo.list_documents(offset=offset, limit=page_size, category=category)