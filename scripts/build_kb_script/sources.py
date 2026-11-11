"""
建库材料清单：文件 → content_type。
CLI 与录入页共用这一份清单。
"""

from pathlib import Path

# 源文档目录：scripts/data/
DATA_DIR = Path(__file__).resolve().parents[1] / "data"

# 文件 → content_type
SOURCE_TYPES: dict[str, str] = {
    "product-faq.md": "faq",
    "returns-policy.md": "policy",
    "after-sales-manual.md": "manual",
}

# 允许的 content_type 取值
CONTENT_TYPES = ("faq", "policy", "manual", "mined")


def is_known_source(filename: str) -> bool:
    """只认清单里的纯文件名，挡掉路径穿越。"""
    return filename in SOURCE_TYPES and "/" not in filename and "\\" not in filename


def source_path(filename: str):
    return DATA_DIR / filename


__all__ = ["DATA_DIR", "SOURCE_TYPES", "CONTENT_TYPES", "is_known_source", "source_path"]