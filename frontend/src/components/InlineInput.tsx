"use client";

import { useRef, useState } from "react";

// A text box for naming something in place (a chat, a new subject or module): Enter or
// clicking away saves, Escape cancels (null).
export function InlineInput({
  initial = "",
  label,
  placeholder,
  maxLength,
  onDone,
  className = "",
}: {
  initial?: string;
  label: string; // for screen readers
  placeholder?: string;
  maxLength: number;
  onDone: (value: string | null) => void;
  className?: string;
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
      aria-label={label}
      value={value}
      placeholder={placeholder}
      maxLength={maxLength}
      autoFocus
      onFocus={(e) => e.currentTarget.select()}
      onChange={(e) => setValue(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter" && !e.nativeEvent.isComposing) finish(value);
        if (e.key === "Escape") finish(null);
      }}
      onBlur={() => finish(value)}
      className={`block w-full rounded-lg bg-white px-2 py-1.5 text-sm ring-1 ring-zinc-300 focus:ring-zinc-500 focus:outline-none dark:bg-zinc-900 dark:ring-zinc-700 dark:focus:ring-zinc-500 ${className}`}
    />
  );
}
