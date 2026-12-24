import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

PRODUCTION_FRONTEND_ORIGIN = "https://blue-moon-travel.vercel.app"


def _csv_env(name: str, default: str) -> list[str]:
    return [origin.strip().rstrip("/") for origin in os.getenv(name, default).split(",") if origin.strip()]


@dataclass(frozen=True)
class Settings:
    supabase_url: str = os.getenv("SUPABASE_URL", "").rstrip("/")
    supabase_anon_key: str = (
        os.getenv("SUPABASE_PUBLISHABLE_KEY")
        or os.getenv("SUPABASE_ANON_KEY", "")
    )
    supabase_secret_key: str = (
        os.getenv("SUPABASE_SECRET_KEY")
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    )
    payhero_basic_auth_token: str = os.getenv("PAYHERO_BASIC_AUTH_TOKEN", "").strip()
    payhero_channel_id: str = os.getenv("PAYHERO_CHANNEL_ID", "").strip()
    payhero_callback_url: str = os.getenv("PAYHERO_CALLBACK_URL", "").strip()
    payhero_return_url: str = os.getenv(
        "PAYHERO_RETURN_URL",
        "https://blue-moon-travel.vercel.app/payment",
    ).strip()
    allowed_origins: list[str] = field(init=False)

    def __post_init__(self):
        allowed_origins = _csv_env(
            "ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        )
        if PRODUCTION_FRONTEND_ORIGIN not in allowed_origins:
            allowed_origins.append(PRODUCTION_FRONTEND_ORIGIN)
        object.__setattr__(
            self,
            "allowed_origins",
            allowed_origins,
        )


settings = Settings()
