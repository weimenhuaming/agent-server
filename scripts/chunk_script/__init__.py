"""切块脚本包。

职责：把源文档切成可入库的知识块。
- chunk.py                Chunk 结构 + build_chunks 构造函数
- chunking_strategy.py    切分原语

源文档目录在 scripts/data/，由 build_kb_script.sources 维护。
"""