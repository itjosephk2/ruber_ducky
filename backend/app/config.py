from functools import lru_cache

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Put .env into the real environment too. Settings below reads .env on its own, but
# LiteLLM looks for provider keys (ANTHROPIC_API_KEY, ...) only in os.environ.
# Variables already set in the shell win over .env.
load_dotenv(".env")


class Settings(BaseSettings):
    """App settings, read from environment variables and backend/.env.

    Field names map to env vars case-insensitively (model -> MODEL).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        # .env also holds provider API keys, meant for LiteLLM (via os.environ); don't reject them.
        extra="ignore",
    )

    # LiteLLM "provider/model" string. Switching to a local model later is a change here only.
    model: str = "anthropic/claude-sonnet-5"
    # Small, cheap model that picks who replies when nothing is @mentioned (see routing.py).
    # Set ROUTER_MODEL= (empty) to switch it off and always use the fallback.
    router_model: str = "anthropic/claude-haiku-4-5"
    # Fake every model reply (no API key or cost). Handy for UI work and demos.
    mock_llm: bool = False
    database_url: str = "sqlite+aiosqlite:///./rubber_duck.db"
    # Browser origins allowed to call the API (the Next.js dev server).
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    # Cached so .env is read once, and tests can swap it via app.dependency_overrides.
    return Settings()
