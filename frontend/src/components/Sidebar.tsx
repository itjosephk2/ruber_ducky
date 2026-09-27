"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";

import { api, errorMessage } from "@/lib/api";
import type { ConversationSummary, ModuleSummary, Place, SubjectSummary } from "@/lib/types";
import { useAppState } from "./AppState";
import { ChatDragProvider, DROP_HIGHLIGHT, useDraggableChat, useDropZone } from "./ChatDrag";
import { PencilIcon } from "./Editable";
import { InlineInput } from "./InlineInput";
import { MoveDialog } from "./MoveDialog";

// The sidebar: subjects (each expanding to its modules, then its general chats; each
// module expanding to its chats), then loose chats.
export function Sidebar() {
  const { conversations, subjects, refreshSidebar, error } = useAppState();
  const router = useRouter();
  const pathname = usePathname();
  const [actionError, setActionError] = useState<string | null>(null);
  const [addingSubject, setAddingSubject] = useState(false);
  // What the user opened or closed; anything else is open only if it contains the
  // current page, so the page you're on is always visible.
  const [toggled, setToggled] = useState<Record<string, boolean>>({});
  const active = activeIds(pathname, conversations, subjects);
  const isOpen = (id: string) => toggled[id] ?? active.has(id);
  const toggle = (id: string) => setToggled((t) => ({ ...t, [id]: !isOpen(id) }));
  const open = (id: string) => setToggled((t) => ({ ...t, [id]: true }));

  // A chat dropped on a subject, module or the loose list (see ChatDrag).
  async function moveChat(chat: ConversationSummary, place: Place) {
    try {
      await api.moveConversation(chat.id, place);
      await refreshSidebar();
    } catch (e) {
      setActionError(errorMessage(e));
    }
  }

  async function addSubject(name: string | null) {
    setAddingSubject(false);
    if (!name?.trim()) return;
    try {
      const created = await api.createSubject(name.trim());
      await refreshSidebar();
      router.push(`/s/${created.id}`);
    } catch (e) {
      setActionError(errorMessage(e));
    }
  }

  const chatsIn = (subjectId: string, moduleId: string | null) =>
    conversations.filter((c) => c.subject_id === subjectId && c.module_id === moduleId);
  const loose = conversations.filter((c) => c.subject_id === null);

  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-zinc-200/70 bg-zinc-50/80 dark:border-zinc-800/70 dark:bg-zinc-950">
      <Link href="/" className="px-4 pt-5 pb-4 font-semibold tracking-tight">
        🦆 rubber-duck
      </Link>

      <div className="px-3 pb-3">
        {/* The chat itself is created when you send its first message (see StartChat). */}
        <Link
          href="/"
          className="flex w-full items-center gap-2 rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm font-medium text-zinc-700 shadow-xs hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-200 dark:hover:bg-zinc-800"
        >
          <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
            <path d="M8 3v10M3 8h10" />
          </svg>
          New chat
        </Link>
      </div>

      {(error || actionError) && (
        <p className="mx-3 mb-3 rounded-lg bg-red-50 p-2 text-xs text-red-700 dark:bg-red-950 dark:text-red-300">
          {actionError ?? error}
        </p>
      )}

      <ChatDragProvider onMove={moveChat}>
      <nav className="flex-1 space-y-4 overflow-y-auto px-2 pb-4" aria-label="Subjects and chats">
        <section>
          <div className="flex items-center justify-between px-2 pt-2 pb-1.5">
            <Heading>Subjects</Heading>
            <button
              type="button"
              onClick={() => setAddingSubject(true)}
              aria-label="New subject"
              title="New subject"
              className="rounded p-0.5 text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100"
            >
              <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
                <path d="M8 3v10M3 8h10" />
              </svg>
            </button>
          </div>
          {addingSubject && (
            <div className="mb-1 px-1">
              <InlineInput label="New subject name" placeholder="e.g. Computer Science" maxLength={100} onDone={addSubject} />
            </div>
          )}
          {subjects.length === 0 && !addingSubject && (
            <p className="px-2 text-xs text-zinc-500">Group chats by subject and module, each with its own syllabus.</p>
          )}
          <ul className="space-y-0.5">
            {subjects.map((s) => (
              <SubjectItem
                key={s.id}
                subject={s}
                pathname={pathname}
                isOpen={isOpen}
                toggle={toggle}
                open={open}
                chatsIn={chatsIn}
                onError={setActionError}
              />
            ))}
          </ul>
        </section>

        <LooseChats chats={loose} showEmpty={!error} onError={setActionError} />
      </nav>
      </ChatDragProvider>
    </aside>
  );
}

