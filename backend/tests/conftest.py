"""Shared test setup.

Tests never call a real model: `fake_llm` stands in for it. They use a throwaway SQLite
file built by the real Alembic migrations, and run offline in a few seconds.
"""

import os
import tempfile
from pathlib import Path

# --- Environment, set before anything imports the app ---------------------------------
# The app reads settings and creates its database engine at import time, so these must
# come first. Environment variables beat backend/.env, so your real settings are ignored.
_TEST_DIR = Path(tempfile.mkdtemp(prefix="rubber-duck-tests-"))
TEST_DATABASE_URL = f"sqlite+aiosqlite:///{_TEST_DIR / 'test.db'}"
os.environ.update(
    DATABASE_URL=TEST_DATABASE_URL,
    DEFAULT_MODEL="local",
    ROUTER_MODEL="local",
    MOCK_LLM="false",
    # Blank keys count as unset (see config.py), so an accidental real call fails fast
    # instead of spending money, even if backend/.env holds real keys.
    ANTHROPIC_API_KEY="",
    OPENAI_API_KEY="",
    GEMINI_API_KEY="",
)

import json  # noqa: E402
from collections.abc import AsyncIterator, Callable  # noqa: E402
from dataclasses import dataclass, field  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import delete  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.model_catalog import ModelSpec  # noqa: E402
from app.models import Conversation, Subject  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parent.parent


def alembic_config(database_url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


@pytest.fixture(scope="session", autouse=True)
def _migrated_database() -> None:
    # Build the schema with the real migrations, so they're exercised on every run.
    command.upgrade(alembic_config(TEST_DATABASE_URL), "head")


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    # Async tests run on asyncio, via anyio's built-in pytest plugin. Session scope keeps
    # one event loop for the whole run: the database engine's pooled connections belong
    # to the loop that opened them.
    return "asyncio"


@pytest.fixture
async def client(anyio_backend: str) -> AsyncIterator[httpx.AsyncClient]:
    """An HTTP client that calls the app directly (no server, no network).

    Afterwards the tables are emptied (modules, syllabuses and messages go too, via
    ON DELETE CASCADE), so every test that uses the database starts from nothing.
    """
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    async with SessionLocal() as session:
        await session.execute(delete(Conversation))
        await session.execute(delete(Subject))
        await session.commit()


# --- A fake model ----------------------------------------------------------------------


@dataclass
class FakeLLM:
    """Stands in for app.llm.stream_chat and app.llm.complete.

    Replies are "<persona id> reply" in a few chunks unless a test sets `reply` (a string,
    or a function of the persona id). `fail_after` raises after that many chunks.
    `router_output` is what the router model "answers"; None makes the router fail.
    `title_output` is the same for naming a chat; None makes titling fail.
    """

    reply: str | Callable[[str], str] | None = None
    fail_after: int | None = None
    router_output: str | None = None
    title_output: str | None = None
    calls: list[tuple[list[dict], ModelSpec]] = field(default_factory=list)
    router_calls: int = 0
    router_prompts: list[list[dict]] = field(default_factory=list)
    title_calls: list[list[dict]] = field(default_factory=list)

    async def stream_chat(self, messages, model: ModelSpec, **_kwargs) -> AsyncIterator[str]:
        self.calls.append((messages, model))
        persona_id = _persona_of(messages)
        text = self.reply(persona_id) if callable(self.reply) else self.reply
        text = text if text is not None else f"{persona_id} reply"
        chunks = [text[i:i + 4] for i in range(0, len(text), 4)]
        for i, chunk in enumerate(chunks):
            if self.fail_after is not None and i == self.fail_after:
                raise RuntimeError("provider exploded")
            yield chunk

    async def complete(self, messages, model: ModelSpec, **_kwargs) -> str:
        self.router_calls += 1
        self.router_prompts.append(messages)
        if self.router_output is None:
            raise TimeoutError("router timed out")
        return self.router_output

    async def complete_title(self, messages, model: ModelSpec, **_kwargs) -> str:
        self.title_calls.append(messages)
        if self.title_output is None:
            raise TimeoutError("titling timed out")
        return self.title_output


def _persona_of(messages: list[dict]) -> str:
    # Each persona's system prompt starts "You are the <Name>".
    system = messages[0]["content"]
    return "professor" if system.startswith("You are the Professor") else "study_buddy"


@pytest.fixture
def fake_llm(monkeypatch: pytest.MonkeyPatch) -> FakeLLM:
    fake = FakeLLM()
    # Patch the names where they're used (each module imported its own reference).
    monkeypatch.setattr("app.routers.conversations.stream_chat", fake.stream_chat)
    monkeypatch.setattr("app.routing.complete", fake.complete)
    monkeypatch.setattr("app.titles.complete", fake.complete_title)

    # Every model counts as available, so tests don't depend on keys or Ollama.
    async def always_available(_spec: ModelSpec) -> None:
        return None

    monkeypatch.setattr("app.routers.conversations.unavailable_reason", always_available)
    return fake


# --- Reading the SSE stream ------------------------------------------------------------


def parse_sse(body: str) -> list[tuple[str, dict]]:
    """Turn an SSE response body into [(event, data), ...]."""
    events = []
    for block in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events


async def send(
    client: httpx.AsyncClient, conversation_id: str, content: str, **extra
) -> list[tuple[str, dict]]:
    response = await client.post(
        f"/conversations/{conversation_id}/messages", json={"content": content, **extra}
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    return parse_sse(response.text)


def events_named(events: list[tuple[str, dict]], name: str) -> list[dict]:
    return [data for event, data in events if event == name]
