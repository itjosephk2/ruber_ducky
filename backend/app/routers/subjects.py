from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_session
from app.models import Conversation, Module, Subject
from app.schemas import (
    Contains,
    ConversationSummary,
    ModuleSummary,
    SubjectCreate,
    SubjectDetail,
    SubjectSummary,
    SubjectUpdate,
)

router = APIRouter(prefix="/subjects", tags=["subjects"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=list[SubjectSummary])
async def list_subjects(session: SessionDep) -> list[Subject]:
    """The sidebar tree: subjects by name, each with its modules in order."""
    result = await session.execute(
        select(Subject).options(selectinload(Subject.modules)).order_by(func.lower(Subject.name))
    )
    return list(result.scalars())


@router.post("", response_model=SubjectDetail, status_code=status.HTTP_201_CREATED)
async def create_subject(body: SubjectCreate, session: SessionDep) -> SubjectDetail:
    subject = Subject(name=body.name, brief=body.brief)
    session.add(subject)
    await session.commit()
    return await _detail(session, subject.id)


@router.get("/{subject_id}", response_model=SubjectDetail)
async def get_subject(subject_id: str, session: SessionDep) -> SubjectDetail:
    return await _detail(session, subject_id)


@router.patch("/{subject_id}", response_model=SubjectDetail)
async def update_subject(
    subject_id: str, body: SubjectUpdate, session: SessionDep
) -> SubjectDetail:
    subject = await _get(session, subject_id)
    if body.name is not None:
        subject.name = body.name
    if body.brief is not None:
        subject.brief = body.brief
    await session.commit()
    return await _detail(session, subject_id)


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subject(subject_id: str, session: SessionDep) -> Response:
    """Deletes the subject and everything inside it: modules, syllabuses, chats. The UI
    shows `contains` from GET first, so this deletes exactly what the warning listed."""
    await session.delete(await _get(session, subject_id))
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def _get(session: AsyncSession, subject_id: str) -> Subject:
    subject = await session.get(Subject, subject_id)
    if subject is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "subject not found")
    return subject


async def _detail(session: AsyncSession, subject_id: str) -> SubjectDetail:
    result = await session.execute(
        select(Subject).where(Subject.id == subject_id).options(selectinload(Subject.modules))
    )
    subject = result.scalar_one_or_none()
    if subject is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "subject not found")

    chats = await session.execute(
        select(Conversation)
        .where(Conversation.subject_id == subject_id, Conversation.module_id.is_(None))
        .order_by(Conversation.updated_at.desc())
    )
    all_chats = await session.scalar(
        select(func.count()).where(Conversation.subject_id == subject_id)
    )
    return SubjectDetail(
        id=subject.id,
        name=subject.name,
        brief=subject.brief,
        modules=[ModuleSummary.model_validate(m) for m in subject.modules],
        conversations=[ConversationSummary.model_validate(c) for c in chats.scalars()],
        contains=Contains(modules=len(subject.modules), chats=all_chats or 0),
        created_at=subject.created_at,
        updated_at=subject.updated_at,
    )


# Used by modules.py too, when a module is created or moved within its subject.
async def next_module_position(session: AsyncSession, subject_id: str) -> int:
    highest = await session.scalar(
        select(func.max(Module.position)).where(Module.subject_id == subject_id)
    )
    return 0 if highest is None else highest + 1
