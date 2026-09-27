"use client";

import { personaStyle } from "@/lib/personas";
import type { Message } from "@/lib/types";
import { useAppState } from "./AppState";
import { Markdown } from "./Markdown";

// A reply still arriving: shown like a saved one, with the text so far.
export interface PendingReply {
  persona: string;
  model: string;
  text: string;
}

export function MessageList({
  messages,
  pending,
  routing,
}: {
  messages: Message[];
  pending: PendingReply | null;
  routing: boolean; // waiting to hear who'll reply
}) {
  return (
    <ul className="space-y-8">
      {messages.map((m) =>
        m.role === "user" ? (
          <UserMessage key={m.id} content={m.content} />
        ) : (
          <Reply
            key={m.id}
            persona={m.persona}
            model={m.model}
            content={m.content}
            note={m.status === "incomplete" ? "stopped early" : routeNote(m)}
          />
        ),
      )}
      {pending && (
        <Reply persona={pending.persona} model={pending.model} content={pending.text} live />
      )}
      {routing && !pending && (
        <li className="flex items-center gap-3 text-sm text-zinc-500" aria-live="polite">
          <TypingDots />
          Choosing who should answer…
        </li>
      )}
    </ul>
  );
}

function UserMessage({ content }: { content: string }) {
  return (
    <li className="flex justify-end">
      <p className="max-w-[80%] rounded-xl bg-zinc-100 px-4 py-2.5 whitespace-pre-wrap text-zinc-900 dark:bg-zinc-800 dark:text-zinc-100">
        {content}
      </p>
    </li>
  );
}

function Reply({
  persona,
  model,
  content,
  note,
  live = false,
}: {
  persona: string | null;
  model: string | null;
  content: string;
  note?: string | null;
  live?: boolean;
}) {
  const { personas, models } = useAppState();
  const name = personas.find((p) => p.id === persona)?.name ?? persona ?? "Assistant";
  const modelName = models.find((m) => m.id === model)?.name ?? model;
  const style = personaStyle(persona);

  return (
    <li aria-live={live ? "polite" : undefined} className="flex gap-3">
      <span
        aria-hidden
        className={`mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${style.avatar}`}
      >
        {name.charAt(0).toUpperCase()}
      </span>
      <div className="min-w-0 flex-1">
        <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
          <span className={`font-semibold ${style.label}`}>{name}</span>
          {modelName && (
            <span className="rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400">
              {modelName}
            </span>
          )}
          {note && <span className="text-xs text-zinc-400">{note}</span>}
        </p>
        <div className="mt-1">
          {content ? (
            <Markdown>{content}</Markdown>
          ) : live ? (
            <div className="py-2">
              <TypingDots />
            </div>
          ) : (
            <p className="text-zinc-400 italic">(no text)</p>
          )}
        </div>
      </div>
    </li>
  );
}

function TypingDots() {
  return (
    <span className="inline-flex gap-1" aria-label="typing">
      {[0, 150, 300].map((delay) => (
        <span
          key={delay}
          className="size-1.5 animate-bounce rounded-full bg-zinc-400"
          style={{ animationDelay: `${delay}ms` }}
        />
      ))}
    </span>
  );
}

function routeNote(m: Message): string | null {
  if (m.routed_by === "mention") return null; // you chose; nothing to explain
  if (m.routed_by === "model") return `picked: ${m.route_reason}`;
  return null;
}
