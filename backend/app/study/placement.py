"""Where a chat can live: loose, in a subject, or in one of that subject's modules."""

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Module, Subject


async def resolve_place(
    session: AsyncSession, subject_id: str | None, module_id: str | None
) -> tuple[str | None, str | None]:
    """Check a requested (subject_id, module_id) and fill in a module's subject.

    Unknown ids, or a module from a different subject, are the caller's mistake: 422.
    (The database would reject a mismatch too, but with an unhelpful error.)
    """
    if module_id is not None:
        module = await session.get(Module, module_id)
        if module is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "module not found")
        if subject_id is not None and subject_id != module.subject_id:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "that module belongs to another subject"
            )
        return module.subject_id, module.id
    if subject_id is not None and await session.get(Subject, subject_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "subject not found")
    return subject_id, None
