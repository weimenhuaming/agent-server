# SQLAlchemy 简介与基础用法速查

SQLAlchemy 是 Python 最主流的**数据库 ORM 与 SQL 工具包**。它有两大用法：ORM（用 Python 类操作表）和 Core（直接拼 SQL）。项目里用的是 **2.0 + asyncio 异步**版本，配 `asyncmy` 驱动连 MySQL。

## 🎯 它有什么用？

1. **用 Python 类操作数据库**：定义模型类等于定义表结构，增删改查不写 SQL 字符串。
2. **异步支持**：2.0 起原生支持 `async/await`，不会阻塞 FastAPI 的事件循环。
3. **防止 SQL 注入**：参数化查询由库保证，不用手动转义。
4. **跨数据库**：换 MySQL / PostgreSQL / SQLite 只需改连接串，业务代码不动。
5. **连接池**：自动管理连接复用，避免频繁建连的开销。

---

## 🛠️ 基础用法速查

### 1. 安装
```bash
uv add "sqlalchemy[asyncio]" "asyncmy"
```
> `asyncmy` 是异步版 MySQL 驱动（`aiomysql` 的替代品，更快）。PostgreSQL 用 `asyncpg`，SQLite 用 `aiosqlite`。

### 2. 连接串格式
```
mysql+asyncmy://用户名:密码@主机:端口/库名?charset=utf8mb4
```
```python
# 本项目 app/config.py 里就是这样拼出来的
mysql+asyncmy://root:@127.0.0.1:3306/agent_server?charset=utf8mb4
```
> `charset=utf8mb4` 必须加，否则中文和 emoji 会存成乱码或报错。

### 3. 创建异步引擎与会话
```python
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

engine = create_async_engine(
    settings.database_url,
    echo=True,          # 打印 SQL，调试用，生产关掉
    pool_pre_ping=True, # 取连接前先 ping，防止用到失效连接
)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

### 4. 定义模型
```python
from datetime import datetime
from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """所有模型的基类。"""


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
```
> `Mapped[类型]` 是 2.0 的写法，类型注解同时决定列类型和 Python 类型。

### 5. 增删改查
```python
from sqlalchemy import select

async with AsyncSessionLocal() as session:
    # 增
    session.add(User(name="Tom", email="tom@example.com"))
    await session.commit()

    # 查
    result = await session.execute(select(User).where(User.name == "Tom"))
    user = result.scalar_one_or_none()

    # 改
    user.name = "Jerry"
    await session.commit()

    # 删
    await session.delete(user)
    await session.commit()
```

### 6. 在 FastAPI 里用依赖注入
```python
from collections.abc import AsyncIterator


async def get_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session          # 请求结束时自动关闭


@router.get("/users/{user_id}")
async def get_user(user_id: int, db: AsyncSession = Depends(get_session)):
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()
```
> 用 `yield` 而不是 `return`，才能保证会话被关闭。

### 7. 启动时建表
```python
from contextlib import asynccontextmanager
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)   # 开发期建表
    yield
    await engine.dispose()                              # 关闭连接池


app = FastAPI(lifespan=lifespan)
```
> `create_all` 只建表、不改表。改字段要用 **Alembic** 做数据库迁移。

### 8. 常用查询
```python
select(User).where(User.name == "Tom")              # WHERE
select(User).order_by(User.id.desc()).limit(10)     # ORDER BY + LIMIT
select(User).offset(20).limit(10)                   # 分页
select(func.count()).select_from(User)              # 计数
select(User).where(User.name.like("%Tom%"))         # 模糊匹配
```

---

## 📌 和 asyncmy 的关系

| 包 | 作用 |
|---|---|
| `sqlalchemy[asyncio]` | ORM 本体，负责模型、查询、连接池 |
| `asyncmy` | **驱动**，负责真正和 MySQL 通信 |

SQLAlchemy 不直接连数据库，它把 SQL 交给驱动执行。连接串里的 `mysql+asyncmy://` 就是在指定"MySQL + asyncmy 驱动"。

---

## 💡 小贴士

- **`expire_on_commit=False`**：提交后对象不失效，否则访问属性会触发额外查询，在异步里容易报错。
- **`echo=True` 只在开发用**，生产会刷屏且影响性能。
- **别把 `AsyncSession` 放在模块级全局**，它是非线程安全的，必须每个请求一个。
- 老教程里的 `session.query(User).filter(...)` 是 1.x 写法，2.0 推荐 `select(...)` + `execute`。
- 生产环境用 Alembic 管理表结构：`uv add --dev alembic`。