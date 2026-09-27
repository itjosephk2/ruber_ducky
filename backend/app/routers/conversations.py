import json
import logging
import re
from collections.abc import AsyncIterator
from contextlib import aclosing
from typing import Annotated, Any

import anyio
from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.db import SessionLocal, get_session
from app.llm import stream_chat
from app.model_catalog import get_model, unavailable_reason
from app.models import Conversation, Message, MessageStatus, Role, utcnow
from app.personas import PERSONAS
from app.prompting import build_messages
from app.routing import Route, choose_route
from app.schemas import (
    ConversationCreate,
    ConversationDetail,
    ConversationSummary,
    ConversationUpdate,
    MessageCreate,
    MessageOut,
)
from app.study.context import load_study_context, render_for_router, render_for_tutors
from app.study.placement import resolve_place
from app.titles import generate_title

router = APIRouter(prefix="/conversations", tags=["conversations"])
logger = logging.getLogger(__name__)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=list[ConversationSummary])
async def list_conversations(session: SessionDep) -> list[Conversation]:
    """The sidebar: most recently active first."""
    result = await session.execute(select(Conversation).order_by(Conversation.updated_at.desc()))
    return list(result.scalars())


@router.post("", response_model=ConversationSummary, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    session: SessionDep, body: ConversationCreate | None = None
) -> Conversation:
    """An empty conversation: loose, or in a subject or module. Both personas take part;
    @mentions pick who replies."""
    body = body or ConversationCreate()
    subject_id, module_id = await resolve_place(session, body.subject_id, body.module_id)
    conversation = Conversation(subject_id=subject_id, module_id=module_id)
    session.add(conversation)
    await session.commit()
    return conversation


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: str, session: SessionDep) -> Conversation:
    return await _get_with_messages(session, conversation_id)


@router.patch("/{conversation_id}", response_model=ConversationSummary)
async def update_conversation(
    conversation_id: str, body: ConversationUpdate, session: SessionDep
) -> Conversation:
    """Rename and/or move. Neither counts as activity, so the chat keeps its place in
    the sidebar's recent list."""
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "conversation not found")
    values: dict[str, str | None] = {}
    if body.title is not None:
        values["title"] = body.title
    if body.moves:
        values["subject_id"], values["module_id"] = await resolve_place(
            session, body.subject_id, body.module_id
        )
    if values:
        await _update_quietly(session, conversation_id, values)
    await session.commit()
    await session.refresh(conversation)
    return conversation


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: str, session: SessionDep) -> Response:
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "conversation not found")
    # The database's ON DELETE CASCADE removes the messages (see passive_deletes in models.py).
    await session.delete(conversation)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{conversation_id}/messages",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}, "description": "SSE stream"}},
)
async def send_message(
    conversation_id: str, body: MessageCreate, session: SessionDep
) -> StreamingResponse:
    """Save the user's message, then stream the reply (or replies) as Server-Sent Events.

    Events, in order:
    - `user_message`: the saved user message
    - `route`: who will reply, and why
    - per reply: `reply_start` {persona, model}, many `token` {text}, then `reply_end` {message}
    - `error` {detail} if a persona's model is unavailable, or the model call fails (any
      partial reply is saved as incomplete)
    - `title` {title} after the first exchange, when the router model has named the chat
    - `done` when everything is finished
    """
    conversation = await _get_with_messages(session, conversation_id)

    user_message = Message(role=Role.USER, content=body.content)
    conversation.messages.append(user_message)
    # The first message names the chat at once; a better title may follow (see titles.py).
    placeholder_title = None
    if conversation.title is None:
        placeholder_title = conversation.title = _make_title(body.content)
    conversation.updated_at = utcnow()
    await session.commit()

    return StreamingResponse(
        _reply_stream(conversation.id, user_message, body.models, placeholder_title),
        media_type="text/event-stream",
        # Stop caches and proxies from holding the stream back.
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _reply_stream(
    conversation_id: str,
    user_message: Message,
    chosen_models: dict[str, str],
    placeholder_title: str | None,  # set when this is the chat's first message
) -> AsyncIterator[str]:
    # Sent first, so the UI can show the saved message while the router is still thinking.
    yield _sse("user_message", MessageOut.model_validate(user_message).model_dump(mode="json"))

    # This runs after the endpoint has returned, when its request-scoped session may already
    # be closed, so the stream opens a session of its own.
    async with SessionLocal() as session:
        history = await _load_history(session, conversation_id)
        # Read once per message, so an edited brief or syllabus applies from the next one.
        study = await load_study_context(session, conversation_id)
        route = await choose_route(history, render_for_router(study))
        first_reply: str | None = None
        yield _sse(
            "route",
            {"personas": route.personas, "routed_by": route.routed_by, "reason": route.reason},
        )

        for i, persona_id in enumerate(route.personas):
            persona = PERSONAS[persona_id]
            # The UI's pick for this persona, else its persona file's model, else the default.
            model = get_model(
                chosen_models.get(persona_id) or persona.model or get_settings().default_model
            )
            if not get_settings().mock_llm and (reason := await unavailable_reason(model)):
                yield _sse("error", {"detail": f"{persona.name} can't use {model.name}: {reason}"})
                return
            if i > 0:
                # Reload: with two personas, the second must see the first one's reply.
                history = await _load_history(session, conversation_id)
            yield _sse("reply_start", {"persona": persona_id, "model": model.id})

            parts: list[str] = []
            error: Exception | None = None
            try:
                # aclosing: if we stop early, the model stream is closed at once, which ends
                # the provider request (and its token cost) instead of leaving it running.
                messages = build_messages(persona, history, render_for_tutors(study))
                async with aclosing(stream_chat(messages, model)) as tokens:
                    async for text in tokens:
                        parts.append(text)
                        yield _sse("token", {"text": text})
            except Exception as exc:  # provider errors: bad key, rate limit, network...
                logger.exception("reply from %s failed", persona_id)
                error = exc
            except BaseException:
                # The client went away (Stop button, closed tab): we're being cancelled or
                # closed. Save what arrived, shielded so the cancellation can't interrupt
                # the save itself, then let the cancellation carry on.
                with anyio.CancelScope(shield=True):
                    await _save_reply(
                        session, conversation_id, persona_id, model.id, route, parts, False
                    )
                raise

            reply = await _save_reply(
                session, conversation_id, persona_id, model.id, route, parts, error is None
            )
            if first_reply is None:
                first_reply = reply.content
            yield _sse(
                "reply_end", {"message": MessageOut.model_validate(reply).model_dump(mode="json")}
            )
            if error is not None:
                yield _sse("error", {"detail": _describe_error(error)})
                return  # don't start the next persona after a failure

        # After the replies, so naming the chat never delays them.
        if placeholder_title is not None and first_reply:
            title = await generate_title(user_message.content, first_reply)
            # Only replace our own placeholder: a name the user gave meanwhile wins.
            changed = title and await _update_quietly(
                session, conversation_id, {"title": title}, only_if_title=placeholder_title
            )
            if changed:
                await session.commit()
                yield _sse("title", {"title": title})

    yield _sse("done", {})


async def _get_with_messages(session: AsyncSession, conversation_id: str) -> Conversation:
    # Async SQLAlchemy can't lazy-load: touching conversation.messages later would need a
    # hidden query and fail. selectinload fetches the messages up front, in one extra query.
    result = await session.execute(
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .options(selectinload(Conversation.messages))
    )
    conversation = result.scalar_one_or_none()
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "conversation not found")
    return conversation


