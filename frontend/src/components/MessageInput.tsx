"use client";

import { useRef, useState, type FormEvent, type KeyboardEvent } from "react";

// Shortcuts shown in the composer; clicking one adds the mention to the message.
const MENTIONS = [
  { text: "@prof", hint: "Professor answers" },
  { text: "@buddy", hint: "Study Buddy answers" },
];

export function MessageInput({
  onSend,
  onStop,
  sending,
  autoFocus = false,
  placeholder = "Ask something…",
}: {
  onSend: (content: string) => void;
  onStop?: () => void; // without it, Send just stays disabled while sending
  sending: boolean; // a reply is streaming: show Stop instead of Send
  autoFocus?: boolean;
  placeholder?: string;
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
    <form
      onSubmit={submit}
      className="rounded-2xl border border-zinc-200 bg-white shadow-sm transition-colors focus-within:border-zinc-400 dark:border-zinc-800 dark:bg-zinc-900 dark:focus-within:border-zinc-600"
    >
      <label htmlFor="message" className="sr-only">
        Message
      </label>
      {/* field-sizing-content: the box grows with the text, up to max-h. */}
      <textarea
        id="message"
        ref={textarea}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={onKeyDown}
        rows={1}
        autoFocus={autoFocus}
        placeholder={placeholder}
        className="block max-h-48 min-h-12 w-full resize-none bg-transparent px-4 pt-3.5 pb-1 [field-sizing:content] placeholder:text-zinc-400 focus:outline-none"
      />
      <div className="flex items-center gap-1.5 px-2.5 pb-2.5">
        {MENTIONS.map((m) => (
          <button
            key={m.text}
            type="button"
            onClick={() => addMention(m.text)}
            title={`${m.hint}. With no mention, the app picks who answers.`}
            className="rounded-md px-2 py-1 font-mono text-xs text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
          >
            {m.text}
          </button>
        ))}
        <div className="flex-1" />
        {sending && onStop ? (
          <button
            type="button"
            onClick={onStop}
            aria-label="Stop"
            title="Stop"
            className="flex size-8 items-center justify-center rounded-lg bg-zinc-900 text-white hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
          >
            <span className="size-2.5 rounded-[2px] bg-current" />
          </button>
        ) : (
          <button
            type="submit"
            disabled={!canSend}
            aria-label="Send"
            title="Send (Enter)"
            className="flex size-8 items-center justify-center rounded-lg bg-zinc-900 text-white hover:bg-zinc-700 disabled:bg-zinc-200 disabled:text-zinc-400 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300 dark:disabled:bg-zinc-800 dark:disabled:text-zinc-600"
          >
            <svg viewBox="0 0 16 16" className="size-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
              <path d="M8 13V3M3.5 7.5 8 3l4.5 4.5" />
            </svg>
          </button>
        )}
      </div>
    </form>
  );
}
