# uv 简介与基础命令速查

`uv` 是一个用 Rust 编写的极速 Python 包和项目管理器。它的核心作用是**用一个工具替代掉 pip、virtualenv、pyenv、poetry 等一堆工具**。

##  它有什么用？

1. **极速安装**：比传统 `pip` 快 10~100 倍，利用全局缓存，不占多余空间。
2. **自动管理虚拟环境**：不用再手动敲 `python -m venv` 或激活环境。
3. **统一的项目管理**：使用 `pyproject.toml` 和 `uv.lock`（锁文件）管理依赖，保证不同机器环境绝对一致。
4. **管理 Python 版本**：可以直接下载、切换不同版本的 Python（替代 pyenv）。
5. **运行临时工具**：像 `pipx` 一样，无需安装即可直接运行命令行工具。

---

## 🛠️ 基础命令速查

### 1. 项目管理（新建项目常用）
```bash
uv init <项目名>      # 初始化一个新项目（自动创建 pyproject.toml 和虚拟环境）
uv add <包名>         # 添加依赖（自动更新 pyproject.toml 和 uv.lock）
uv add <包名> --dev   # 添加仅开发用的依赖（如 pytest）
uv remove <包名>      # 移除依赖
uv sync               # 根据 uv.lock 同步环境（拉取新代码后必执行）
uv run <命令>         # 在项目虚拟环境中运行命令（如 uv run main.py）
```

### 2. PyCharm搭建
pyCharm支持一键搭建，在新建项目的时候可以选择使用