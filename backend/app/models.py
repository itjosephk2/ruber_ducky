import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import Enum, ForeignKey, Index, String, Text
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


def _str_enum(enum_cls: type[StrEnum]) -> Enum:
    # Store the lowercase values ("user"), not the member names ("USER"), as plain
    # strings. Adding a new value later then needs no table rebuild.
    return Enum(
        enum_cls,
        native_enum=False,
        length=20,
        values_callable=lambda cls: [member.value for member in cls],
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    # Null until the first message arrives and a title is derived from it.
    title: Mapped[str | None] = mapped_column(String(200))
    # A persona id like "professor", pointing at app/personas/<id>.md, not at a table.
    persona: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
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
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE")
    )
    role: Mapped[Role] = mapped_column(_str_enum(Role))
    content: Mapped[str] = mapped_column(Text)
    status: Mapped[MessageStatus] = mapped_column(
        _str_enum(MessageStatus), default=MessageStatus.COMPLETE
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
