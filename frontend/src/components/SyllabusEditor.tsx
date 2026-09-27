"use client";

import { useState } from "react";

import { errorMessage } from "@/lib/api";
import type { SyllabusTopic, SyllabusTopicInput } from "@/lib/types";

// A topic being edited. `key` keeps React's inputs attached to the right topic while
// topics are added, removed and reordered.
interface Draft {
  key: string;
  title: string;
  outcomes: string;
}

let nextKey = 0;
const draftOf = (t: { title: string; outcomes: string | null }): Draft => ({
  key: `t${nextKey++}`,
  title: t.title,
  outcomes: t.outcomes ?? "",
});

// The module's syllabus: edit the list as it should look, then Save sends it in one go
// (PUT replaces the whole syllabus), so adding, removing and reordering are all the same.
export function SyllabusEditor({
  topics,
  onSave,
}: {
  topics: SyllabusTopic[];
  onSave: (topics: SyllabusTopicInput[]) => Promise<void>;
}) {
  const [drafts, setDrafts] = useState<Draft[]>(() => topics.map(draftOf));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const cleaned: SyllabusTopicInput[] = drafts
    .filter((d) => d.title.trim())
    .map((d) => ({ title: d.title.trim(), outcomes: d.outcomes.trim() || null }));
  const dirty =
    JSON.stringify(cleaned) !==
    JSON.stringify(topics.map((t) => ({ title: t.title, outcomes: t.outcomes })));

  function update(i: number, changes: Partial<Draft>) {
    setDrafts((ds) => ds.map((d, j) => (j === i ? { ...d, ...changes } : d)));
  }

  function move(i: number, by: number) {
    setDrafts((ds) => {
      const next = [...ds];
      [next[i], next[i + by]] = [next[i + by], next[i]];
      return next;
    });
  }

  async function save() {
    setSaving(true);
    setError(null);
    try {
      await onSave(cleaned);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSaving(false);
    }
  }

  return (
    <section>
      <h2 className="text-sm font-medium">
        Syllabus{" "}
        <span className="font-normal text-zinc-500">
          · module chats follow it, in this order
        </span>
      </h2>

      {drafts.length === 0 ? (
        <p className="mt-2 text-sm text-zinc-500">
          No topics yet. Without a syllabus, the tutors keep to the module&apos;s name and brief.
        </p>
      ) : (
        <ol className="mt-2 space-y-2">
          {drafts.map((d, i) => (
            <li
              key={d.key}
              className="flex gap-3 rounded-xl bg-zinc-50 p-3 ring-1 ring-zinc-200/70 dark:bg-zinc-900 dark:ring-zinc-800"
            >
              <span className="w-5 shrink-0 pt-1.5 text-right text-sm text-zinc-400 tabular-nums">
                {i + 1}.
              </span>
              <div className="min-w-0 flex-1 space-y-1.5">
                <input
                  aria-label={`Topic ${i + 1} title`}
                  value={d.title}
                  maxLength={200}
                  placeholder="Topic, e.g. Pointers and addresses"
                  onChange={(e) => update(i, { title: e.target.value })}
                  className="block w-full rounded-lg bg-white px-2.5 py-1.5 text-sm font-medium ring-1 ring-zinc-200 focus:ring-zinc-400 focus:outline-none dark:bg-zinc-950 dark:ring-zinc-800"
                />
                <textarea
                  aria-label={`Topic ${i + 1} learning outcomes`}
                  value={d.outcomes}
                  maxLength={2000}
                  rows={1}
                  placeholder="Learning outcomes (optional), e.g. trace a double pointer"
                  onChange={(e) => update(i, { outcomes: e.target.value })}
                  className="block max-h-40 w-full resize-none rounded-lg bg-white px-2.5 py-1.5 text-sm ring-1 ring-zinc-200 [field-sizing:content] placeholder:text-zinc-400 focus:ring-zinc-400 focus:outline-none dark:bg-zinc-950 dark:ring-zinc-800"
                />
              </div>
              <div className="flex shrink-0 flex-col gap-0.5">
                <IconButton label={`Move topic ${i + 1} up`} disabled={i === 0} onClick={() => move(i, -1)}>
                  <path d="M4 10l4-4 4 4" />
                </IconButton>
                <IconButton
                  label={`Move topic ${i + 1} down`}
                  disabled={i === drafts.length - 1}
                  onClick={() => move(i, 1)}
                >
                  <path d="M4 6l4 4 4-4" />
                </IconButton>
                <IconButton
                  label={`Remove topic ${i + 1}`}
                  onClick={() => setDrafts((ds) => ds.filter((_, j) => j !== i))}
                  danger
                >
                  <path d="M4.5 4.5l7 7M11.5 4.5l-7 7" />
                </IconButton>
              </div>
            </li>
          ))}
        </ol>
      )}

      <div className="mt-3 flex items-center gap-3 text-sm">
        <button
          type="button"
          onClick={() => setDrafts((ds) => [...ds, draftOf({ title: "", outcomes: null })])}
          className="rounded-lg px-3 py-1.5 font-medium ring-1 ring-zinc-300 hover:bg-zinc-100 dark:ring-zinc-700 dark:hover:bg-zinc-800"
        >
          + Add topic
        </button>
        {dirty && (
          <>
            <button
              type="button"
              onClick={save}
              disabled={saving}
              className="rounded-lg bg-zinc-900 px-3 py-1.5 font-medium text-white hover:bg-zinc-700 disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
            >
              Save syllabus
            </button>
            <button
              type="button"
              onClick={() => setDrafts(topics.map(draftOf))}
              className="text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100"
            >
              Discard
            </button>
          </>
        )}
        {error && <span className="text-red-600">{error}</span>}
      </div>
    </section>
  );
}

function IconButton({
  label,
  onClick,
  disabled = false,
  danger = false,
  children,
}: {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  danger?: boolean;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={onClick}
      disabled={disabled}
      className={`rounded p-1 text-zinc-400 disabled:opacity-30 ${
        danger ? "hover:text-red-600" : "hover:text-zinc-900 dark:hover:text-zinc-100"
      }`}
    >
      <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        {children}
      </svg>
    </button>
  );
}
