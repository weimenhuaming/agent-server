"""作业运行器：只允许白名单里的目标，命令写死在这里，前端只能传作业名。"""

import logging
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = ROOT / "log" / "acceptance"


@dataclass(frozen=True)
class JobSpec:
    name: str
    title: str
    argv: list[str]
    heavy: bool = False


# 白名单：argv 全部写死，不接受任何外部拼装
_JOBS: dict[str, JobSpec] = {
    "kb-build": JobSpec(
        "kb-build", "离线建库（data/kb → MySQL pending）",
        [sys.executable, "-m", "scripts.build_kb_script.build"],
    ),
    "kb-vectorize": JobSpec(
        "kb-vectorize", "向量化待补块",
        [sys.executable, "-m", "scripts.build_kb_script.vectorize"],
    ),
    "kb-mine": JobSpec(
        "kb-mine", "对话挖知识",
        [sys.executable, "-m", "scripts.build_qa_memory_script.mining"],
        heavy=True,
    ),
}


@dataclass
class _Running:
    spec: JobSpec
    proc: subprocess.Popen
    started_at: datetime
    log_path: Path = field(default=None)


_running: dict[str, _Running] = {}


def get_job(name: str) -> JobSpec | None:
    return _JOBS.get(name)


def list_jobs() -> list[JobSpec]:
    return list(_JOBS.values())


def _log_path(name: str) -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    return LOG_DIR / f"{name}.log"


def start(name: str) -> tuple[bool, str]:
    """启动作业。返回 (是否成功, 消息)。"""
    spec = get_job(name)
    if spec is None:
        return False, f"未知作业：{name}"
    if name in _running and _running[name].proc.poll() is None:
        return False, f"作业 {name} 正在运行中"

    log_path = _log_path(name)
    fh = log_path.open("w", encoding="utf-8")
    proc = subprocess.Popen(
        spec.argv,
        cwd=str(ROOT),
        stdout=fh,
        stderr=subprocess.STDOUT,
        start_new_session=True,  # 独立会话，停止时能连子进程一起收
    )
    _running[name] = _Running(spec=spec, proc=proc, started_at=datetime.now(), log_path=log_path)
    return True, "已启动"


def status(name: str) -> dict:
    spec = get_job(name)
    if spec is None:
        return {"error": "未知作业"}
    r = _running.get(name)
    if r is None:
        return {
            "name": name,
            "title": spec.title,
            "heavy": spec.heavy,
            "state": "idle",
            "exit_code": None,
        }
    code = r.proc.poll()
    return {
        "name": name,
        "title": spec.title,
        "heavy": spec.heavy,
        "state": "running" if code is None else ("done" if code == 0 else "failed"),
        "exit_code": code,
        "started_at": r.started_at.isoformat(timespec="seconds"),
    }


def tail(name: str, lines: int = 200) -> str:
    path = _log_path(name)
    if not path.exists():
        return ""
    content = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(content[-lines:])


def stop(name: str) -> tuple[bool, str]:
    r = _running.get(name)
    if r is None or r.proc.poll() is not None:
        return False, "作业当前没有运行"
    try:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/PID", str(r.proc.pid), "/F", "/T"],
                capture_output=True,
            )
        else:
            import os
            import signal

            os.killpg(os.getpgid(r.proc.pid), signal.SIGTERM)
        return True, "已请求停止"
    except Exception as e:  # noqa: BLE001
        logger.exception("停止作业失败 name=%s", name)
        return False, f"停止失败：{e}"