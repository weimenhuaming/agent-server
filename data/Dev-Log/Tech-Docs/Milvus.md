# Milvus 简介与基础用法速查

Milvus 是开源的**向量数据库**，专门用来存储和检索高维向量。它解决的是「语义相似度搜索」问题：给一段文字，找出知识库里意思最接近的几条。

## 🎯 它有什么用？

1. **语义检索**：按*意思*找，不是按关键词找。「退货」能召回「7 天无理由」，关键词 LIKE 查不到。
2. **向量相似度计算**：内置余弦、内积、欧氏距离，亿级向量毫秒级返回。
3. **元数据过滤**：向量检索 + 字段条件（如 `category == "售后"`）混合查询。
4. **多种部署形态**：本地文件（Lite）、Docker、K8s 集群，同一套 API。
5. **存算分离**：元数据交给 etcd、数据交给 MinIO（对象存储），Milvus 只负责计算，可独立扩容。
6. **给 RAG 打底**：检索增强生成的标准底座，把文档切块向量化后存进去。

---

## 🏗️ Milvus 的架构（为什么它要三个容器）

Milvus 采用**存算分离**架构。它自己不负责持久化，而是把「登记簿」和「仓库」外包给两个组件：

```
                ┌──────────────────────────────┐
                │   Milvus（计算层）            │
                │   解析查询、向量计算、排序      │
                └───────┬──────────────┬───────┘
                        │              │
              ┌─────────▼────┐  ┌──────▼────────┐
              │    etcd      │  │    MinIO      │
              │   元数据      │  │   实际数据     │
              └──────────────┘  └───────────────┘
```

| 组件 | 存什么 | 类比 | 端口 |
|---|---|---|---|
| **etcd** | 集合结构、分区、索引配置、节点状态 | 目录 / 登记簿 | 2379 |
| **MinIO** | 向量数据、索引文件、WAL 日志 | 仓库本体 | 9000（API）、9001（控制台）|
| **Milvus** | 不持久化，只算 | 干活的人 | 19530（SDK）、9091（健康检查）|

### MinIO 是什么

**MinIO 是兼容 Amazon S3 API 的对象存储服务**，可以理解成「自建的网盘」。它按「桶（bucket）→ 对象（object）」组织文件，和传统文件系统不同，天生适合存海量小文件。

### 为什么向量数据库要搭对象存储

1. **存算分离**：查询节点从 MinIO 拉数据到内存计算，用完即释放。算力和存储可以独立扩容。
2. **数据只有一份**：多个查询节点共享同一份 MinIO 数据，不用各存一份。
3. **对象存储天然适合向量**：索引文件往往几十上百 MB，S3 接口比文件系统更适合这种大块、只写一次的数据。
4. **可替换**：MinIO 可以换成真正的 AWS S3、阿里云 OSS，改配置即可。

### docker-compose 三件套

```bash
docker compose up -d        # 启动 etcd + minio + milvus-standalone
docker compose ps           # 等三个都 healthy
```

启动顺序由 `depends_on` 保证：Milvus 必须等 etcd（元数据就绪）和 MinIO（存储就绪）都起来。

**验证服务可用**：

```bash
curl http://localhost:9091/healthz     # Milvus 健康检查
curl http://localhost:19530/v2/vectordb/collections/list  # 端口通不通
```

**MinIO 控制台**：浏览器打开 `http://localhost:9001`，账号密码都是 `minioadmin`，能看到 Milvus 建的桶。

> ⚠️ 生产环境务必改掉 `MINIO_ACCESS_KEY` / `MINIO_SECRET_KEY` 的默认值 `minioadmin`。

### Lite 与 Standalone 怎么选

| | Milvus Lite | Standalone（三件套）|
|---|---|---|
| 启动方式 | 一个 `.db` 文件 | 3 个容器 |
| 依赖 | 无需 Docker | 需要 Docker |
| URI | `data/milvus_knowledge.db` | `http://localhost:19530` |
| 并发 | 仅单进程 | 多进程/多客户端 |
| 数据量 | 百万级以内 | 可水平扩展 |
| 适用 | 本地开发、单元测试 | 联调、部署 |

