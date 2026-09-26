from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_session
from app.models import Conversation
from app.schemas import ConversationCreate, ConversationDetail, ConversationSummary

router = APIRouter(prefix="/conversations", tags=["conversations"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=list[ConversationSummary])
async def list_conversations(session: SessionDep) -> list[Conversation]:
    """The sidebar: most recently active first."""
    result = await session.execute(select(Conversation).order_by(Conversation.updated_at.desc()))
    return list(result.scalars())


@router.post("", response_model=ConversationSummary, status_code=status.HTTP_201_CREATED)
async def create_conversation(body: ConversationCreate, session: SessionDep) -> Conversation:
    conversation = Conversation(persona=body.persona)
    session.add(conversation)
    await session.commit()
    return conversation


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: str, session: SessionDep) -> Conversation:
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


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: str, session: SessionDep) -> Response:
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "conversation not found")
    # The database's ON DELETE CASCADE removes the messages (see passive_deletes in models.py).
    await session.delete(conversation)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
