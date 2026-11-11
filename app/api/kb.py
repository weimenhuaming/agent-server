"""知识库后台 API：概览 / 切块预览 / 录入 / 向量化 / 检索自测 / 暂存表 / 材料清单。"""

import logging
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

import app.infras.db.mysqlbase as db
from app.core.rag import dualwrite, retrieval
from app.infras.db import repository
from app.infras.db.models import KnowledgeChunk
from app.infras.vector import milvus_client
from scripts.build_kb_script.sources import (
    CONTENT_TYPES,
    DATA_DIR,
    SOURCE_TYPES,
    is_known_source,
)
from scripts.chunk_script import chunk

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------- schemas


class PreviewRequest(BaseModel):
    content_type: str = Field(description="内容类型")
    text: str = Field(min_length=1, description="markdown 正文")


class IngestRequest(BaseModel):
    content_type: str = Field(description="内容类型")
    text: str = Field(min_length=1, description="markdown 正文")
    vectorize: bool = Field(default=True, description="入库后是否顺手向量化")


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, description="要检索的问题")
    top_k: int | None = Field(default=None, description="返回条数")


# ---------------------------------------------------------------- helpers

# 归一化时只去空白与标点（\W 不含中文，中文属 \w）
_STRIP_RE = re.compile(r"[\s\W_]+", re.UNICODE)


def _normalize(text: str) -> str:
    return _STRIP_RE.sub("", text.strip().lower())


def _chunk_fingerprint(questions: str, answer: str) -> str:
    """查重指纹：问法 + 正文归一化后拼接。"""
    return f"{_normalize(questions)}|{_normalize(answer)}"


async def _existing_fingerprints() -> set[str]:
    async with db.async_session() as s:
        rows = (await s.execute(select(KnowledgeChunk.questions, KnowledgeChunk.answer))).all()
    return {_chunk_fingerprint(q, a) for q, a in rows}


def _chunk_to_view(c: chunk.Chunk, dup: bool = False) -> dict:
    return {
        "category": c.category,
        "questions": c.questions,
        "answer": c.answer,
        "section_path": c.section_path,
        "content_type": c.content_type,
        "is_key_clause": bool(c.is_key_clause),
        "is_table": c.answer.lstrip().startswith("|"),
        "chars": len(c.answer),
        "duplicate": dup,
    }


# ---------------------------------------------------------------- 概览


@router.get("/kb/overview")
async def kb_overview():
    """库存盘点。各依赖独立 try，读不到不影响其他数。"""
    out: dict = {"pending": None, "done": None, "milvus_count": None, "consistent": None}

    try:
        out["pending"] = await repository.count_chunks_by_status("pending")
        out["done"] = await repository.count_chunks_by_status("done")
    except Exception:
        logger.exception("读取 MySQL 知识块统计失败")

    try:
        client = milvus_client.get_client()
        out["milvus_count"] = milvus_client.count(client) if client.has_collection(
            milvus_client.COLLECTION
        ) else 0
    except Exception:
        logger.exception("读取 Milvus 统计失败")

    # 读不到就说读不到（None），不报「对不上」（False）
    if out["done"] is not None and out["milvus_count"] is not None:
        out["consistent"] = out["done"] == out["milvus_count"]

    return out


# ---------------------------------------------------------------- 材料清单


@router.get("/kb/sources")
async def kb_sources():
    """建库材料清单：文件名 / 类型 / 是否存在 / 切块数。"""
    items = []
    for fname, ctype in SOURCE_TYPES.items():
        path = DATA_DIR / fname
        exists = path.exists()
        chunks = chunk.build_chunks(path.read_text(encoding="utf-8"), ctype) if exists else []
        items.append(
            {
                "file": fname,
                "content_type": ctype,
                "exists": exists,
                "chunks": len(chunks),
                "tables": sum(1 for c in chunks if c.answer.lstrip().startswith("|")),
                "key_clauses": sum(1 for c in chunks if c.is_key_clause),
            }
        )
    return {"items": items, "total_chunks": sum(i["chunks"] for i in items)}


# ---------------------------------------------------------------- 切块预览（dry-run）


@router.post("/kb/preview")
async def kb_preview(req: PreviewRequest):
    """只切不写：返回切块结果与查重标记。"""
    if req.content_type not in CONTENT_TYPES:
        raise HTTPException(400, f"content_type 只能是 {CONTENT_TYPES}")

    chunks = chunk.build_chunks(req.text, content_type=req.content_type)
    existing = await _existing_fingerprints()
    views = [
        _chunk_to_view(c, dup=_chunk_fingerprint(c.questions, c.answer) in existing)
        for c in chunks
    ]
    return {
        "count": len(views),
        "tables": sum(1 for v in views if v["is_table"]),
        "key_clauses": sum(1 for v in views if v["is_key_clause"]),
        "duplicates": sum(1 for v in views if v["duplicate"]),
        "chunks": views,
    }