async def _update_quietly(
    session: AsyncSession,
    conversation_id: str,
    values: dict[str, str | None],
    only_if_title: str | None = None,
) -> bool:
    """Update columns, leaving updated_at alone so the chat keeps its place in the sidebar.

    With `only_if_title`, only while the title is still that. Returns whether a row changed.
    """
    statement = (
        update(Conversation)
        .where(Conversation.id == conversation_id)
        # Setting updated_at to itself stops its onupdate from bumping it.
        .values(**values, updated_at=Conversation.updated_at)
        .execution_options(synchronize_session="fetch")
    )
    if only_if_title is not None:
        statement = statement.where(Conversation.title == only_if_title)
    result = await session.execute(statement)
    return result.rowcount > 0


async def _load_history(session: AsyncSession, conversation_id: str) -> list[Message]:
    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    return list(result.scalars())


async def _save_reply(
    session: AsyncSession,
    conversation_id: str,
    persona_id: str,
    model_id: str,
    route: Route,
    parts: list[str],
    complete: bool,
) -> Message:
    reply = Message(
        conversation_id=conversation_id,
        role=Role.ASSISTANT,
        persona=persona_id,
        model=model_id,
        content="".join(parts),
        status=MessageStatus.COMPLETE if complete else MessageStatus.INCOMPLETE,
        routed_by=route.routed_by,
        route_reason=route.reason,
    )
    session.add(reply)
    conversation = await session.get(Conversation, conversation_id)
    if conversation is not None:
        conversation.updated_at = utcnow()
    await session.commit()
    return reply


def _sse(event: str, data: dict[str, Any]) -> str:
    # One Server-Sent Event: a named event plus a JSON payload, ended by a blank line.
    # json.dumps never emits raw newlines, so the payload always fits on one data: line.
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _describe_error(error: Exception) -> str:
    # Short and safe to show in the UI; the full exception is in the server log.
    message = str(error).strip() or "no details"
    return f"{type(error).__name__}: {message[:300]}"


def _make_title(content: str) -> str:
    """A sidebar title from the first message: mentions removed, about 60 characters."""
    text = re.sub(r"(?<!\w)@\w+", "", content)
    text = " ".join(text.split()) or "New conversation"
    if len(text) <= 60:
        return text
    return text[:60].rsplit(" ", 1)[0] + "…"
