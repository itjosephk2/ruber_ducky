import Link from "next/link";

import type { ConversationSummary } from "@/lib/types";

// The chats on a subject or module page, newest first.
export function ChatList({ chats, empty }: { chats: ConversationSummary[]; empty: string }) {
  if (chats.length === 0) return <p className="text-sm text-zinc-500">{empty}</p>;
  return (
    <ul className="divide-y divide-zinc-200/70 dark:divide-zinc-800">
      {chats.map((c) => (
        <li key={c.id}>
          <Link
            href={`/c/${c.id}`}
            className="flex items-baseline justify-between gap-4 py-2 text-sm hover:text-zinc-500"
          >
            <span className={`truncate ${c.title ? "" : "text-zinc-500 italic"}`}>
              {c.title ?? "New conversation"}
            </span>
            <time dateTime={c.updated_at} className="shrink-0 text-xs text-zinc-400">
              {new Date(c.updated_at).toLocaleDateString(undefined, { day: "numeric", month: "short" })}
            </time>
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function SectionTitle({ children }: { children: React.ReactNode }) {
  return <h2 className="mb-2 text-sm font-medium">{children}</h2>;
}

export function DangerButton({ onClick, children }: { onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="rounded-lg px-3 py-1.5 text-sm font-medium text-red-600 ring-1 ring-red-200 hover:bg-red-50 dark:ring-red-900 dark:hover:bg-red-950/50"
    >
      {children}
    </button>
  );
}
