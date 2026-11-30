from app.infras.vector import milvus_client
from app.infras.vector.vrepo_document import DocumentRepo

DEFAULT_PAGE_SIZE = 10


async def list_documents(
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    category: str | None = None,
    client=None,
) -> list[dict]:
    """
    分页列出向量库中的文档（一条记录就是一个切块）。
    :param page: 页码，从 1 开始
    :param page_size: 每页条数，默认 10
    :param category: 只取该分类的文档；None 表示取全部
    :param client: 可注入的 MilvusClient，便于测试
    :return: 当前页的文档列表，按 id 升序
    """
    client = client or milvus_client.get_client()
    return DocumentRepo(client).list_docs(page, page_size, category)


async def clear_documents(client=None) -> int:
    """
    清空向量库中的所有向量记录（保留集合结构，可继续写入）。
    :param client: 可注入的 MilvusClient，便于测试
    :return: 删除前的记录条数
    """
    client = client or milvus_client.get_client()
    return DocumentRepo(client).clear()