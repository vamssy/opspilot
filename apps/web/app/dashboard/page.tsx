"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CalendarClock,
  CheckCircle2,
  Clock,
  FileCheck2,
  Flame,
  MessagesSquare,
  Sparkles,
  Users,
  XCircle,
} from "lucide-react";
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
import { AppShell } from "@/components/AppShell";
import { Badge, Button, EmptyRow, Panel, StatCard } from "@/components/ui";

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
  const [convStatus, setConvStatus] = useState("");
  const [leadTemp, setLeadTemp] = useState("");

  function refresh() {
    api.metricsToday().then(setMetrics).catch(() => {});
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

  const act = (p: Promise<unknown>) => p.then(refresh).catch(() => {});

  return (
    <AppShell
      title="Operations Dashboard"
      subtitle="Live view of conversations, leads, approvals & agent quality"
      right={
        <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-500" /> Live
        </span>
      }
    >
      <section className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
        <StatCard label="Leads today" value={metrics?.leads_created} icon={<Users size={16} />} tone="blue" />
        <StatCard label="Hot leads" value={metrics?.hot_leads} icon={<Flame size={16} />} tone="orange" />
        <StatCard label="Pending approvals" value={metrics?.pending_approvals} icon={<FileCheck2 size={16} />} tone="amber" />
        <StatCard label="Avg 1st response" value={metrics ? fmtSec(metrics.avg_first_response_seconds) : undefined} icon={<Clock size={16} />} tone="green" />
        <StatCard label="Open escalations" value={metrics?.open_escalations} icon={<AlertTriangle size={16} />} tone="red" />
        <StatCard label="Conversations" value={metrics?.conversations_total} icon={<MessagesSquare size={16} />} tone="slate" />
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel
          title="Conversations"
          icon={<MessagesSquare size={16} />}
          action={<Select value={convStatus} onChange={setConvStatus} options={["", "agent", "paused_for_human", "closed"]} />}
        >
          <Table head={["Status", "Channel", "Last activity", ""]}>
            {conversations.slice(0, 8).map((c) => (
              <tr key={c.id} className="border-t border-slate-100 hover:bg-slate-50/60">
                <td className="py-2.5"><StatusBadge status={c.status} /></td>
                <td className="text-slate-600">{c.channel}</td>
                <td className="text-slate-500">{fmtDate(c.last_message_at)}</td>
                <td className="text-right">
                  <Link href={`/dashboard/conversations/${c.id}`} className="text-sm font-medium text-brand-600 hover:underline">view</Link>
                </td>
              </tr>
            ))}
            {conversations.length === 0 && <EmptyRow cols={4} />}
          </Table>
        </Panel>

        <Panel
          title="Leads"
          icon={<Users size={16} />}
          action={<Select value={leadTemp} onChange={setLeadTemp} options={["", "hot", "warm", "cold"]} />}
        >
          <Table head={["Temp", "Intent", "Budget", "Source", "Status"]}>
            {leads.slice(0, 8).map((l) => (
              <tr key={l.id} className="border-t border-slate-100 hover:bg-slate-50/60">
                <td className="py-2.5"><TempBadge temp={l.temperature} /></td>
                <td className="text-slate-600">{l.intent}</td>
                <td className="text-slate-600">{l.budget_band}</td>
                <td className="text-slate-500">{l.source}</td>
                <td className="text-slate-600">{l.status}</td>
              </tr>
            ))}
            {leads.length === 0 && <EmptyRow cols={5} />}
          </Table>
        </Panel>
      </div>

      <Panel title={`Quote approvals · ${quotes.length} pending`} icon={<FileCheck2 size={16} />}>
        <Table head={["Quote", "Total (AED)", "Discount", "Reason", "Action"]} lastRight>
          {quotes.map((q) => (
            <tr key={q.id} className="border-t border-slate-100 hover:bg-slate-50/60">
              <td className="py-2.5 font-mono text-xs text-slate-500">{q.id.slice(0, 8)}</td>
              <td className="font-medium text-slate-800">{Number(q.total_aed).toLocaleString()}</td>
              <td className="text-slate-600">{q.discount_pct}%</td>
              <td><Badge tone="amber">{q.approval_reason}</Badge></td>
              <td className="text-right">
                <div className="inline-flex items-center gap-2">
                  <Button variant="ghost" href={api.quotePdfUrl(q.id)}>PDF</Button>
                  <Button onClick={() => act(api.approveQuote(q.id))}>Approve &amp; send</Button>
                  <Button variant="soft" onClick={() => act(api.rejectQuote(q.id))}>Reject</Button>
                </div>
              </td>
            </tr>
          ))}
          {quotes.length === 0 && <EmptyRow cols={5} label="No quotes awaiting approval" />}
        </Table>
      </Panel>

      <Panel title={`Escalations · ${escalations.length} open`} icon={<AlertTriangle size={16} />}>
        <Table head={["Reason", "Urgency", "Summary", "Action"]} lastRight>
          {escalations.map((e) => (
            <tr key={e.id} className="border-t border-slate-100 hover:bg-slate-50/60">
              <td className="py-2.5"><Badge tone="red">{e.reason_code}</Badge></td>
              <td className="text-slate-600">{e.urgency}</td>
              <td className="max-w-sm truncate text-slate-500">{e.summary}</td>
              <td className="text-right">
                <div className="inline-flex items-center gap-2">
                  <Button variant="ghost" href={`/dashboard/conversations/${e.conversation_id}`}>view</Button>
                  <Button onClick={() => act(api.resolveEscalation(e.id, true))}>Resolve → agent</Button>
                </div>
              </td>
            </tr>
          ))}
          {escalations.length === 0 && <EmptyRow cols={4} label="No open escalations" />}
        </Table>
      </Panel>

      <Panel title={`Scheduled follow-ups · ${followups.length}`} icon={<CalendarClock size={16} />}>
        <Table head={["When", "Channel", "Template", "Reason", "Action"]} lastRight>
          {followups.map((f) => (
            <tr key={f.id} className="border-t border-slate-100 hover:bg-slate-50/60">
              <td className="py-2.5 text-slate-500">{fmtDate(f.scheduled_at)}</td>
              <td className="text-slate-600">{f.channel}</td>
              <td className="text-slate-600">{f.template_id}</td>
              <td className="max-w-xs truncate text-slate-500">{f.reason}</td>
              <td className="text-right"><Button variant="soft" onClick={() => act(api.cancelFollowup(f.id))}>Cancel</Button></td>
            </tr>
          ))}
          {followups.length === 0 && <EmptyRow cols={5} label="No scheduled follow-ups" />}
        </Table>
      </Panel>

      <Panel
        title="Evaluation quality"
        icon={<Sparkles size={16} />}
        action={
          evalRun ? (
            <Badge tone={evalRun.passed ? "green" : "red"}>
              {evalRun.passed ? "PASS" : "FAIL"} · {evalRun.provider} · {evalRun.num_cases} cases
            </Badge>
          ) : undefined
        }
      >
        {!evalRun ? (
          <div className="py-4 text-sm text-slate-400">
            No eval runs yet — run <code className="rounded bg-slate-100 px-1">make eval</code>.
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {Object.entries(EVAL_TARGETS).map(([k, target]) => {
              const v = evalRun.metrics[k];
              const ok = v >= target;
              return (
                <div key={k} className="rounded-xl border border-slate-100 bg-slate-50/50 p-3">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] text-slate-500">{label(k)}</span>
                    {ok ? <CheckCircle2 size={14} className="text-emerald-500" /> : <XCircle size={14} className="text-red-500" />}
                  </div>
                  <div className={`mt-1 text-lg font-bold ${ok ? "text-slate-900" : "text-red-600"}`}>{v ?? "—"}</div>
                  <div className="text-[10px] text-slate-400">target ≥ {target}</div>
                </div>
              );
            })}
          </div>
        )}
      </Panel>
    </AppShell>
  );
}