// Loose chats; dropping a chat here takes it out of its subject.
function LooseChats({
  chats,
  showEmpty,
  onError,
}: {
  chats: ConversationSummary[];
  showEmpty: boolean;
  onError: (message: string) => void;
}) {
  const drop = useDropZone("loose", {});
  return (
    <section {...drop.props} className={`min-h-16 pb-1 ${drop.isOver ? DROP_HIGHLIGHT : ""}`}>
      <div className="px-2 pt-2 pb-1.5">
        <Heading>Chats</Heading>
      </div>
      {chats.length === 0 && showEmpty && (
        <p className="px-2 text-xs text-zinc-500">No loose chats. Drop one here to take it out of a subject.</p>
      )}
      <ul className="space-y-0.5">
        {chats.map((c) => (
          <ChatRow key={c.id} chat={c} onError={onError} />
        ))}
      </ul>
    </section>
  );
}

// Ids of the subject, module and chat the current page is in (to open them in the tree).
function activeIds(
  pathname: string,
  conversations: ConversationSummary[],
  subjects: SubjectSummary[],
): Set<string> {
  const [, kind, id] = pathname.split("/");
  const ids = new Set<string>(id ? [id] : []);
  if (kind === "c") {
    const chat = conversations.find((c) => c.id === id);
    if (chat?.subject_id) ids.add(chat.subject_id);
    if (chat?.module_id) ids.add(chat.module_id);
  }
  if (kind === "m") {
    const subject = subjects.find((s) => s.modules.some((m) => m.id === id));
    if (subject) ids.add(subject.id);
  }
  return ids;
}

function SubjectItem({
  subject,
  pathname,
  isOpen,
  toggle,
  open: openItem,
  chatsIn,
  onError,
}: {
  subject: SubjectSummary;
  pathname: string;
  isOpen: (id: string) => boolean;
  toggle: (id: string) => void;
  open: (id: string) => void;
  chatsIn: (subjectId: string, moduleId: string | null) => ConversationSummary[];
  onError: (message: string) => void;
}) {
  const general = chatsIn(subject.id, null);
  const open = isOpen(subject.id);
  // Dropped here: one of the subject's general chats. Modules inside are their own zones.
  const drop = useDropZone(subject.id, { subject_id: subject.id }, () => openItem(subject.id));
  return (
    <li {...drop.props} className={drop.isOver ? DROP_HIGHLIGHT : ""}>
      <TreeRow
        href={`/s/${subject.id}`}
        label={subject.name}
        active={pathname === `/s/${subject.id}`}
        open={open}
        onToggle={() => toggle(subject.id)}
        strong
      />
      {open && (
        <ul className="ml-3 space-y-0.5 border-l border-zinc-200 pl-1.5 dark:border-zinc-800">
          {subject.modules.map((m) => (
            <ModuleItem key={m.id} module={m} pathname={pathname} isOpen={isOpen} toggle={toggle} open={openItem} chats={chatsIn(subject.id, m.id)} onError={onError} />
          ))}
          {general.map((c) => (
            <ChatRow key={c.id} chat={c} onError={onError} />
          ))}
          {subject.modules.length === 0 && general.length === 0 && (
            <li className="px-2 py-1 text-xs text-zinc-400">Empty</li>
          )}
        </ul>
      )}
    </li>
  );
}

function ModuleItem({
  module,
  pathname,
  isOpen,
  toggle,
  open: openItem,
  chats,
  onError,
}: {
  module: ModuleSummary;
  pathname: string;
  isOpen: (id: string) => boolean;
  toggle: (id: string) => void;
  open: (id: string) => void;
  chats: ConversationSummary[];
  onError: (message: string) => void;
}) {
  const open = isOpen(module.id);
  const drop = useDropZone(
    module.id,
    { subject_id: module.subject_id, module_id: module.id },
    () => openItem(module.id),
  );
  return (
    <li {...drop.props} className={drop.isOver ? DROP_HIGHLIGHT : ""}>
      <TreeRow
        href={`/m/${module.id}`}
        label={module.name}
        active={pathname === `/m/${module.id}`}
        open={open}
        onToggle={() => toggle(module.id)}
      />
      {open && (
        <ul className="ml-3 space-y-0.5 border-l border-zinc-200 pl-1.5 dark:border-zinc-800">
          {chats.map((c) => (
            <ChatRow key={c.id} chat={c} onError={onError} />
          ))}
          {chats.length === 0 && <li className="px-2 py-1 text-xs text-zinc-400">No chats yet</li>}
        </ul>
      )}
    </li>
  );
}

