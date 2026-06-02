"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  api,
  Conversation,
  Escalation,
  EvalRun,
  FollowUp,
  Lead,
  Quote,
  TodayMetrics,
} from "@/lib/api";

// Baseline targets (mirror eval/runner.py THRESHOLDS) for the quality panel.
const EVAL_TARGETS: Record<string, number> = {
  tool_call_success_rate: 0.95,
  escalation_precision: 0.85,
  escalation_recall: 0.85,
  intent_accuracy: 0.85,
  qualification_field_accuracy: 0.85,
  lead_decision_accuracy: 0.85,
  grounding_pass_rate: 0.85,
  csat_proxy: 4.0,
};

export default function Dashboard() {
  const [metrics, setMetrics] = useState<TodayMetrics | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [escalations, setEscalations] = useState<Escalation[]>([]);
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [followups, setFollowups] = useState<FollowUp[]>([]);
  const [evalRun, setEvalRun] = useState<EvalRun | null>(null);
  const [convStatus, setConvStatus] = useState<string>("");
  const [leadTemp, setLeadTemp] = useState<string>("");
  const [err, setErr] = useState<string | null>(null);

  // Metrics tiles + approval/escalation queues refresh every 10s (FR-DASH-3).
  function refresh() {
    api.metricsToday().then(setMetrics).catch((e) => setErr(String(e)));
    api.escalations().then(setEscalations).catch(() => {});
    api.quotes("pending_approval").then(setQuotes).catch(() => {});
    api.followups().then(setFollowups).catch(() => {});
    api.evals().then((r) => setEvalRun(r[0] ?? null)).catch(() => {});
  }

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 10_000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    api.conversations(convStatus || undefined).then(setConversations).catch(() => {});
  }, [convStatus]);

  useEffect(() => {
    api.leads({ temperature: leadTemp || undefined }).then(setLeads).catch(() => {});
  }, [leadTemp]);

  async function approve(id: string) {
    await api.approveQuote(id).catch((e) => setErr(String(e)));
    refresh();
  }
  async function reject(id: string) {
    await api.rejectQuote(id).catch((e) => setErr(String(e)));
    refresh();
  }
  async function resolveEsc(id: string) {
    await api.resolveEscalation(id, true).catch((e) => setErr(String(e)));
    refresh();
  }
  async function cancelFu(id: string) {
    await api.cancelFollowup(id).catch((e) => setErr(String(e)));
    refresh();
  }

  return (
    <main className="min-h-screen bg-slate-50 p-6">
      <div className="max-w-6xl mx-auto space-y-6">
        <header className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Operations Dashboard</h1>
            <p className="text-sm text-slate-500">JLT Brokerage · today</p>
          </div>
          <Link href="/chat" className="text-sm text-whatsapp-header hover:underline">
            Open chat surface →
          </Link>
        </header>

        {err && <div className="text-sm text-red-600">API error: {err}</div>}

        <section className="grid grid-cols-2 md:grid-cols-6 gap-3">
          <Tile label="Leads today" value={metrics?.leads_created} />
          <Tile label="Hot leads" value={metrics?.hot_leads} accent="text-orange-600" />
          <Tile label="Pending approvals" value={metrics?.pending_approvals} accent="text-amber-600" />
          <Tile
            label="Avg 1st response"
            value={metrics ? fmtSeconds(metrics.avg_first_response_seconds) : undefined}
          />
          <Tile label="Open escalations" value={metrics?.open_escalations} accent="text-red-600" />
          <Tile label="Conversations" value={metrics?.conversations_total} />
        </section>

        <div className="grid lg:grid-cols-2 gap-6">
          <Panel title="Conversations">
            <FilterRow
              label="Status"
              value={convStatus}
              onChange={setConvStatus}
              options={["", "agent", "paused_for_human", "closed"]}
            />
            <table className="w-full text-sm">
              <thead className="text-left text-slate-400">
                <tr>
                  <th className="py-1">Status</th>
                  <th>Channel</th>
                  <th>Last activity</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {conversations.map((c) => (
                  <tr key={c.id} className="border-t border-slate-100">
                    <td className="py-2">
                      <StatusBadge status={c.status} />
                    </td>
                    <td className="text-slate-600">{c.channel}</td>
                    <td className="text-slate-500">{fmtDate(c.last_message_at)}</td>
                    <td className="text-right">
                      <Link
                        href={`/dashboard/conversations/${c.id}`}
                        className="text-whatsapp-header hover:underline"
                      >
                        view
                      </Link>
                    </td>
                  </tr>
                ))}
                {conversations.length === 0 && <Empty cols={4} />}
              </tbody>
            </table>
          </Panel>

          <Panel title="Leads">
            <FilterRow
              label="Temperature"
              value={leadTemp}
              onChange={setLeadTemp}
              options={["", "hot", "warm", "cold"]}
            />
            <table className="w-full text-sm">
              <thead className="text-left text-slate-400">
                <tr>
                  <th className="py-1">Temp</th>
                  <th>Intent</th>
                  <th>Budget</th>
                  <th>Source</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {leads.map((l) => (
                  <tr key={l.id} className="border-t border-slate-100">
                    <td className="py-2">
                      <TempBadge temp={l.temperature} />
                    </td>
                    <td className="text-slate-600">{l.intent}</td>
                    <td className="text-slate-600">{l.budget_band}</td>
                    <td className="text-slate-500">{l.source}</td>
                    <td className="text-slate-600">{l.status}</td>
                  </tr>
                ))}
                {leads.length === 0 && <Empty cols={5} />}
              </tbody>
            </table>
          </Panel>
        </div>

        <Panel title={`Quote approvals (${quotes.length} pending)`}>
          <table className="w-full text-sm">
            <thead className="text-left text-slate-400">
              <tr>
                <th className="py-1">Quote</th>
                <th>Total (AED)</th>
                <th>Discount</th>
                <th>Reason</th>
                <th className="text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {quotes.map((q) => (
                <tr key={q.id} className="border-t border-slate-100">
                  <td className="py-2 font-mono text-xs">{q.id.slice(0, 8)}</td>
                  <td className="text-slate-700">{Number(q.total_aed).toLocaleString()}</td>
                  <td className="text-slate-600">{q.discount_pct}%</td>
                  <td className="text-slate-500">{q.approval_reason}</td>
                  <td className="text-right space-x-2 whitespace-nowrap">
                    <a
                      href={api.quotePdfUrl(q.id)}
                      target="_blank"
                      rel="noreferrer"
                      className="text-slate-500 hover:underline"
                    >
                      PDF
                    </a>
                    <button
                      onClick={() => approve(q.id)}
                      className="rounded bg-green-600 text-white px-2 py-0.5 text-xs"
                    >
                      Approve & send
                    </button>
                    <button
                      onClick={() => reject(q.id)}
                      className="rounded bg-slate-200 text-slate-700 px-2 py-0.5 text-xs"
                    >
                      Reject
                    </button>
                  </td>
                </tr>
              ))}
              {quotes.length === 0 && <Empty cols={5} />}
            </tbody>
          </table>
        </Panel>

        <Panel title={`Escalations (${escalations.length} open)`}>
          <table className="w-full text-sm">
            <thead className="text-left text-slate-400">
              <tr>
                <th className="py-1">Reason</th>
                <th>Urgency</th>
                <th>Summary</th>
                <th className="text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {escalations.map((e) => (
                <tr key={e.id} className="border-t border-slate-100">
                  <td className="py-2">
                    <span className="rounded px-2 py-0.5 text-xs bg-red-100 text-red-700">
                      {e.reason_code}
                    </span>
                  </td>
                  <td className="text-slate-600">{e.urgency}</td>
                  <td className="text-slate-500 max-w-sm truncate">{e.summary}</td>
                  <td className="text-right space-x-2 whitespace-nowrap">
                    <Link
                      href={`/dashboard/conversations/${e.conversation_id}`}
                      className="text-whatsapp-header hover:underline"
                    >
                      view
                    </Link>
                    <button
                      onClick={() => resolveEsc(e.id)}
                      className="rounded bg-green-600 text-white px-2 py-0.5 text-xs"
                    >
                      Resolve → agent
                    </button>
                  </td>
                </tr>
              ))}
              {escalations.length === 0 && <Empty cols={4} />}
            </tbody>
          </table>
        </Panel>

        <Panel title={`Scheduled follow-ups (${followups.length})`}>
          <table className="w-full text-sm">
            <thead className="text-left text-slate-400">
              <tr>
                <th className="py-1">When</th>
                <th>Channel</th>
                <th>Template</th>
                <th>Reason</th>
                <th className="text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {followups.map((f) => (
                <tr key={f.id} className="border-t border-slate-100">
                  <td className="py-2 text-slate-500">{fmtDate(f.scheduled_at)}</td>
                  <td className="text-slate-600">{f.channel}</td>
                  <td className="text-slate-600">{f.template_id}</td>
                  <td className="text-slate-500 max-w-xs truncate">{f.reason}</td>
                  <td className="text-right">
                    <button
                      onClick={() => cancelFu(f.id)}
                      className="rounded bg-slate-200 text-slate-700 px-2 py-0.5 text-xs"
                    >
                      Cancel
                    </button>
                  </td>
                </tr>
              ))}
              {followups.length === 0 && <Empty cols={5} />}
            </tbody>
          </table>
        </Panel>

        <Panel
          title={
            evalRun
              ? `Eval quality — latest run (${evalRun.provider}) ${evalRun.passed ? "✅ PASS" : "❌ FAIL"}`
              : "Eval quality"
          }
        >
          {!evalRun && (
            <div className="text-sm text-slate-400 py-2">
              No eval runs yet — run <code>make eval</code>.
            </div>
          )}
          {evalRun && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {Object.entries(EVAL_TARGETS).map(([k, target]) => {
                const v = evalRun.metrics[k];
                const ok = v >= target;
                return (
                  <div key={k} className="rounded border border-slate-100 p-2">
                    <div className="text-[11px] text-slate-500">{k}</div>
                    <div className={`text-lg font-semibold ${ok ? "text-green-600" : "text-red-600"}`}>
                      {v ?? "—"}
                    </div>
                    <div className="text-[10px] text-slate-400">target ≥ {target}</div>
                  </div>
                );
              })}
            </div>
          )}
        </Panel>
      </div>
    </main>
  );
}

