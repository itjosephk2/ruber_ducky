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
    <ul className="space-y-5">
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
        <Reply
          persona={pending.persona}
          model={pending.model}
          content={pending.text}
          note="typing…"
          live
        />
      )}
      {routing && !pending && (
        <li className="text-sm text-zinc-500" aria-live="polite">
          Choosing who should answer…
        </li>
      )}
    </ul>
  );
}

function UserMessage({ content }: { content: string }) {
  return (
    <li className="flex justify-end">
      <p className="max-w-[80%] rounded-2xl rounded-br-sm bg-zinc-900 px-4 py-2.5 whitespace-pre-wrap text-white dark:bg-zinc-100 dark:text-zinc-900">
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
    <li aria-live={live ? "polite" : undefined}>
      <p className="mb-1 flex flex-wrap items-baseline gap-x-2 text-xs">
        <span className={`font-semibold ${style.label}`}>{name}</span>
        {modelName && <span className="text-zinc-500">{modelName}</span>}
        {note && <span className="text-zinc-400 italic">· {note}</span>}
      </p>
      <div className={`max-w-[90%] rounded-2xl rounded-tl-sm border px-4 py-2.5 ${style.bubble}`}>
        {content ? (
          <Markdown>{content}</Markdown>
        ) : (
          <p className="text-zinc-400 italic">{live ? "…" : "(no text)"}</p>
        )}
      </div>
    </li>
  );
}

function routeNote(m: Message): string | null {
  if (m.routed_by === "mention") return null; // you chose; nothing to explain
  if (m.routed_by === "model") return `picked: ${m.route_reason}`;
  return null;
}
