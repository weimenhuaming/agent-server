# LangChain 简介与组件速查

LangChain 是构建 LLM 应用的框架。它把「调模型」这件事拆成可组合的积木：模型、提示词、消息、工具、链（Runnable）。本项目（`agent-server`）用的就是 `langchain-core` 的这几个组件，配合 `langchain-openai` 直连 OpenAI 兼容上游。

## 🎯 它有什么用？

1. **统一模型接口**：换上游只改配置，代码不动（`ChatOpenAI` 说 OpenAI 协议，DeepSeek / Qwen / GLM 都兼容）。
2. **提示词模板化**：把人设、约束、变量抽成模板，避免到处拼字符串。
3. **工具调用（Function Calling）**：用 `@tool` 定义函数，模型自己决定调哪个，后端执行后回灌结果。
4. **流式输出**：`astream` 逐 token 吐，配合 SSE 做打字机效果。
5. **可组合（Runnable）**：用 `|` 把提示词和模型串成管道，当函数一样调用。

---

## 🧩 组件一：消息 Messages

LangChain 把对话抽象成消息列表，每种角色一个类。

```python
from langchain_core.messages import (
    SystemMessage,   # 系统设定（人设、约束）
    HumanMessage,    # 用户说的话
    AIMessage,       # 模型说的话（可带 tool_calls）
    ToolMessage,     # 工具执行结果，必须带 tool_call_id
)

messages = [
    SystemMessage("你是电商客服"),
    HumanMessage("订单 1001 到哪了"),
]
ai = await model.ainvoke(messages)
print(ai.content)       # 模型的文本回答
print(ai.tool_calls)    # 模型想调的工具 [{"name","args","id"}]
```

| 类 | 角色 | 关键字段 |
|---|---|---|
| `SystemMessage` | system | `content` |
| `HumanMessage` | user | `content` |
| `AIMessage` | assistant | `content`、`tool_calls` |
| `ToolMessage` | tool | `content`、`tool_call_id`、status |

> **要点**：`ToolMessage.tool_call_id` 必须和 `AIMessage.tool_calls[i].id` 对上，否则上游报错「tool message 找不到对应的调用」。

**流式时是 `AIMessageChunk`**，结构类似但支持 `+` 拼接：

```python
full = None
async for chunk in model.astream(messages):
    full = chunk if full is None else full + chunk
print(full.content)
```

---

## 🧩 组件二：模型 Models

基类 `BaseChatModel`，具体实现如 `ChatOpenAI`。

```python
from langchain_openai import ChatOpenAI

model = ChatOpenAI(
    model="deepseek-chat",
    base_url="https://api.deepseek.com/v1",
    api_key="sk-xxx",
    streaming=False,
    temperature=0.3,
)
```

**四个核心方法**：

| 方法 | 说明 |
|---|---|
| `invoke(msgs)` | 同步调用，返回 `AIMessage` |
| `ainvoke(msgs)` | 异步调用（FastAPI 里用这个） |
| `stream(msgs)` | 同步流式，迭代出 `AIMessageChunk` |
| `astream(msgs)` | 异步流式（SSE 接口里用这个） |

> **要点**：`base_url` 指向 OpenAI 兼容端点即可换上游。DeepSeek、阿里百炼、智谱 GLM 都提供兼容模式。个别模型对 `temperature` 有限制（如 glm 只接受 `1`），报错时优先查这里。

---

## 🧩 组件三：提示词 PromptTemplate

用模板管理提示词，支持变量占位。

### ChatPromptTemplate

```python
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

prompt = ChatPromptTemplate.from_messages([
    ("system", "你是{role}，负责解答{domain}问题"),
    MessagesPlaceholder("history"),          # 插入一整个消息列表
])

messages = prompt.format_messages(
    role="电商客服",
    domain="订单物流",
    history=[HumanMessage("你好")],
)
```

| 占位方式 | 用途 |
|---|---|
| `("system", "...")` | 简单文本模板 |
| `MessagesPlaceholder("history")` | 插入消息列表（多轮对话的核心） |
| `("human", "{text}")` | 带变量的人类消息 |

> **要点**：`MessagesPlaceholder` 是给多轮对话用的——把历史消息整个塞进去，而不是拼成一个长字符串。这样模型能正确识别每轮的说话人。

### 直接用字符串也可以

简单场景不必上模板：

```python
messages = [SystemMessage("你是电商客服"), HumanMessage(user_text)]
```

---

## 🧩 组件四：工具 Tools（Function Calling）

用 `@tool` 把普通函数变成模型可调用的工具。

### 定义工具

```python
from pydantic import BaseModel, Field
from langchain_core.tools import tool

class OrderInput(BaseModel):
    order_id: str = Field(description="订单号，例如 1001")

@tool(args_schema=OrderInput)
async def query_order(order_id: str) -> dict:
    """查询订单的状态、金额、商品名。用于用户询问订单情况时。"""
    return {"order_id": order_id, "status": "已发货"}
```

> **要点**：**docstring 就是给模型看的工具说明**，写得越清楚，模型选得越准。`Field(description=...)` 同理，会进 schema。

### 绑定与调用

