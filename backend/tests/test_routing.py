import pytest

from app.models import Message, Role, RoutedBy
from app.routing import choose_route, parse_mentions, parse_router_output


def user(content: str) -> Message:
    return Message(role=Role.USER, content=content)


def reply(persona: str, content: str = "...") -> Message:
    return Message(role=Role.ASSISTANT, persona=persona, content=content)


# --- Mentions ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ("@prof what is a pointer?", ["professor"]),
        ("hey @Buddy, quiz me", ["study_buddy"]),  # case-insensitive, punctuation after
        ("@buddy @prof explain", ["study_buddy", "professor"]),  # order of mention
        ("@prof @professor again", ["professor"]),  # two names, one persona
        ("mail me@prof.com", []),  # not a mention: part of a word
        ("@someone hello", []),  # unknown names are ignored
        ("no mentions here", []),
    ],
)
def test_parse_mentions(content: str, expected: list[str]) -> None:
    assert parse_mentions(content) == expected


# --- Router output ----------------------------------------------------------------------


def test_router_output_plain_json() -> None:
    raw = '{"personas": ["study_buddy"], "reason": "wants a quiz"}'
    assert parse_router_output(raw) == (["study_buddy"], "wants a quiz")


def test_router_output_json_wrapped_in_text() -> None:
    raw = 'Sure!\n```json\n{"personas": ["professor", "study_buddy"], "reason": "both"}\n```'
    assert parse_router_output(raw) == (["professor", "study_buddy"], "both")


def test_router_output_repeats_removed_and_reason_defaulted() -> None:
    raw = '{"personas": ["professor", "professor"]}'
    assert parse_router_output(raw) == (["professor"], "no reason given")


@pytest.mark.parametrize(
    "raw",
    [
        "professor",  # no JSON at all
        "{broken",  # not valid JSON
        '{"personas": []}',  # nobody
        '{"personas": ["pirate"]}',  # unknown persona
        '{"personas": "professor"}',  # not a list
    ],
)
def test_router_output_rejected(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_router_output(raw)


# --- Choosing a route -------------------------------------------------------------------

@pytest.mark.anyio
async def test_mention_wins_without_calling_router(fake_llm) -> None:
    fake_llm.router_output = '{"personas": ["study_buddy"], "reason": "x"}'
    route = await choose_route([user("@prof explain")])
    assert route.personas == ["professor"]
    assert route.routed_by == RoutedBy.MENTION
    assert fake_llm.router_calls == 0


@pytest.mark.anyio
async def test_router_picks_when_nothing_is_mentioned(fake_llm) -> None:
    fake_llm.router_output = '{"personas": ["study_buddy"], "reason": "user feels lost"}'
    route = await choose_route([user("what?"), reply("professor"), user("I'm lost")])
    assert route.personas == ["study_buddy"]
    assert route.routed_by == RoutedBy.MODEL
    assert route.reason == "user feels lost"


@pytest.mark.anyio
async def test_router_failure_falls_back_to_last_speaker(fake_llm) -> None:
    fake_llm.router_output = None  # the fake raises TimeoutError
    route = await choose_route([user("hi"), reply("study_buddy"), user("and then?")])
    assert route.personas == ["study_buddy"]
    assert route.routed_by == RoutedBy.FALLBACK
    assert "TimeoutError" in route.reason


@pytest.mark.anyio
async def test_unusable_router_answer_falls_back(fake_llm) -> None:
    fake_llm.router_output = "I think the buddy should answer"
    route = await choose_route([user("hi")])
    assert route.personas == ["professor"]  # the default in a new conversation
    assert route.routed_by == RoutedBy.FALLBACK


@pytest.mark.anyio
async def test_router_switched_off(fake_llm, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "router_model", "")
    route = await choose_route([user("hi")])
    assert route.routed_by == RoutedBy.FALLBACK
    assert "router off" in route.reason
    assert fake_llm.router_calls == 0
