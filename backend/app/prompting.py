"""Turn a stored conversation into the message list one persona sends to the model.

Model APIs know two speakers, "user" and "assistant", but our chats have three: the user
and two personas. So from the replying persona's point of view:
- its own earlier replies are "assistant",
- the user's messages and the other persona's replies are "user", the latter labelled
  "[Professor]: ..." so it knows who said what.
"""

from app.llm import ChatMessage
from app.models import Message, MessageStatus, Role
from app.personas import PERSONAS, Persona


def _group_note(persona: Persona) -> str:
    others = [p.name for p in PERSONAS.values() if p.id != persona.id]
    return (
        f"You are in a study chat with the user and {', '.join(others)}. "
        'Their replies appear in user turns, labelled like "[Name]: ...". '
        "You may build on or refer to what they said. Speak only as yourself: "
        "never write their lines, and don't start your reply with your own name label. "
        "@mentions in the user's messages (like @prof or @buddy) only choose who replies; "
        "if several of you are mentioned, the others answer separately, so give only your "
        "own answer."
    )


def build_messages(
    persona: Persona, history: list[Message], study_context: str | None = None
) -> list[ChatMessage]:
    """System prompt first, then the history (oldest first) from `persona`'s view.

    `study_context` is where the chat lives (subject, module, syllabus), from
    app.study.context.render_for_tutors; None for a loose chat.
    """
    system = f"{persona.system_prompt}\n\n{_group_note(persona)}"
    if study_context:
        system += f"\n\n{study_context}"
    messages: list[ChatMessage] = [{"role": "system", "content": system}]
    for message in history:
        if not message.content:
            continue  # e.g. a reply stopped before any text arrived
        content = message.content
        if message.status == MessageStatus.INCOMPLETE:
            content += "\n\n[This reply was cut off.]"

        if message.role == Role.USER:
            role, text = "user", content
        elif message.persona == persona.id:
            role, text = "assistant", content
        else:
            other = PERSONAS.get(message.persona or "")
            label = other.name if other else (message.persona or "Assistant")
            role, text = "user", f"[{label}]: {content}"

        # Merge consecutive same-role turns (e.g. user message + other persona's reply):
        # several providers and local models require user/assistant to alternate.
        if len(messages) > 1 and messages[-1]["role"] == role:
            messages[-1]["content"] += f"\n\n{text}"
        else:
            messages.append({"role": role, "content": text})
    return messages
