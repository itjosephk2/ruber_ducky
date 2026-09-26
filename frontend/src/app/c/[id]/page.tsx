"use client";

import { use, useEffect, useState } from "react";

import { useAppState } from "@/components/AppState";
import { api, ApiError } from "@/lib/api";
import type { ConversationDetail } from "@/lib/types";

// One conversation. For now it shows the saved history; sending and streaming come next.
export default function ConversationPage({ params }: PageProps<"/c/[id]">) {
  const { id } = use(params);
  const { personas } = useAppState();
  // What was loaded, tagged with the id it's for: after moving to another chat, the old
  // one's data is simply ignored until the new one arrives.
  const [loaded, setLoaded] = useState<{
    id: string;
    conversation?: ConversationDetail;
    error?: string;
  } | null>(null);

  useEffect(() => {
    let cancelled = false; // ignore a slow response if the user has already moved on
    api
      .conversation(id)
      .then((conversation) => !cancelled && setLoaded({ id, conversation }))
      .catch(
        (e) =>
          !cancelled && setLoaded({ id, error: e instanceof ApiError ? e.message : String(e) }),
      );
    return () => {
      cancelled = true;
    };
  }, [id]);

  const current = loaded?.id === id ? loaded : null;
  const conversation = current?.conversation;
  const error = current?.error;

  const nameOf = (personaId: string | null) =>
    personas.find((p) => p.id === personaId)?.name ?? personaId ?? "You";

  if (error) return <p className="m-6 text-red-600">{error}</p>;
  if (!conversation) return <p className="m-6 text-zinc-500">Loading…</p>;

  return (
    <div className="mx-auto w-full max-w-3xl flex-1 px-6 py-6">
      <h1 className="mb-6 text-xl font-semibold">{conversation.title ?? "New conversation"}</h1>
      {conversation.messages.length === 0 ? (
        <p className="text-zinc-500">No messages yet.</p>
      ) : (
        <ul className="space-y-4">
          {conversation.messages.map((m) => (
            <li key={m.id}>
              <p className="text-xs font-medium text-zinc-500">{nameOf(m.persona)}</p>
              <p className="whitespace-pre-wrap">{m.content}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
