# pytest 简介与基础用法速查

pytest 是 Python 最主流的测试框架。写一个以 `test_` 开头的函数、里面放 `assert`，就能跑测试；断言失败时会自动给出详细的对比信息，不用自己拼错误消息。

## 🎯 它有什么用？

1. **写法极简**：普通函数 + `assert` 就是测试，不需要继承类、不需要 `assertEqual` 这类方法。
2. **失败信息友好**：`assert a == b` 失败时自动展开两边的值，一眼看出差在哪。
3. **夹具（fixture）自动注入**：数据库连接、临时文件、测试客户端等，写好一次复用。
4. **参数化**：一组数据跑同一个测试，避免复制粘贴一堆相似函数。
5. **生态好**：FastAPI、SQLAlchemy 等都有成熟的 pytest 配套。

---

## 🛠️ 基础用法速查

### 1. 安装与运行
```bash
uv add --dev pytest
```
```bash
uv run pytest              # 跑全部（按 pyproject.toml 里的 testpaths）
uv run pytest tests/test_config.py       # 跑指定文件
uv run pytest -v           # 显示每个用例名
uv run pytest -k "env"     # 只跑名字含 env 的用例
uv run pytest -x           # 第一个失败就停
uv run pytest -s           # 显示 print 输出
```

### 2. 最简单的测试
```python
def test_add():
    assert 1 + 1 == 2
```
> 文件名要 `test_*.py`，函数名要 `test_*`，pytest 才会自动收集。

### 3. 断言失败长什么样
```python
def test_fail():
    assert {"a": 1} == {"a": 2}
```
pytest 会把两个 dict 并排展开，并标出哪个键不一致——这是它比自己写 `raise` 最省事的地方。

### 4. 期望抛异常
```python
import pytest
from pydantic import ValidationError

def test_port_out_of_range():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, port=99999)
```
> 想校验异常信息内容：`pytest.raises(ValueError, match="名字不能含空格")`。

### 5. 环境变量：monkeypatch
```python
def test_settings_env_override(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "m")      # 临时设置
    monkeypatch.delenv("LLM_API_KEY", raising=False)   # 临时删除
    assert Settings(_env_file=None).llm_model == "m"
```
> **测试结束后自动还原**，不会污染系统环境或其他测试。`raising=False` 表示变量本来不存在也不报错。

### 6. 临时文件：tmp_path
```python
def test_read_env_file(tmp_path):
    fake = tmp_path / ".env"                # 每个用例独立的临时目录
    fake.write_text("APP_NAME=fake\n", encoding="utf-8")
    assert Settings(_env_file=fake).app_name == "fake"
```
> `tmp_path` 也是内置 fixture，用 `tmp_path_factory` 可创建更多。

### 7. 夹具 fixture
```python
import pytest

@pytest.fixture
def small_budget_settings():
    return Settings(_env_file=None, llm_token_budget="100")

def test_budget(small_budget_settings):
    assert small_budget_settings.llm_token_budget == "100"
```
> 在函数参数里写上夹具名，pytest 自动创建并传入。`yield` 之前是准备、之后是清理：
> ```python
> @pytest.fixture
> def db():
>     conn = connect()
>     yield conn          # 测试代码用这个
>     conn.close()        # 测试结束后清理
> ```

### 8. 参数化：一组数据跑多次
```python
import pytest

@pytest.mark.parametrize("port", [0, 65536, -1])
def test_bad_port(port):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, port=port)
```
> 上述会生成 3 个独立用例，哪个数据挂了显示得清清楚楚。

### 9. 测试导入路径配置
项目里直接用 `from app.config import Settings` 时，需要让 pytest 把项目根目录加进 `sys.path`。在 `pyproject.toml` 里加：
```toml
[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```
> `pythonpath` 解决 `ModuleNotFoundError: No module named 'app'`；`testpaths` 让直接敲 `pytest` 时只收集 `tests/`。

---

## 📌 测试里几个容易踩的坑

- **断言没意义**：如果 `.env` 里的值和代码默认值完全一样，那"读到了文件"和"没读到"的断言结果相同，测试永远通过等于没测。要挑「默认值 ≠ 期望值」的字段来断言。
- **不隔离 `.env`**：`Settings()` 会读项目根目录的真实 `.env`，导致测试结果随本机配置变化。用 `Settings(_env_file=None)` 切断，可复现性好得多。
- **文件名/函数名没加 `test_`**：不会被收集，跑完显示 `0 passed`，容易被误认为"没问题"。
- **fixture 名拼错**：pytest 会报 `fixture 'xxx' not found`，而不是当成普通参数。

---

## 💡 小贴士

- `unittest` 风格的 `TestCase` pytest 也能跑，但新项目直接用函数式写法更简洁。
- 想让测试更快定位，用 `-v`；想只看失败，什么都不加就行。
- 覆盖率：`uv add --dev pytest-cov`，然后 `uv run pytest --cov=app`。