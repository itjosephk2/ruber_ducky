"use client";

import { useState } from "react";

import { ApiError } from "@/lib/api";
import { streamMessage } from "@/lib/stream";
import type { ConversationDetail, Message } from "@/lib/types";
import { useAppState } from "./AppState";
import { MessageInput } from "./MessageInput";
import { MessageList, type PendingReply } from "./MessageList";

export function ChatView({ conversation }: { conversation: ConversationDetail }) {
  const { modelChoices, refreshConversations } = useAppState();
  const [messages, setMessages] = useState<Message[]>(conversation.messages);
  const [pending, setPending] = useState<PendingReply | null>(null);
  const [sending, setSending] = useState(false);
  const [routing, setRouting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function send(content: string) {
    setSending(true);
    setError(null);
    try {
      const events = streamMessage(conversation.id, { content, models: modelChoices });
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
            setPending({ persona: data.persona, model: data.model, text: "" });
            break;
          case "token":
            setPending((p) => p && { ...p, text: p.text + data.text });
            break;
          case "reply_end": // swap the live reply for the saved one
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
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setPending(null);
      setRouting(false);
      setSending(false);
      refreshConversations(); // move this chat to the top of the sidebar
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex-1 overflow-y-auto">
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
        <div className="mx-auto w-full max-w-3xl px-6 py-4">
          {error && (
            <p role="alert" className="mb-3 rounded-md bg-red-50 p-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">
              {error}
            </p>
          )}
          <MessageInput onSend={send} disabled={sending} />
        </div>
      </div>
    </div>
  );
}