```python
bound = model.bind_tools([query_order])
ai = await bound.ainvoke(messages)      # 模型自己决定要不要调、调哪个

if ai.tool_calls:
    for tc in ai.tool_calls:
        print(tc["name"], tc["args"], tc["id"])
```

**执行后回灌**——把 `ToolMessage` 追加回消息列表，再调一次模型：

```python
results = []
for tc in ai.tool_calls:
    out = await tools_by_name[tc["name"]].ainvoke(tc["args"])
    results.append(ToolMessage(content=str(out), tool_call_id=tc["id"], name=tc["name"]))

final = await model.ainvoke([*messages, ai, *results])   # 注意：这次不要再 bind_tools
print(final.content)
```

| 概念 | 说明 |
|---|---|
| `@tool` | 装饰器，把函数包装成 `BaseTool` |
| `bind_tools(tools)` | 告知模型有哪些工具 |
| `ai.tool_calls` | 模型给出的调用意图（可能为空） |
| `ToolMessage` | 工具结果，靠 `tool_call_id` 对上 |

> **关键**：**收敛那一步不要再 `bind_tools`**。绑了模型可能继续调工具，形成多轮循环。不绑才是「单轮：调一次工具然后回答」。

### 特殊参数：系统注入

有些参数模型不该看到（比如会话主键），可以由系统注入：

```python
from typing import Annotated
from langchain_core.tools import InjectedToolArg

@tool
async def create_ticket(
    description: str,
    conversation_id: Annotated[int, InjectedToolArg],   # 模型不填，执行时注入
) -> dict:
    ...
```

> ⚠️ **实测坑**：在 `langchain-core 1.7.x` 中，`InjectedToolArg` 只做**执行时的参数过滤**，**不会把该参数从 schema 中移除**，它仍会出现在 `required` 里，导致模型被迫编造一个值。稳妥做法是给它默认值、由自己的执行层覆盖，并在 docstring 注明「由系统填写」。

---

## 🧩 组件五：Runnable 与管道

Runnable 是"可调用对象"的统一抽象，用 `|` 组合成管道。

```python
from langchain_core.prompts import ChatPromptTemplate

chain = prompt | model                          # 提示词 → 模型
result = await chain.ainvoke({"text": "你好"})   # 一次调用跑完整条管道

# 结构化输出：再加一段
ticket_chain = prompt | model.with_structured_output(AfterSalesTicket)
ticket = await ticket_chain.ainvoke({"text": user_text})
```

| 能力 | 说明 |
|---|---|
| `a \| b` | 串联，a 的输出作为 b 的输入 |
| `.ainvoke(input)` | 异步跑通整条链 |
| `.astream(input)` | 流式跑通整条链 |
| `.with_structured_output(Model)` | 让模型按 Pydantic 模型输出 JSON |

> **要点**：`with_structured_output` 底层用 function calling / JSON schema，模型必须按给定结构返回，不用自己解析 JSON 字符串。

---

## 🧩 组件六：消息历史裁剪

长对话会超出上下文窗口，需要裁剪。

```python
from langchain_core.messages.utils import count_tokens_approximately, trim_messages

trimmed = trim_messages(
    messages,
    strategy="last",                        # 保留最近的消息
    token_counter=count_tokens_approximately,
    max_tokens=2000,
    start_on="human",                       # 裁剪后必须从用户消息开始
    allow_partial=False,                    # 不保留半轮
)
```

| 参数 | 说明 |
|---|---|
| `strategy="last"` | 从最近往前保留（另可选 `"first"`） |
| `token_counter` | 计数函数，`count_tokens_approximately` 是粗略估算 |
| `start_on="human"` | 保证第一句是用户，不留半轮对话 |
| `allow_partial=False` | 整条消息保留，不截断 |

> **要点**：`count_tokens_approximately` 是**字符级估算**，不等于真实 token 数。要精确计数得用 `tiktoken` 之类，但代价是快慢和依赖。

---

## 📌 本项目用到的组合

```
app/core/llm/llm.py      → ChatOpenAI 直连，读 settings
app/core/prompts/prompt.py → ChatPromptTemplate + MessagesPlaceholder
app/core/tools/*         → @tool + bind_tools + ToolMessage 回灌
app/core/memory/memory.py → SessionStore + trim_messages
app/core/agent.py        → 编排：turn1 bind_tools 定工具 → 执行 → 不 bind 收敛
```

---

## 💡 小贴士

- **`langchain` vs `langchain-core`**：`core` 是基础抽象（消息、Runnable、工具），`langchain` 是上层集成。写业务只需要 `core`，装 `langchain-openai` 拿到具体模型。
- **`chunk.content` 可能是字符串，也可能是 list**：多模态模型返回 list 结构，取文本要兼容处理。
- **异步优先**：FastAPI 里用 `ainvoke` / `astream`，不要用同步版，否则阻塞事件循环。
- **`astream` 只能迭代一次**：它是异步生成器，需要多次消费就先 `collect` 成列表。
- 网上老教程里的 `LLMChain`、`initialize_agent`、`AgentExecutor` 已被弃用，v1 之后以 `Runnable` + `bind_tools` 为主。