> **切换只需改 `.env` 的 `VECTOR_DB_URI`**，代码里 `MilvusClient(uri=settings.milvus_uri)` 不用动。注意两边的 URI 形态不同，这也是前面说的「环境变量不能叫 `MILVUS_URI`」的原因——pymilvus 只接受 `http(s)://`。

---

## 🛠️ 基础用法速查

### 1. 安装与运行模式
```bash
uv add "pymilvus[milvus-lite]"
```

| 模式 | URI 写法 | 场景 |
|---|---|---|
| **Milvus Lite** | `data/milvus_knowledge.db` | 本地开发，无需 Docker |
| **Standalone** | `http://localhost:19530` | Docker / 单机 |
| **Cluster** | `http://milvus-cluster:19530` | 生产集群 |

> 本项目用 **Lite 模式**，`.env` 里配 `VECTOR_DB_URI=data/milvus_knowledge.db`，开箱即用。
>
> ⚠️ **两个必踩的坑**，装之前先看：
> - **必须装 `milvus-lite` 附加包**，只装 `pymilvus` 会报 `milvus-lite is required for local database connections`。
> - **`data/` 目录要先存在**，Milvus Lite 不会自动创建父目录，会报 `Open local milvus failed, dir: data not exists`。

### 2. 连接

```python
from pymilvus import MilvusClient

from core.config import settings

client = MilvusClient(uri=settings.milvus_uri)
```

> ⚠️ **环境变量别叫 `MILVUS_URI`**：`pymilvus/settings.py` 在导入时会自己执行 `load_dotenv()` 并读取 `MILVUS_URI`，而且只认 `http(s)://` 形式。如果值写成 Lite 的文件路径，**一 import pymilvus 就直接抛 `ConnectionConfigException`**。
>
> 所以本项目 `.env` 里用的是 `VECTOR_DB_URI`，字段名仍叫 `milvus_uri`（用 pydantic 的 `validation_alias` 映射）：
> ```python
> milvus_uri: str = Field(
>     default="data/milvus_knowledge.db", validation_alias="VECTOR_DB_URI"
> )
> ```

### 3. 核心概念

| 概念 | 类比 MySQL | 说明 |
|---|---|---|
| Collection | Table | 一类向量的集合 |
| Entity | Row | 一条记录（向量 + 字段） |
| Field | Column | 字段，含一个向量字段 |
| Index | Index | 向量索引，决定检索速度 |
| Partition | 分区 | 可选的物理分组 |

### 4. 建集合
```python
from pymilvus import DataType

schema = client.create_schema(auto_id=True, enable_dynamic_field=False)
schema.add_field("id", DataType.INT64, is_primary=True)
schema.add_field("doc_id", DataType.VARCHAR, max_length=128)
schema.add_field("chunk_no", DataType.INT64)
schema.add_field("content", DataType.VARCHAR, max_length=8192)
schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=1024)   # bge-m3 是 1024 维

index_params = client.prepare_index_params()
index_params.add_index(
    field_name="embedding",
    index_type="AUTOINDEX",     # 自动选最合适的
    metric_type="COSINE",       # 余弦相似度
)

client.create_collection(
    collection_name="knowledge",
    schema=schema,
    index_params=index_params,
)
```

> **要点**：`dim` 必须和你用的 embedding 模型输出维度一致。`BAAI/bge-m3` 是 **1024** 维，用错会报 dimension mismatch。

### 5. 写入数据
```python
client.insert(
    collection_name="knowledge",
    data=[
        {
            "doc_id": "faq-1",
            "chunk_no": 0,
            "content": "支持 7 天无理由退货……",
            "embedding": vector,       # list[float]，长度必须 = dim
        },
    ],
)
```

