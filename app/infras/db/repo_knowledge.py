from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.infras.db.models import KnowledgeChunk


class KnowledgeRepo:
    def __init__(self, db: AsyncSession):
        self.db: AsyncSession = db

    async def create(
        self,
        chunk_id: str,
        doc_id: str,
        chunk_no: int,
        questions: str,
        answer: str,
        content_type: str,
        is_key_clause: int = 0,
        status: int = 0,
    ) -> KnowledgeChunk:
        """
        创建知识块记录
        :param chunk_id: 块ID，格式 {doc_id}_{chunk_no}
        :param doc_id: 原文档ID
        :param chunk_no: 文档内分块序号
        :param questions: 问题/标题
        :param answer: 正文内容
        :param content_type: 内容类型
        :param is_key_clause: 是否关键条款（0 否 / 1 是）
        :param status: 状态（0 生效 / 1 下线）
        :return: 已填充自增主键的知识块实体对象（向量化状态默认为pending）
        """
        chunk = KnowledgeChunk(
            chunk_id=chunk_id,
            doc_id=doc_id,
            chunk_no=chunk_no,
            questions=questions,
            answer=answer,
            content_type=content_type,
            is_key_clause=is_key_clause,
            status=status,
        )
        self.db.add(chunk)
        await self.db.flush()
        return chunk

    async def get_by_id(self, chunk_id: int) -> type[KnowledgeChunk] | None:
        """
        根据知识块ID查询知识块
        :param chunk_id: 知识块主键ID
        :return: 知识块实体对象，不存在则返回None
        """
        return await self.db.get(KnowledgeChunk, chunk_id)

    async def list_pending(self) -> list[KnowledgeChunk]:
        """
        列出所有待向量化的知识块
        :return: 状态为pending的知识块实体列表，按ID升序
        """
        result = await self.db.execute(
            select(KnowledgeChunk)
            .where(KnowledgeChunk.vectorize_status == "pending")
            .order_by(KnowledgeChunk.id)
        )
        return list(result.scalars())

    async def mark_vectorized(self, chunk_id: int, vector_id: str) -> None:
        """
        标记知识块已向量化
        :param chunk_id: 知识块主键ID
        :param vector_id: 向量库中对应的向量ID
        :return: 无
        """
        chunk = await self.get_by_id(chunk_id)
        if chunk is not None:
            chunk.vector_id = vector_id
            chunk.vectorize_status = "done"

    async def set_neighbors(
        self, chunk_id: int, prev_id: int | None, next_id: int | None
    ) -> None:
        """
        设置同一文档内相邻块的指针
        :param chunk_id: 知识块主键ID
        :param prev_id: 前一个知识块ID，无则传None
        :param next_id: 后一个知识块ID，无则传None
        :return: 无
        """
        chunk = await self.get_by_id(chunk_id)
        if chunk is not None:
            chunk.prev_chunk_id = prev_id
            chunk.next_chunk_id = next_id

    async def count_by_status(self, status: str) -> int:
        """
        统计指定向量化状态的知识块数量
        :param status: 向量化状态（pending / done）
        :return: 知识块数量
        """
        result = await self.db.execute(
            select(func.count())
            .select_from(KnowledgeChunk)
            .where(KnowledgeChunk.vectorize_status == status)
        )
        return int(result.scalar_one())

    async def count_by_content_types(self, content_types: Iterable[str]) -> int:
        """
        统计指定内容类型的知识块数量
        :param content_types: 内容类型集合
        :return: 知识块数量
        """
        result = await self.db.execute(
            select(func.count())
            .select_from(KnowledgeChunk)
            .where(KnowledgeChunk.content_type.in_(list(content_types)))
        )
        return int(result.scalar_one())

    async def list_all_questions(self) -> list[str]:
        """
        列出所有问法
        :return: 问法列表，供去重比对
        """
        result = await self.db.execute(select(KnowledgeChunk.questions))
        return list(result.scalars())