"use client";

import { useRef, useState, type FormEvent, type KeyboardEvent } from "react";

// Shortcuts shown under the input; clicking one adds the mention to the message.
const MENTIONS = [
  { text: "@prof", hint: "Professor answers" },
  { text: "@buddy", hint: "Study Buddy answers" },
];

export function MessageInput({
  onSend,
  onStop,
  sending,
}: {
  onSend: (content: string) => void;
  onStop: () => void;
  sending: boolean; // a reply is streaming: show Stop instead of Send
}) {
  const [text, setText] = useState("");
  const textarea = useRef<HTMLTextAreaElement>(null);
  const canSend = !sending && text.trim().length > 0;

  function submit(e?: FormEvent) {
    e?.preventDefault();
    if (!canSend) return;
    onSend(text.trim());
    setText("");
  }

  // Enter sends; Shift+Enter adds a new line. Ignore Enter while an IME is composing
  // (e.g. typing Japanese), where it confirms the characters instead.
  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit();
    }
  }

  function addMention(mention: string) {
    setText((current) =>
      current.includes(mention) ? current : `${mention} ${current}`.trimEnd() + " ",
    );
    textarea.current?.focus();
  }

  return (
    <form onSubmit={submit}>
      <div className="flex items-end gap-2">
        <label htmlFor="message" className="sr-only">
          Message
        </label>
        <textarea
          id="message"
          ref={textarea}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKeyDown}
          rows={2}
          placeholder="Ask something… use @prof or @buddy to choose who answers"
          className="flex-1 resize-none rounded-xl border border-zinc-300 bg-white px-3 py-2 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-900"
        />
        {sending ? (
          <button
            type="button"
            onClick={onStop}
            className="rounded-xl border border-zinc-300 px-4 py-2.5 font-medium hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
          >
            Stop
          </button>
        ) : (
          <button
            type="submit"
            disabled={!canSend}
            className="rounded-xl bg-zinc-900 px-4 py-2.5 font-medium text-white hover:bg-zinc-700 disabled:opacity-40 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
          >
            Send
          </button>
        )}
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-zinc-500">
        {MENTIONS.map((m) => (
          <button
            key={m.text}
            type="button"
            onClick={() => addMention(m.text)}
            title={m.hint}
            className="rounded-full border border-zinc-300 px-2 py-0.5 font-mono hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
          >
            {m.text}
          </button>
        ))}
        <span>No mention: the app picks who answers. Mention both for two replies.</span>
      </div>
    </form>
  );
}
