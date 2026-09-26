"""Shapes of the API's requests and responses (what goes over the wire).

Kept apart from models.py (what's stored) so a database change can't silently change
the API. The frontend's lib/types.ts mirrors these.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from app.models import MessageStatus, Role
from app.personas import PERSONAS


class PersonaOut(BaseModel):
    id: str
    name: str
    description: str
    # system_prompt is deliberately left out: the UI doesn't need it.


class ConversationCreate(BaseModel):
    persona: str

    @field_validator("persona")
    @classmethod
    def persona_must_exist(cls, value: str) -> str:
        # Validated here, so an unknown persona gets FastAPI's standard 422 error.
        if value not in PERSONAS:
            raise ValueError(f"unknown persona; expected one of: {', '.join(sorted(PERSONAS))}")
        return value


class ConversationSummary(BaseModel):
    """One row in the sidebar."""

    # Lets these be built straight from SQLAlchemy objects (reads attributes, not dict keys).
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str | None
    persona: str
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: Role
    content: str
    status: MessageStatus
    created_at: datetime


class ConversationDetail(ConversationSummary):
    """A conversation with its full history, oldest message first."""

    messages: list[MessageOut]
