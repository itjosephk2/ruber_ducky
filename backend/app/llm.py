"""The only module that talks to LiteLLM.

Callers pass plain {"role", "content"} dicts and a catalog entry (see model_catalog.py),
and get text back. They never deal with providers: adding one is a line in
model_catalog.toml plus its API key in .env.
"""

import asyncio
from collections.abc import AsyncGenerator
from typing import TypedDict

import litellm
from litellm import CustomStreamWrapper, ModelResponse

from app.config import get_settings
from app.model_catalog import ModelSpec


class ChatMessage(TypedDict):
    role: str  # "system", "user" or "assistant"
    content: str


async def stream_chat(
    messages: list[ChatMessage],
    model: ModelSpec,
    *,
    mock_response: str | None = None,
) -> AsyncGenerator[str]:
    """Yield the model's reply piece by piece as it arrives.

    `mock_response` makes LiteLLM stream that text
    back without any API call, for tests and offline work. With the MOCK_LLM setting on,
    every call is mocked like that, slowed down to look like a real stream.

    Provider errors (bad key, rate limit, network) are raised as LiteLLM exceptions,
    possibly after some text has already been yielded. The caller decides what to do.
    """
    settings = get_settings()
    delay = 0.0
    if mock_response is None and settings.mock_llm:
        mock_response = _mock_reply(messages, model)
        delay = 0.02  # slow enough to watch it stream, and to test the Stop button

    response = await litellm.acompletion(
        model=model.litellm,
        messages=messages,
        stream=True,
        mock_response=mock_response,
        # None (unset) means "not sent", so models that don't support it are unaffected.
        reasoning_effort=model.reasoning_effort,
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
    model: ModelSpec,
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
        model=model.litellm,
        messages=messages,
        max_tokens=max_tokens,
        timeout=timeout,
        response_format={"type": "json_object"} if json_mode else None,
        mock_response=mock_response,
        reasoning_effort=model.reasoning_effort,
    )
    assert isinstance(response, ModelResponse)  # stream=False: always a full response
    return response.choices[0].message.content or ""


def _mock_reply(messages: list[ChatMessage], model: ModelSpec) -> str:
    last = messages[-1]["content"] if messages else ""
    snippet = last if len(last) <= 80 else last[:77] + "..."
    return (
        f"This is a mock reply standing in for {model.name} (MOCK_LLM is on, so no model "
        "was called). "
        f'The last message I was given was: "{snippet}"'
    )
