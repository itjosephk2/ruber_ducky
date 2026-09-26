"""Shapes of the API's requests and responses (what goes over the wire).

Kept apart from models.py (what's stored) so a database change can't silently change
the API. The frontend's lib/types.ts mirrors these.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.models import MessageStatus, Role, RoutedBy


class PersonaOut(BaseModel):
    id: str
    name: str
    description: str
    # system_prompt is deliberately left out: the UI doesn't need it.


class ConversationSummary(BaseModel):
    """One row in the sidebar."""

    # Lets these be built straight from SQLAlchemy objects (reads attributes, not dict keys).
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str | None
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: Role
    persona: str | None  # who wrote it; null for the user's messages
    content: str
    status: MessageStatus
    routed_by: RoutedBy | None
    route_reason: str | None
    created_at: datetime


class MessageCreate(BaseModel):
    # "@prof" / "@buddy" in the text choose who replies; see app/routing.py.
    # Whitespace is trimmed first, so a message of only spaces is rejected (422).
    content: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)
    ]


class ConversationDetail(ConversationSummary):
    """A conversation with its full history, oldest message first."""

    messages: list[MessageOut]
