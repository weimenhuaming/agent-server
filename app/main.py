from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.api import setup_routers
from app.config import settings
app = FastAPI(title=settings.app_name)

setup_routers(app)

STATIC_DIR = Path(__file__).parent / "static"

# 静态资源：/static/index.html、/static/admin.js 等
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/kb", include_in_schema=False)
async def kb_page():
    """知识库录入页。"""
    return FileResponse(STATIC_DIR / "kb.html")


@app.get("/admin", include_in_schema=False)
async def admin_page():
    """后台管理首页。"""
    return FileResponse(STATIC_DIR / "admin.html")


def main() -> None:
    """程序入口：启动 uvicorn 服务。"""
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )

if __name__ == "__main__":
    main()