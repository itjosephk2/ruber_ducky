import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.model_catalog import MODELS

# Put .env into the real environment too. Settings below reads .env on its own, but
# LiteLLM looks for provider keys (ANTHROPIC_API_KEY, ...) only in os.environ.
# Variables already set in the shell win over .env.
load_dotenv(".env")
# A blank "OPENAI_API_KEY=" line (as in .env.example) would still count as a key being set,
# so its model would show as available and then fail. Treat blank keys as absent.
for _name in [n for n, v in os.environ.items() if n.endswith("_API_KEY") and not v.strip()]:
    del os.environ[_name]


class Settings(BaseSettings):
    """App settings, read from environment variables and backend/.env.

    Field names map to env vars case-insensitively (default_model -> DEFAULT_MODEL).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        # .env also holds provider API keys, meant for LiteLLM (via os.environ); don't reject them.
        extra="ignore",
    )

    # Model ids from app/model_catalog.toml.
    # Used for a persona when neither the UI nor its persona file picks a model.
    default_model: str = "local"
    # Picks who replies when nothing is @mentioned (see routing.py). A small model is
    # enough. Set ROUTER_MODEL= (empty) to switch it off and always use the fallback.
    router_model: str = "local"
    # Fake every model reply (no API key or cost). Handy for UI work and demos.
    mock_llm: bool = False
    database_url: str = "sqlite+aiosqlite:///./rubber_duck.db"
    # Browser origins allowed to call the API (the Next.js dev server).
    cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("default_model", "router_model")
    @classmethod
    def model_must_exist(cls, value: str) -> str:
        # Fail at startup on a typo, not on the first chat message.
        if value and value not in MODELS:
            raise ValueError(f"unknown model {value!r}; expected one of: {', '.join(MODELS)}")
        return value


@lru_cache
def get_settings() -> Settings:
    # Cached so .env is read once, and tests can swap it via app.dependency_overrides.
    return Settings()
