# FastAPI 简介与基础命令速查

FastAPI 是一个现代、高性能的 Python Web 框架，专门用于构建 API。它基于标准的 Python 类型提示（Type Hints），底层依赖 Starlette（处理 Web 部分）和 Pydantic（处理数据部分）。

##  它有什么用？

1. **极速开发**：基于 Python 标准类型声明，代码量极少，开发速度可提升 200%~300%。
2. **自动数据验证**：得益于 Pydantic，请求参数、请求体、响应数据都会自动校验和转换，无效数据会返回清晰的错误信息。
3. **自动生成交互式文档**：启动后自动提供 Swagger UI（`/docs`）和 ReDoc（`/redoc`）两套文档界面，可直接在浏览器中测试 API。
4. **编辑器友好**：完整的类型标注带来极佳的自动补全和类型检查体验，减少调试时间。
5. **生产就绪**：性能与 NodeJS、Go 相当，支持 WebSocket、后台任务、依赖注入、OAuth2/JWT 安全认证等。

---

##  一.基础命令速查

### 1. 安装与初始化（配合 uv）
```bash
uv init awesome-project --bare   # 创建最小化项目
cd awesome-project
uv add "fastapi[standard]"       # 安装 FastAPI 及标准依赖（含 CLI）
```

## 二.相关知识介绍
