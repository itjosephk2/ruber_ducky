"""Decide which persona(s) reply to a user message.

Order of precedence:
1. Mentions: "@prof", "@buddy", ... Exact, instant and free, so they always win.
2. (Step 5b) the router model, when nothing is mentioned.
3. Fallback: whoever replied last, or the default persona in a new conversation.
"""

import re
from dataclasses import dataclass

from app.models import RoutedBy
from app.personas import MENTIONS

DEFAULT_PERSONA = "professor"

# "@" not preceded by a word character, so emails like me@prof.com don't count.
_MENTION_RE = re.compile(r"(?<!\w)@(\w+)")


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


def choose_route(content: str, last_persona: str | None) -> Route:
    mentioned = parse_mentions(content)
    if mentioned:
        return Route(mentioned, RoutedBy.MENTION, "mentioned " + ", ".join(mentioned))
    if last_persona:
        return Route([last_persona], RoutedBy.FALLBACK, "last to reply")
    return Route([DEFAULT_PERSONA], RoutedBy.FALLBACK, "default for a new conversation")