@router.post("/kb/preview-file")
async def kb_preview_file(file: str):
    """就地预览一份材料文件的切块。"""
    if not is_known_source(file):
        raise HTTPException(400, f"文件不在材料清单里：{file}")
    path = DATA_DIR / file
    if not path.exists():
        raise HTTPException(404, f"文件不存在：{file}")

    ctype = SOURCE_TYPES[file]
    chunks = chunk.build_chunks(path.read_text(encoding="utf-8"), ctype)
    existing = await _existing_fingerprints()
    views = [
        _chunk_to_view(c, dup=_chunk_fingerprint(c.questions, c.answer) in existing)
        for c in chunks
    ]
    return {"file": file, "content_type": ctype, "count": len(views), "chunks": views}


# ---------------------------------------------------------------- 录入


@router.post("/kb/ingest")
async def kb_ingest(req: IngestRequest):
    """录入：按指纹跳过重复块 → 写 MySQL → 可选向量化。

    向量化失败不回滚，明确告知「已入库 N 块，补跑一次即可」。
    """
    if req.content_type not in CONTENT_TYPES:
        raise HTTPException(400, f"content_type 只能是 {CONTENT_TYPES}")

    chunks = chunk.build_chunks(req.text, content_type=req.content_type)
    existing = await _existing_fingerprints()

    fresh: list[chunk.Chunk] = []
    skipped = 0
    for c in chunks:
        fp = _chunk_fingerprint(c.questions, c.answer)
        if fp in existing:
            skipped += 1
        else:
            existing.add(fp)
            fresh.append(c)

    inserted_ids = await dualwrite.write_pending(fresh) if fresh else []

    vectorized = 0
    vectorize_error = None
    if req.vectorize and inserted_ids:
        try:
            client = milvus_client.get_client()
            milvus_client.ensure_collection(client)
            vectorized = await dualwrite.vectorize_pending(client)
        except Exception as e:  # 不回滚，只是补跑
            logger.exception("录入后向量化失败")
            vectorize_error = f"{type(e).__name__}: {e}"

    return {
        "inserted": len(inserted_ids),
        "skipped": skipped,
        "vectorized": vectorized,
        "vectorize_error": vectorize_error,
        "note": (
            f"已入库 {len(inserted_ids)} 块，向量化失败，补跑一次向量化即可"
            if vectorize_error
            else None
        ),
    }


# ---------------------------------------------------------------- 向量化


@router.post("/kb/vectorize")
async def kb_vectorize():
    """补向量：把 pending 全部嵌入写入 Milvus（幂等可重跑）。"""
    try:
        client = milvus_client.get_client()
        milvus_client.ensure_collection(client)
        n = await dualwrite.vectorize_pending(client)
        return {"vectorized": n, "milvus_count": milvus_client.count(client)}
    except Exception as e:
        logger.exception("向量化失败")
        raise HTTPException(502, f"向量化失败：{type(e).__name__}: {e}")


# ---------------------------------------------------------------- 检索自测


@router.post("/kb/search")
async def kb_search(req: SearchRequest):
    """检索自测：返回带分数的 Top-K，便于判断阈值是否合理。"""
    try:
        hits = await retrieval.search_knowledge(req.query, top_k=req.top_k)
        return {"query": req.query, "count": len(hits), "hits": hits}
    except Exception as e:
        logger.exception("检索失败")
        raise HTTPException(502, f"检索失败：{type(e).__name__}: {e}")


@router.post("/kb/search-debug")
async def kb_search_debug(req: SearchRequest):
    """不过阈值，看原始分数分布（调阈值用）。"""
    from app.core.rag import embedding

    try:
        client = milvus_client.get_client()
        milvus_client.ensure_collection(client)
        vec = await embedding.embed_query(req.query)
        hits = milvus_client.search(client, vec, req.top_k or 5)
        return {"query": req.query, "hits": hits}
    except Exception as e:
        logger.exception("调试检索失败")
        raise HTTPException(502, f"检索失败：{type(e).__name__}: {e}")


# ---------------------------------------------------------------- 最近入库 / 暂存表


@router.get("/kb/recent")
async def kb_recent(limit: int = 20):
    """最近入库的知识块。"""
    async with db.async_session() as s:
        rows = list(
            (
                await s.execute(
                    select(KnowledgeChunk).order_by(KnowledgeChunk.id.desc()).limit(limit)
                )
            ).scalars()
        )
    return {
        "items": [
            {
                "id": r.id,
                "category": r.category,
                "questions": r.questions,
                "answer": r.answer[:160],
                "content_type": r.content_type,
                "section_path": r.section_path,
                "is_key_clause": bool(r.is_key_clause),
                "vectorize_status": r.vectorize_status,
            }
            for r in rows
        ]
    }


@router.get("/kb/staging")
async def kb_staging():
    """暂存表三态统计与条目（挖知识用）。"""
    out: dict = {"extracted": [], "kept": [], "discarded": []}
    for status in out:
        try:
            rows = await repository.list_staging_by_status(status)
            out[status] = [
                {"id": r.id, "question": r.question, "answer": r.answer[:160], "source": r.source_ref}
                for r in rows
            ]
        except Exception:
            logger.exception("读取暂存表失败 status=%s", status)
            out[status] = None
    return {
        "counts": {k: (len(v) if v is not None else None) for k, v in out.items()},
        "items": out,
    }