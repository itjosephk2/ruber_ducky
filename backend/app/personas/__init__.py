"""Persona registry: each persona is a Markdown file in this folder.

A file looks like this (the file name, minus .md, is the persona's id):

    ---
    name: Professor
    description: One line shown in the UI.
    ---
    The system prompt, as plain text.
"""

from dataclasses import dataclass
from pathlib import Path

PERSONA_DIR = Path(__file__).parent


@dataclass(frozen=True)
class Persona:
    id: str
    name: str
    description: str
    system_prompt: str


def _parse(path: Path) -> Persona:
    # A tiny hand-rolled header parser: two "key: value" lines don't justify a YAML dependency.
    text = path.read_text(encoding="utf-8")
    _, header, body = text.split("---\n", 2)
    fields = dict(line.split(":", 1) for line in header.strip().splitlines())
    return Persona(
        id=path.stem,
        name=fields["name"].strip(),
        description=fields["description"].strip(),
        system_prompt=body.strip(),
    )


# Loaded once at import. Editing a prompt needs a server restart (uvicorn --reload
# doesn't watch .md files), which is a fair trade for not reading files per request.
PERSONAS: dict[str, Persona] = {p.stem: _parse(p) for p in sorted(PERSONA_DIR.glob("*.md"))}


def get_persona(persona_id: str) -> Persona | None:
    return PERSONAS.get(persona_id)
