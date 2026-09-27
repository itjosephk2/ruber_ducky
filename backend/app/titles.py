"""Name a conversation after its first exchange, like most chat apps do.

The first message gives an instant placeholder title (see _make_title in the router).
Once the first reply is in, the router model (small and cheap) writes a short title.
Titling must never get in the way of chatting, so any failure just keeps the placeholder.
"""

import json
import logging
import re

from app.config import get_settings
from app.llm import ChatMessage, complete
from app.model_catalog import get_model

logger = logging.getLogger(__name__)

MAX_TITLE_CHARS = 60
_CONTEXT_CHARS = 1000


async def generate_title(user_message: str, reply: str) -> str | None:
    """A short title for a chat that starts with this exchange, or None if there's none."""
    settings = get_settings()
    if not settings.router_model or settings.mock_llm:
        return None
    try:
        raw = await complete(
            _title_prompt(user_message, reply),
            get_model(settings.router_model),
            max_tokens=100,
            timeout=20,  # generous for local models, as for routing
            json_mode=True,
        )
        return parse_title_output(raw)
    except Exception as exc:
        logger.warning("titling failed, keeping the placeholder: %s: %s", type(exc).__name__, exc)
        return None


def parse_title_output(raw: str) -> str:
    """Clean up the model's {"title": "..."}. Anything unusable raises ValueError."""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match is None:
        raise ValueError(f"no JSON object in title output: {raw[:100]!r}")
    title = json.loads(match.group()).get("title")
    if not isinstance(title, str):
        raise ValueError(f"bad title: {title!r}")

    title = " ".join(title.split()).strip("\"'`*# ").rstrip(".!?:;,")
    if not title:
        raise ValueError("empty title")
    if len(title) > MAX_TITLE_CHARS:
        title = title[:MAX_TITLE_CHARS].rsplit(" ", 1)[0] + "…"
    return title


def _title_prompt(user_message: str, reply: str) -> list[ChatMessage]:
    system = """You name conversations in a study app, for a sidebar list.

Write a title of 3 to 6 words saying what the conversation is about: the topic, not
the people. No quotes, no ending punctuation, no emoji. Use sentence case.
Examples: "Pointers and double pointers in C", "Photosynthesis light reactions".

Answer with JSON only, no other text:
{"title": "<the title>"}"""
    user = (
        f"The user wrote:\n{user_message[:_CONTEXT_CHARS]}\n\n"
        f"The tutor replied:\n{reply[:_CONTEXT_CHARS]}"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
