from pydantic import BaseModel, Field


class DocumentView(BaseModel):
    """向量库中的一条文档（一个切块），字段与 chunks.Chunk 严格对齐。"""

    chunk_id: str = Field(default="", description="块ID = {doc_id}_{chunk_no}")
    doc_id: str = Field(default="", description="原文档ID，用于回源")
    chunk_no: int = Field(default=0, description="文档内分块序号")
    question: str = Field(default="", description="问题/标题（Chunk.questions）")
    answer: str = Field(default="", description="正文内容（Chunk.content）")
    content_type: str = Field(default="", description="内容类型：faq / policy / manual")
    created_at: int = Field(default=0, description="创建时间（秒级时间戳）")
    updated_at: int = Field(default=0, description="更新时间（秒级时间戳）")
    status: int = Field(default=0, description="状态：0 生效 / 1 下线")
    is_key_clause: int = Field(default=0, description="是否关键条款：0 否 / 1 是")
    id: int = Field(default=0, description="主键ID，对应 MySQL knowledge_chunks.id")