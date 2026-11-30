import logging

from fastapi import APIRouter, HTTPException, Query

from app.schemas.knowledge import DocumentView
from app.services.kb_service.docs_svc import DEFAULT_PAGE_SIZE, DocumentService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/docs", response_model=list[DocumentView])
async def list_docs(
    collection: str = Query(default="knowledge", description="集合名"),
    page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=100, description="每页条数"),
    category: str | None = Query(default=None, description="只取该内容类型，留空取全部"),
) -> list[DocumentView]:
    """分页列出集合内的文档（切块）"""
    try:
        rows = await DocumentService().list(collection, page, page_size, category)
    except Exception:
        logger.exception("列出文档失败 collection=%s", collection)
        raise HTTPException(status_code=503, detail="向量库暂时不可用,请稍后重试")

    return [DocumentView(**r) for r in rows]


@router.get("/docs/count")
async def count_docs(
    collection: str = Query(default="knowledge", description="集合名"),
) -> dict:
    """统计集合内文档数"""
    try:
        total = await DocumentService().count(collection)
    except Exception:
        logger.exception("统计文档失败 collection=%s", collection)
        raise HTTPException(status_code=503, detail="向量库暂时不可用,请稍后重试")

    return {"collection": collection, "count": total}


@router.delete("/docs/{id}")
async def delete_doc(
    id: int,
    collection: str = Query(default="knowledge", description="集合名"),
) -> dict:
    """删除单条文档"""
    try:
        await DocumentService().delete(collection, id)
    except Exception:
        logger.exception("删除文档失败 collection=%s id=%s", collection, id)
        raise HTTPException(status_code=503, detail="向量库暂时不可用,请稍后重试")

    return {"deleted": True, "id": id}


@router.delete("/docs")
async def clear_docs(
    collection: str = Query(default="knowledge", description="集合名"),
) -> dict:
    """清空集合内所有文档（保留集合本身）"""
    try:
        total = await DocumentService().clear(collection)
    except Exception:
        logger.exception("清空文档失败 collection=%s", collection)
        raise HTTPException(status_code=503, detail="向量库暂时不可用,请稍后重试")

    return {"cleared": total, "collection": collection}