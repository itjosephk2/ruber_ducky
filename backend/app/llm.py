"""The only module that talks to LiteLLM.

Routes pass in plain {"role", "content"} dicts and get text back. They never learn which
provider answered, so moving to a local model is a change to the MODEL setting only.
"""

import asyncio
from collections.abc import AsyncGenerator
from typing import TypedDict

import litellm
from litellm import CustomStreamWrapper, ModelResponse

from app.config import get_settings


class ChatMessage(TypedDict):
    role: str  # "system", "user" or "assistant"
    content: str


async def stream_chat(
    messages: list[ChatMessage],
    model: str | None = None,
    *,
    mock_response: str | None = None,
) -> AsyncGenerator[str]:
    """Yield the model's reply piece by piece as it arrives.

    `model` defaults to the MODEL setting. `mock_response` makes LiteLLM stream that text
    back without any API call, for tests and offline work. With the MOCK_LLM setting on,
    every call is mocked like that, slowed down to look like a real stream.

    Provider errors (bad key, rate limit, network) are raised as LiteLLM exceptions,
    possibly after some text has already been yielded. The caller decides what to do.
    """
    settings = get_settings()
    delay = 0.0
    if mock_response is None and settings.mock_llm:
        mock_response = _mock_reply(messages)
        delay = 0.02  # slow enough to watch it stream, and to test the Stop button

    response = await litellm.acompletion(
        model=model or settings.model,
        messages=messages,
        stream=True,
        mock_response=mock_response,
        # None (unset) means "not sent", so models that don't support it are unaffected.
        reasoning_effort=get_settings().reasoning_effort,
    )
    # acompletion is typed to return a full response or a stream; with stream=True it's
    # always a stream. This tells the type checker so, and fails loudly if that ever changes.
    assert isinstance(response, CustomStreamWrapper)
    async for chunk in response:
        # Some chunks carry no text (e.g. the final one, which only has finish_reason).
        text = chunk.choices[0].delta.content
        if text:
            yield text
            if delay:
                await asyncio.sleep(delay)


async def complete(
    messages: list[ChatMessage],
    model: str,
    *,
    max_tokens: int,
    timeout: float,
    json_mode: bool = False,
    mock_response: str | None = None,
) -> str:
    """One short, non-streamed reply, for internal jobs like routing.

    `json_mode` asks the provider to return valid JSON only (supported by OpenAI, Gemini,
    Ollama and others; LiteLLM adapts it per provider).
    Raises LiteLLM exceptions (including timeouts) like stream_chat does.
    """
    response = await litellm.acompletion(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        timeout=timeout,
        response_format={"type": "json_object"} if json_mode else None,
        mock_response=mock_response,
        # None (unset) means "not sent", so models that don't support it are unaffected.
        reasoning_effort=get_settings().reasoning_effort,
    )
    assert isinstance(response, ModelResponse)  # stream=False: always a full response
    return response.choices[0].message.content or ""


def _mock_reply(messages: list[ChatMessage]) -> str:
    last = messages[-1]["content"] if messages else ""
    snippet = last if len(last) <= 80 else last[:77] + "..."
    return (
        "This is a mock reply (MOCK_LLM is on, so no model was called). "
        f'The last message I was given was: "{snippet}"'
    )
