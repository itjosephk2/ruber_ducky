// Typed wrappers around the FastAPI backend. Components call these, never fetch() directly.

import type {
  ConversationDetail,
  ConversationSummary,
  Model,
  ModuleDetail,
  Persona,
  Place,
  SubjectDetail,
  SubjectSummary,
  SyllabusTopic,
  SyllabusTopicInput,
} from "./types";

// Inlined into the browser bundle at build time (NEXT_PUBLIC_ prefix); see .env.local.
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number | null, // null: the backend couldn't be reached at all
  ) {
    super(message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new ApiError(`Can't reach the backend at ${API_URL}. Is it running?`, null);
  }
  if (!response.ok) {
    throw new ApiError(await errorDetail(response), response.status);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

// FastAPI errors look like {"detail": "..."} or, for validation, {"detail": [{msg}, ...]}.
export async function errorDetail(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return body.detail.map((d: { msg: string }) => d.msg).join("; ");
  } catch {
    // not JSON: fall through
  }
  return `${response.status} ${response.statusText}`;
}

// A request with a JSON body.
function send<T>(method: string, path: string, body: unknown): Promise<T> {
  return request<T>(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export const api = {
  personas: () => request<Persona[]>("/personas"),
  models: () => request<Model[]>("/models"),

  conversations: () => request<ConversationSummary[]>("/conversations"),
  conversation: (id: string) => request<ConversationDetail>(`/conversations/${id}`),
  createConversation: (place: Place = {}) =>
    send<ConversationSummary>("POST", "/conversations", place),
  renameConversation: (id: string, title: string) =>
    send<ConversationSummary>("PATCH", `/conversations/${id}`, { title }),
  // {} makes it a loose chat; a module alone is enough (its subject is filled in).
  moveConversation: (id: string, place: Place) =>
    send<ConversationSummary>("PATCH", `/conversations/${id}`, {
      subject_id: place.subject_id ?? null,
      module_id: place.module_id ?? null,
    }),
  deleteConversation: (id: string) =>
    request<void>(`/conversations/${id}`, { method: "DELETE" }),

  subjects: () => request<SubjectSummary[]>("/subjects"),
  subject: (id: string) => request<SubjectDetail>(`/subjects/${id}`),
  createSubject: (name: string) => send<SubjectDetail>("POST", "/subjects", { name }),
  updateSubject: (id: string, changes: { name?: string; brief?: string }) =>
    send<SubjectDetail>("PATCH", `/subjects/${id}`, changes),
  deleteSubject: (id: string) => request<void>(`/subjects/${id}`, { method: "DELETE" }),

  module: (id: string) => request<ModuleDetail>(`/modules/${id}`),
  createModule: (subjectId: string, name: string) =>
    send<ModuleDetail>("POST", "/modules", { subject_id: subjectId, name }),
  updateModule: (id: string, changes: { name?: string; brief?: string; position?: number }) =>
    send<ModuleDetail>("PATCH", `/modules/${id}`, changes),
  deleteModule: (id: string) => request<void>(`/modules/${id}`, { method: "DELETE" }),
  replaceSyllabus: (id: string, topics: SyllabusTopicInput[]) =>
    send<SyllabusTopic[]>("PUT", `/modules/${id}/syllabus`, topics),
};

// For showing any caught error to the user.
export function errorMessage(e: unknown): string {
  return e instanceof ApiError ? e.message : String(e);
}
