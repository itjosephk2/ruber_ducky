"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { api, errorMessage } from "@/lib/api";
import type { Place } from "@/lib/types";
import { useAppState } from "./AppState";
import { MessageInput } from "./MessageInput";
import { ModelPicker } from "./ModelPicker";

// The message box that starts a new chat: loose (home page), or in a subject or module.
// Sending creates the conversation, then its page sends the message (see
// takeFirstMessage in AppState).
export function StartChat({
  place = {},
  placeholder,
  autoFocus = false,
}: {
  place?: Place;
  placeholder?: string;
  autoFocus?: boolean;
}) {
  const { refreshSidebar, setFirstMessage } = useAppState();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function start(content: string) {
    setBusy(true);
    setError(null);
    try {
      const conversation = await api.createConversation(place);
      setFirstMessage(conversation.id, content);
      await refreshSidebar();
      router.push(`/c/${conversation.id}`);
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2">
      {error && <ErrorNote>{error}</ErrorNote>}
      <MessageInput onSend={start} sending={busy} autoFocus={autoFocus} placeholder={placeholder} />
      <ModelPicker disabled={busy} />
    </div>
  );
}

export function ErrorNote({ children }: { children: React.ReactNode }) {
  return (
    <p
      role="alert"
      className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950/60 dark:text-red-300"
    >
      {children}
    </p>
  );
}
