"""The plain REST endpoints: health, personas, models, and conversations."""

import pytest

pytestmark = pytest.mark.anyio


async def test_health(client) -> None:
    response = await client.get("/health")
    assert response.json() == {"status": "ok"}


async def test_personas_list_defaults_and_hide_system_prompts(client) -> None:
    personas = (await client.get("/personas")).json()
    assert [p["id"] for p in personas] == ["professor", "study_buddy"]
    assert all(p["default_model"] == "local" for p in personas)
    assert all("system_prompt" not in p for p in personas)


async def test_models_report_availability(client, monkeypatch: pytest.MonkeyPatch) -> None:
    # Pretend Ollama is down, so the result doesn't depend on this machine.
    async def ollama_down(_spec):
        return "Ollama isn't running"

    monkeypatch.setattr("app.model_catalog._ollama_unavailable_reason", ollama_down)
    models = {m["id"]: m for m in (await client.get("/models")).json()}

    assert models["local"]["cost"] == "free"
    assert models["local"]["available"] is False
    # conftest blanks every API key, so cloud models say which key to set.
    assert models["gemini-lite"]["available"] is False
    assert "GEMINI_API_KEY" in models["gemini-lite"]["unavailable_reason"]
    assert models["claude-sonnet"]["cost"] == "paid"


async def test_create_list_get_delete(client) -> None:
    first = (await client.post("/conversations")).json()
    second = (await client.post("/conversations")).json()
    assert first["title"] is None

    listed = (await client.get("/conversations")).json()
    assert [c["id"] for c in listed] == [second["id"], first["id"]]  # newest activity first

    detail = (await client.get(f"/conversations/{first['id']}")).json()
    assert detail["messages"] == []

    assert (await client.delete(f"/conversations/{first['id']}")).status_code == 204
    assert (await client.get(f"/conversations/{first['id']}")).status_code == 404
    assert (await client.delete(f"/conversations/{first['id']}")).status_code == 404


async def test_unknown_conversation_is_404(client) -> None:
    assert (await client.get("/conversations/nope")).status_code == 404
    response = await client.post("/conversations/nope/messages", json={"content": "hi"})
    assert response.status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"content": ""},
        {"content": "   "},  # whitespace only
        {"content": "x" * 20_001},  # too long
        {"content": "hi", "models": {"professor": "gpt-9"}},  # unknown model
        {"content": "hi", "models": {"pirate": "local"}},  # unknown persona
    ],
)
async def test_bad_message_bodies_are_422(client, body) -> None:
    conversation = (await client.post("/conversations")).json()
    response = await client.post(f"/conversations/{conversation['id']}/messages", json=body)
    assert response.status_code == 422


async def test_rename_keeps_the_sidebar_order(client) -> None:
    older = (await client.post("/conversations")).json()
    newer = (await client.post("/conversations")).json()

    response = await client.patch(f"/conversations/{older['id']}", json={"title": "  Exam prep "})
    assert response.status_code == 200
    assert response.json()["title"] == "Exam prep"  # trimmed
    assert response.json()["updated_at"] == older["updated_at"]  # not counted as activity

    listed = (await client.get("/conversations")).json()
    assert [c["id"] for c in listed] == [newer["id"], older["id"]]


@pytest.mark.parametrize("body", [{"title": ""}, {"title": "   "}, {"title": "x" * 201}, {}])
async def test_bad_renames_are_422(client, body) -> None:
    conversation = (await client.post("/conversations")).json()
    response = await client.patch(f"/conversations/{conversation['id']}", json=body)
    assert response.status_code == 422


async def test_rename_unknown_conversation_is_404(client) -> None:
    response = await client.patch("/conversations/nope", json={"title": "x"})
    assert response.status_code == 404
