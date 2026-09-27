"use client";

import { useState } from "react";

import { api, errorMessage } from "@/lib/api";
import type { ConversationSummary, Place } from "@/lib/types";
import { useAppState } from "./AppState";
import { Dialog } from "./Dialog";
import { ErrorNote } from "./StartChat";

// "Move to…": every place a chat can live, with its current one marked.
export function MoveDialog({
  chat,
  onClose,
}: {
  chat: ConversationSummary;
  onClose: () => void;
}) {
  const { subjects, refreshSidebar } = useAppState();
  const [error, setError] = useState<string | null>(null);

  async function move(place: Place) {
    setError(null);
    try {
      await api.moveConversation(chat.id, place);
      await refreshSidebar();
      onClose();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  const isHere = (place: Place) =>
    (place.subject_id ?? null) === chat.subject_id &&
    (place.module_id ?? null) === chat.module_id;
  const option = (place: Place, label: string, indent = false) => (
    <Option
      key={place.module_id ?? place.subject_id ?? "loose"}
      label={label}
      indent={indent}
      here={isHere(place)}
      onPick={() => move(place)}
    />
  );

  return (
    <Dialog
      title={`Move “${chat.title ?? "New conversation"}”`}
      onClose={onClose}
    >
      {error && (
        <div className="mb-2">
          <ErrorNote>{error}</ErrorNote>
        </div>
      )}
      <ul className="-mx-2 max-h-80 space-y-0.5 overflow-y-auto">
        {option({}, "No subject (loose chat)")}
        {subjects.map((s) => (
          <li key={s.id}>
            <ul className="space-y-0.5">
              {option({ subject_id: s.id }, `${s.name} · general`)}
              {s.modules.map((m) =>
                option({ subject_id: s.id, module_id: m.id }, m.name, true),
              )}
            </ul>
          </li>
        ))}
      </ul>
      {subjects.length === 0 && (
        <p className="mt-2 text-sm text-zinc-500">
          Create a subject in the sidebar to move chats into it.
        </p>
      )}
      <div className="mt-4 flex justify-end">
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg px-3 py-2 text-sm font-medium ring-1 ring-zinc-300 hover:bg-zinc-100 dark:ring-zinc-700 dark:hover:bg-zinc-800"
        >
          Cancel
        </button>
      </div>
    </Dialog>
  );
}

function Option({
  label,
  indent,
  here,
  onPick,
}: {
  label: string;
  indent: boolean;
  here: boolean;
  onPick: () => void;
}) {
  return (
    <li>
      <button
        type="button"
        disabled={here}
        onClick={onPick}
        className={`flex w-full items-center justify-between rounded-lg py-1.5 pr-2 text-left text-sm hover:bg-zinc-100 disabled:cursor-default disabled:hover:bg-transparent dark:hover:bg-zinc-800 ${
          indent ? "pl-6" : "pl-2"
        } ${here ? "text-zinc-400" : ""}`}
      >
        <span className="truncate">{label}</span>
        {here && <span className="text-xs">current</span>}
      </button>
    </li>
  );
}
