"use client";

// State shared by the sidebar and the chat: the conversation list, personas, models, and
// which model each persona uses. One small context is enough for an app this size.

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { api, ApiError } from "@/lib/api";
import type {
  ConversationSummary,
  Model,
  ModelChoices,
  Persona,
  SubjectSummary,
} from "@/lib/types";

const MODEL_CHOICES_KEY = "rubber-duck:model-choices";

interface AppState {
  conversations: ConversationSummary[];
  subjects: SubjectSummary[]; // the sidebar tree: subjects with their modules
  personas: Persona[];
  models: Model[];
  modelChoices: ModelChoices; // persona id -> model id
  setModelChoice: (personaId: string, modelId: string) => void;
  refreshConversations: () => Promise<void>;
  // Reload subjects and chats together, after anything that changes the sidebar tree.
  refreshSidebar: () => Promise<void>;
  error: string | null; // e.g. the backend isn't running
  // The home page creates a chat from your first message, then hands that message to the
  // chat's page to send. take returns it once (then forgets it), so it's never sent twice.
  setFirstMessage: (conversationId: string, content: string) => void;
  takeFirstMessage: (conversationId: string) => string | null;
}

const AppStateContext = createContext<AppState | null>(null);

export function AppStateProvider({ children }: { children: ReactNode }) {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [subjects, setSubjects] = useState<SubjectSummary[]>([]);
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [modelChoices, setModelChoices] = useState<ModelChoices>({});
  const [error, setError] = useState<string | null>(null);
  const firstMessage = useRef<{ conversationId: string; content: string } | null>(null);

  const refreshConversations = useCallback(async () => {
    try {
      setConversations(await api.conversations());
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    }
  }, []);

  const refreshSidebar = useCallback(async () => {
    try {
      const [loadedSubjects, loadedConversations] = await Promise.all([
        api.subjects(),
        api.conversations(),
      ]);
      setSubjects(loadedSubjects);
      setConversations(loadedConversations);
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    }
  }, []);

  useEffect(() => {
    // Load everything once on start-up. The model list says which models are usable
    // right now, so it's fetched fresh rather than cached.
    let cancelled = false;
    Promise.all([api.personas(), api.models(), api.conversations(), api.subjects()])
      .then(([loadedPersonas, loadedModels, loadedConversations, loadedSubjects]) => {
        if (cancelled) return;
        setSubjects(loadedSubjects);
        setPersonas(loadedPersonas);
        setModels(loadedModels);
        setModelChoices(withDefaults(loadSavedChoices(), loadedPersonas, loadedModels));
        setConversations(loadedConversations);
      })
      .catch((e) => !cancelled && setError(e instanceof ApiError ? e.message : String(e)));
    return () => {
      cancelled = true;
    };
  }, []);

  const setModelChoice = useCallback((personaId: string, modelId: string) => {
    setModelChoices((current) => {
      const next = { ...current, [personaId]: modelId };
      saveChoices(next);
      return next;
    });
  }, []);

  const setFirstMessage = useCallback((conversationId: string, content: string) => {
    firstMessage.current = { conversationId, content };
  }, []);

  const takeFirstMessage = useCallback((conversationId: string) => {
    const first = firstMessage.current;
    if (first?.conversationId !== conversationId) return null;
    firstMessage.current = null;
    return first.content;
  }, []);

  return (
    <AppStateContext.Provider
      value={{
        conversations,
        subjects,
        personas,
        models,
        modelChoices,
        setModelChoice,
        refreshConversations,
        refreshSidebar,
        error,
        setFirstMessage,
        takeFirstMessage,
      }}
    >
      {children}
    </AppStateContext.Provider>
  );
}

export function useAppState(): AppState {
  const state = useContext(AppStateContext);
  if (!state) throw new Error("useAppState must be used inside <AppStateProvider>");
  return state;
}

// Model choices are remembered in this browser. Storage can be unavailable (private
// windows, blocked site data), so every access is guarded and failures are ignored.
function loadSavedChoices(): ModelChoices {
  try {
    return JSON.parse(localStorage.getItem(MODEL_CHOICES_KEY) ?? "{}");
  } catch {
    return {};
  }
}

function saveChoices(choices: ModelChoices): void {
  try {
    localStorage.setItem(MODEL_CHOICES_KEY, JSON.stringify(choices));
  } catch {
    // not saved; the choice still applies until the page is reloaded
  }
}

// Start from each persona's default, keeping saved choices that still name a real model.
function withDefaults(saved: ModelChoices, personas: Persona[], models: Model[]): ModelChoices {
  const known = new Set(models.map((m) => m.id));
  return Object.fromEntries(
    personas.map((p) => [p.id, known.has(saved[p.id]) ? saved[p.id] : p.default_model]),
  );
}
