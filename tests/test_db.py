"""数据库连通性测试。

连接配置来自 .env（DB_HOST / DB_PORT / DB_USER / DB_PASSWORD / DB_NAME）。

运行：uv run pytest tests/test_db.py -v -s
"""

from sqlalchemy import text

from app.infras.db.mysql_client import engine


async def test_connection():
    """能建连并执行一条 SQL 就算连通。"""
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1


async def test_query_test_table():
    """能读到 test 表里 id=1 的那条数据。"""
    async with engine.connect() as conn:
        row = (
            await conn.execute(
                text("SELECT id, context FROM test WHERE id = :id"), {"id": 1}
            )
        ).one_or_none()

    assert row is not None, "test 表里没有 id=1 的数据"
    assert row.id == 1
    assert row.context, "context 字段为空"
    print(f"\nid=1 -> context={row.context!r}")