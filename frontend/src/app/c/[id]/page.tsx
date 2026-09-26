"use client";

import { use, useEffect, useState } from "react";

import { ChatView } from "@/components/ChatView";
import { api, ApiError } from "@/lib/api";
import type { ConversationDetail } from "@/lib/types";

// One conversation: loads its history, then hands over to the live chat.
export default function ConversationPage({ params }: PageProps<"/c/[id]">) {
  const { id } = use(params);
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

  if (error) return <p className="m-6 text-red-600">{error}</p>;
  if (!conversation) return <p className="m-6 text-zinc-500">Loading…</p>;

  // key: switching chats starts a fresh ChatView instead of reusing the old one's state.
  return <ChatView key={conversation.id} conversation={conversation} />;
}
