"""Persona registry: each persona is a Markdown file in this folder.

A file looks like this (the file name, minus .md, is the persona's id):

    ---
    name: Professor
    description: One line shown in the UI.
    mentions: professor, prof       (names that summon it with @, e.g. "@prof")
    route_when: explanations, ...   (tells the router model when to pick this persona)
    model: local                    (optional default model id from model_catalog.toml)
    ---
    The system prompt, as plain text.
"""

from dataclasses import dataclass
from pathlib import Path

from app.model_catalog import MODELS

PERSONA_DIR = Path(__file__).parent


@dataclass(frozen=True)
class Persona:
    id: str
    name: str
    description: str
    mentions: tuple[str, ...]
    route_when: str
    model: str | None  # default model id; the UI can override it per persona
    system_prompt: str


def _parse(path: Path) -> Persona:
    # A tiny hand-rolled header parser: a few "key: value" lines don't justify a YAML dependency.
    text = path.read_text(encoding="utf-8")
    _, header, body = text.split("---\n", 2)
    fields = dict(line.split(":", 1) for line in header.strip().splitlines())
    model = fields.get("model", "").strip() or None
    if model is not None and model not in MODELS:
        raise ValueError(f"{path.name}: unknown model {model!r}; see model_catalog.toml")
    return Persona(
        id=path.stem,
        name=fields["name"].strip(),
        description=fields["description"].strip(),
        mentions=tuple(m.strip().lower() for m in fields["mentions"].split(",") if m.strip()),
        route_when=fields["route_when"].strip(),
        model=model,
        system_prompt=body.strip(),
    )


# Loaded once at import. Editing a prompt needs a server restart (uvicorn --reload
# doesn't watch .md files), which is a fair trade for not reading files per request.
PERSONAS: dict[str, Persona] = {p.stem: _parse(p) for p in sorted(PERSONA_DIR.glob("*.md"))}


# "@prof" -> "professor". Built once; a name claimed by two personas is a startup error.
MENTIONS: dict[str, str] = {}
for _persona in PERSONAS.values():
    for _name in _persona.mentions:
        if _name in MENTIONS:
            raise ValueError(f"mention @{_name} is claimed by {MENTIONS[_name]} and {_persona.id}")
        MENTIONS[_name] = _persona.id


def get_persona(persona_id: str) -> Persona | None:
    return PERSONAS.get(persona_id)
