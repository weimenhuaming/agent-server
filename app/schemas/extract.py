from enum import Enum
from pydantic import BaseModel, Field


class ExtractRequest(BaseModel):
    text: str = Field(min_length=1, description="用户的博客灵感、草稿或参考资料")

class RequestType(str, Enum):
    TECH = "技术分享"
    LIFE = "生活随笔"
    REVIEW = "产品测评"
    TUTORIAL = "教程指南"
    OTHER = "其他"

class BlogDraft(BaseModel):
    """从用户输入中提取的博客结构。"""

    title: str = Field(description="根据内容拟定的博客标题，要求吸引人")
    category: RequestType = Field(description="博客分类")
    outline: str = Field(description="用一句话或列表形式概括博客的核心大纲")