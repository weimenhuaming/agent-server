"""从历史对话构建 QA 记忆。

职责：把历史客服对话里可复用的问答对抽出来，去重后写进知识库。

流程：
    历史对话 → 抽取 QA → 暂存表 → 去重 → knowledge_chunks(pending)
                                                    ↓
                                            build_kb_script.vectorize 补向量

模块：
    extract_qa   抽取（纯 LLM，不落库）
    dedup        去重（文本归一化）
    mining       全流程编排（抽取 + 暂存 + 去重 + 落库）
"""