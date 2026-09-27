"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useRef, useState } from "react";

import { api, ApiError } from "@/lib/api";
import { useAppState } from "./AppState";

export function Sidebar() {
  const { conversations, refreshConversations, error } = useAppState();
  const router = useRouter();
  const pathname = usePathname();
  const [actionError, setActionError] = useState<string | null>(null);
  const [renaming, setRenaming] = useState<string | null>(null); // id of the chat being renamed

  async function rename(id: string, oldTitle: string, newTitle: string) {
    setRenaming(null);
    const title = newTitle.trim();
    if (!title || title === oldTitle) return;
    setActionError(null);
    try {
      await api.renameConversation(id, title);
      await refreshConversations();
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : String(e));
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
    <aside className="flex w-64 shrink-0 flex-col border-r border-zinc-200/70 bg-zinc-50/80 dark:border-zinc-800/70 dark:bg-zinc-950">
      <Link href="/" className="px-4 pt-5 pb-4 font-semibold tracking-tight">
        🦆 rubber-duck
      </Link>

      <div className="px-3 pb-3">
        {/* The chat itself is created when you send its first message (see the home page). */}
        <Link
          href="/"
          className="flex w-full items-center gap-2 rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm font-medium text-zinc-700 shadow-xs hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-200 dark:hover:bg-zinc-800"
        >
          <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
            <path d="M8 3v10M3 8h10" />
          </svg>
          New chat
        </Link>
      </div>

      {(error || actionError) && (
        <p className="mx-3 mb-3 rounded-lg bg-red-50 p-2 text-xs text-red-700 dark:bg-red-950 dark:text-red-300">
          {actionError ?? error}
        </p>
      )}

      <nav className="flex-1 overflow-y-auto px-2 pb-4" aria-label="Conversations">
        <p className="px-2 pt-2 pb-1.5 text-[11px] font-medium tracking-wide text-zinc-400 uppercase">
          Chats
        </p>
        {conversations.length === 0 && !error && (
          <p className="px-2 text-sm text-zinc-500">No conversations yet.</p>
        )}
        <ul className="space-y-0.5">
          {conversations.map((c) => {
            const title = c.title ?? "New conversation";
            const active = pathname === `/c/${c.id}`;
            if (renaming === c.id) {
              return (
                <li key={c.id}>
                  <RenameInput
                    initial={c.title ?? ""}
                    onDone={(value) =>
                      value === null ? setRenaming(null) : rename(c.id, c.title ?? "", value)
                    }
                  />
                </li>
              );
            }
            return (
              <li key={c.id} className="group relative">
                <Link
                  href={`/c/${c.id}`}
                  aria-current={active ? "page" : undefined}
                  onDoubleClick={(e) => {
                    e.preventDefault();
                    setRenaming(c.id);
                  }}
                  className={`block truncate rounded-lg py-1.5 pr-14 pl-2 text-sm ${
                    active
                      ? "bg-zinc-200/70 text-zinc-900 dark:bg-zinc-800 dark:text-zinc-100"
                      : "text-zinc-600 hover:bg-zinc-200/40 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800/50 dark:hover:text-zinc-100"
                  } ${c.title ? "" : "italic text-zinc-500"}`}
                >
                  {title}
                </Link>
                <div className="absolute top-1/2 right-1 flex -translate-y-1/2 opacity-0 group-hover:opacity-100 focus-within:opacity-100">
                  <button
                    type="button"
                    onClick={() => setRenaming(c.id)}
                    aria-label={`Rename ${title}`}
                    title="Rename"
                    className="rounded p-1 text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100"
                  >
                    <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
                      <path d="M11 2.5 13.5 5 6 12.5H3.5V10z" />
                    </svg>
                  </button>
                  <button
                    type="button"
                    onClick={() => remove(c.id, title)}
                    aria-label={`Delete ${title}`}
                    title="Delete"
                    className="rounded p-1 text-zinc-400 hover:text-red-600"
                  >
                    <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden>
                      <path d="M4 4l8 8M12 4l-8 8" />
                    </svg>
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      </nav>
    </aside>
  );
}

// Editing a chat's title in place: Enter or clicking away saves, Escape cancels (null).
function RenameInput({
  initial,
  onDone,
}: {
  initial: string;
  onDone: (value: string | null) => void;
}) {
  const [value, setValue] = useState(initial);
  const done = useRef(false); // Enter/Escape then blur would otherwise finish twice

  function finish(result: string | null) {
    if (done.current) return;
    done.current = true;
    onDone(result);
  }

  return (
    <input
      aria-label="Chat name"
      value={value}
      maxLength={200}
      autoFocus
      onFocus={(e) => e.currentTarget.select()}
      onChange={(e) => setValue(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter" && !e.nativeEvent.isComposing) finish(value);
        if (e.key === "Escape") finish(null);
      }}
      onBlur={() => finish(value)}
      className="block w-full rounded-lg bg-white px-2 py-1.5 text-sm ring-1 ring-zinc-300 focus:ring-zinc-500 focus:outline-none dark:bg-zinc-900 dark:ring-zinc-700 dark:focus:ring-zinc-500"
    />
  );
}
