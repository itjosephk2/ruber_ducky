import asyncio

from fastapi import APIRouter

from app.model_catalog import MODELS, unavailable_reason
from app.schemas import ModelOut

router = APIRouter(prefix="/models", tags=["models"])


@router.get("", response_model=list[ModelOut])
async def list_models() -> list[ModelOut]:
    """Every model in model_catalog.toml, and whether it can be used right now."""
    specs = list(MODELS.values())
    reasons = await asyncio.gather(*(unavailable_reason(spec) for spec in specs))
    return [
        ModelOut(
            id=spec.id,
            name=spec.name,
            cost=spec.cost,
            available=reason is None,
            unavailable_reason=reason,
        )
        for spec, reason in zip(specs, reasons)
    ]
