"""列出向量库中文档（切块）的测试。

连接 .env 里 MILVUS_URI 指向的真实 Milvus（集合 knowledge），只读不写。

运行：uv run pytest tests/vector-test/test_docs.py -v -s
"""

import asyncio

from app.services import service_kb_docs
from app.services.service_kb_docs import DEFAULT_PAGE_SIZE


def _one_line(value) -> str:
    """把任意字段值压成单行，避免正文换行打乱「一行一条」。"""
    return " ".join(str(value).split())


def _print_rows(title: str, rows: list[dict]) -> None:
    """一个文档打印一行，把所有返回字段都带出来。"""
    print(f"\n==== {title}：本页 {len(rows)} 条 ====")
    for r in rows:
        print(
            f"[{r['chunk_id']}] id={r['id']} doc_id={r['doc_id']} no={r['chunk_no']} "
            f"type={r['content_type']} status={r['status']} key={r['is_key_clause']} "
            f"t={r['created_at']}/{r['updated_at']} | q={_one_line(r['question'])} | "
            f"a={_one_line(r['answer'])[:40]}"
        )


def test_list_all_documents():
    """不传分类：分页返回全部文档，每页 10 条。"""
    rows = asyncio.run(service_kb_docs.list_documents())
    _print_rows("全部文档", rows)


def test_list_documents_by_category():
    """传分类（即内容类型 content_type）：只返回该类型的文档，同样每页 10 条。"""
    first = asyncio.run(service_kb_docs.list_documents())
    assert first, "向量库没有数据，先跑一遍向量化脚本"

    # 取库里真实存在的第一个内容类型来过滤
    category = first[0]["content_type"]
    rows = asyncio.run(service_kb_docs.list_documents(category=category))

    _print_rows(f"内容类型「{category}」", rows)
    assert rows, f"内容类型 {category} 查不到文档"
    assert len(rows) <= DEFAULT_PAGE_SIZE
    assert all(r["content_type"] == category for r in rows)