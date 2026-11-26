"""
chunks 存放各种chunk结构，以及build_chunk策略

"""
import re
import time
from dataclasses import dataclass
from app.infras.vector import chunking_strategy


@dataclass
class Chunk:
    """RAG 检索用的知识块单元。"""
    chunk_id: str              # 文档id = {doc_id}_{chunk_no}
    doc_id: str                # 原文档id，用于回源
    chunk_no: str              # 分块序号
    questions: str             # 问题/标题，代表该块回答什么
    content: str               # 正文内容，被检索返回并喂给 LLM 的文本片段
    content_type: str          # 内容类型，如 政策/手册，用于跨库区分
    created_at: int            # 创建时间
    updated_at: int            # 更新时间
    status: int                # 0 生效/ 1下线
    is_key_clause: int = 0     # 是否关键条款，0/1 标记，用于加权或过滤

# 命中这些词的小节视为「关键条款」，优先展示
_KEY_TERMS = ("退款", "退货", "时效", "运费", "邮费", "费用", "保修", "赔偿", "期限", "包邮")


def _is_key(title: str, body: str) -> int:
    head = title + body[:40]
    return int(any(t in head for t in _KEY_TERMS))


def build_chunks(
        md: str,
        content_type: str,
        doc_id: str ,
        chunk_size: int = 400,
        overlap: int = 60,
        table_max_rows: int = 10,
) -> list[Chunk]:
    """
    把 Markdown 文档切成多个 Chunk（RAG 检索用）。

    :param md: Markdown 原文
    :param content_type: 内容类型，如 政策/手册，用于跨库区分
    :param doc_id: 原文档唯一标识；不传则按 content_type + 时间戳自动生成
    :param chunk_size: 正文递归切分的单块最大字符数
    :param overlap: 相邻块之间的句子重叠字符数
    :param table_max_rows: 表格每块最多保留的数据行数，超出则拆块并重贴表头
    :return: 按文档顺序排列的 Chunk 列表
    """
    now = int(time.time())
    out: list[Chunk] = []

    # 首先按照标题切割，逐节处理
    for sec in chunking_strategy.split_sections(md):
        # 收集 h1~h4 中非空的标题，拼成层级路径
        path = [sec.metadata[k] for k in ("h1", "h2", "h3", "h4") if sec.metadata.get(k)]
        section_path = " / ".join(path)  # 完整章节路径，如 "第三章 / 3.2 报销流程"
        title = path[-1] if path else content_type  # 末级标题作问题，无标题则用 content_type
        # 分类：有上级标题用上级路径；仅一级标题用该标题；无标题则用 content_type
        category = " / ".join(path[:-1]) if len(path) > 1 else (path[0] if path else content_type)

        body = sec.page_content.strip()  # 本节正文
        if not body:
            continue  # 空内容跳过

        # 按内容类型选择切分策略
        if is_table_block(body):
            # 表格：按行切，每块最多 N 行
            pieces = chunking_strategy.split_table_rows(body, table_max_rows)
        else:
            # 正文：先按字符递归切
            base = chunking_strategy.recursive_split(body, chunk_size, chunk_overlap=0)
            # 再在句子边界加重叠
            pieces = chunking_strategy.apply_sentence_overlap(base, overlap)

        # 每片封装成一个 Chunk
        for piece in pieces:
            chunk_no = str(len(out) + 1)
            out.append(Chunk(
                chunk_id=f"{doc_id}_{chunk_no}",
                doc_id=doc_id,
                chunk_no=chunk_no,
                questions=title,
                content=piece,
                content_type=content_type,
                created_at=now,
                updated_at=now,
                status=0,
                is_key_clause=_is_key(title, piece),  # 标记是否关键条款
            ))
    return out


def is_table_block(text: str) -> bool:
    """判断是否为 markdown 表格块（首行是表格行，次行是分隔行）。"""
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return (
        len(lines) >= 2
        and lines[0].lstrip().startswith("|")
        and bool(re.compile(r"^\s*\|?[\s:|-]+\|?\s*$").match(lines[1]))
        and "-" in lines[1]
    )