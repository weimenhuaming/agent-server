"""知识去重：文本归一化后比对，避免同义问法重复入库。"""

import re

# 归一化时只去空白与标点（\W 不含中文，中文属 \w）
_STRIP_RE = re.compile(r"[\s\W_]+", re.UNICODE)


def normalize_question(q: str) -> str:
    """归一化问法：去空白与标点，统一小写。"""
    return _STRIP_RE.sub("", q.strip().lower())


def dedupe(items: list, existing_questions: list[str]) -> tuple[list, list]:
    """按归一化问法去重，返回 (kept, discarded)。

    items 是带 .question 属性的对象；existing_questions 是库里已有的问法。
    """
    seen = {normalize_question(q) for q in existing_questions}
    kept, discarded = [], []
    for item in items:
        key = normalize_question(item.question)
        if not key or key in seen:
            discarded.append(item)
        else:
            seen.add(key)
            kept.append(item)
    return kept, discarded