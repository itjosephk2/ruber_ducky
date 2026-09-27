"""Shapes of the API's requests and responses (what goes over the wire).

Kept apart from models.py (what's stored) so a database change can't silently change
the API. The frontend's lib/types.ts mirrors these.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.model_catalog import MODELS, Cost
from app.models import MessageStatus, Role, RoutedBy
from app.personas import PERSONAS

# Trimmed first, so a name of only spaces is rejected (422).
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Brief = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]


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
    # Where the chat lives: both null for a loose chat, subject only for a subject-level
    # chat, both for a module chat.
    subject_id: str | None
    module_id: str | None
    created_at: datetime
    updated_at: datetime


class ConversationCreate(BaseModel):
    """Where to start a chat. Nothing: a loose chat. A module alone is enough; its
    subject is filled in."""

    subject_id: str | None = None
    module_id: str | None = None


class ConversationUpdate(BaseModel):
    """Rename and/or move a chat. Only the fields sent are changed.

    To move, send subject_id and/or module_id; one left out counts as null.
    {"module_id": m} moves into module m (its subject is filled in), {"subject_id": s}
    to subject s's general chats, and {"subject_id": null} makes it a loose chat.
    Whitespace in a title is trimmed, so a blank one is a 422.
    """

    title: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
        | None
    ) = None
    subject_id: str | None = None
    module_id: str | None = None

    @property
    def moves(self) -> bool:
        return bool({"subject_id", "module_id"} & self.model_fields_set)


# --- Subjects and modules ------------------------------------------------------------


class Contains(BaseModel):
    """Everything nested inside a subject or module: what deleting it would delete."""

    modules: int
    chats: int


class ModuleSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    subject_id: str
    name: str
    position: int


class SubjectSummary(BaseModel):
    """One subject in the sidebar tree, with its modules in order."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    modules: list[ModuleSummary]


class SubjectCreate(BaseModel):
    name: Name
    brief: Brief = ""


class SubjectUpdate(BaseModel):
    """Only the fields sent are changed."""

    name: Name | None = None
    brief: Brief | None = None


class SubjectDetail(BaseModel):
    """A subject's page: its brief, modules, general chats, and what's inside it."""

    id: str
    name: str
    brief: str
    modules: list[ModuleSummary]
    conversations: list[ConversationSummary]  # subject-level chats only, newest first
    contains: Contains
    created_at: datetime
    updated_at: datetime


class ModuleCreate(BaseModel):
    subject_id: str
    name: Name
    brief: Brief = ""


class ModuleUpdate(BaseModel):
    """Only the fields sent are changed. `position` moves the module within its
    subject (0 = first); the others shift to make room."""

    name: Name | None = None
    brief: Brief | None = None
    position: int | None = Field(default=None, ge=0)


class SyllabusTopicIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    outcomes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = (
        None
    )

    @field_validator("outcomes")
    @classmethod
    def blank_is_none(cls, value: str | None) -> str | None:
        return value or None


class SyllabusTopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    position: int
    title: str
    outcomes: str | None


class ModuleDetail(BaseModel):
    """A module's page: its brief, syllabus, chats, and what's inside it."""

    id: str
    subject_id: str
    subject_name: str  # for the breadcrumb
    name: str
    brief: str
    position: int
    syllabus: list[SyllabusTopicOut]
    conversations: list[ConversationSummary]  # newest first
    contains: Contains
    created_at: datetime
    updated_at: datetime


# Plenty for a real module; a bound keeps one request from writing thousands of rows.
MAX_SYLLABUS_TOPICS = 100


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
