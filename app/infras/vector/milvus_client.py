import asyncio
import functools
from concurrent.futures import ThreadPoolExecutor

from pymilvus import MilvusClient

from app.core.config import settings

# 专用单线程执行器：同步 pymilvus(gRPC) 客户端在多线程间共享会间歇静默返回空，
# 把所有 Milvus 调用固定到这一个线程，即单线程独占。
_EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="milvus")


async def acall(fn, *args, **kwargs):
    """在专用单线程上执行同步 pymilvus 调用（供 async 在线路径用）。"""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_EXECUTOR, functools.partial(fn, *args, **kwargs))


def get_client(uri: str | None = None) -> MilvusClient:
    return MilvusClient(uri=uri or settings.milvus_uri)


async def init_kb() -> None:
    from services.kb_service.collection_svc import CollectionService

    svc = CollectionService(get_client(uri=settings.milvus_uri))
    await svc.create(settings.milvus_collection_name)