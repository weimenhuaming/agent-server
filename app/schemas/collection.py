from pydantic import BaseModel, Field


class CreateCollectionRequest(BaseModel):
    name: str = Field(min_length=1, description="集合名，只能字母/数字/下划线")


class CollectionView(BaseModel):
    name: str = Field(description="集合名")
    count: int = Field(default=0, description="集合内记录数")


class CreateCollectionResponse(BaseModel):
    created: bool = Field(description="本次是否新建；false 表示已存在")
    name: str = Field(description="集合名")


class DeleteCollectionResponse(BaseModel):
    deleted: bool = Field(description="是否删掉；false 表示原本不存在")
    name: str = Field(description="集合名")