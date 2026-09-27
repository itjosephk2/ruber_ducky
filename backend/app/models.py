import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, UTCDateTime


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(UTC)


class Role(StrEnum):
    # Matches LiteLLM's message format, so rows go straight into a model call.
    # No "system": the persona prompt is added at call time, never stored.
    USER = "user"
    ASSISTANT = "assistant"


class MessageStatus(StrEnum):
    COMPLETE = "complete"
    # The stream failed or the user pressed Stop; content holds what arrived.
    INCOMPLETE = "incomplete"


class RoutedBy(StrEnum):
    """Why a persona replied; stored so wrong picks can be spotted and the router tuned."""

    MENTION = "mention"  # the user wrote @prof / @buddy
    MODEL = "model"  # the router model chose
    FALLBACK = "fallback"  # no mention and no usable router answer: last speaker, or default


def _str_enum(enum_cls: type[StrEnum]) -> Enum:
    # Store the lowercase values ("user"), not the member names ("USER"), as plain
    # strings. Adding a new value later then needs no table rebuild.
    return Enum(
        enum_cls,
        native_enum=False,
        length=20,
        values_callable=lambda cls: [member.value for member in cls],
    )


# --- Subjects and modules (milestone 2, see docs/PLAN-2.md) ------------------------------
# A subject (e.g. "Computer Science") holds modules (e.g. "Systems Programming in C"), and
# each module has a syllabus. Deleting either deletes everything inside it: the database
# cascades, and the UI warns first with exact counts.


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(100))
    # Free text the tutors read: level, goals, deadlines, how you like to be taught.
    brief: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), default=utcnow, onupdate=utcnow
    )

    modules: Mapped[list["Module"]] = relationship(
        back_populates="subject",
        cascade="all, delete-orphan",
        passive_deletes=True,  # the database's ON DELETE CASCADE does the work
        order_by="Module.position",
    )


class Module(Base):
    __tablename__ = "modules"
    __table_args__ = (
        # Lets conversations point at (module, subject) as a pair, so a chat's module
        # always belongs to its subject (see Conversation).
        UniqueConstraint("id", "subject_id", name="uq_modules_id_subject_id"),
        Index("ix_modules_subject_id_position", "subject_id", "position"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    subject_id: Mapped[str] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    brief: Mapped[str] = mapped_column(Text, default="")
    # Order within the subject, as shown in the sidebar.
    position: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), default=utcnow, onupdate=utcnow
    )

    subject: Mapped[Subject] = relationship(back_populates="modules")
    syllabus: Mapped[list["SyllabusTopic"]] = relationship(
        back_populates="module",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="SyllabusTopic.position",
    )


class SyllabusTopic(Base):
    """One topic of a module's syllabus. Rows, not free text, so they can be reordered
    and, in milestone 3, carry progress."""

    __tablename__ = "syllabus_topics"
    __table_args__ = (Index("ix_syllabus_topics_module_id_position", "module_id", "position"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    module_id: Mapped[str] = mapped_column(ForeignKey("modules.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    # What you should be able to do after this topic, e.g. "trace a double pointer".
    outcomes: Mapped[str | None] = mapped_column(Text)

    module: Mapped[Module] = relationship(back_populates="syllabus")


# --- Conversations and messages -------------------------------------------------------


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        # A module chat names its module *and* that module's subject. As one foreign key
        # the database rejects a mismatched pair, and deleting the module deletes the chat.
        # (SQLite skips the check when module_id is null: a subject-level or loose chat.)
        ForeignKeyConstraint(
            ["module_id", "subject_id"],
            ["modules.id", "modules.subject_id"],
            ondelete="CASCADE",
            name="fk_conversations_module_subject",
        ),
        CheckConstraint(
            "module_id IS NULL OR subject_id IS NOT NULL", name="module_needs_subject"
        ),
        Index("ix_conversations_subject_id_module_id", "subject_id", "module_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    # Both null: a loose chat. Subject only: a subject-level chat. Both: a module chat.
    subject_id: Mapped[str | None] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE")
    )
    module_id: Mapped[str | None] = mapped_column(String(36))
    # Null until the first message arrives and a title is derived from it.
    title: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    # Bumped by the chat endpoint on every message, so the sidebar can sort by activity.
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), default=utcnow, onupdate=utcnow
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        # On delete, let the database's ON DELETE CASCADE remove the messages instead of
        # SQLAlchemy loading them first (a lazy load, which async sessions can't do).
        passive_deletes=True,
        order_by="Message.created_at",
    )


class Message(Base):
    __tablename__ = "messages"
    # Loading one conversation's history in order is the most common query.
    __table_args__ = (
        Index("ix_messages_conversation_id_created_at", "conversation_id", "created_at"),
        # Assistant messages always name their persona; user messages never do.
        CheckConstraint("(role = 'user') = (persona IS NULL)", name="persona_matches_role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE")
    )
    role: Mapped[Role] = mapped_column(_str_enum(Role))
    # Which persona wrote this reply: an id like "professor", pointing at
    # app/personas/<id>.md, not at a table. Null for the user's messages.
    persona: Mapped[str | None] = mapped_column(String(50))
    # Which model wrote this reply: a model_catalog.toml id like "local". Null for the
    # user's messages, and for replies from before models could be chosen.
    model: Mapped[str | None] = mapped_column(String(50))
    content: Mapped[str] = mapped_column(Text)
    status: Mapped[MessageStatus] = mapped_column(
        _str_enum(MessageStatus), default=MessageStatus.COMPLETE
    )
    # Null for the user's messages.
    routed_by: Mapped[RoutedBy | None] = mapped_column(_str_enum(RoutedBy))
    # A short human-readable explanation, e.g. "mentioned @prof" or the router's reason.
    route_reason: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
