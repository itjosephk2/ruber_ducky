"""Decide which persona(s) reply to a user message.

Order of precedence:
1. Mentions: "@prof", "@buddy", ... Exact, instant and free, so they always win.
2. The router model: a small, cheap model reads the recent chat and picks.
3. Fallback: whoever replied last, or the default persona in a new conversation. Used when
   the router is switched off, mocked, fails, or answers with something unusable.
"""

import json
import logging
import re
from dataclasses import dataclass

from app.config import get_settings
from app.llm import ChatMessage, complete
from app.model_catalog import get_model
from app.models import Message, Role, RoutedBy
from app.personas import MENTIONS, PERSONAS

logger = logging.getLogger(__name__)

DEFAULT_PERSONA = "professor"

# "@" not preceded by a word character, so emails like me@prof.com don't count.
_MENTION_RE = re.compile(r"(?<!\w)@(\w+)")

# How much recent chat the router sees. Enough to spot a follow-up; small enough to be cheap.
_CONTEXT_MESSAGES = 6
_CONTEXT_CHARS = 300


@dataclass(frozen=True)
class Route:
    personas: list[str]  # reply order; usually one, two when both should answer
    routed_by: RoutedBy
    reason: str


def parse_mentions(content: str) -> list[str]:
    """Persona ids mentioned in `content`, in order of first mention, without repeats.

    Unknown names (e.g. "@someone") are ignored.
    """
    found: list[str] = []
    for name in _MENTION_RE.findall(content):
        persona_id = MENTIONS.get(name.lower())
        if persona_id and persona_id not in found:
            found.append(persona_id)
    return found


async def choose_route(history: list[Message], study_context: str | None = None) -> Route:
    """Pick who replies to the last message in `history` (the user's new message).

    `study_context` says where the chat lives (app.study.context.render_for_router), so
    e.g. "quiz me" in an exam-prep module routes sensibly. None for a loose chat.
    """
    new_message = history[-1]
    last_persona = next((m.persona for m in reversed(history) if m.persona), None)

    mentioned = parse_mentions(new_message.content)
    if mentioned:
        return Route(mentioned, RoutedBy.MENTION, "mentioned " + ", ".join(mentioned))

    settings = get_settings()
    if settings.router_model and not settings.mock_llm:
        try:
            raw = await complete(
                _router_prompt(history, last_persona, study_context),
                get_model(settings.router_model),
                max_tokens=100,
                # Generous for local models, which may need a few seconds to load.
                timeout=20,
                json_mode=True,
            )
            personas, reason = parse_router_output(raw)
            return Route(personas, RoutedBy.MODEL, reason)
        except Exception as exc:
            # Routing must never block a reply: log it, then fall back below.
            logger.warning("router failed, falling back: %s: %s", type(exc).__name__, exc)
            fallback_note = f" (router failed: {type(exc).__name__})"
    else:
        fallback_note = " (router off)"

    if last_persona:
        return Route([last_persona], RoutedBy.FALLBACK, "last to reply" + fallback_note)
    return Route([DEFAULT_PERSONA], RoutedBy.FALLBACK, "default persona" + fallback_note)


def parse_router_output(raw: str) -> tuple[list[str], str]:
    """Check the router's answer strictly. Anything off raises ValueError (so we fall back).

    Expected: {"personas": ["professor"], "reason": "..."}, possibly with text around it.
    """
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match is None:
        raise ValueError(f"no JSON object in router output: {raw[:100]!r}")
    data = json.loads(match.group())

    personas = data.get("personas")
    if not isinstance(personas, list) or not 1 <= len(personas) <= len(PERSONAS):
        raise ValueError(f"bad personas: {personas!r}")
    unique: list[str] = []
    for persona_id in personas:
        if persona_id not in PERSONAS:
            raise ValueError(f"unknown persona: {persona_id!r}")
        if persona_id not in unique:
            unique.append(persona_id)

    reason = str(data.get("reason") or "no reason given").strip()
    return unique, reason[:200]


def _router_prompt(
    history: list[Message], last_persona: str | None, study_context: str | None = None
) -> list[ChatMessage]:
    persona_lines = "\n".join(
        f'- "{p.id}" ({p.name}): {p.description} Pick for: {p.route_when}.'
        for p in PERSONAS.values()
    )
    system = f"""You route messages in a study chat to the persona(s) who should reply.

Personas:
{persona_lines}

Rules:
- Usually pick exactly one persona.
- Pick both only when the message clearly asks for two different things that suit each,
  for example "explain X and then quiz me". List them in the order they should reply.
- If the message is a short follow-up to the last reply (thanks, "go on", an answer to a
  question they were asked), keep the persona who spoke last.

Answer with JSON only, no other text:
{{"personas": ["<persona id>"], "reason": "<under 12 words>"}}"""

    context = []
    earlier = history[:-1]  # everything before the new message
    for message in earlier[-_CONTEXT_MESSAGES:]:
        persona = PERSONAS.get(message.persona or "")
        speaker = "User" if message.role == Role.USER else (persona.name if persona else "?")
        context.append(f"{speaker}: {message.content[:_CONTEXT_CHARS]}")

    last = PERSONAS[last_persona].name if last_persona in PERSONAS else "nobody yet"
    user = (
        (f"Where this chat is:\n{study_context}\n\n" if study_context else "")
        + "Recent chat:\n"
        + ("\n".join(context) or "(this is the first message)")
        + f"\n\nLast to reply: {last}"
        + f"\n\nNew message from the user:\n{history[-1].content[:1000]}"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
