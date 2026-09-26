from fastapi import APIRouter

from app.config import get_settings
from app.personas import PERSONAS
from app.schemas import PersonaOut

router = APIRouter(prefix="/personas", tags=["personas"])


@router.get("", response_model=list[PersonaOut])
async def list_personas() -> list[PersonaOut]:
    default_model = get_settings().default_model
    return [
        PersonaOut(
            id=p.id,
            name=p.name,
            description=p.description,
            default_model=p.model or default_model,
        )
        for p in PERSONAS.values()
    ]
