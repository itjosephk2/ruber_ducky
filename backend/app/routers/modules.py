from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_session
from app.models import Conversation, Module, Subject, SyllabusTopic
from app.routers.subjects import next_module_position
from app.schemas import (
    MAX_SYLLABUS_TOPICS,
    Contains,
    ConversationSummary,
    ModuleCreate,
    ModuleDetail,
    ModuleUpdate,
    SyllabusTopicIn,
    SyllabusTopicOut,
)

router = APIRouter(prefix="/modules", tags=["modules"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.post("", response_model=ModuleDetail, status_code=status.HTTP_201_CREATED)
async def create_module(body: ModuleCreate, session: SessionDep) -> ModuleDetail:
    """A new module goes last in its subject."""
    if await session.get(Subject, body.subject_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "subject not found")
    module = Module(
        subject_id=body.subject_id,
        name=body.name,
        brief=body.brief,
        position=await next_module_position(session, body.subject_id),
    )
    session.add(module)
    await session.commit()
    return await _detail(session, module.id)


@router.get("/{module_id}", response_model=ModuleDetail)
async def get_module(module_id: str, session: SessionDep) -> ModuleDetail:
    return await _detail(session, module_id)


@router.patch("/{module_id}", response_model=ModuleDetail)
async def update_module(module_id: str, body: ModuleUpdate, session: SessionDep) -> ModuleDetail:
    module = await _get(session, module_id)
    if body.name is not None:
        module.name = body.name
    if body.brief is not None:
        module.brief = body.brief
    if body.position is not None:
        await _move(session, module, body.position)
    await session.commit()
    return await _detail(session, module_id)


@router.delete("/{module_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_module(module_id: str, session: SessionDep) -> Response:
    """Deletes the module and everything inside it: its syllabus and chats. The
    subject and its general chats stay."""
    await session.delete(await _get(session, module_id))
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{module_id}/syllabus", response_model=list[SyllabusTopicOut])
async def replace_syllabus(
    module_id: str, topics: list[SyllabusTopicIn], session: SessionDep
) -> list[SyllabusTopic]:
    """Replace the whole syllabus with `topics`, in order.

    One PUT rather than an endpoint per topic: the editor sends the list as it looks, so
    adding, editing, removing and reordering are all the same request.
    """
    if len(topics) > MAX_SYLLABUS_TOPICS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"a syllabus can have at most {MAX_SYLLABUS_TOPICS} topics",
        )
    await _get(session, module_id)
    await session.execute(delete(SyllabusTopic).where(SyllabusTopic.module_id == module_id))
    rows = [
        SyllabusTopic(module_id=module_id, position=i, title=t.title, outcomes=t.outcomes)
        for i, t in enumerate(topics)
    ]
    session.add_all(rows)
    await session.commit()
    return rows


async def _get(session: AsyncSession, module_id: str) -> Module:
    module = await session.get(Module, module_id)
    if module is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "module not found")
    return module


async def _move(session: AsyncSession, module: Module, position: int) -> None:
    """Put `module` at `position` among its subject's modules and renumber them 0..n-1,
    so positions stay dense whatever was sent (too large just means last)."""
    result = await session.execute(
        select(Module)
        .where(Module.subject_id == module.subject_id, Module.id != module.id)
        .order_by(Module.position)
    )
    siblings = list(result.scalars())
    siblings.insert(min(position, len(siblings)), module)
    for i, sibling in enumerate(siblings):
        sibling.position = i


async def _detail(session: AsyncSession, module_id: str) -> ModuleDetail:
    result = await session.execute(
        select(Module)
        .where(Module.id == module_id)
        .options(selectinload(Module.syllabus), selectinload(Module.subject))
    )
    module = result.scalar_one_or_none()
    if module is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "module not found")

    chats = list(
        (
            await session.execute(
                select(Conversation)
                .where(Conversation.module_id == module_id)
                .order_by(Conversation.updated_at.desc())
            )
        ).scalars()
    )
    return ModuleDetail(
        id=module.id,
        subject_id=module.subject_id,
        subject_name=module.subject.name,
        name=module.name,
        brief=module.brief,
        position=module.position,
        syllabus=[SyllabusTopicOut.model_validate(t) for t in module.syllabus],
        conversations=[ConversationSummary.model_validate(c) for c in chats],
        contains=Contains(modules=0, chats=len(chats)),
        created_at=module.created_at,
        updated_at=module.updated_at,
    )
