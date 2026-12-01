from pathlib import Path

import asyncio
import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api import setup_routers
from core.config import settings
from app.infras.db.mysql_client import init_db
from app.infras.vector.milvus_client import init_kb

logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)

setup_routers(app)

STATIC_DIR = Path(__file__).parent / "static"

# 静态资源：/static/collection.html、/static/docs.html 等
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


async def _bootstrap() -> None:
    """初始化 MySQL / Milvus；任一不可用只告警，不阻断服务启动。"""
    for name, fn in (("MySQL", init_db), ("Milvus", init_kb)):
        try:
            await fn()
        except Exception as e:
            logger.warning("%s 初始化失败（服务仍会启动）：%s", name, e)


def main() -> None:
    """程序入口：启动 uvicorn 服务。"""
    import uvicorn

    asyncio.run(_bootstrap())

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )


if __name__ == "__main__":
    main()