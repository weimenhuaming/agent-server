from core.config import Settings


def test_settings_env_override(monkeypatch):
   print(Settings())