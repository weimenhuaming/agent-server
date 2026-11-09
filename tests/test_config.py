"""app/config.py 的单元测试。

每个测试都在「干净环境」下运行：
    - 清空所有以 APP_ / HOST / PORT / LLM_ / DATABASE_ / CORS_ 开头的环境变量
    - 让 _env_file=None，即不读取项目根目录的真实 .env
这样测试结果就不会受本机 .env 内容影响。
"""

from __future__ import annotations

import os

import pytest
from pydantic import SecretStr, ValidationError

from app.config import ENV_FILE, Settings, get_settings

# 测试隔离时清除的环境变量前缀（与 Settings 字段一一对应）
ENV_PREFIXES = ("APP_", "HOST", "PORT", "LLM_", "DATABASE_", "CORS_")


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """清除可能干扰测试的环境变量，并让 get_settings 缓存失效。"""
    for name in list(os.environ):
        if name.upper().startswith(ENV_PREFIXES):
            monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()


def make_settings(**overrides: object) -> Settings:
    """构造一个不读取 .env 的 Settings 实例。"""
    return Settings(_env_file=None, **overrides)


# ---------------------------------------------------------------- 默认值


def test_default_values() -> None:
    s = make_settings()

    assert s.app_name == "agent-server"
    assert s.app_env == "development"
    assert s.app_debug is False
    assert s.host == "127.0.0.1"
    assert s.port == 8000
    assert s.llm_provider == "deepseek"
    assert s.llm_api_key is None
    assert s.llm_base_url == "https://api.deepseek.com/v1"
    assert s.llm_model == "deepseek-chat"
    assert s.llm_temperature == 0.7
    assert s.llm_timeout == 60.0
    assert s.database_url == ""
    assert s.cors_origins == []


def test_env_file_is_project_root_env() -> None:
    assert ENV_FILE.name == ".env"
    assert ENV_FILE == ENV_FILE.parent / ".env"


# ---------------------------------------------------------------- 环境变量读取


def test_reads_values_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "my-agent")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("PORT", "9000")
    monkeypatch.setenv("LLM_MODEL", "deepseek-reasoner")
    monkeypatch.setenv("LLM_TEMPERATURE", "1.2")

    s = make_settings()

    assert s.app_name == "my-agent"
    assert s.app_env == "production"
    assert s.port == 9000
    assert s.llm_model == "deepseek-reasoner"
    assert s.llm_temperature == 1.2


def test_env_var_names_are_case_insensitive(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("app_name", "lower-name")
    monkeypatch.setenv("llm_provider", "openai")

    s = make_settings()

    assert s.app_name == "lower-name"
    assert s.llm_provider == "openai"


def test_type_coercion(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_DEBUG", "true")
    monkeypatch.setenv("PORT", "7000")
    monkeypatch.setenv("LLM_TIMEOUT", "30")

    s = make_settings()

    assert s.app_debug is True
    assert isinstance(s.port, int) and s.port == 7000
    assert isinstance(s.llm_timeout, float) and s.llm_timeout == 30.0


# ---------------------------------------------------------------- 密钥保护


def test_api_key_is_masked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "sk-super-secret")

    s = make_settings()

    assert isinstance(s.llm_api_key, SecretStr)
    assert s.llm_api_key.get_secret_value() == "sk-super-secret"
    # 直接打印或转字符串都不会暴露明文
    assert "sk-super-secret" not in str(s.llm_api_key)
    assert "sk-super-secret" not in repr(s)


def test_empty_api_key_treated_as_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "")

    assert make_settings().llm_api_key is None


# ---------------------------------------------------------------- CORS 解析


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("http://a.com,http://b.com", ["http://a.com", "http://b.com"]),
        ("http://a.com, http://b.com ", ["http://a.com", "http://b.com"]),
        ('["http://a.com","http://b.com"]', ["http://a.com", "http://b.com"]),
        ("", []),
    ],
)
def test_cors_origins_parsing(
    monkeypatch: pytest.MonkeyPatch, raw: str, expected: list[str]
) -> None:
    monkeypatch.setenv("CORS_ORIGINS", raw)

    assert make_settings().cors_origins == expected


# ---------------------------------------------------------------- 校验规则


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("PORT", "0"),  # 端口下界
        ("PORT", "65536"),  # 端口上界
        ("PORT", "not-a-number"),
        ("LLM_TEMPERATURE", "-0.1"),
        ("LLM_TEMPERATURE", "2.1"),
        ("LLM_TIMEOUT", "0"),
        ("APP_ENV", "staging"),  # 只允许 development/testing/production
    ],
)
def test_invalid_values_raise(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        make_settings()


# ---------------------------------------------------------------- 属性与缓存


@pytest.mark.parametrize(
    ("env", "debug_flag", "expected"),
    [
        ("development", True, True),
        ("testing", True, True),
        ("development", False, False),
        ("production", True, False),  # 生产环境强制关闭 debug
    ],
)
def test_debug_property(env: str, debug_flag: bool, expected: bool) -> None:
    s = make_settings(app_env=env, app_debug=debug_flag)

    assert s.debug is expected


def test_production_flag() -> None:
    assert make_settings(app_env="production").is_production is True
    assert make_settings(app_env="development").is_production is False


def test_get_settings_is_cached() -> None:
    first = get_settings()
    second = get_settings()

    assert first is second


def test_get_settings_cache_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    before = get_settings()

    monkeypatch.setenv("APP_NAME", "reloaded-name")
    get_settings.cache_clear()
    after = get_settings()

    assert after is not before
    assert after.app_name == "reloaded-name"


def test_module_level_settings_instance() -> None:
    from app.config import settings as module_settings

    assert isinstance(module_settings, Settings)