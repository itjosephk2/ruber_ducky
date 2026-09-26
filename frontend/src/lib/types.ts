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

// Persona id -> model id, sent with each message.
export type ModelChoices = Record<string, string>;
