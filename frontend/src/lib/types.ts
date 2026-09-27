// Mirrors backend/app/schemas.py. Keep the two in step: these are the API's shapes.

export type Role = "user" | "assistant";
export type MessageStatus = "complete" | "incomplete";
export type RoutedBy = "mention" | "model" | "fallback";
export type Cost = "free" | "free-tier" | "paid";

export interface Persona {
  id: string;
  name: string;
  description: string;
  default_model: string;
}

export interface Model {
  id: string;
  name: string;
  cost: Cost;
  available: boolean;
  unavailable_reason: string | null;
}

export interface ConversationSummary {
  id: string;
  title: string | null;
  // Both null: a loose chat. Subject only: a subject-level chat. Both: a module chat.
  subject_id: string | null;
  module_id: string | null;
  created_at: string; // ISO 8601, UTC
  updated_at: string;
}

export interface Message {
  id: string;
  role: Role;
  persona: string | null; // null for the user's messages
  model: string | null;
  content: string;
  status: MessageStatus;
  routed_by: RoutedBy | null;
  route_reason: string | null;
  created_at: string;
}

export interface ConversationDetail extends ConversationSummary {
  messages: Message[];
}

// --- Subjects and modules -------------------------------------------------------------

// Where a chat lives. A module alone is enough when creating: the backend fills in its subject.
export interface Place {
  subject_id?: string | null;
  module_id?: string | null;
}

// Everything nested inside a subject or module: what deleting it would delete.
export interface Contains {
  modules: number;
  chats: number;
}

export interface ModuleSummary {
  id: string;
  subject_id: string;
  name: string;
  position: number;
}

export interface SubjectSummary {
  id: string;
  name: string;
  modules: ModuleSummary[]; // in order
}

export interface SubjectDetail {
  id: string;
  name: string;
  brief: string;
  modules: ModuleSummary[];
  conversations: ConversationSummary[]; // subject-level chats only, newest first
  contains: Contains;
  created_at: string;
  updated_at: string;
}

export interface SyllabusTopic {
  id: string;
  position: number;
  title: string;
  outcomes: string | null;
}

export interface SyllabusTopicInput {
  title: string;
  outcomes: string | null;
}

export interface ModuleDetail {
  id: string;
  subject_id: string;
  subject_name: string;
  name: string;
  brief: string;
  position: number;
  syllabus: SyllabusTopic[];
  conversations: ConversationSummary[]; // newest first
  contains: Contains;
  created_at: string;
  updated_at: string;
}

// Persona id -> model id, sent with each message.
export type ModelChoices = Record<string, string>;