// A subject or module: a chevron that opens it in the tree, and a link to its page.
function TreeRow({
  href,
  label,
  active,
  open,
  onToggle,
  strong = false,
}: {
  href: string;
  label: string;
  active: boolean;
  open: boolean;
  onToggle: () => void;
  strong?: boolean;
}) {
  return (
    <div
      className={`flex items-center rounded-lg text-sm ${
        active ? "bg-zinc-200/70 text-zinc-900 dark:bg-zinc-800 dark:text-zinc-100" : "text-zinc-700 hover:bg-zinc-200/40 dark:text-zinc-300 dark:hover:bg-zinc-800/50"
      }`}
    >
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        aria-label={`${open ? "Collapse" : "Expand"} ${label}`}
        className="rounded p-1.5 text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100"
      >
        <svg viewBox="0 0 16 16" className={`size-3 transition-transform ${open ? "rotate-90" : ""}`} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
          <path d="M6 4l4 4-4 4" />
        </svg>
      </button>
      <Link
        href={href}
        aria-current={active ? "page" : undefined}
        className={`min-w-0 flex-1 truncate py-1.5 pr-2 ${strong ? "font-medium" : ""}`}
      >
        {label}
      </Link>
    </div>
  );
}

// One chat: a link, with rename, "Move to…" and delete on hover. Double-click also renames.
function ChatRow({ chat, onError }: { chat: ConversationSummary; onError: (message: string) => void }) {
  const { refreshSidebar } = useAppState();
  const router = useRouter();
  const pathname = usePathname();
  const [renaming, setRenaming] = useState(false);
  const [moving, setMoving] = useState(false);
  const title = chat.title ?? "New conversation";
  const active = pathname === `/c/${chat.id}`;
  const draggable = useDraggableChat(chat);

  async function rename(value: string | null) {
    setRenaming(false);
    const next = value?.trim();
    if (!next || next === chat.title) return;
    try {
      await api.renameConversation(chat.id, next);
      await refreshSidebar();
    } catch (e) {
      onError(errorMessage(e));
    }
  }

  async function remove() {
    if (!window.confirm(`Delete "${title}"? This can't be undone.`)) return;
    try {
      await api.deleteConversation(chat.id);
      await refreshSidebar();
      if (active) router.push("/");
    } catch (e) {
      onError(errorMessage(e));
    }
  }

  if (renaming) {
    return (
      <li>
        <InlineInput initial={chat.title ?? ""} label="Chat name" maxLength={200} onDone={rename} />
      </li>
    );
  }

  return (
    <li className="group relative">
      <Link
        href={`/c/${chat.id}`}
        aria-current={active ? "page" : undefined}
        {...draggable}
        title={title}
        onDoubleClick={(e) => {
          e.preventDefault();
          setRenaming(true);
        }}
        className={`block truncate rounded-lg py-1.5 pr-20 pl-2 text-sm ${
          active
            ? "bg-zinc-200/70 text-zinc-900 dark:bg-zinc-800 dark:text-zinc-100"
            : "text-zinc-600 hover:bg-zinc-200/40 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800/50 dark:hover:text-zinc-100"
        } ${chat.title ? "" : "italic text-zinc-500"}`}
      >
        {title}
      </Link>
      <div className="absolute top-1/2 right-1 flex -translate-y-1/2 opacity-0 group-hover:opacity-100 focus-within:opacity-100">
        <RowButton label={`Rename ${title}`} title="Rename" onClick={() => setRenaming(true)}>
          <PencilIcon />
        </RowButton>
        <RowButton label={`Move ${title}`} title="Move to…" onClick={() => setMoving(true)}>
          <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
            <path d="M2.5 4.5h4l1.5 1.5h5.5v6.5h-11zM7 9.5h4M9.5 8l1.5 1.5L9.5 11" />
          </svg>
        </RowButton>
        <RowButton label={`Delete ${title}`} title="Delete" onClick={remove} danger>
          <svg viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden>
            <path d="M4 4l8 8M12 4l-8 8" />
          </svg>
        </RowButton>
      </div>
      {moving && <MoveDialog chat={chat} onClose={() => setMoving(false)} />}
    </li>
  );
}

function RowButton({
  label,
  title,
  onClick,
  danger = false,
  children,
}: {
  label: string;
  title: string;
  onClick: () => void;
  danger?: boolean;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      title={title}
      className={`rounded p-1 text-zinc-400 ${danger ? "hover:text-red-600" : "hover:text-zinc-900 dark:hover:text-zinc-100"}`}
    >
      {children}
    </button>
  );
}

function Heading({ children }: { children: React.ReactNode }) {
  return <p className="text-[11px] font-medium tracking-wide text-zinc-400 uppercase">{children}</p>;
}
