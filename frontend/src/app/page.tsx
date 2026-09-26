"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { useAppState } from "@/components/AppState";
import { api, ApiError } from "@/lib/api";

export default function Home() {
  const { personas, refreshConversations } = useAppState();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function start() {
    setBusy(true);
    setError(null);
    try {
      const conversation = await api.createConversation();
      await refreshConversations();
      router.push(`/c/${conversation.id}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-1 flex-col justify-center gap-8 px-6 py-12">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Study with two tutors 🦆</h1>
        <p className="mt-3 text-zinc-600 dark:text-zinc-400">
          Both take part in every chat. Write <code className="font-mono">@prof</code> or{" "}
          <code className="font-mono">@buddy</code> to choose who answers, or mention both. With
          no mention, the app picks whoever fits your message best.
        </p>
      </div>

      <ul className="grid gap-3 sm:grid-cols-2">
        {personas.map((p) => (
          <li
            key={p.id}
            className="rounded-xl border border-zinc-200 p-4 dark:border-zinc-800"
          >
            <p className="font-medium">{p.name}</p>
            <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">{p.description}</p>
          </li>
        ))}
      </ul>

      <div>
        <button
          type="button"
          onClick={start}
          disabled={busy}
          className="rounded-lg bg-zinc-900 px-5 py-2.5 font-medium text-white hover:bg-zinc-700 disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
        >
          Start a chat
        </button>
        {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
      </div>
    </div>
  );
}
