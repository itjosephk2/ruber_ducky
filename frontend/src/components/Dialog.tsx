"use client";

import { useEffect, useRef, type ReactNode } from "react";

// A modal built on the browser's <dialog>: it traps focus, closes on Escape, and puts the
// rest of the page behind a backdrop, with no library.
export function Dialog({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const dialog = useRef<HTMLDialogElement>(null);

  // Open once mounted. No close() on cleanup: unmounting removes the dialog anyway, and
  // in development React runs effects twice, so a close() there would fire onClose and
  // shut the dialog the moment it opened.
  useEffect(() => {
    const el = dialog.current;
    if (el && !el.open) el.showModal();
  }, []);

  return (
    <dialog
      ref={dialog}
      aria-label={title}
      onClose={onClose} // Escape, or form method="dialog"
      onClick={(e) => e.target === dialog.current && onClose()} // a click on the backdrop
      className="m-auto w-[calc(100%-2rem)] max-w-md rounded-2xl bg-white p-0 text-zinc-900 shadow-xl ring-1 ring-zinc-200 backdrop:bg-zinc-900/30 dark:bg-zinc-900 dark:text-zinc-100 dark:ring-zinc-800"
    >
      <div className="p-5">
        <h2 className="text-base font-semibold">{title}</h2>
        <div className="mt-2">{children}</div>
      </div>
    </dialog>
  );
}
