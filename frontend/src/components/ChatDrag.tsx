"use client";

// Drag a chat onto a subject, module or the loose "Chats" list to move it there, with the
// browser's own drag and drop (no library). "Move to…" does the same from the keyboard.

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type DragEvent,
  type ReactNode,
} from "react";

import type { ConversationSummary, Place } from "@/lib/types";

// Our own data type, so dragging a link or text from elsewhere isn't mistaken for a chat.
const DRAG_TYPE = "application/x-rubber-duck-chat";
// Hovering a closed subject or module this long while dragging opens it.
const HOVER_OPEN_MS = 600;

interface Drag {
  chat: ConversationSummary | null; // being dragged
  over: string | null; // key of the drop zone under the pointer
  setOver: (key: string | null) => void;
  start: (chat: ConversationSummary) => void;
  end: () => void;
  move: (chat: ConversationSummary, place: Place) => void;
}

const DragContext = createContext<Drag | null>(null);

export function ChatDragProvider({
  onMove,
  children,
}: {
  onMove: (chat: ConversationSummary, place: Place) => void;
  children: ReactNode;
}) {
  const [chat, setChat] = useState<ConversationSummary | null>(null);
  const [over, setOver] = useState<string | null>(null);
  const end = useCallback(() => {
    setChat(null);
    setOver(null);
  }, []);
  return (
    <DragContext.Provider value={{ chat, over, setOver, start: setChat, end, move: onMove }}>
      {children}
    </DragContext.Provider>
  );
}

function useDrag(): Drag {
  const drag = useContext(DragContext);
  if (!drag) throw new Error("chat dragging must be inside <ChatDragProvider>");
  return drag;
}

// Props for a chat's link, making it draggable.
export function useDraggableChat(chat: ConversationSummary) {
  const drag = useDrag();
  return {
    draggable: true,
    onDragStart: (e: DragEvent) => {
      e.dataTransfer.setData(DRAG_TYPE, chat.id); // Firefox won't start a drag without data
      e.dataTransfer.effectAllowed = "move";
      drag.start(chat);
    },
    onDragEnd: drag.end,
  };
}

// Props for somewhere a chat can be dropped, and whether one is hovering over it now.
// Zones can nest (a module inside a subject): the innermost one under the pointer wins.
export function useDropZone(key: string, place: Place, onHoverOpen?: () => void) {
  const drag = useDrag();
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const clearTimer = () => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = null;
  };
  useEffect(() => clearTimer, []);

  const chat = drag.chat;
  const accepts = chat !== null && !isAt(chat, place); // dropping where it already is: no-op
  const ours = (e: DragEvent) => chat !== null && e.dataTransfer.types.includes(DRAG_TYPE);

  const props = {
    onDragEnter: (e: DragEvent) => {
      if (!ours(e)) return;
      e.stopPropagation();
      if (onHoverOpen && !timer.current) timer.current = setTimeout(onHoverOpen, HOVER_OPEN_MS);
    },
    onDragOver: (e: DragEvent) => {
      if (!ours(e)) return;
      e.stopPropagation(); // don't let the subject around a module claim it too
      if (!accepts) {
        e.dataTransfer.dropEffect = "none";
        if (drag.over === key) drag.setOver(null);
        return;
      }
      e.preventDefault(); // allows the drop
      e.dataTransfer.dropEffect = "move";
      if (drag.over !== key) drag.setOver(key);
    },
    onDragLeave: (e: DragEvent) => {
      // Moving onto a child element fires dragleave too; only leaving the zone counts.
      if (e.currentTarget.contains(e.relatedTarget as Node | null)) return;
      clearTimer();
      if (drag.over === key) drag.setOver(null);
    },
    onDrop: (e: DragEvent) => {
      if (!ours(e)) return;
      e.preventDefault();
      e.stopPropagation();
      clearTimer();
      if (chat && accepts) drag.move(chat, place);
      drag.end(); // the dragged row may be gone after the move, so don't wait for dragend
    },
  };
  return { props, isOver: accepts && drag.over === key };
}

function isAt(chat: ConversationSummary, place: Place): boolean {
  return (
    (place.subject_id ?? null) === chat.subject_id && (place.module_id ?? null) === chat.module_id
  );
}

// The highlight for a zone with a chat hovering over it.
export const DROP_HIGHLIGHT =
  "rounded-lg bg-zinc-200/60 ring-1 ring-zinc-400 dark:bg-zinc-800/80 dark:ring-zinc-600";
