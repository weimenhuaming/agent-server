# Pydantic 简介与基础用法速查

Pydantic 是 Python 最流行的**数据校验与序列化**库。它基于 Python 的类型注解（Type Hints），在运行时自动校验、转换数据。FastAPI 的请求体校验、`pydantic-settings` 的配置读取，底层都是它。

## 🎯 它有什么用？

1. **自动数据校验**：类型不匹配直接报错，并给出清晰的错误信息，省去手写一堆 `if` 判断。
2. **自动类型转换**：`"8000"` 能自动转成 `8000`，`"true"` 能转成 `True`，处理表单/环境变量特别省事。
3. **强类型提示**：字段有类型，编辑器能自动补全、跳转、重构，减少低级错误。
4. **序列化/反序列化**：模型一键转 `dict` / JSON（`model_dump()`、`model_dump_json()`），也支持从 JSON 还原。
5. **约束与自定义校验**：限定范围、长度、正则，还能写自己的校验逻辑。

---

## 🛠️ 基础用法速查

### 1. 安装与定义一个模型
```bash
uv add pydantic
```
```python
from pydantic import BaseModel

class User(BaseModel):
    id: int
    name: str
    is_active: bool = True      # 有默认值 = 可选字段

u = User(id=1, name="Tom")
print(u)                        # id=1 name='Tom' is_active=True
print(u.name)                   # Tom
```

### 2. 校验与错误处理
```python
from pydantic import ValidationError

try:
    User(id="abc", name="Tom")  # id 不是数字
except ValidationError as e:
    print(e.errors())
    # [{'type': 'int_parsing', 'loc': ('id',), 'msg': '...', ...}]
```
> 校验失败抛 `ValidationError`，而不是返回 `False`，所以要用 `try/except`。

### 3. 类型转换（Coercion）
```python
User(id="42", name="Tom", is_active="true")
# id=42（int）  is_active=True（bool）—— 字符串会被自动转换
```

### 4. 字段约束
```python
from pydantic import BaseModel, Field

class Product(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    price: float = Field(gt=0)                     # 必须大于 0
    stock: int = Field(default=0, ge=0)            # 大于等于 0
    tags: list[str] = Field(default_factory=list)  # 可变默认值要用 factory
```
> **坑**：列表/字典的默认值必须用 `default_factory=list`，不能写 `= []`。

### 5. 可选字段
```python
from pydantic import BaseModel

class Config(BaseModel):
    api_key: str | None = None      # 可以不传，默认 None
    host: str = "127.0.0.1"
```
> `str | None = None` 才是"可省略"；只写 `str | None` 不写 `= None` 仍然是必填。

### 6. 嵌套模型
```python
class Address(BaseModel):
    city: str
    street: str

class Person(BaseModel):
    name: str
    addr: Address               # 传 dict 会自动转成 Address

p = Person(name="Tom", addr={"city": "Beijing", "street": "A"})
print(p.addr.city)              # Beijing
```

### 7. 自定义校验
```python
from pydantic import BaseModel, field_validator

class User(BaseModel):
    name: str

    @field_validator("name", mode="before")   # before：在类型转换之前执行
    @classmethod
    def strip_first(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("name")
    @classmethod
    def no_space(cls, v: str) -> str:
        if " " in v:
            raise ValueError("名字不能含空格")
        return v
```

### 8. 序列化
```python
u = User(id=1, name="Tom")
u.model_dump()                    # {'id': 1, 'name': 'Tom', ...}   → dict
u.model_dump_json()               # '{"id":1,...}'                   → JSON 字符串
u.model_dump(exclude_unset=True)  # 只导出用户显式传了的字段
User.model_validate_json('{"id":1,"name":"Tom"}')   # JSON → 模型
User.model_validate({"id": 1, "name": "Tom"})       # dict → 模型
```

### 9. 常用类型
```python
from datetime import datetime
from pydantic import BaseModel, EmailStr, SecretStr, HttpUrl

class Item(BaseModel):
    email: EmailStr         # 需另装：uv add "pydantic[email]"
    url: HttpUrl
    password: SecretStr     # 打印/日志自动显示 **********，取明文用 .get_secret_value()
    created: datetime       # 自动解析 "2026-01-01T00:00:00"
```

### 10. 常用配置（model_config）
```python
from pydantic import BaseModel, ConfigDict

class User(BaseModel):
    model_config = ConfigDict(
        extra="ignore",             # 多余字段忽略（forbid 报错，allow 保留）
        frozen=True,                # 不可变，修改会报错
        str_strip_whitespace=True,  # 自动去掉字符串首尾空格
    )
    id: int
```

---

## 📌 和 pydantic-settings 的关系

`pydantic-settings` 是 Pydantic 的官方扩展，专门**从环境变量 / `.env` 读取配置**，基类是 `BaseSettings` 而不是 `BaseModel`：

```bash
uv add pydantic-settings
```
```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)
    app_name: str = "agent-server"   # 自动读环境变量 APP_NAME

settings = Settings()
```
> 本项目 `app/config.py` 用的就是这个写法。环境变量名默认等于字段名大写；`case_sensitive=False` 时不区分大小写；`extra="ignore"` 让 `.env` 里未声明的变量不报错。

---

## 💡 小贴士

- 修改模型用 `model_copy(update={...})`，避免直接改原对象。
- 网上老教程里的 `.dict()`、`.json()`、`@validator` 都是 **v1 写法**；v2 已改为 `model_dump()`、`model_dump_json()`、`@field_validator`。
- Pydantic v2 的核心 `pydantic-core` 用 Rust 编写，速度比 v1 快很多。