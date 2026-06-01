// Typed client for the FastAPI backend. In the browser we hit same-origin /api/*
// which next.config.mjs rewrites to the API service.

export type TodayMetrics = {
  leads_created: number;
  hot_leads: number;
  pending_approvals: number;
  avg_first_response_seconds: number | null;
  open_escalations: number;
  tool_call_success_rate_24h: number | null;
  conversations_total: number;
};

export type Conversation = {
  id: string;
  customer_id: string;
  channel: string;
  status: string;
  opted_out: boolean;
  first_response_at: string | null;
  last_message_at: string | null;
  summary: string | null;
  created_at: string;
};

export type Message = {
  id: string;
  direction: string;
  sender_role: string;
  content: string;
  message_type: string;
  trace_id: string | null;
  created_at: string;
};

export type ConversationDetail = Conversation & { messages: Message[] };

export type Lead = {
  id: string;
  customer_id: string;
  conversation_id: string;
  intent: string;
  budget_band: string;
  urgency: string;
  source: string;
  temperature: string;
  qualification_score: string;
  qualification_notes: string | null;
  status: string;
  assigned_to: string | null;
  created_at: string;
};

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`/api${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`${path} -> ${res.status}`);
  return res.json() as Promise<T>;
}

export const api = {
  metricsToday: () => get<TodayMetrics>("/v1/metrics/today"),
  conversations: (status?: string) =>
    get<Conversation[]>(`/v1/conversations${status ? `?status=${status}` : ""}`),
  conversation: (id: string) => get<ConversationDetail>(`/v1/conversations/${id}`),
  leads: (params: { status?: string; temperature?: string } = {}) => {
    const q = new URLSearchParams();
    if (params.status) q.set("status", params.status);
    if (params.temperature) q.set("temperature", params.temperature);
    const qs = q.toString();
    return get<Lead[]>(`/v1/leads${qs ? `?${qs}` : ""}`);
  },
};
