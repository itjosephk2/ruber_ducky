"""Subjects, modules and syllabuses in the database (milestone 2, step 1).

Deleting a subject or module deletes everything inside it; these tests pin down exactly
what that is, since the UI's delete warning promises it.
"""

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import Conversation, Message, Module, Role, Subject, SyllabusTopic

pytestmark = pytest.mark.anyio


async def count(session, model) -> int:
    return (await session.execute(select(func.count()).select_from(model))).scalar_one()


async def make_course(session, name: str) -> tuple[Subject, Module]:
    """A subject with one module, a two-topic syllabus, and a chat at each level."""
    subject = Subject(name=name)
    module = Module(name=f"{name} module", subject=subject)
    module.syllabus = [
        SyllabusTopic(position=0, title="Intro"),
        SyllabusTopic(position=1, title="More"),
    ]
    session.add_all([subject, module])
    await session.flush()
    for module_id in (None, module.id):  # a subject-level chat and a module chat
        chat = Conversation(subject_id=subject.id, module_id=module_id)
        chat.messages = [Message(role=Role.USER, content="hi")]
        session.add(chat)
    await session.commit()
    return subject, module


async def test_deleting_a_subject_deletes_everything_inside_it(client) -> None:
    async with SessionLocal() as session:
        doomed, _ = await make_course(session, "Physics")
        await make_course(session, "Computer Science")
        loose = Conversation(messages=[Message(role=Role.USER, content="quick question")])
        session.add(loose)
        await session.commit()

        await session.delete(doomed)
        await session.commit()

        # Only Computer Science's things and the loose chat are left.
        assert (await count(session, Subject), await count(session, Module)) == (1, 1)
        assert await count(session, SyllabusTopic) == 2
        assert await count(session, Conversation) == 3  # 2 in Computer Science + loose
        assert await count(session, Message) == 3


async def test_deleting_a_module_keeps_the_subject_and_its_general_chats(client) -> None:
    async with SessionLocal() as session:
        subject, module = await make_course(session, "Physics")
        await session.delete(module)
        await session.commit()

        chats = (await session.execute(select(Conversation))).scalars().all()
        assert [(c.subject_id, c.module_id) for c in chats] == [(subject.id, None)]
        assert await count(session, SyllabusTopic) == 0
        assert await count(session, Message) == 1


async def test_a_chat_cannot_name_another_subjects_module(client) -> None:
    async with SessionLocal() as session:
        physics, _ = await make_course(session, "Physics")
        _, cs_module = await make_course(session, "Computer Science")
        session.add(Conversation(subject_id=physics.id, module_id=cs_module.id))
        with pytest.raises(IntegrityError):
            await session.commit()


async def test_a_module_chat_must_name_its_subject(client) -> None:
    async with SessionLocal() as session:
        _, module = await make_course(session, "Physics")
        session.add(Conversation(subject_id=None, module_id=module.id))
        with pytest.raises(IntegrityError):  # the module_needs_subject CHECK
            await session.commit()
