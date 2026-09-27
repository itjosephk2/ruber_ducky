"""What the tutors are told about a chat's subject, module and syllabus (milestone 2, step 3)."""

import pytest
from conftest import send

from app.personas import PERSONAS
from app.prompting import build_messages
from app.study.context import (
    ModuleInfo,
    StudyContext,
    Topic,
    render_for_router,
    render_for_tutors,
)

COSMOLOGY = ModuleInfo("Cosmology", "Year 2, taught by Dr Reyes.\nExam in January.")
QUANTUM = ModuleInfo("Quantum", "")


def physics(module: ModuleInfo | None = None, syllabus: list[Topic] | None = None):
    return StudyContext(
        subject_name="Physics",
        subject_brief="BSc, second year. I learn best from worked examples.",
        modules=[COSMOLOGY, QUANTUM],
        module=module,
        syllabus=syllabus or [],
    )


# --- Wording at each level -----------------------------------------------------------


def test_loose_chats_get_nothing() -> None:
    assert render_for_tutors(None) is None
    assert render_for_router(None) is None


def test_subject_level_gets_the_brief_and_a_module_outline() -> None:
    text = render_for_tutors(physics())
    assert '"Physics"' in text and "subject level" in text
    assert "I learn best from worked examples" in text
    # Each module: its name and the first line of its brief.
    assert "- Cosmology: Year 2, taught by Dr Reyes." in text
    assert "Exam in January" not in text
    assert "- Quantum\n" in text
    assert "syllabus, in teaching order" not in text


def test_module_level_gets_both_briefs_and_the_numbered_syllabus() -> None:
    syllabus = [Topic("Expansion", "Derive Hubble's law"), Topic("Dark matter", None)]
    text = render_for_tutors(physics(COSMOLOGY, syllabus))
    assert '"Cosmology", part of the subject "Physics"' in text
    assert "I learn best from worked examples" in text
    assert "Exam in January" in text
    assert "1. Expansion\n   Learning outcomes: Derive Hubble's law\n2. Dark matter" in text
    assert "outside the syllabus" in text  # the focus rules
    assert "- Quantum" not in text  # no subject outline inside a module


def test_a_module_without_a_syllabus_still_keeps_to_its_scope() -> None:
    text = render_for_tutors(physics(QUANTUM))
    assert "no syllabus yet" in text
    assert "About this module" not in text  # its brief is empty


def test_router_gets_where_the_chat_is_but_not_the_syllabus() -> None:
    text = render_for_router(physics(COSMOLOGY, [Topic("Expansion", None)]))
    assert text.startswith('This chat is in the subject "Physics", module "Cosmology".')
    assert "Module brief: Year 2" in text
    assert "Expansion" not in text


def test_the_context_follows_the_persona_prompt_for_both_personas() -> None:
    context = render_for_tutors(physics(COSMOLOGY))
    for persona in PERSONAS.values():
        system = build_messages(persona, [], context)[0]["content"]
        assert system.startswith(persona.system_prompt)
        assert system.endswith(context)


# --- End to end: the stream uses the chat's real context ------------------------------


async def make_module_chat(client) -> tuple[str, str]:
    subject_id = (await client.post("/subjects", json={"name": "Physics"})).json()["id"]
    module = (
        await client.post("/modules", json={"subject_id": subject_id, "name": "Cosmology"})
    ).json()
    await client.put(f"/modules/{module['id']}/syllabus", json=[{"title": "Expansion"}])
    chat = (await client.post("/conversations", json={"module_id": module["id"]})).json()
    return module["id"], chat["id"]


@pytest.mark.anyio
async def test_replies_in_a_module_chat_see_its_syllabus(client, fake_llm) -> None:
    fake_llm.router_output = '{"personas": ["professor", "study_buddy"], "reason": "both"}'
    _, chat_id = await make_module_chat(client)
    await send(client, chat_id, "what is redshift?")

    for messages, _ in fake_llm.calls:  # one call per persona
        assert "1. Expansion" in messages[0]["content"]
    [router_prompt] = fake_llm.router_prompts
    assert 'module "Cosmology"' in router_prompt[-1]["content"]


@pytest.mark.anyio
async def test_an_edited_syllabus_applies_to_the_next_reply(client, fake_llm) -> None:
    module_id, chat_id = await make_module_chat(client)
    await send(client, chat_id, "@prof hi")
    await client.put(f"/modules/{module_id}/syllabus", json=[{"title": "Inflation"}])
    await send(client, chat_id, "@prof and now?")

    first, second = (messages[0]["content"] for messages, _ in fake_llm.calls)
    assert "1. Expansion" in first
    assert "1. Inflation" in second and "Expansion" not in second


@pytest.mark.anyio
async def test_loose_chats_are_unchanged(client, fake_llm) -> None:
    chat_id = (await client.post("/conversations")).json()["id"]
    await send(client, chat_id, "@prof hi")
    [(messages, _)] = fake_llm.calls
    assert "Where this chat is" not in messages[0]["content"]
