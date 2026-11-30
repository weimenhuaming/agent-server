from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api import setup_routers
from app.config import settings
from infras.db.mysql_client import init_db
from infras.vector.milvus_client import init_kb

app = FastAPI(title=settings.app_name)

setup_routers(app)

STATIC_DIR = Path(__file__).parent / "static"

# 静态资源：/static/index.html、/static/admin.js 等
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

def main() -> None:
    """程序入口：启动 uvicorn 服务。"""
    import uvicorn

    # 初始化数据库和vector
    init_db()
    init_kb()

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )

if __name__ == "__main__":
    main()