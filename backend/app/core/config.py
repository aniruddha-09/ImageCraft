import os
from typing import Optional
from pydantic import BaseModel


class Settings(BaseModel):
    """Application settings loaded from environment variables with IMAGECRAFT_ prefix."""
    # Provider API Keys
    openai_api_key: str = ""
    stability_api_key: str = ""
    replicate_api_token: str = ""

    # App
    secret_key: str = "imagecraft-dev-secret-change-me"
    database_url: str = "sqlite+aiosqlite:///./imagecraft.db"
    upload_dir: str = "./uploads"
    generated_dir: str = "./generated"
    thumbnail_dir: str = "./thumbnails"
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    allowed_origins: str = "http://localhost:5173,http://localhost:3000"

    # Redis
    redis_url: Optional[str] = None

    # Rate Limiting
    rate_limit: str = "30/minute"

    # JWT
    access_token_expire_minutes: int = 1440  # 24 hours
    algorithm: str = "HS256"


def _load_settings() -> Settings:
    """Load settings from environment with IMAGECRAFT_ prefix."""
    prefix = "IMAGECRAFT_"
    overrides = {}
    for field_name in Settings.model_fields:
        env_key = f"{prefix}{field_name.upper()}"
        val = os.environ.get(env_key)
        if val is not None:
            field_info = Settings.model_fields[field_name]
            if field_info.annotation is int:
                val = int(val)
            overrides[field_name] = val
    return Settings(**overrides)


settings = _load_settings()
