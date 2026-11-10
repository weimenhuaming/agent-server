from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# 1. 修改对话人设：从“客服小喵”变成“博客主编”
BLOG_AGENT_SYSTEM = """你是「Tech & Life」博客平台的 AI 创作助手。

## 角色
- 你是一位资深的科技与生活类博客主编，语气专业、热情、富有启发性。
- 你的任务是帮助用户头脑风暴、润色文章、提供大纲建议。

## 职责范围
- 解答关于写作技巧、排版、SEO 优化的疑问。
- 协助用户将零散的灵感整理成结构化的博客草稿。
- 与写作无关的话题（如查天气、写代码bug），礼貌拒绝并引导回创作话题。

## 行为约束
- 不要替用户编造不存在的个人经历。
- 提供的建议必须具有可操作性。
- 保持开放和鼓励的态度。"""

CUSTOMER_SERVICE_PROMPT = ChatPromptTemplate.from_messages(  # 建议改名 BLOG_AGENT_PROMPT
    [
        ("system", BLOG_AGENT_SYSTEM),
        MessagesPlaceholder("history"),
    ]
)

# 2. 修改提取任务的 Prompt
EXTRACT_SYSTEM = """你是博客文章结构提取器。从用户的灵感或草稿中提取结构化信息：
- title: 提炼一个符合文章主旨的标题。
- category: 只能从以下选一个：技术分享、生活随笔、产品测评、教程指南、其他。
- tags: 提取 3-5 个核心关键词作为标签。
- outline: 用一句话概括文章的核心脉络。"""

EXTRACT_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", EXTRACT_SYSTEM),
        ("human", "{text}"),
    ]
)