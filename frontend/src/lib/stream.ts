// Reads the chat endpoint's Server-Sent Events stream.
//
// The browser's EventSource only does GET, and sending a message is a POST, so this reads
// the response body by hand: bytes -> text -> blocks separated by a blank line -> events.

import { API_URL, ApiError, errorDetail } from "./api";
import type { Message, ModelChoices, RoutedBy } from "./types";

// One event per server-side `_sse(...)` call in backend/app/routers/conversations.py.
export type StreamEvent =
  | { event: "user_message"; data: Message }
  | { event: "route"; data: { personas: string[]; routed_by: RoutedBy; reason: string } }
  | { event: "reply_start"; data: { persona: string; model: string } }
  | { event: "token"; data: { text: string } }
  | { event: "reply_end"; data: { message: Message } }
  | { event: "error"; data: { detail: string } }
  | { event: "title"; data: { title: string } }
  | { event: "done"; data: Record<string, never> };

export async function* streamMessage(
  conversationId: string,
  body: { content: string; models: ModelChoices },
  signal?: AbortSignal,
): AsyncGenerator<StreamEvent> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/conversations/${conversationId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal, // aborting (the Stop button) closes the connection; the server saves what it has
    });
  } catch (e) {
    if (signal?.aborted) throw e;
    throw new ApiError(`Can't reach the backend at ${API_URL}. Is it running?`, null);
  }
  if (!response.ok || !response.body) {
    throw new ApiError(await errorDetail(response), response.status);
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    // A network chunk can end mid-event, so only complete blocks are parsed; the rest
    // waits in the buffer for the next chunk.
    let end: number;
    while ((end = buffer.indexOf("\n\n")) !== -1) {
      const event = parseBlock(buffer.slice(0, end));
      buffer = buffer.slice(end + 2);
      if (event) yield event;
    }
  }
}

// "event: token\ndata: {...}" -> { event: "token", data: {...} }
function parseBlock(block: string): StreamEvent | null {
  let event = "";
  let data = "";
  for (const line of block.split("\n")) {
    if (line.startsWith("event: ")) event = line.slice(7);
    else if (line.startsWith("data: ")) data += line.slice(6);
  }
  if (!event || !data) return null;
  return { event, data: JSON.parse(data) } as StreamEvent;
}
