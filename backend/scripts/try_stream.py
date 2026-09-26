"""Stream one reply from a persona in the terminal, with no web server involved.

Run from backend/:

    uv run python -m scripts.try_stream professor "What is a derivative?"
    uv run python -m scripts.try_stream study_buddy "Quiz me on photosynthesis" --mock

--mock streams a canned reply through LiteLLM without an API call or key.
"""

import argparse
import asyncio
import sys
import time

from app.config import get_settings
from app.llm import ChatMessage, stream_chat
from app.model_catalog import MODELS, get_model
from app.personas import PERSONAS


async def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("persona", choices=sorted(PERSONAS))
    parser.add_argument("message")
    parser.add_argument(
        "--model", choices=sorted(MODELS), help="model id (default: the persona's model)"
    )
    parser.add_argument("--mock", action="store_true", help="fake the reply, no API call")
    args = parser.parse_args()

    # argparse already rejected unknown ids (choices=...), so this lookup can't miss.
    persona = PERSONAS[args.persona]
    # The system prompt is added at call time, exactly as the chat endpoint will do it.
    messages: list[ChatMessage] = [
        {"role": "system", "content": persona.system_prompt},
        {"role": "user", "content": args.message},
    ]
    mock = None
    if args.mock:
        mock = f"This is a mocked reply from the {persona.name}. No API call was made."

    start = time.perf_counter()
    first_token_at = None
    pieces = 0
    model = get_model(args.model or persona.model or get_settings().default_model)
    print(f"[{persona.name} on {model.name}]", file=sys.stderr)
    async for text in stream_chat(messages, model, mock_response=mock):
        if first_token_at is None:
            first_token_at = time.perf_counter()
        pieces += 1
        print(text, end="", flush=True)  # flush, or the terminal buffers and hides the streaming
    end = time.perf_counter()

    print(file=sys.stderr)
    if first_token_at is not None:
        first = first_token_at - start
        total = end - start
        print(
            f"\n[{pieces} chunks | first token after {first:.2f}s | total {total:.2f}s]",
            file=sys.stderr,
        )


if __name__ == "__main__":
    asyncio.run(main())