function Table({ head, children, lastRight }: { head: string[]; children: React.ReactNode; lastRight?: boolean }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs uppercase tracking-wide text-slate-400">
            {head.map((h, i) => (
              <th key={h + i} className={`pb-2 font-medium ${lastRight && i === head.length - 1 ? "text-right" : ""}`}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

function Select({ value, onChange, options }: { value: string; onChange: (v: string) => void; options: string[] }) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-600 outline-none focus:border-brand-400"
    >
      {options.map((o) => (
        <option key={o} value={o}>{o === "" ? "all" : o}</option>
      ))}
    </select>
  );
}

function StatusBadge({ status }: { status: string }) {
  const tone = status === "paused_for_human" ? "amber" : status === "closed" ? "slate" : "green";
  return <Badge tone={tone as "amber" | "slate" | "green"}>{status}</Badge>;
}
function TempBadge({ temp }: { temp: string }) {
  const tone = temp === "hot" ? "orange" : temp === "warm" ? "amber" : "sky";
  return <Badge tone={tone as "orange" | "amber" | "sky"}>{temp}</Badge>;
}

function label(k: string) {
  return k.replace(/_/g, " ").replace("rate", "").replace("proxy", "").trim();
}
function fmtDate(s: string | null) {
  return s ? new Date(s).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "—";
}
function fmtSec(s: number | null) {
  return s == null ? "—" : `${Math.round(s)}s`;
}
