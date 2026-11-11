"""切块脚本：把 data/ 下的源文档切成知识块，结果写到 result/。

产出两种文件：
- result/<doc>.chunks.json   单个文档的切块结果
- result/all_chunks.json     全部文档汇总（供入库使用）

运行：uv run python -m scripts.chunk_script.run
"""

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.chunk_script import DATA_DIR, RESULT_DIR  # noqa: E402
from scripts.chunk_script import chunk, sources  # noqa: E402


def chunk_one(fname: str) -> list[dict]:
    """切一个文件，返回块的 dict 列表。"""
    path = DATA_DIR / fname
    ctype = sources.SOURCE_TYPES[fname]
    md = path.read_text(encoding="utf-8")
    chunks = chunk.build_chunks(md, content_type=ctype)
    return [c.to_dict() for c in chunks]


def main() -> int:
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    summary: list[dict] = []
    all_chunks: list[dict] = []

    for fname, ctype in sources.SOURCE_TYPES.items():
        path = DATA_DIR / fname
        if not path.exists():
            print(f"  跳过 {fname}（文件不存在）")
            summary.append({"file": fname, "content_type": ctype, "exists": False, "chunks": 0})
            continue

        items = chunk_one(fname)
        for i, item in enumerate(items):
            item["source_file"] = fname
            item["chunk_no"] = i

        out_file = RESULT_DIR / f"{Path(fname).stem}.chunks.json"
        out_file.write_text(
            json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        tables = sum(1 for c in items if c["answer"].lstrip().startswith("|"))
        keys = sum(1 for c in items if c["is_key_clause"])
        summary.append(
            {
                "file": fname,
                "content_type": ctype,
                "exists": True,
                "chunks": len(items),
                "tables": tables,
                "key_clauses": keys,
                "result": out_file.name,
            }
        )
        all_chunks.extend(items)
        print(f"  {fname}: {len(items)} 块（表格 {tables}，关键条款 {keys}）→ {out_file.name}")

    # 汇总文件
    total_file = RESULT_DIR / "all_chunks.json"
    total_file.write_text(
        json.dumps(
            {
                "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
                "documents": summary,
                "total": len(all_chunks),
                "chunks": all_chunks,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # 统计文件
    stats_file = RESULT_DIR / "summary.json"
    stats_file.write_text(
        json.dumps(
            {
                "documents": summary,
                "total_chunks": len(all_chunks),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"\n切块完成：共 {len(all_chunks)} 块 → {RESULT_DIR}")
    print(f"  汇总：{total_file.name}")
    print(f"  统计：{stats_file.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())