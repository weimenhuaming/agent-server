"""
把 data/docs 下的 Markdown 文档切块，结果写到 data/result/chunks.json。

运行：uv run python -m scripts.script_chunking
"""

import json
import uuid
from dataclasses import asdict
from pathlib import Path

from app.infras.vector.chunks import build_chunks

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "data" / "docs"
OUT_FILE = ROOT / "data" / "result" / "chunks.json"

# 文件名前缀 → content_type
STYPES = {"product-faq": "faq", "returns-policy": "policy", "after-sales-manual": "manual"}


def main() -> None:
    all_chunks = []
    for path in sorted(DOCS_DIR.glob("*.md")):
        ctype = STYPES.get(path.stem, "unknown")
        chunks = build_chunks(
            path.read_text(encoding="utf-8"),
            content_type=ctype,
            doc_id=uuid.uuid4().hex,
        )
        all_chunks.extend(chunks)
        print(f"{path.name}: {len(chunks)} 块")

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps([asdict(c) for c in all_chunks], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"共 {len(all_chunks)} 块 → {OUT_FILE.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()