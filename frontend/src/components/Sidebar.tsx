"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";

import { api, ApiError } from "@/lib/api";
import { useAppState } from "./AppState";

export function Sidebar() {
  const { conversations, refreshConversations, error } = useAppState();
  const router = useRouter();
  const pathname = usePathname();
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  async function newChat() {
    setBusy(true);
    setActionError(null);
    try {
      const conversation = await api.createConversation();
      await refreshConversations();
      router.push(`/c/${conversation.id}`);
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string, title: string) {
    if (!window.confirm(`Delete "${title}"? This can't be undone.`)) return;
    setActionError(null);
    try {
      await api.deleteConversation(id);
      await refreshConversations();
      if (pathname === `/c/${id}`) router.push("/");
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : String(e));
    }
  }

  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-zinc-200 bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900">
      <Link href="/" className="px-4 pt-4 pb-3 text-lg font-semibold tracking-tight">
        🦆 rubber-duck
      </Link>

      <div className="px-3 pb-3">
        <button
          type="button"
          onClick={newChat}
          disabled={busy}
          className="w-full rounded-lg bg-zinc-900 px-3 py-2 text-sm font-medium text-white hover:bg-zinc-700 disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
        >
          + New chat
        </button>
      </div>

      {(error || actionError) && (
        <p className="mx-3 mb-3 rounded-md bg-red-50 p-2 text-xs text-red-700 dark:bg-red-950 dark:text-red-300">
          {actionError ?? error}
        </p>
      )}

      <nav className="flex-1 overflow-y-auto px-2 pb-4" aria-label="Conversations">
        {conversations.length === 0 && !error && (
          <p className="px-2 text-sm text-zinc-500">No conversations yet.</p>
        )}
        <ul className="space-y-0.5">
          {conversations.map((c) => {
            const title = c.title ?? "New conversation";
            const active = pathname === `/c/${c.id}`;
            return (
              <li key={c.id} className="group relative">
                <Link
                  href={`/c/${c.id}`}
                  aria-current={active ? "page" : undefined}
                  className={`block truncate rounded-md py-2 pr-8 pl-2 text-sm ${
                    active
                      ? "bg-zinc-200 font-medium dark:bg-zinc-800"
                      : "text-zinc-700 hover:bg-zinc-100 dark:text-zinc-300 dark:hover:bg-zinc-800/60"
                  } ${c.title ? "" : "italic text-zinc-500"}`}
                >
                  {title}
                </Link>
                <button
                  type="button"
                  onClick={() => remove(c.id, title)}
                  aria-label={`Delete ${title}`}
                  title="Delete"
                  className="absolute top-1/2 right-1 -translate-y-1/2 rounded px-1.5 text-zinc-400 opacity-0 group-hover:opacity-100 hover:text-red-600 focus:opacity-100"
                >
                  ×
                </button>
              </li>
            );
          })}
        </ul>
      </nav>
    </aside>
  );
}
