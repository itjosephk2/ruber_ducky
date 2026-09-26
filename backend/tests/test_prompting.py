"""How a stored conversation looks to the persona that's about to reply."""

from app.models import Message, MessageStatus, Role
from app.personas import PERSONAS
from app.prompting import build_messages

PROFESSOR = PERSONAS["professor"]
BUDDY = PERSONAS["study_buddy"]


def user(content: str) -> Message:
    return Message(role=Role.USER, content=content, status=MessageStatus.COMPLETE)


def reply(persona: str, content: str, status=MessageStatus.COMPLETE) -> Message:
    return Message(role=Role.ASSISTANT, persona=persona, content=content, status=status)


def test_system_prompt_comes_first_and_mentions_the_other_persona() -> None:
    messages = build_messages(PROFESSOR, [user("hi")])
    assert messages[0]["role"] == "system"
    assert messages[0]["content"].startswith(PROFESSOR.system_prompt)
    assert "Study Buddy" in messages[0]["content"]


def test_own_replies_are_assistant_and_the_others_are_labelled_user_turns() -> None:
    history = [
        user("What is a pointer?"),
        reply("professor", "An address."),
        user("Quiz me"),
        reply("study_buddy", "What does *p do?"),
        user("Dereferences it?"),
    ]
    as_professor = build_messages(PROFESSOR, history)
    assert [m["role"] for m in as_professor] == ["system", "user", "assistant", "user"]
    assert as_professor[2]["content"] == "An address."
    # The Study Buddy's line is shown as a labelled user turn, merged with the user's
    # messages around it so user/assistant keep alternating.
    assert as_professor[3]["content"] == (
        "Quiz me\n\n[Study Buddy]: What does *p do?\n\nDereferences it?"
    )

    as_buddy = build_messages(BUDDY, history)
    assert [m["role"] for m in as_buddy] == ["system", "user", "assistant", "user"]
    assert as_buddy[1]["content"] == "What is a pointer?\n\n[Professor]: An address.\n\nQuiz me"
    assert as_buddy[2]["content"] == "What does *p do?"


def test_cut_off_replies_are_marked_and_empty_ones_skipped() -> None:
    history = [
        user("Explain malloc"),
        reply("professor", "malloc asks the heap", MessageStatus.INCOMPLETE),
        reply("study_buddy", "", MessageStatus.INCOMPLETE),  # stopped before any text
        user("go on"),
    ]
    messages = build_messages(PROFESSOR, history)
    assert messages[2] == {
        "role": "assistant",
        "content": "malloc asks the heap\n\n[This reply was cut off.]",
    }
    assert "[Study Buddy]" not in messages[3]["content"]
    assert messages[3]["content"] == "go on"
