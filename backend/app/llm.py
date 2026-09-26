"""The only module that talks to LiteLLM.

Routes pass in plain {"role", "content"} dicts and get text back. They never learn which
provider answered, so moving to a local model is a change to the MODEL setting only.
"""

from collections.abc import AsyncIterator
from typing import TypedDict

import litellm
from litellm import CustomStreamWrapper

from app.config import get_settings


class ChatMessage(TypedDict):
    role: str  # "system", "user" or "assistant"
    content: str


async def stream_chat(
    messages: list[ChatMessage],
    model: str | None = None,
    *,
    mock_response: str | None = None,
) -> AsyncIterator[str]:
    """Yield the model's reply piece by piece as it arrives.

    `model` defaults to the MODEL setting. `mock_response` makes LiteLLM stream that text
    back without any API call, for tests and offline work.

    Provider errors (bad key, rate limit, network) are raised as LiteLLM exceptions,
    possibly after some text has already been yielded. The caller decides what to do.
    """
    response = await litellm.acompletion(
        model=model or get_settings().model,
        messages=messages,
        stream=True,
        mock_response=mock_response,
    )
    # acompletion is typed to return a full response or a stream; with stream=True it's
    # always a stream. This tells the type checker so, and fails loudly if that ever changes.
    assert isinstance(response, CustomStreamWrapper)
    async for chunk in response:
        # Some chunks carry no text (e.g. the final one, which only has finish_reason).
        text = chunk.choices[0].delta.content
        if text:
            yield text
