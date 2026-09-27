"""Shapes of the API's requests and responses (what goes over the wire).

Kept apart from models.py (what's stored) so a database change can't silently change
the API. The frontend's lib/types.ts mirrors these.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from app.model_catalog import MODELS, Cost
from app.models import MessageStatus, Role, RoutedBy
from app.personas import PERSONAS


class PersonaOut(BaseModel):
    id: str
    name: str
    description: str
    # The model this persona uses unless the UI picks another: its persona file's
    # model, else DEFAULT_MODEL.
    default_model: str
    # system_prompt is deliberately left out: the UI doesn't need it.


class ModelOut(BaseModel):
    id: str
    name: str
    cost: Cost
    available: bool
    # Why it can't be used right now, e.g. "set GEMINI_API_KEY in backend/.env".
    unavailable_reason: str | None


class ConversationSummary(BaseModel):
    """One row in the sidebar."""

    # Lets these be built straight from SQLAlchemy objects (reads attributes, not dict keys).
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str | None
    created_at: datetime
    updated_at: datetime


class ConversationUpdate(BaseModel):
    """A rename. Whitespace is trimmed, so a blank title is rejected (422)."""

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: Role
    persona: str | None  # who wrote it; null for the user's messages
    model: str | None  # which model wrote it (a model id); null for the user's messages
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
    # Model per persona for this message's replies, e.g. {"study_buddy": "gemini-lite"}.
    # Personas left out use their default model (see PersonaOut.default_model).
    models: dict[str, str] = {}

    @field_validator("models")
    @classmethod
    def known_personas_and_models(cls, value: dict[str, str]) -> dict[str, str]:
        for persona_id, model_id in value.items():
            if persona_id not in PERSONAS:
                raise ValueError(f"unknown persona {persona_id!r}")
            if model_id not in MODELS:
                choices = ", ".join(MODELS)
                raise ValueError(f"unknown model {model_id!r}; expected one of: {choices}")
        return value


class ConversationDetail(ConversationSummary):
    """A conversation with its full history, oldest message first."""

    messages: list[MessageOut]
