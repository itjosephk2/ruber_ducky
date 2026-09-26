"""The models the app can use, loaded from model_catalog.toml.

Routes and settings refer to models by catalog id ("local", "claude-sonnet"); only this
module and llm.py deal with the LiteLLM strings behind them.
"""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import httpx
import litellm

CATALOG_PATH = Path(__file__).with_name("model_catalog.toml")
OLLAMA_PREFIXES = ("ollama/", "ollama_chat/")

Cost = Literal["free", "free-tier", "paid"]
ReasoningEffort = Literal["none", "minimal", "low", "medium", "high"]


@dataclass(frozen=True)
class ModelSpec:
    id: str
    name: str
    litellm: str
    cost: Cost
    reasoning_effort: ReasoningEffort | None = None

    @property
    def is_local(self) -> bool:
        return self.litellm.startswith(OLLAMA_PREFIXES)


def _load() -> dict[str, ModelSpec]:
    data = tomllib.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    specs = [ModelSpec(**entry) for entry in data["models"]]
    catalog = {spec.id: spec for spec in specs}
    if len(catalog) != len(specs):
        raise ValueError(f"duplicate model id in {CATALOG_PATH.name}")
    return catalog


# Loaded once at import, like the personas. Editing the file needs a server restart.
MODELS: dict[str, ModelSpec] = _load()


def get_model(model_id: str) -> ModelSpec:
    """Look up a catalog id. Unknown ids raise KeyError with the valid choices."""
    try:
        return MODELS[model_id]
    except KeyError:
        raise KeyError(f"unknown model {model_id!r}; expected one of: {', '.join(MODELS)}")


async def unavailable_reason(spec: ModelSpec) -> str | None:
    """Why `spec` can't be used right now, or None if it looks usable.

    Only checks what's cheap to check: an API key is set, or Ollama has the model. A paid
    model whose account has no credits still counts as available; that shows up as an
    error when it's called.
    """
    if spec.is_local:
        return await _ollama_unavailable_reason(spec)
    check = litellm.validate_environment(spec.litellm)
    if not check["keys_in_environment"]:
        return f"set {' or '.join(check['missing_keys'])} in backend/.env"
    return None


async def _ollama_unavailable_reason(spec: ModelSpec) -> str | None:
    base = os.environ.get("OLLAMA_API_BASE", "http://localhost:11434")
    wanted = spec.litellm.split("/", 1)[1]
    try:
        async with httpx.AsyncClient(timeout=2) as client:
            response = await client.get(f"{base}/api/tags")
            response.raise_for_status()
    except httpx.HTTPError:
        return "Ollama isn't running (start it with: brew services start ollama)"
    installed = {m["name"] for m in response.json().get("models", [])}
    # Ollama lists "rubber-duck-qwen:latest"; the catalog may leave off ":latest".
    if wanted not in installed and f"{wanted}:latest" not in installed:
        return f"model not installed in Ollama (see backend/ollama/Modelfile): {wanted}"
    return None
