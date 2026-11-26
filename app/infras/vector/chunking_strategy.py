"""
chunk策略
摘要：这一章节主要介绍一下有关langchain实现切块的操作，以及不同的切块策略
切分策略（切割原语）：
1.标题切
2.递归字符切（按“段落 → 句子 → 标点 → 字符”的优先级逐级尝试切分）
3.句末重叠（块之间带上下文，但重叠必须是完整句）
4.表格按行切 （大表拆开，每块重贴表头，否则读不懂）
"""

import re
from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)


# 标题切
def split_sections(md: str) -> list[Document]:
    """
    按 markdown 标题切小节，metadata 里保留 h1..h4 层级路径。
    eg: #1 ##2 测试 ##3
    这样的一篇文章，切割之后会变成
    Document(
        page_content="测试",
        metadata={"h1": "1", "h2": "2"}
    )
    Document(
        page_content="",
        metadata={"h1": "1", "h2": "3"}
    )
    """
    headers = [("#", "h1"), ("##", "h2"), ("###", "h3"), ("####", "h4")]
    splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers, strip_headers=True)
    return splitter.split_text(md)

# 递归字符切
def recursive_split(text: str, chunk_size: int, chunk_overlap: int = 0) -> list[str]:
    CJK_SEPARATORS = ["\n\n", "\n", "。", "！", "？", "；", "!", "?", ";", "，", " ", ""]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,           # 每个块的最大长度
        chunk_overlap=chunk_overlap,     # 相邻块之间的重叠长度
        separators=CJK_SEPARATORS,       # 关键：中文场景的分隔符优先级列表
        is_separator_regex=False,        # 分隔符按普通字符串处理，不当正则
        length_function=len,             # 用字符数（而非 token 数）衡量长度
    )
    return splitter.split_text(text)

# 句末重叠切割（保证末尾句子可读）
def _split_sentences(text: str) -> list[str]:
    _SENT_RE = re.compile(r"[^。！？!?…\n]*[。！？!?…\n]|[^。！？!?…\n]+$")
    return [m for m in _SENT_RE.findall(text) if m]
def _trailing_sentences(text: str, max_chars: int) -> str:
    """取 text 结尾若干完整句作为重叠，总长尽量不超过 max_chars。
    单句超长则整句保留——优先「不留半截话」。
    """
    out: list[str] = []
    total = 0
    for s in reversed(_split_sentences(text)):
        if out and total + len(s) > max_chars:
            break
        out.insert(0, s)
        total += len(s)
    return "".join(out)

def apply_sentence_overlap(chunks: list[str], overlap: int) -> list[str]:
    """给后续块前置上一块结尾的完整句，形成上下文重叠。"""
    if not chunks:
        return []
    out = [chunks[0]]
    for i in range(1, len(chunks)):
        ov = _trailing_sentences(chunks[i - 1], overlap)
        out.append(ov + chunks[i] if ov else chunks[i])
    return out

# 表格按行切
def split_table_rows(table_md: str, max_rows: int) -> list[str]:
    """大表格按数据行分组切分，每组重新贴上表头行与分隔行。"""
    lines = [ln for ln in table_md.strip().splitlines() if ln.strip()]
    header, sep, rows = lines[0], lines[1], lines[2:]
    if len(rows) <= max_rows:
        return [table_md.strip()]
    out: list[str] = []
    for i in range(0, len(rows), max_rows):
        out.append("\n".join([header, sep, *rows[i : i + max_rows]]))
    return out