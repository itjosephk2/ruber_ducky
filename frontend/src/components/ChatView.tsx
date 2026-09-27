"use client";

import Link from "next/link";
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
  const { modelChoices, refreshConversations, takeFirstMessage } = useAppState();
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

  // Arrived from the home page with a first message: send it now.
  useEffect(() => {
    const first = takeFirstMessage(conversation.id);
    if (first) send(first);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, on arrival
  }, []);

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
          case "title": // the chat has been named: show it in the sidebar
            refreshConversations();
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
      <Breadcrumb conversationId={conversation.id} />
      <div ref={scroller} onScroll={onScroll} className="flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-6 pt-10 pb-6">
          {messages.length === 0 && !pending ? (
            <div className="mt-24 text-center">
              <p className="text-2xl font-semibold tracking-tight">What are we studying?</p>
              <p className="mt-2 text-zinc-500">
                The Professor and the Study Buddy are both here.
              </p>
            </div>
          ) : (
            <MessageList messages={messages} pending={pending} routing={routing} />
          )}
        </div>
      </div>

      <div className="relative">
        {/* Fades the messages out as they scroll under the composer. */}
        <div className="pointer-events-none absolute inset-x-0 -top-8 h-8 bg-gradient-to-t from-background to-transparent" />
        <div className="mx-auto w-full max-w-3xl space-y-2 px-6 pb-5">
          {error && (
            <p
              role="alert"
              className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950/60 dark:text-red-300"
            >
              {error}
            </p>
          )}
          <MessageInput onSend={send} onStop={() => abort.current?.abort()} sending={sending} />
          <ModelPicker disabled={sending} />
        </div>
      </div>
    </div>
  );
}

// Where the chat lives, e.g. "Physics › Cosmology", linking to each page. Read from the
// sidebar's data, so it follows the chat when it's moved.
function Breadcrumb({ conversationId }: { conversationId: string }) {
  const { conversations, subjects } = useAppState();
  const chat = conversations.find((c) => c.id === conversationId);
  const subject = subjects.find((s) => s.id === chat?.subject_id);
  if (!subject) return null;
  const studyModule = subject.modules.find((m) => m.id === chat?.module_id);

  const link = "hover:text-zinc-900 dark:hover:text-zinc-100";
  return (
    <nav aria-label="Breadcrumb" className="mx-auto w-full max-w-3xl px-6 pt-4 text-sm text-zinc-500">
      <Link href={`/s/${subject.id}`} className={link}>
        {subject.name}
      </Link>
      {studyModule && (
        <>
          <span className="mx-1.5 text-zinc-300 dark:text-zinc-600">›</span>
          <Link href={`/m/${studyModule.id}`} className={link}>
            {studyModule.name}
          </Link>
        </>
      )}
    </nav>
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
