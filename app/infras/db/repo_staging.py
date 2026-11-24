"""暂存表 qa_extraction_staging 的增删改查。"""

from sqlalchemy import select

import app.infras.db.mysql_client as db
from app.infras.db.models import QaExtractionStaging


async def insert_staging(
    batch_no: str, source_ref: str | None, question: str, answer: str
) -> int:
    """写入一条对话挖出的问答对（状态 extracted）。"""
    async with db.async_session() as s:
        row = QaExtractionStaging(
            batch_no=batch_no, source_ref=source_ref, question=question, answer=answer
        )
        s.add(row)
        await s.commit()
        return row.id


async def list_staging_by_status(status: str) -> list[QaExtractionStaging]:
    async with db.async_session() as s:
        result = await s.execute(
            select(QaExtractionStaging)
            .where(QaExtractionStaging.status == status)
            .order_by(QaExtractionStaging.id)
        )
        return list(result.scalars())


async def set_staging_status(ids: list[int], status: str) -> None:
    if not ids:
        return
    async with db.async_session() as s:
        for i in ids:
            row = await s.get(QaExtractionStaging, i)
            if row is not None:
                row.status = status
        await s.commit()