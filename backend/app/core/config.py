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
