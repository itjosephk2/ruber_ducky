"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useState } from "react";

import { useAppState } from "@/components/AppState";
import { ChatList, DangerButton, SectionTitle } from "@/components/ChatList";
import { DeleteWarning } from "@/components/DeleteWarning";
import { BriefEditor, EditableTitle } from "@/components/Editable";
import { InlineInput } from "@/components/InlineInput";
import { StartChat } from "@/components/StartChat";
import { api, errorMessage } from "@/lib/api";
import { useResource } from "@/lib/useResource";

// A subject: its brief, modules, general chats, and a box to start a subject-level chat.
export default function SubjectPage({ params }: PageProps<"/s/[id]">) {
  const { id } = use(params);
  const { data: subject, error, reload } = useResource(id, api.subject);
  const { refreshSidebar } = useAppState();
  const router = useRouter();
  const [addingModule, setAddingModule] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  if (error) return <p className="m-6 text-red-600">{error}</p>;
  if (!subject) return <p className="m-6 text-zinc-500">Loading…</p>;

  // After a change: this page and the sidebar both show it.
  async function changed() {
    await Promise.all([reload(), refreshSidebar()]);
  }

  async function addModule(name: string | null) {
    setAddingModule(false);
    if (!name?.trim()) return;
    try {
      const created = await api.createModule(id, name.trim());
      await refreshSidebar();
      router.push(`/m/${created.id}`);
    } catch (e) {
      setActionError(errorMessage(e));
    }
  }

  async function moveModule(moduleId: string, position: number) {
    try {
      await api.updateModule(moduleId, { position });
      await changed();
    } catch (e) {
      setActionError(errorMessage(e));
    }
  }

  return (
    <div className="flex-1 overflow-y-auto">
      <div className="mx-auto w-full max-w-3xl space-y-10 px-6 py-10">
        <header className="space-y-5">
          <p className="text-xs font-medium tracking-wide text-zinc-400 uppercase">Subject</p>
          <EditableTitle
            value={subject.name}
            label="Subject name"
            onSave={async (name) => {
              await api.updateSubject(id, { name });
              await changed();
            }}
          />
          <BriefEditor
            key={subject.id}
            value={subject.brief}
            placeholder="What you're studying and why: your course and level, goals, deadlines, how you like to be taught…"
            onSave={async (brief) => {
              await api.updateSubject(id, { brief });
              await reload();
            }}
          />
        </header>

        <section>
          <SectionTitle>Ask about {subject.name}</SectionTitle>
          <StartChat
            place={{ subject_id: id }}
            placeholder="A big-picture or cross-module question…"
          />
        </section>

        <section>
          <SectionTitle>Modules</SectionTitle>
          {actionError && <p className="mb-2 text-sm text-red-600">{actionError}</p>}
          <ul className="space-y-1">
            {subject.modules.map((m, i) => (
              <li
                key={m.id}
                className="group flex items-center justify-between rounded-lg px-3 py-2 ring-1 ring-zinc-200/70 dark:ring-zinc-800"
              >
                <Link href={`/m/${m.id}`} className="truncate text-sm font-medium hover:underline">
                  {m.name}
                </Link>
                <span className="flex opacity-0 group-hover:opacity-100 focus-within:opacity-100">
                  <OrderButton label={`Move ${m.name} up`} disabled={i === 0} onClick={() => moveModule(m.id, i - 1)} up />
                  <OrderButton
                    label={`Move ${m.name} down`}
                    disabled={i === subject.modules.length - 1}
                    onClick={() => moveModule(m.id, i + 1)}
                  />
                </span>
              </li>
            ))}
          </ul>
          <div className="mt-2">
            {addingModule ? (
              <InlineInput label="New module name" placeholder="Module name" maxLength={100} onDone={addModule} />
            ) : (
              <button
                type="button"
                onClick={() => setAddingModule(true)}
                className="rounded-lg px-3 py-1.5 text-sm font-medium ring-1 ring-zinc-300 hover:bg-zinc-100 dark:ring-zinc-700 dark:hover:bg-zinc-800"
              >
                + Add module
              </button>
            )}
          </div>
        </section>

        <section>
          <SectionTitle>General chats</SectionTitle>
          <ChatList chats={subject.conversations} empty="No subject-level chats yet." />
        </section>

        <footer className="border-t border-zinc-200/70 pt-6 dark:border-zinc-800">
          <DangerButton onClick={() => setDeleting(true)}>Delete subject…</DangerButton>
        </footer>
      </div>

      {deleting && (
        <DeleteWarning
          kind="subject"
          name={subject.name}
          contains={subject.contains}
          onClose={() => setDeleting(false)}
          onDelete={async () => {
            await api.deleteSubject(id);
            await refreshSidebar();
            router.push("/");
          }}
        />
      )}
    </div>
  );
}

function OrderButton({
  label,
  onClick,
  disabled,
  up = false,
}: {
  label: string;
  onClick: () => void;
  disabled: boolean;
  up?: boolean;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={onClick}
      disabled={disabled}
      className="rounded p-1 text-zinc-400 hover:text-zinc-900 disabled:opacity-30 dark:hover:text-zinc-100"
    >
      <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <path d={up ? "M4 10l4-4 4 4" : "M4 6l4 4 4-4"} />
      </svg>
    </button>
  );
}