### 6. 向量检索
```python
results = client.search(
    collection_name="knowledge",
    data=[query_vector],            # 查询向量（问题本身也过一遍 embedding）
    limit=settings.retrieval_top_k,
    output_fields=["doc_id", "content"],
)

for hit in results[0]:
    print(hit["distance"], hit["entity"]["content"])
```
> 返回是**二维列表**：`results[0]` 是第一条查询的结果，因为 `data` 支持批量查询。

### 7. 按阈值过滤
```python
results = client.search(
    collection_name="knowledge",
    data=[query_vector],
    limit=3,
    search_params={"radius": 0.4, "range_filter": 1.0},  # 余弦：只留 >= 0.4
    output_fields=["content"],
)
```
> 也可以查完在 Python 里过滤：`[h for h in hits if h["distance"] >= settings.retrieval_min_score]`。本项目用后者，更直观。

### 8. 带元数据过滤
```python
results = client.search(
    collection_name="knowledge",
    data=[query_vector],
    limit=3,
    filter='category == "售后"',     # 类 SQL 的过滤表达式
    output_fields=["content", "category"],
)
```

### 9. 常用管理操作
```python
client.has_collection("knowledge")          # 判断存在
client.list_collections()                    # 列出全部
client.describe_collection("knowledge")      # 看结构
client.delete("knowledge", ids=[1, 2])       # 按主键删
client.delete("knowledge", filter='doc_id == "faq-1"')  # 按条件删
client.drop_collection("knowledge")          # 删库
client.close()                               # 释放连接
```

---

## 🧩 和 Embedding 的配合

Milvus 只负责**存和查**向量，向量本身要靠 embedding 模型生成。完整链路：

```
用户提问
  │
  ▼
embedding 模型（如 BAAI/bge-m3）  ──►  查询向量
                                          │
                                          ▼
                                    Milvus search
                                          │
                                          ▼
                                    最相似的 N 条文本
                                          │
                                          ▼
                          拼进 prompt → 大模型生成回答（RAG）
```

```python
from openai import OpenAI

from core.config import settings

# 硅基流动等平台提供 OpenAI 兼容的 embedding 接口
embed_client = OpenAI(
    base_url=settings.embed_base_url,
    api_key=settings.embed_api_key,
)


def embed(text: str) -> list[float]:
    resp = embed_client.embeddings.create(
        model=settings.embed_model,  # BAAI/bge-m3
        input=text,
    )
    return resp.data[0].embedding
```

> **关键**：**写入**和**查询**必须用**同一个** embedding 模型。换模型要重建整个集合，否则向量空间对不上，检索结果完全无意义。

---

## 📌 和关键词检索的差别

| | 关键词 LIKE（ch02 现状） | 向量检索（Milvus） |
|---|---|---|
| 「退货政策是什么」 | ✅ 命中「退货政策」 | ✅ 命中 |
| 「买的鞋子能不能退」 | ❌ 查不到「鞋子」 | ✅ 能召回退货政策 |
| 同义词/近义表达 | ❌ 字面对不上 | ✅ 语义接近即可 |
| 结果可解释性 | ✅ 一眼看出为什么命中 | ❌ 只有相似度分数 |

这正是 ch02 里埋的「漏召回」问题，ch03 用向量检索来解决。

---

## 💡 小贴士

- **Milvus Lite 有数据量上限**：适合开发验证，生产要切 Standalone/Cluster，`uri` 换成 `http://host:19530` 即可，代码不用改。
- **`dim` 写错是最常见的报错**，先查模型文档确认维度（bge-m3 = 1024，text-embedding-3-small = 1536）。
- **`metric_type` 要和向量归一化方式匹配**：bge 系列推荐 `COSINE`。
- **写入前先 `flush`**（Lite 模式自动处理，Standalone 可能需要）才能立刻查到。
- **删集合不可恢复**，`drop_collection` 慎用。
- 老教程里的 `connections.connect()` + `Collection()` 写法仍然可用，但 `MilvusClient` 更简洁，官方推荐新项目用它。