function Tile({ label, value, accent }: { label: string; value?: number | string; accent?: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm">
      <div className="text-xs text-slate-500">{label}</div>
      <div className={`text-2xl font-bold ${accent ?? "text-slate-900"}`}>
        {value ?? "—"}
      </div>
    </div>
  );
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="font-semibold text-slate-900 mb-2">{title}</h2>
      {children}
    </div>
  );
}

function FilterRow({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: string[];
}) {
  return (
    <div className="flex items-center gap-2 mb-2 text-sm">
      <span className="text-slate-400">{label}:</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="border border-slate-200 rounded px-2 py-1"
      >
        {options.map((o) => (
          <option key={o} value={o}>
            {o === "" ? "all" : o}
          </option>
        ))}
      </select>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const color =
    status === "paused_for_human"
      ? "bg-amber-100 text-amber-700"
      : status === "closed"
        ? "bg-slate-100 text-slate-500"
        : "bg-green-100 text-green-700";
  return <span className={`rounded px-2 py-0.5 text-xs ${color}`}>{status}</span>;
}

function TempBadge({ temp }: { temp: string }) {
  const color =
    temp === "hot"
      ? "bg-orange-100 text-orange-700"
      : temp === "warm"
        ? "bg-yellow-100 text-yellow-700"
        : "bg-sky-100 text-sky-700";
  return <span className={`rounded px-2 py-0.5 text-xs ${color}`}>{temp}</span>;
}

function Empty({ cols }: { cols: number }) {
  return (
    <tr>
      <td colSpan={cols} className="py-4 text-center text-slate-400">
        No rows
      </td>
    </tr>
  );
}

function fmtDate(s: string | null): string {
  if (!s) return "—";
  return new Date(s).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function fmtSeconds(s: number | null): string {
  return s == null ? "—" : `${Math.round(s)}s`;
}
