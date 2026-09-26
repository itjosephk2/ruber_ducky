"use client";

import { useEffect, useRef, useState } from "react";

import { ApiError } from "@/lib/api";
import { streamMessage } from "@/lib/stream";
import type { ConversationDetail, Message } from "@/lib/types";
import { useAppState } from "./AppState";
import { MessageInput } from "./MessageInput";
import { MessageList, type PendingReply } from "./MessageList";
import { ModelPicker } from "./ModelPicker";

// Within this distance of the bottom, new text keeps the view scrolled to the end.
const STICK_TO_BOTTOM_PX = 80;

export function ChatView({ conversation }: { conversation: ConversationDetail }) {
  const { modelChoices, refreshConversations } = useAppState();
  const [messages, setMessages] = useState<Message[]>(conversation.messages);
  const [pending, setPending] = useState<PendingReply | null>(null);
  const [sending, setSending] = useState(false);
  const [routing, setRouting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const abort = useRef<AbortController | null>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const stickToBottom = useRef(true);

  // Follow new text only if the reader is already at the bottom, so scrolling up to reread
  // something isn't yanked back down on every token.
  useEffect(() => {
    const el = scroller.current;
    if (el && stickToBottom.current) el.scrollTop = el.scrollHeight;
  }, [messages, pending]);

  function onScroll() {
    const el = scroller.current;
    if (el) {
      stickToBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight < STICK_TO_BOTTOM_PX;
    }
  }

  async function send(content: string) {
    const controller = new AbortController();
    abort.current = controller;
    stickToBottom.current = true;
    setSending(true);
    setError(null);
    // The reply being streamed, kept here too so Stop can keep its text.
    // (`as`: without it TypeScript decides it's always null, missing the loop's updates.)
    let current = null as PendingReply | null;

    try {
      const events = streamMessage(
        conversation.id,
        { content, models: modelChoices },
        controller.signal,
      );
      for await (const { event, data } of events) {
        switch (event) {
          case "user_message": // saved by the server: show it, and the title may be new
            setMessages((m) => [...m, data]);
            setRouting(true);
            refreshConversations();
            break;
          case "route":
            break; // who'll reply; reply_start says the same, one persona at a time
          case "reply_start":
            setRouting(false);
            current = { persona: data.persona, model: data.model, text: "" };
            setPending(current);
            break;
          case "token":
            if (current) {
              current = { ...current, text: current.text + data.text };
              setPending(current);
            }
            break;
          case "reply_end": // swap the live reply for the saved one
            current = null;
            setPending(null);
            setMessages((m) => [...m, data.message]);
            break;
          case "error":
            setError(data.detail);
            break;
          case "done":
            break;
        }
      }
    } catch (e) {
      if (controller.signal.aborted) {
        // Stopped: the server saves the partial reply as incomplete. Show it the same way
        // now; a reload will show the saved copy.
        const stopped = current;
        if (stopped) setMessages((m) => [...m, stoppedReply(stopped)]);
      } else {
        setError(e instanceof ApiError ? e.message : String(e));
      }
    } finally {
      abort.current = null;
      setPending(null);
      setRouting(false);
      setSending(false);
      refreshConversations(); // move this chat to the top of the sidebar
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div ref={scroller} onScroll={onScroll} className="flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-6 py-6">
          {messages.length === 0 && !pending ? (
            <p className="mt-16 text-center text-zinc-500">
              Ask anything to start. The Professor and the Study Buddy are both here.
            </p>
          ) : (
            <MessageList messages={messages} pending={pending} routing={routing} />
          )}
        </div>
      </div>

      <div className="border-t border-zinc-200 dark:border-zinc-800">
        <div className="mx-auto w-full max-w-3xl space-y-3 px-6 py-4">
          <ModelPicker disabled={sending} />
          {error && (
            <p
              role="alert"
              className="rounded-md bg-red-50 p-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300"
            >
              {error}
            </p>
          )}
          <MessageInput onSend={send} onStop={() => abort.current?.abort()} sending={sending} />
        </div>
      </div>
    </div>
  );
}

function stoppedReply(reply: PendingReply): Message {
  return {
    id: `stopped-${Date.now()}`,
    role: "assistant",
    persona: reply.persona,
    model: reply.model,
    content: reply.text,
    status: "incomplete",
    routed_by: null,
    route_reason: null,
    created_at: new Date().toISOString(),
  };
}
