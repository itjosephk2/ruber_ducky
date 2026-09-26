from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings

settings = get_settings()

app = FastAPI(title="rubber-duck")

# The frontend (localhost:3000) and API (localhost:8000) are different origins,
# so the browser blocks the frontend's requests unless the API explicitly allows them.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness check: answers if the server is up. Touches nothing else."""
    return {"status": "ok"}
