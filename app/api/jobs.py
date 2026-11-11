"""作业 API：发起 / 状态与日志尾 / 停止。"""

from fastapi import APIRouter, HTTPException

from app.core import jobs

router = APIRouter()


@router.get("/jobs")
async def list_jobs():
    """列出全部可用作业及其状态。"""
    return [
        {**jobs.status(spec.name), "name": spec.name}
        for spec in jobs.list_jobs()
    ]


@router.post("/jobs/{name}")
async def start_job(name: str):
    """启动作业（作业名必须在白名单内）。"""
    if jobs.get_job(name) is None:
        raise HTTPException(404, f"未知作业：{name}")
    ok, msg = jobs.start(name)
    if not ok:
        raise HTTPException(409, msg)
    return {"ok": True, "message": msg}


@router.get("/jobs/{name}")
async def job_status(name: str, tail: int = 200):
    """作业状态 + 日志尾。"""
    if jobs.get_job(name) is None:
        raise HTTPException(404, f"未知作业：{name}")
    return {**jobs.status(name), "log": jobs.tail(name, tail)}


@router.post("/jobs/{name}/stop")
async def stop_job(name: str):
    if jobs.get_job(name) is None:
        raise HTTPException(404, f"未知作业：{name}")
    ok, msg = jobs.stop(name)
    if not ok:
        raise HTTPException(409, msg)
    return {"ok": True, "message": msg}