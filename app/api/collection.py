import logging

from fastapi import APIRouter, HTTPException

from app.schemas.collection import (
    CollectionView,
    CreateCollectionRequest,
    CreateCollectionResponse,
    DeleteCollectionResponse,
)
from app.services.kb_service.collection_svc import CollectionService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/collections", response_model=list[CollectionView])
async def list_collections() -> list[CollectionView]:
    """列出所有集合及其记录数"""
    try:
        rows = await CollectionService().list()
    except Exception:
        logger.exception("列出集合失败")
        raise HTTPException(status_code=503, detail="向量库暂时不可用,请稍后重试")

    return [CollectionView(**r) for r in rows]


@router.post("/collections", response_model=CreateCollectionResponse)
async def create_collection(req: CreateCollectionRequest) -> CreateCollectionResponse:
    """新建集合（已存在则直接复用，created=false）"""
    try:
        created = await CollectionService().create(req.name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("新建集合失败 name=%s", req.name)
        raise HTTPException(status_code=503, detail="向量库暂时不可用,请稍后重试")

    return CreateCollectionResponse(created=created, name=req.name.strip())


@router.delete("/collections/{name}", response_model=DeleteCollectionResponse)
async def delete_collection(name: str) -> DeleteCollectionResponse:
    """删除集合（连同其中的所有向量，不可恢复）"""
    try:
        deleted = await CollectionService().delete(name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("删除集合失败 name=%s", name)
        raise HTTPException(status_code=503, detail="向量库暂时不可用,请稍后重试")

    return DeleteCollectionResponse(deleted=deleted, name=name.strip())