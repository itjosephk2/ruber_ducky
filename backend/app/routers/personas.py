from fastapi import APIRouter

from app.personas import PERSONAS
from app.schemas import PersonaOut

router = APIRouter(prefix="/personas", tags=["personas"])


@router.get("", response_model=list[PersonaOut])
async def list_personas() -> list[PersonaOut]:
    return [
        PersonaOut(id=p.id, name=p.name, description=p.description) for p in PERSONAS.values()
    ]
