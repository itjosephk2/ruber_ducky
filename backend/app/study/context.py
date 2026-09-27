"""What the tutors are told about where a chat lives: its subject, module and syllabus.

Loaded fresh for every message, so editing a brief or syllabus changes existing chats'
next replies too (like persona prompts). Loading is separate from rendering, so the
wording can be tested without a database.

- Loose chat: no context (how chats worked before subjects existed).
- Subject-level chat: the subject brief and an outline of its modules.
- Module chat: both briefs and the syllabus, with instructions to stay within it.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Conversation, Module, Subject

# In the subject-level outline, each module is its name plus the start of its brief.
_OUTLINE_BRIEF_CHARS = 120


@dataclass(frozen=True)
class Topic:
    title: str
    outcomes: str | None


@dataclass(frozen=True)
class ModuleInfo:
    name: str
    brief: str


@dataclass(frozen=True)
class StudyContext:
    subject_name: str
    subject_brief: str
    modules: list[ModuleInfo]  # the subject's modules, in order (for the outline)
    module: ModuleInfo | None  # set for a module chat
    syllabus: list[Topic]  # the module's syllabus, in order; empty outside a module


async def load_study_context(session: AsyncSession, conversation_id: str) -> StudyContext | None:
    """The context for a chat, or None for a loose chat (or one that no longer exists)."""
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None or conversation.subject_id is None:
        return None

    subject = (
        await session.execute(
            select(Subject)
            .where(Subject.id == conversation.subject_id)
            .options(selectinload(Subject.modules).selectinload(Module.syllabus))
        )
    ).scalar_one()
    module = next((m for m in subject.modules if m.id == conversation.module_id), None)
    return StudyContext(
        subject_name=subject.name,
        subject_brief=subject.brief,
        modules=[ModuleInfo(m.name, m.brief) for m in subject.modules],
        module=ModuleInfo(module.name, module.brief) if module else None,
        syllabus=[Topic(t.title, t.outcomes) for t in module.syllabus] if module else [],
    )


def render_for_tutors(context: StudyContext | None) -> str | None:
    """The section added to both personas' system prompts."""
    if context is None:
        return None
    if context.module is None:
        return _subject_level(context)
    return _module_level(context, context.module)


def render_for_router(context: StudyContext | None) -> str | None:
    """A compact version for the router: where the chat is and the briefs, but not the
    syllabus. Picking who answers doesn't need the topic list, and a long prompt slows
    the small router model down."""
    if context is None:
        return None
    lines = [f"This chat is in the subject {_q(context.subject_name)}"]
    if context.module is not None:
        lines[0] += f", module {_q(context.module.name)}"
    lines[0] += "."
    if context.subject_brief:
        lines.append(f"Subject brief: {context.subject_brief}")
    if context.module is not None and context.module.brief:
        lines.append(f"Module brief: {context.module.brief}")
    return "\n".join(lines)


def _subject_level(context: StudyContext) -> str:
    parts = [
        "## Where this chat is",
        f"The student is studying the subject {_q(context.subject_name)}. This chat is at the "
        "subject level, for big-picture questions and ones that connect several modules.",
    ]
    if context.subject_brief:
        parts.append(f"About this subject, in the student's words:\n{context.subject_brief}")
    if context.modules:
        outline = "\n".join(
            f"- {m.name}" + (f": {_first_line(m.brief)}" if m.brief else "")
            for m in context.modules
        )
        parts.append(
            f"The subject's modules:\n{outline}\n\n"
            "When a question clearly belongs to one module, answer it, and you may suggest "
            "continuing in that module's chats, where the tutors follow its syllabus."
        )
    return "\n\n".join(parts)


def _module_level(context: StudyContext, module: ModuleInfo) -> str:
    parts = [
        "## Where this chat is",
        f"The student is studying the module {_q(module.name)}, part of the subject "
        f"{_q(context.subject_name)}. This chat is for working through this module.",
    ]
    if context.subject_brief:
        parts.append(f"About the subject, in the student's words:\n{context.subject_brief}")
    if module.brief:
        parts.append(f"About this module, in the student's words:\n{module.brief}")

    if context.syllabus:
        topics = "\n".join(
            f"{i}. {t.title}" + (f"\n   Learning outcomes: {t.outcomes}" if t.outcomes else "")
            for i, t in enumerate(context.syllabus, start=1)
        )
        parts.append(f"The module's syllabus, in teaching order:\n{topics}")
        parts.append(
            "How to use the syllabus:\n"
            "- Relate answers to it by topic number when that helps the student see where "
            'they are, e.g. "this is topic 3; topic 5 builds on it".\n'
            "- Teach to the learning outcomes. Go beyond them only if the student asks.\n"
            "- If a question is outside this module, answer it briefly, say that it's "
            "outside the syllabus, and suggest asking it in the subject's general chats.\n"
            "- When the student asks what to study next, suggest a syllabus topic."
        )
    else:
        parts.append(
            "This module has no syllabus yet. Keep to the module's scope as its name and "
            "description suggest, and say so when a question goes well beyond it."
        )
    return "\n\n".join(parts)


def _q(name: str) -> str:
    return f'"{name}"'


def _first_line(text: str) -> str:
    line = text.strip().splitlines()[0] if text.strip() else ""
    if len(line) <= _OUTLINE_BRIEF_CHARS:
        return line
    return line[:_OUTLINE_BRIEF_CHARS].rsplit(" ", 1)[0] + "…"
