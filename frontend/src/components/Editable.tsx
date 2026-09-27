"use client";

import { useState } from "react";

import { errorMessage } from "@/lib/api";
import { InlineInput } from "./InlineInput";

// A page title you can click to rename.
export function EditableTitle({
  value,
  label,
  onSave,
}: {
  value: string;
  label: string;
  onSave: (value: string) => Promise<void>;
}) {
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function done(next: string | null) {
    setEditing(false);
    const name = next?.trim();
    if (!name || name === value) return;
    try {
      await onSave(name);
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <div>
      {editing ? (
        <InlineInput
          initial={value}
          label={label}
          maxLength={100}
          onDone={done}
          className="text-2xl font-semibold"
        />
      ) : (
        <h1 className="group flex items-center gap-2 text-2xl font-semibold tracking-tight">
          <span>{value}</span>
          <button
            type="button"
            onClick={() => setEditing(true)}
            aria-label={`Rename ${value}`}
            title="Rename"
            className="rounded p-1 text-zinc-400 opacity-0 group-hover:opacity-100 hover:text-zinc-900 focus:opacity-100 dark:hover:text-zinc-100"
          >
            <PencilIcon />
          </button>
        </h1>
      )}
      {error && <p className="mt-1 text-sm text-red-600">{error}</p>}
    </div>
  );
}

// A brief the tutors read: edit freely, then Save.
export function BriefEditor({
  value,
  placeholder,
  onSave,
}: {
  value: string;
  placeholder: string;
  onSave: (value: string) => Promise<void>;
}) {
  const [draft, setDraft] = useState(value);
  const [state, setState] = useState<"idle" | "saving" | "saved">("idle");
  const [error, setError] = useState<string | null>(null);
  const dirty = draft.trim() !== value;

  async function save() {
    setState("saving");
    setError(null);
    try {
      await onSave(draft.trim());
      setState("saved");
    } catch (e) {
      setError(errorMessage(e));
      setState("idle");
    }
  }

  return (
    <div>
      <label className="text-sm font-medium" htmlFor="brief">
        Brief{" "}
        <span className="font-normal text-zinc-500">
          · the tutors read this in every chat here
        </span>
      </label>
      <textarea
        id="brief"
        value={draft}
        onChange={(e) => {
          setDraft(e.target.value);
          setState("idle");
        }}
        placeholder={placeholder}
        maxLength={4000}
        rows={3}
        className="mt-1.5 block max-h-72 min-h-20 w-full resize-y rounded-xl bg-white px-3 py-2 text-sm ring-1 ring-zinc-200 [field-sizing:content] placeholder:text-zinc-400 focus:ring-zinc-400 focus:outline-none dark:bg-zinc-900 dark:ring-zinc-800 dark:focus:ring-zinc-600"
      />
      <div className="mt-2 flex items-center gap-3 text-sm">
        {dirty && (
          <>
            <button
              type="button"
              onClick={save}
              disabled={state === "saving"}
              className="rounded-lg bg-zinc-900 px-3 py-1.5 font-medium text-white hover:bg-zinc-700 disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
            >
              Save brief
            </button>
            <button
              type="button"
              onClick={() => setDraft(value)}
              className="text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100"
            >
              Discard
            </button>
          </>
        )}
        {!dirty && state === "saved" && (
          <span className="text-zinc-500">Saved</span>
        )}
        {error && <span className="text-red-600">{error}</span>}
      </div>
    </div>
  );
}

export function PencilIcon() {
  return (
    <svg
      viewBox="0 0 16 16"
      className="size-3.5"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      <path d="M11 2.5 13.5 5 6 12.5H3.5V10z" />
    </svg>
  );
}
