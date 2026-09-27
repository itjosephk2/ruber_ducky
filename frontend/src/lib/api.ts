// Typed wrappers around the FastAPI backend. Components call these, never fetch() directly.

import type {
  ConversationDetail,
  ConversationSummary,
  Model,
  Persona,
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

export const api = {
  personas: () => request<Persona[]>("/personas"),
  models: () => request<Model[]>("/models"),
  conversations: () => request<ConversationSummary[]>("/conversations"),
  conversation: (id: string) => request<ConversationDetail>(`/conversations/${id}`),
  createConversation: () =>
    request<ConversationSummary>("/conversations", { method: "POST" }),
  renameConversation: (id: string, title: string) =>
    request<ConversationSummary>(`/conversations/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title }),
    }),
  deleteConversation: (id: string) =>
    request<void>(`/conversations/${id}`, { method: "DELETE" }),
};
