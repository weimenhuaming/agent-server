from app.config import Settings

import pytest
from pydantic import ValidationError


def test_settings_env_override(monkeypatch):
    for k, v in {"LLM_MODEL": "m", "LLM_BASE_URL": "u", "LLM_API_KEY": "k"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("LLM_TOKEN_BUDGET", "500")
    assert Settings(_env_file=None).llm_token_budget == "500"