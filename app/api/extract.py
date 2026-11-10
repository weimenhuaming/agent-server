import logging

from fastapi import APIRouter, Depends, HTTPException
from langchain_core.runnables import Runnable

from app.core.llm.llm import get_chat_model
from app.core.prompts.prompt import EXTRACT_PROMPT
from app.schemas.extract import BlogDraft, ExtractRequest

logger = logging.getLogger(__name__)
router = APIRouter()


def get_extractor() -> Runnable:
    model = get_chat_model()
    return EXTRACT_PROMPT | model.with_structured_output(BlogDraft)


@router.post("/extract", response_model=BlogDraft)
async def extract(
    req: ExtractRequest, extractor: Runnable = Depends(get_extractor)
) -> BlogDraft:
    """结构化提取接口，从灵感或草稿中提取博客结构。"""
    try:
        return await extractor.ainvoke({"text": req.text})
    except Exception as exc:
        logger.exception("结构化提取失败")
        raise HTTPException(status_code=502, detail="上游模型暂时不可用,请稍后重试") from exc