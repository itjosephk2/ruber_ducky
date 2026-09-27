"""The streaming chat endpoint: POST /conversations/{id}/messages."""

import pytest
from conftest import events_named, send
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Message, MessageStatus
from app.routers.conversations import _reply_stream

pytestmark = pytest.mark.anyio


async def new_conversation(client) -> str:
    return (await client.post("/conversations")).json()["id"]


async def test_one_reply_streams_and_is_saved(client, fake_llm) -> None:
    conversation_id = await new_conversation(client)
    events = await send(client, conversation_id, "@prof What is a pointer?")

    assert [name for name, _ in events if name != "token"] == [
        "user_message",
        "route",
        "reply_start",
        "reply_end",
        "done",
    ]
    assert "".join(t["text"] for t in events_named(events, "token")) == "professor reply"

    route = events_named(events, "route")[0]
    assert route == {"personas": ["professor"], "routed_by": "mention", "reason": route["reason"]}
    saved = events_named(events, "reply_end")[0]["message"]
    assert saved["persona"] == "professor"
    assert saved["model"] == "local"
    assert saved["status"] == "complete"

    # Reloading the conversation shows the same thing, in order.
    detail = (await client.get(f"/conversations/{conversation_id}")).json()
    assert [(m["role"], m["persona"], m["content"]) for m in detail["messages"]] == [
        ("user", None, "@prof What is a pointer?"),
        ("assistant", "professor", "professor reply"),
    ]
    assert detail["title"] == "What is a pointer?"  # from the first message, minus mentions


async def test_both_personas_reply_and_the_second_sees_the_first(client, fake_llm) -> None:
    conversation_id = await new_conversation(client)
    events = await send(client, conversation_id, "@prof @buddy explain then quiz me")

    assert [e["persona"] for e in events_named(events, "reply_start")] == [
        "professor",
        "study_buddy",
    ]
    buddy_messages, _ = fake_llm.calls[1]
    assert "[Professor]: professor reply" in buddy_messages[-1]["content"]


async def test_router_decides_without_a_mention(client, fake_llm) -> None:
    fake_llm.router_output = '{"personas": ["study_buddy"], "reason": "wants practice"}'
    conversation_id = await new_conversation(client)
    events = await send(client, conversation_id, "give me a practice question")

    route = events_named(events, "route")[0]
    assert (route["personas"], route["routed_by"]) == (["study_buddy"], "model")
    saved = events_named(events, "reply_end")[0]["message"]
    assert (saved["routed_by"], saved["route_reason"]) == ("model", "wants practice")


async def test_chosen_model_per_persona_is_used_and_recorded(client, fake_llm) -> None:
    conversation_id = await new_conversation(client)
    events = await send(
        client,
        conversation_id,
        "@prof @buddy hi",
        models={"study_buddy": "gemini-lite"},
    )

    assert [spec.id for _, spec in fake_llm.calls] == ["local", "gemini-lite"]
    assert [e["model"] for e in events_named(events, "reply_start")] == ["local", "gemini-lite"]
    assert [e["message"]["model"] for e in events_named(events, "reply_end")] == [
        "local",
        "gemini-lite",
    ]


async def test_unavailable_model_errors_before_calling_it(
    client, fake_llm, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def no_key(_spec):
        return "set GEMINI_API_KEY in backend/.env"

    monkeypatch.setattr("app.routers.conversations.unavailable_reason", no_key)
    conversation_id = await new_conversation(client)
    events = await send(
        client, conversation_id, "@buddy hi", models={"study_buddy": "gemini-lite"}
    )

    assert [name for name, _ in events] == ["user_message", "route", "error"]
    assert "GEMINI_API_KEY" in events_named(events, "error")[0]["detail"]
    assert fake_llm.calls == []


async def test_provider_error_saves_partial_reply_and_stops(client, fake_llm) -> None:
    fake_llm.fail_after = 2  # two chunks, "prof" and "esso", then an exception
    conversation_id = await new_conversation(client)
    events = await send(client, conversation_id, "@prof @buddy hi")

    saved = events_named(events, "reply_end")[0]["message"]
    assert (saved["content"], saved["status"]) == ("professo", "incomplete")
    assert "provider exploded" in events_named(events, "error")[0]["detail"]
    # The second persona is not started after a failure, and there's no "done".
    assert len(fake_llm.calls) == 1
    assert events_named(events, "done") == []


async def test_stop_mid_stream_saves_what_arrived(client, fake_llm) -> None:
    # Pressing Stop closes the connection, which closes the stream generator mid-reply.
    # ASGITransport can't disconnect halfway, so drive the generator directly.
    conversation_id = await new_conversation(client)
    await send(client, conversation_id, "@prof first message")  # creates history
    fake_llm.reply = "a long answer that gets interrupted"

    user_message = Message(conversation_id=conversation_id, role="user", content="@prof go on")
    async with SessionLocal() as session:
        session.add(user_message)
        await session.commit()

    stream = _reply_stream(conversation_id, user_message, {}, None)
    tokens = 0
    async for event in stream:
        tokens += event.startswith("event: token")
        if tokens == 3:
            break  # three chunks in, the user presses Stop
    await stream.aclose()

    async with SessionLocal() as session:
        result = await session.execute(
            select(Message).where(Message.conversation_id == conversation_id)
        )
        last = list(result.scalars())[-1]
    assert last.persona == "professor"
    assert last.status == MessageStatus.INCOMPLETE
    assert last.content == "a long answer that gets interrupted"[:12]


async def test_sidebar_orders_by_latest_activity(client, fake_llm) -> None:
    older = await new_conversation(client)
    newer = await new_conversation(client)
    await send(client, older, "@prof bump")  # activity moves it to the top

    listed = (await client.get("/conversations")).json()
    assert [c["id"] for c in listed] == [older, newer]


async def test_first_exchange_names_the_chat(client, fake_llm) -> None:
    fake_llm.title_output = '{"title": "  \\"Pointers in C.\\" "}'
    conversation_id = await new_conversation(client)
    events = await send(client, conversation_id, "@prof What is a pointer?")

    assert [name for name, _ in events][-2:] == ["title", "done"]
    assert events_named(events, "title") == [{"title": "Pointers in C"}]  # tidied up
    [prompt] = fake_llm.title_calls
    assert "What is a pointer?" in prompt[-1]["content"]
    assert "professor reply" in prompt[-1]["content"]
    detail = (await client.get(f"/conversations/{conversation_id}")).json()
    assert detail["title"] == "Pointers in C"

    # Only the first exchange is titled.
    events = await send(client, conversation_id, "@prof and arrays?")
    assert events_named(events, "title") == []
    assert len(fake_llm.title_calls) == 1


async def test_a_name_the_user_gave_is_never_replaced(client, fake_llm) -> None:
    fake_llm.title_output = '{"title": "Something else"}'
    conversation_id = await new_conversation(client)
    await client.patch(f"/conversations/{conversation_id}", json={"title": "My C notes"})
    events = await send(client, conversation_id, "@prof What is a pointer?")

    assert events_named(events, "title") == []
    assert fake_llm.title_calls == []
    detail = (await client.get(f"/conversations/{conversation_id}")).json()
    assert detail["title"] == "My C notes"


async def test_unusable_title_keeps_the_placeholder(client, fake_llm) -> None:
    fake_llm.title_output = "Sure! Here's a title: Pointers"  # not JSON
    conversation_id = await new_conversation(client)
    events = await send(client, conversation_id, "@prof What is a pointer?")

    assert events_named(events, "title") == []
    detail = (await client.get(f"/conversations/{conversation_id}")).json()
    assert detail["title"] == "What is a pointer?"
