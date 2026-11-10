from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api import setup_routers
from app.config import settings
app = FastAPI(title=settings.app_name)

setup_routers(app)

# 静态页面：http://127.0.0.1:8000/static/index.html
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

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