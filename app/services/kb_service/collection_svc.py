"""向量库集合（collection）的业务服务。

一个集合 = 一个独立的向量库；每条记录是一个切块（见 docs_svc.py）。
本模块只管集合本身：新建、删除、列表。
"""

import re

from pymilvus import MilvusClient

from app.infras.vector import milvus_client
from app.infras.vector.vrepo_collection import CollectionRepo
from app.infras.vector.vrepo_document import DocumentRepo

# Milvus 集合名限制：只能字母/数字/下划线，且不能以数字开头，长度不超过 255
_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,254}$")


class CollectionService:
    def __init__(self, client: MilvusClient | None = None):
        self.client: MilvusClient = client or milvus_client.get_client()
        self.repo: CollectionRepo = CollectionRepo(self.client)

    async def create(self, name: str) -> bool:
        """新建集合，已存在返回 False，本次新建返回 True。"""
        name = self._validate_name(name)

        created = not self.repo.exists(name)
        self.repo.create(name)  # 已存在时会确保加载

        return created

    async def delete(self, name: str) -> bool:
        """删除集合，删掉了返回 True，本来就不存在返回 False。"""
        name = self._validate_name(name)

        if not self.repo.exists(name):
            return False

        self.repo.drop(name)
        return True

    async def list(self) -> list[dict]:
        return [{"name": name, "count": self._count(name)} for name in self.repo.list()]

    # ------------------------------- 内部工具 -----------------------------------

    @staticmethod
    def _validate_name(name: str) -> str:
        """校验集合名，不合法直接抛 ValueError"""
        cleaned = (name or "").strip()
        if not _NAME_RE.match(cleaned):
            raise ValueError(
                f"集合名不合法：{name!r}，只能包含字母、数字、下划线，且不能以数字开头"
            )
        return cleaned

    def _count(self, name: str) -> int:
        return DocumentRepo(self.client, name).count()
