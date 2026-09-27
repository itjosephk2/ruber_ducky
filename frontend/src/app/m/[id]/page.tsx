"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useState } from "react";

import { useAppState } from "@/components/AppState";
import { ChatList, DangerButton, SectionTitle } from "@/components/ChatList";
import { DeleteWarning } from "@/components/DeleteWarning";
import { BriefEditor, EditableTitle } from "@/components/Editable";
import { StartChat } from "@/components/StartChat";
import { SyllabusEditor } from "@/components/SyllabusEditor";
import { api } from "@/lib/api";
import { useResource } from "@/lib/useResource";

// A module: its brief, syllabus, chats, and a box to start a chat that follows the syllabus.
export default function ModulePage({ params }: PageProps<"/m/[id]">) {
  const { id } = use(params);
  const { data: mod, error, reload } = useResource(id, api.module);
  const { refreshSidebar } = useAppState();
  const router = useRouter();
  const [deleting, setDeleting] = useState(false);

  if (error) return <p className="m-6 text-red-600">{error}</p>;
  if (!mod) return <p className="m-6 text-zinc-500">Loading…</p>;

  return (
    <div className="flex-1 overflow-y-auto">
      <div className="mx-auto w-full max-w-3xl space-y-10 px-6 py-10">
        <header className="space-y-5">
          <nav aria-label="Breadcrumb" className="text-xs font-medium tracking-wide text-zinc-400 uppercase">
            <Link href={`/s/${mod.subject_id}`} className="hover:text-zinc-900 dark:hover:text-zinc-100">
              {mod.subject_name}
            </Link>{" "}
            › Module
          </nav>
          <EditableTitle
            value={mod.name}
            label="Module name"
            onSave={async (name) => {
              await api.updateModule(id, { name });
              await Promise.all([reload(), refreshSidebar()]);
            }}
          />
          <BriefEditor
            key={mod.id}
            value={mod.brief}
            placeholder="About this module: who teaches it, how it's assessed, what you find hard…"
            onSave={async (brief) => {
              await api.updateModule(id, { brief });
              await reload();
            }}
          />
        </header>

        <SyllabusEditor
          key={mod.id}
          topics={mod.syllabus}
          onSave={async (topics) => {
            await api.replaceSyllabus(id, topics);
            await reload();
          }}
        />

        <section>
          <SectionTitle>Study {mod.name}</SectionTitle>
          <StartChat
            place={{ module_id: id }}
            placeholder={mod.syllabus.length ? "Ask about a syllabus topic…" : "Ask something…"}
          />
        </section>

        <section>
          <SectionTitle>Chats</SectionTitle>
          <ChatList chats={mod.conversations} empty="No chats in this module yet." />
        </section>

        <footer className="border-t border-zinc-200/70 pt-6 dark:border-zinc-800">
          <DangerButton onClick={() => setDeleting(true)}>Delete module…</DangerButton>
        </footer>
      </div>

      {deleting && (
        <DeleteWarning
          kind="module"
          name={mod.name}
          contains={mod.contains}
          onClose={() => setDeleting(false)}
          onDelete={async () => {
            await api.deleteModule(id);
            await refreshSidebar();
            router.push(`/s/${mod.subject_id}`);
          }}
        />
      )}
    </div>
  );
}
