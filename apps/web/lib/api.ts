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
  autonomy_rate: number | null;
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

export type ToolCall = {
  id: string;
  turn_id: string;
  tool_name: string;
  arguments: Record<string, unknown>;
  output: Record<string, unknown> | null;
  status: string;
  error_message: string | null;
  duration_ms: number | null;
  requires_approval: boolean;
  trace_id: string;
  created_at: string;
};

export type Escalation = {
  id: string;
  conversation_id: string;
  reason_code: string;
  summary: string;
  urgency: string;
  status: string;
  created_at: string;
};

export type Quote = {
  id: string;
  conversation_id: string;
  customer_id: string;
  subtotal_aed: string;
  discount_pct: string;
  discount_aed: string;
  total_aed: string;
  status: string;
  valid_until: string;
  approval_reason: string | null;
  created_at: string;
};

export type FollowUp = {
  id: string;
  lead_id: string;
  conversation_id: string;
  scheduled_at: string;
  channel: string;
  template_id: string;
  reason: string | null;
  status: string;
};

export type EvalRun = {
  id: string;
  provider: string;
  model: string | null;
  num_cases: number;
  metrics: Record<string, number>;
  passed: boolean;
  created_at: string;
};

export type LeadLite = {
  intent: string;
  budget_band: string;
  urgency: string;
  temperature: string;
  score: number;
} | null;

export type QuoteLite = {
  title: string;
  line_items: { label: string; amount: number }[];
  discount_pct: number;
  valid_days: number;
  status: string;
} | null;

export type InboxItem = {
  id: string;
  conversation_id: string;
  kind: "quote" | "escalation";
  reasonCode: string;
  reason: string;
  urgency: string;
  customer: { name: string; phone: string; area: string };
  receivedAt: string;
  lead: LeadLite;
  quote?: QuoteLite;
  summary: string;
  suggested_action?: string | null;
  trace_id: string | null;
};

export type LiveConversation = {
  id: string;
  customer: { name: string; phone: string; area: string };
  last: string;
  status: string;
  at: string;
  temp: string;
};

export type ToolTrace = {
  name: string;
  status: string;
  ms: number | null;
  requires_approval: boolean;
  args: Record<string, unknown>;
  output: Record<string, unknown> | null;
};

export type TraceStep = {
  node: string;
  label: string;
  ms: number | null;
  status: string;
  detail: string;
  blocked: boolean;
  cites: string[];
};

export type AgentTrace = {
  steps: TraceStep[];
  total_ms: number | null;
  intent: string | null;
  confidence: number | null;
  escalated: boolean;
} | null;

export type ItemDetail = {
  conversation_id: string;
  customer: { name: string; phone: string; area: string };
  lead: LeadLite;
  transcript: { role: string; t: string; text: string }[];
  quote: QuoteLite;
  tools: ToolTrace[];
  trace: AgentTrace;
  trace_id: string | null;
};

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${path} -> ${res.status}`);
  return res.json() as Promise<T>;
}

// WebSocket base — the Next /api rewrite only proxies HTTP, so connect to the
// API origin directly. Override with NEXT_PUBLIC_WS_URL in other environments.
export function wsBase(): string {
  if (process.env.NEXT_PUBLIC_WS_URL) return process.env.NEXT_PUBLIC_WS_URL;
  if (typeof window !== "undefined") {
    return `ws://${window.location.hostname}:8000`;
  }
  return "ws://localhost:8000";
}

export const api = {
  metricsToday: () => get<TodayMetrics>("/v1/metrics/today"),
  conversations: (status?: string) =>
    get<Conversation[]>(`/v1/conversations${status ? `?status=${status}` : ""}`),
  conversation: (id: string) => get<ConversationDetail>(`/v1/conversations/${id}`),
  createConversation: (customer_phone: string) =>
    post<Conversation>("/v1/conversations", { customer_phone, channel: "web" }),
  toolCalls: (id: string) => get<ToolCall[]>(`/v1/conversations/${id}/tool-calls`),
  escalations: () => get<Escalation[]>("/v1/escalations?status=open"),
  acknowledgeEscalation: (id: string) => post<Escalation>(`/v1/escalations/${id}/acknowledge`, {}),
  resolveEscalation: (id: string, return_to_agent = true) =>
    post<Escalation>(`/v1/escalations/${id}/resolve`, { return_to_agent }),
  quotes: (status?: string) =>
    get<Quote[]>(`/v1/quotes${status ? `?status=${status}` : ""}`),
  approveQuote: (id: string) => post<Quote>(`/v1/quotes/${id}/approve`, {}),
  rejectQuote: (id: string) => post<Quote>(`/v1/quotes/${id}/reject`, {}),
  quotePdfUrl: (id: string) => `/api/v1/quotes/${id}/pdf`,
  followups: () => get<FollowUp[]>("/v1/followups?status=scheduled"),
  cancelFollowup: (id: string) => post<FollowUp>(`/v1/followups/${id}/cancel`, {}),
  evals: () => get<EvalRun[]>("/v1/metrics/evals?limit=1"),
  consoleInbox: () => get<InboxItem[]>("/v1/console/inbox"),
  consoleLive: () => get<LiveConversation[]>("/v1/console/live"),
  consoleItem: (conversationId: string) => get<ItemDetail>(`/v1/console/item/${conversationId}`),
  leads: (params: { status?: string; temperature?: string } = {}) => {
    const q = new URLSearchParams();
    if (params.status) q.set("status", params.status);
    if (params.temperature) q.set("temperature", params.temperature);
    const qs = q.toString();
    return get<Lead[]>(`/v1/leads${qs ? `?${qs}` : ""}`);
  },
};
