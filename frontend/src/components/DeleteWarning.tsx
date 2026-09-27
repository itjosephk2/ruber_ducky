"use client";

import { useState } from "react";

import { errorMessage } from "@/lib/api";
import type { Contains } from "@/lib/types";
import { Dialog } from "./Dialog";
import { ErrorNote } from "./StartChat";

// The warning before deleting a subject or module, which deletes everything inside it.
// It lists exactly what will go (counted by the backend), and the safe choice,
// "Restructure first", is the default button, so Enter can't delete anything.
export function DeleteWarning({
  kind,
  name,
  contains,
  onDelete,
  onClose,
}: {
  kind: "subject" | "module";
  name: string;
  contains: Contains;
  onDelete: () => Promise<void>;
  onClose: () => void; // also "Restructure first": you're already on its page
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      await onDelete();
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  return (
    <Dialog title={`Delete “${name}”?`} onClose={onClose}>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        {describe(kind, contains)}
      </p>
      <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
        To keep some chats, choose <strong>Restructure first</strong> and use{" "}
        <em>Move to…</em> on them.
      </p>
      {error && (
        <div className="mt-3">
          <ErrorNote>{error}</ErrorNote>
        </div>
      )}
      <div className="mt-5 flex justify-end gap-2">
        <button
          type="button"
          autoFocus
          onClick={onClose}
          className="rounded-lg px-3 py-2 text-sm font-medium ring-1 ring-zinc-300 hover:bg-zinc-100 dark:ring-zinc-700 dark:hover:bg-zinc-800"
        >
          Restructure first
        </button>
        <button
          type="button"
          onClick={confirm}
          disabled={busy}
          className="rounded-lg bg-red-600 px-3 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
        >
          Delete everything
        </button>
      </div>
    </Dialog>
  );
}

function describe(kind: "subject" | "module", contains: Contains): string {
  const parts = [
    kind === "module" ? "its syllabus" : null,
    count(contains.modules, "module"),
    count(contains.chats, "chat"),
  ].filter(Boolean) as string[];
  const what = parts.length
    ? `This deletes ${list(parts)}.`
    : `This ${kind} is empty.`;
  return `${what} This can't be undone.`;
}

function count(n: number, noun: string): string | null {
  return n === 0 ? null : `${n} ${noun}${n === 1 ? "" : "s"}`;
}

function list(parts: string[]): string {
  return parts.length === 1
    ? parts[0]
    : `${parts.slice(0, -1).join(", ")} and ${parts[parts.length - 1]}`;
}
