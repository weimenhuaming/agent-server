"""
API 模块初始化

提供 API 路由配置和健康检查接口。
"""
from fastapi import APIRouter, FastAPI

from app.api.admin.admin import router as admin_router
from app.api.agent import router as agent_router
from app.api.chat import router as chat_router
from app.api.extract import router as extract_router
from app.api.jobs import router as jobs_router
from app.api.kb import router as kb_router


# 设置路由
def setup_routers(app: FastAPI) -> None:
    """
    配置 API 路由

    Args:
        app: FastAPI 应用实例
    """
    root_router = APIRouter()

    @root_router.get("/")
    async def root():
        return {"message": "Hello World"}

    @root_router.get("/health")
    async def health_check():
        """健康检查接口"""
        return {"status": "healthy", "version": "1.0.0"}

    # 基础路由：比如健康和检测
    app.include_router(root_router)

    # 业务路由：api下的路由
    app.include_router(chat_router, prefix="/api", tags=["chat"])
    app.include_router(agent_router, prefix="/api", tags=["agent"])
    app.include_router(extract_router, prefix="/api", tags=["extract"])
    app.include_router(kb_router, prefix="/api", tags=["kb"])
    app.include_router(jobs_router, prefix="/api", tags=["jobs"])
    app.include_router(admin_router, prefix="/api", tags=["admin"])