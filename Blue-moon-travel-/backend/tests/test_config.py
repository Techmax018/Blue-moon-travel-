from pydantic import SecretStr

from app.core.config import Settings


def test_settings_accepts_supabase_secret_key_environment_name(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "test-supabase-secret")

    settings = Settings(_env_file=None)

    assert settings.supabase_url == "https://example.supabase.co"
    assert settings.supabase_secret_key == SecretStr("test-supabase-secret")
