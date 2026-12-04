"""Configuration loaded from environment variables (never hardcoded)."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings for Robiul AI Studio Control Plane."""

    app_name: str = "Robiul AI Studio Control Plane"
    database_url: str = ""
    upstash_redis_rest_url: str = ""
    upstash_redis_rest_token: str = ""
    worker_shared_token: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # Phase 3: Free-First LLM Providers (start with 2-3, expand later)
    gemini_api_key: str = ""
    gemini_model: str = "gemini/gemini-3.6-flash"
    groq_api_key: str = ""
    openrouter_api_key: str = ""

    # Optional Local/Custom OpenAI-Compatible Free LLM Proxy (e.g. http://127.0.0.1:31415/v1)
    openai_compat_base_url: str = ""
    openai_compat_api_key: str = ""
    openai_compat_model: str = "auto"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
