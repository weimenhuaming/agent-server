import logging

from fastapi import APIRouter, HTTPException, Query

from app.schemas.knowledge import DocumentView
from services.db_service.service_db_knowledge import DEFAULT_PAGE_SIZE
from services.kb_service import docs_svc

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/kb/documents", response_model=list[DocumentView])
async def list_documents(
    page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=100, description="每页条数，默认 10"),
    category: str | None = Query(default=None, description="只取该分类，留空取全部"),
) -> list[DocumentView]:
    """分页列出向量库中的所有文档（切块），可按分类过滤。"""
    try:
        rows = await docs_svc.list_documents(page, page_size, category)
    except Exception:
        logger.exception("读取向量库文档失败 category=%s", category)
        raise HTTPException(status_code=503, detail="向量库暂时不可用,请稍后重试")

    return [DocumentView(**r) for r in rows]