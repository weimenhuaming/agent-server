"""离线建库脚本包。

职责：把切块结果导入知识库，并完成向量化。

上游产物：app/infras/vector/chunks.py 的 build_chunks 切块结果
下游去向：MySQL knowledge_chunks → Milvus knowledge 集合

步骤：
    build    读 result → MySQL(pending)
    vectorize pending → Milvus(done)
    reset    清空两表 + drop 集合
"""

from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
# 项目根目录
ROOT = PKG_DIR.parents[1]

__all__ = ["PKG_DIR", "ROOT"]