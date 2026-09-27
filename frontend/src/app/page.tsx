"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { useAppState } from "@/components/AppState";
import { MessageInput } from "@/components/MessageInput";
import { ModelPicker } from "@/components/ModelPicker";
import { api, ApiError } from "@/lib/api";
import { personaStyle } from "@/lib/personas";

// A new chat: just the message box. Sending creates the conversation, then its page
// sends the message (see takeFirstMessage in AppState).
export default function Home() {
  const { personas, refreshConversations, setFirstMessage } = useAppState();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function start(content: string) {
    setBusy(true);
    setError(null);
    try {
      const conversation = await api.createConversation();
      setFirstMessage(conversation.id, content);
      await refreshConversations();
      router.push(`/c/${conversation.id}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
      setBusy(false);
    }
  }

  return (
    // Two equal flex-1 halves around the message box and model picker keep them centred.
    <div className="mx-auto flex w-full max-w-3xl flex-1 flex-col px-6">
      <div className="flex flex-1 flex-col justify-end pb-8">
        <h1 className="text-center text-3xl font-semibold tracking-tight">
          What are we studying? 🦆
        </h1>
        <p className="mt-3 text-center text-zinc-500">
          Two tutors in one chat. Write{" "}
          <code className="rounded bg-zinc-100 px-1 font-mono text-sm dark:bg-zinc-800">
            @prof
          </code>{" "}
          or{" "}
          <code className="rounded bg-zinc-100 px-1 font-mono text-sm dark:bg-zinc-800">
            @buddy
          </code>{" "}
          to choose who answers, or let the app pick.
        </p>
      </div>

      <div className="space-y-2">
        {error && (
          <p
            role="alert"
            className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950/60 dark:text-red-300"
          >
            {error}
          </p>
        )}
        <MessageInput onSend={start} sending={busy} autoFocus />
        <ModelPicker disabled={busy} />
      </div>

      <div className="flex-1 pt-10">
        <ul className="grid gap-3 sm:grid-cols-2">
          {personas.map((p) => (
            <li key={p.id} className="flex gap-3">
              <span
                aria-hidden
                className={`mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${personaStyle(p.id).avatar}`}
              >
                {p.name.charAt(0).toUpperCase()}
              </span>
              <div>
                <p className="text-sm font-medium">{p.name}</p>
                <p className="text-sm text-zinc-500">{p.description}</p>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
