"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import "../console.css";
import "../console-components.css";
import {
  api,
  EvalRun,
  InboxItem,
  ItemDetail,
  LiveConversation,
  TodayMetrics,
  ToolTrace,
} from "@/lib/api";
import { aed, Badge, hm, Icon, NODE_ICON, pct, TempBadge } from "@/components/console/icons";

const VAT = 0.05;
const EVAL_META: Record<string, { label: string; target: number; unit: string }> = {
  tool_call_success_rate: { label: "Tool-call success", target: 0.95, unit: "%" },
  escalation_precision: { label: "Escalation precision", target: 0.85, unit: "%" },
  escalation_recall: { label: "Escalation recall", target: 0.85, unit: "%" },
  intent_accuracy: { label: "Intent accuracy", target: 0.85, unit: "%" },
  qualification_field_accuracy: { label: "Qualification", target: 0.85, unit: "%" },
  lead_decision_accuracy: { label: "Lead decision", target: 0.85, unit: "%" },
  grounding_pass_rate: { label: "Grounding", target: 0.85, unit: "%" },
  csat_proxy: { label: "CSAT proxy", target: 4.0, unit: "/5" },
};

function quoteMath(items: { amount: number }[], discountPct: number) {
  const subtotal = items.reduce((s, li) => s + li.amount, 0);
  const discount = Math.round(subtotal * (discountPct / 100));
  const afterDisc = subtotal - discount;
  const vat = Math.round(afterDisc * VAT);
  return { subtotal, discount, afterDisc, vat, total: afterDisc + vat };
}

export default function Console() {
  const [view, setView] = useState<"inbox" | "live" | "evals">("inbox");
  const [theme, setTheme] = useState("night");
  const [items, setItems] = useState<InboxItem[]>([]);
  const [selId, setSelId] = useState<string | null>(null);
  const [filter, setFilter] = useState("all");
  const [metrics, setMetrics] = useState<TodayMetrics | null>(null);
  const [evalRun, setEvalRun] = useState<EvalRun | null>(null);
  const [live, setLive] = useState<LiveConversation[]>([]);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    document.documentElement.setAttribute("data-density", "regular");
  }, [theme]);

  function loadInbox() {
    api.consoleInbox().then((d) => {
      setItems(d);
      setSelId((cur) => cur ?? (d[0]?.id ?? null));
    }).catch(() => {});
  }
  useEffect(() => {
    loadInbox();
    api.metricsToday().then(setMetrics).catch(() => {});
    api.evals().then((r) => setEvalRun(r[0] ?? null)).catch(() => {});
    const t = setInterval(() => {
      api.metricsToday().then(setMetrics).catch(() => {});
    }, 10_000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    if (view === "live") api.consoleLive().then(setLive).catch(() => {});
  }, [view]);

  const sel = items.find((i) => i.id === selId) || null;

  function resolveItem(id: string) {
    const rest = items.filter((i) => i.id !== id);
    setItems(rest);
    setSelId(rest[0]?.id ?? null);
    api.metricsToday().then(setMetrics).catch(() => {});
  }

  const NAV = [
    { id: "inbox", icon: "inbox", badge: items.length },
    { id: "live", icon: "activity" },
    { id: "evals", icon: "gauge" },
  ] as const;
  const titles: Record<string, [string, string]> = {
    inbox: ["Approval inbox", "High-stakes actions the agent held for you"],
    live: ["Live conversations", "Everything the agent is handling right now"],
    evals: ["Agent quality", "Evaluation metrics, gated in CI"],
  };

  return (
    <div className="app">
      <nav className="rail">
        <div className="logo" style={{ fontStyle: "italic" }}>O</div>
        {NAV.map((n) => (
          <button key={n.id} className={"rail-btn" + (view === n.id ? " active" : "")} onClick={() => setView(n.id)} title={n.id}>
            <Icon name={n.icon} />
            {"badge" in n && n.badge ? <span className="dot">{n.badge}</span> : null}
          </button>
        ))}
        <div className="spacer" />
        <Link href="/chat" className="rail-btn" title="customer chat"><Icon name="send" /></Link>
        <div className="avatar">RA</div>
      </nav>

      <div className="main">
        <header className="topbar">
          <div>
            <h1>{titles[view][0]}</h1>
            <div className="sub">{titles[view][1]}</div>
          </div>
          <div className="grow" />
          <div className="theme-seg">
            {["night", "calm", "console", "editorial"].map((th) => (
              <button key={th} className={theme === th ? "on" : ""} onClick={() => setTheme(th)}>{th}</button>
            ))}
          </div>
          <span className="live-pill"><span className="beat" />JLT Brokerage · live</span>
        </header>

        {view === "inbox" && (
          <>
            <MetricsStrip m={metrics} />
            <div className="workspace">
              <Inbox items={items} selId={selId} onSelect={setSelId} filter={filter} setFilter={setFilter} />
              {sel ? (
                <Detail item={sel} onResolve={resolveItem} />
              ) : (
                <div className="detail"><div className="resolved"><div>
                  <div className="big"><Icon name="check" /></div>
                  <div style={{ fontFamily: "var(--font-display)", fontWeight: 700, fontSize: 20, color: "var(--text)" }}>Inbox zero</div>
                  <p style={{ marginTop: 8 }}>No actions awaiting you. The agent has it from here.</p>
                </div></div></div>
              )}
            </div>
          </>
        )}
        {view === "live" && <div style={{ overflowY: "auto" }}><LiveView live={live} autonomy={metrics?.autonomy_rate} /></div>}
        {view === "evals" && <div style={{ overflowY: "auto" }}><EvalsView e={evalRun} /></div>}
      </div>
    </div>
  );
}

function MetricsStrip({ m }: { m: TodayMetrics | null }) {
  const M = ({ k, v, unit, accent }: { k: string; v: number | string | null | undefined; unit?: string; accent?: boolean }) => (
    <div className="metric">
      <div className="k">{k}</div>
      <div className="v" style={accent ? { color: "var(--accent-strong)" } : undefined}>
        {v ?? "—"}{unit && <span className="unit">{unit}</span>}
      </div>
    </div>
  );
  return (
    <div className="metrics">
      <M k="Leads today" v={m?.leads_created} />
      <M k="Hot leads" v={m?.hot_leads} />
      <M k="Awaiting you" v={m?.pending_approvals} accent />
      <M k="Avg 1st reply" v={m?.avg_first_response_seconds != null ? Math.round(m.avg_first_response_seconds) : null} unit="s" />
      <M k="Open escalations" v={m?.open_escalations} />
      <M k="Autonomy" v={m?.autonomy_rate != null ? pct(m.autonomy_rate) : null} unit="%" />
    </div>
  );
}

function Inbox({ items, selId, onSelect, filter, setFilter }: {
  items: InboxItem[]; selId: string | null; onSelect: (id: string) => void; filter: string; setFilter: (f: string) => void;
}) {
  const TABS = [
    { id: "all", label: "All" },
    { id: "quote", label: "Quotes" },
    { id: "escalation", label: "Escalations" },
    { id: "high", label: "Urgent" },
  ];
  const shown = items.filter((it) =>
    filter === "all" ? true : filter === "high" ? it.urgency === "high" : it.kind === filter
  );
  return (
    <div className="inbox">
      <div className="inbox-head">
        <Icon name="inbox" style={{ width: 17, height: 17, color: "var(--accent)" }} />
        <span className="title">Approval inbox</span>
        <span className="count">{items.length}</span>
      </div>
      <div className="inbox-tabs">
        {TABS.map((t) => (
          <button key={t.id} className={"tab" + (filter === t.id ? " active" : "")} onClick={() => setFilter(t.id)}>{t.label}</button>
        ))}
      </div>
      <div className="inbox-list">
        {shown.map((it) => {
          const q = it.quote ? quoteMath(it.quote.line_items, it.quote.discount_pct) : null;
          return (
            <button key={it.id} className={"card" + (it.id === selId ? " sel" : "")} onClick={() => onSelect(it.id)}>
              <div className="row1">
                <span className={"urgency-dot " + it.urgency} />
                <span className="who">{it.customer.name}</span>
                <span className="time">{hm(it.receivedAt)}</span>
              </div>
              <div className="reason">{it.reason}</div>
              <div className="meta">
                <Badge tone={"kind-" + it.kind} icon={it.kind === "quote" ? "file" : "alert"}>
                  {it.kind === "quote" ? (it.reasonCode === "contract_send" ? "contract" : "quote") : "escalation"}
                </Badge>
                {it.lead && <TempBadge temp={it.lead.temperature} />}
                {q && <Badge tone="neutral">AED {aed(q.total)}</Badge>}
              </div>
            </button>
          );
        })}
        {shown.length === 0 && <div className="placeholder" style={{ marginTop: 8 }}><div className="mono">inbox zero — nothing in this filter</div></div>}
      </div>
    </div>
  );
}

function Detail({ item, onResolve }: { item: InboxItem; onResolve: (id: string) => void }) {
  const [done, setDone] = useState<null | "approved" | "rejected">(null);
  const [detail, setDetail] = useState<ItemDetail | null>(null);

  useEffect(() => {
    setDone(null);
    setDetail(null);
    api.consoleItem(item.conversation_id).then(setDetail).catch(() => {});
  }, [item.id, item.conversation_id]);

  async function decide(kind: "approved" | "rejected") {
    setDone(kind);
    try {
      if (item.kind === "quote") {
        await (kind === "approved" ? api.approveQuote(item.id) : api.rejectQuote(item.id));
      } else {
        await api.resolveEscalation(item.id, kind === "approved");
      }
    } catch { /* optimistic */ }
  }

  if (done) {
    return (
      <div className="detail"><div className="resolved"><div>
        <div className="big"><Icon name={done === "approved" ? "check" : "x"} /></div>
        <div style={{ fontFamily: "var(--font-display)", fontWeight: 700, fontSize: 20, color: "var(--text)" }}>
          {done === "approved" ? "Approved & returned to agent" : "Rejected — agent notified"}
        </div>
        <p style={{ maxWidth: 380, margin: "10px auto 0", lineHeight: 1.5 }}>
          {done === "approved"
            ? "The held action was released. The agent sends it to the customer and logs the tool call with your approval on the trace."
            : "The agent was told to revise. The customer sees no change; the conversation stays on autopilot."}
        </p>
        <button className="btn ghost" style={{ marginTop: 20 }} onClick={() => onResolve(item.id)}>Next item <Icon name="arrowRight" /></button>
      </div></div></div>
    );
  }

  const isQuote = item.kind === "quote";
  const q = item.quote ? quoteMath(item.quote.line_items, item.quote.discount_pct) : null;
  // Prefer the REAL persisted per-node trace; fall back to the labelled
  // reconstruction only for conversations recorded before trace persistence.
  const live = detail?.trace && detail.trace.steps.length > 0 ? detail.trace : null;
  const turns: Turn[] = live ? live.steps : deriveTurns(item, detail);

  return (
    <div className="detail">
      <div className="detail-inner">
        <div className="dh">
          <div className="grow">
            <div className="id">{item.trace_id || "trace —"} · {item.customer.phone}</div>
            <h2>{item.customer.name}</h2>
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", justifyContent: "flex-end" }}>
            <Badge tone={"kind-" + item.kind} icon={isQuote ? "file" : "alert"}>{item.reasonCode.replace(/_/g, " ")}</Badge>
            {item.lead && <TempBadge temp={item.lead.temperature} />}
          </div>
        </div>

        <p className="lede" dangerouslySetInnerHTML={{ __html: item.summary.replace(/(\d+%|AED [\d,]+|48[- ]hour|5%)/g, "<b>$1</b>") }} />

        <div className="detail-grid">
          <div>
            {isQuote && item.quote && q && (
              <div className="panel">
                <div className="panel-h"><Icon name="file" className="ic" /><span className="t">{item.quote.title}</span><span className="grow" /><Badge tone="neutral">valid {item.quote.valid_days}d</Badge></div>
                <div className="panel-b">
                  <table className="qtable"><tbody>
                    {item.quote.line_items.map((li, i) => (
                      <tr key={i}><td className="lbl">{li.label}</td><td className="amt">{aed(li.amount)}</td></tr>
                    ))}
                  </tbody></table>
                  <div style={{ marginTop: 10 }}>
                    <div className="qsum"><span>Subtotal</span><span className="v">AED {aed(q.subtotal)}</span></div>
                    {item.quote.discount_pct > 0 && <div className="qsum discount"><span>Discount · {item.quote.discount_pct}%</span><span className="v">− AED {aed(q.discount)}</span></div>}
                    <div className="qsum"><span className="muted">VAT · 5%</span><span className="v muted">AED {aed(q.vat)}</span></div>
                    <div className="qtotal"><span className="lbl">Total payable</span><span className="v"><small>AED</small>{aed(q.total)}</span></div>
                  </div>
                </div>
              </div>
            )}

            <div className="panel" style={isQuote ? { marginTop: 18 } : undefined}>
              <div className="panel-h"><Icon name="send" className="ic" /><span className="t">Conversation</span><span className="grow" /><Badge tone="warm" icon="pause">paused for human</Badge></div>
              <div className="panel-b">
                <div className="chat">
                  {(detail?.transcript || []).map((m, i) => (
                    <div key={i} className={"msg " + m.role}>
                      <div className="who">{m.role === "agent" ? "AI agent" : "customer"}</div>
                      <div>{m.text}</div>
                      <div className="when">{m.t}</div>
                    </div>
                  ))}
                  {!detail && <div className="muted mono" style={{ fontSize: 12 }}>loading transcript…</div>}
                </div>
              </div>
            </div>

            {!isQuote && item.suggested_action && (
              <div className="panel"><div className="panel-h"><Icon name="sparkle" className="ic" /><span className="t">Suggested action</span></div>
                <div className="panel-b" style={{ fontSize: 13.5, lineHeight: 1.55, color: "var(--text-muted)" }}>{item.suggested_action}</div></div>
            )}

            {item.lead && (
              <div className="panel"><div className="panel-h"><Icon name="user" className="ic" /><span className="t">Lead</span></div>
                <div className="panel-b"><dl className="kv">
                  <dt>Intent</dt><dd>{item.lead.intent}</dd>
                  <dt>Budget band</dt><dd>{item.lead.budget_band}</dd>
                  <dt>Urgency</dt><dd>{item.lead.urgency.replace(/_/g, " ")}</dd>
                  <dt>Qualification</dt><dd>{item.lead.score.toFixed(2)}</dd>
                </dl></div></div>
            )}
          </div>

          <div>
            <div className="panel">
              <div className="panel-h"><Icon name="route" className="ic" /><span className="t">Agent reasoning · LangGraph</span><span className="grow" />
                <span className="mono" style={{ fontSize: 10.5, color: live ? "var(--ok, #3aa76d)" : "var(--text-faint)" }}>
                  {live ? `live trace · ${live.total_ms ?? 0}ms` : "reconstructed from trace"}</span></div>
              <div className="panel-b"><div className="flow">
                {turns.map((t, i) => (
                  <div key={i} className={"step" + (t.blocked ? " blocked" : "")}>
                    <div className="node"><Icon name={NODE_ICON[t.node]} /></div>
                    <div className="body">
                      <div className="stitle">{t.label}{t.ms != null && <span className="ms">{t.ms}ms</span>}{t.blocked && <Badge tone="danger" icon="shield">guard hold</Badge>}</div>
                      <div className="sdetail">{t.detail}</div>
                      {t.cites && t.cites.length > 0 && (
                        <div>{t.cites.map((c, j) => <span className="cite" key={j}><Icon name="book" className="ic" /><span className="src">{c}</span></span>)}</div>
                      )}
                    </div>
                  </div>
                ))}
              </div></div>
            </div>

            <div className="panel">
              <div className="panel-h"><Icon name="wrench" className="ic" /><span className="t">Typed tool calls</span><span className="grow" />
                <span className="mono" style={{ fontSize: 10.5, color: "var(--text-faint)" }}>{detail?.tools.length ?? 0} calls · Pydantic-validated</span></div>
              <div className="panel-b">
                {(detail?.tools || []).map((t, i) => <ToolCall key={i} t={t} />)}
                {detail && detail.tools.length === 0 && <div className="muted mono" style={{ fontSize: 12 }}>no tool calls on this conversation</div>}
              </div>
            </div>
          </div>
        </div>

        <div className="actions">
          <div className="hint">
            {isQuote
              ? <>Releasing this approves the held tool call and lets the agent send it.{q && <> Customer pays <b className="mono">AED {aed(q.total)}</b>.</>}</>
              : <>This action is held by the guard layer — the agent cannot proceed without your decision.</>}
          </div>
          <button className="btn danger" onClick={() => decide("rejected")}><Icon name="x" /> {isQuote ? "Reject" : "Decline"}</button>
          <button className="btn primary" onClick={() => decide("approved")}>
            <Icon name="check" /> {isQuote ? (item.reasonCode === "contract_send" ? "Approve & send contract" : "Approve & send") : "Resolve → agent"}
          </button>
        </div>
      </div>
    </div>
  );
}

type Turn = { node: string; label: string; detail: string; ms?: number | null; blocked?: boolean; cites?: string[] };

function deriveTurns(item: InboxItem, detail: ItemDetail | null): Turn[] {
  const tools: ToolTrace[] = detail?.tools || [];
  const sp = tools.find((t) => t.name === "search_policy");
  const cites = sp?.output && Array.isArray((sp.output as { chunks?: { source: string }[] }).chunks)
    ? (sp.output as { chunks: { source: string }[] }).chunks.map((c) => c.source)
    : [];
  const actMs = tools.reduce((s, t) => s + (t.ms || 0), 0) || null;
  const turns: Turn[] = [
    { node: "ingest", label: "Ingest", detail: "Inbound message linked to the conversation." },
  ];
  if (item.lead) {
    turns.push({ node: "classify", label: "Classify intent", detail: `intent=${item.lead.intent} · budget=${item.lead.budget_band} · urgency=${item.lead.urgency}` });
  }
  if (sp) turns.push({ node: "retrieve", label: "Retrieve (RAG)", detail: "Grounded answer from the policy/pricing KB.", ms: sp.ms, cites });
  turns.push({ node: "plan", label: "Plan", detail: item.kind === "quote" ? "Draft quote from catalogue pricing." : "Compose a grounded response." });
  turns.push({
    node: "guard", label: "Guard", blocked: true,
    detail: item.kind === "quote"
      ? "Discount/total over policy → requires_approval. Enforced as code; the LLM cannot override."
      : `${item.reasonCode.replace(/_/g, " ")} → mandatory human review.`,
  });
  turns.push({ node: "act", label: "Act (held)", detail: "Validated tool call persisted; send held for your approval.", ms: actMs });
  return turns;
}

function ToolCall({ t }: { t: ToolTrace }) {
  const [open, setOpen] = useState(false);
  const statusIcon = t.status === "success" ? "checkCircle" : t.status === "requires_approval" ? "clock" : "x";
  return (
    <div className={"tool" + (open ? " open" : "")}>
      <div className="tool-h" onClick={() => setOpen(!open)}>
        <Icon name={statusIcon} className={"status-ic " + t.status} />
        <span className="name">{t.name}()</span>
        {t.requires_approval && <Badge tone="warm" icon="shield">approval</Badge>}
        <span className="grow" />
        {t.ms != null && <span className="ms">{t.ms}ms</span>}
        <Icon name="chevron" className="chev" />
      </div>
      {open && (
        <div className="tool-body">
          <div className="label">arguments</div>
          <pre>{JSON.stringify(t.args, null, 2)}</pre>
          <div className="label">output</div>
          <pre>{JSON.stringify(t.output, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}

function LiveView({ live, autonomy }: { live: LiveConversation[]; autonomy?: number | null }) {
  return (
    <div className="view-pad">
      <div className="panel">
        <div className="panel-h"><Icon name="activity" className="ic" /><span className="t">Live conversations</span><span className="grow" /><span className="live-pill"><span className="beat" />on autopilot</span></div>
        <div>
          {live.map((c) => (
            <div className="live-row" key={c.id}>
              <div className="av">{c.customer.name.split(" ").map((w) => w[0]).join("").slice(0, 2) || "?"}</div>
              <div className="mid">
                <div className="who">{c.customer.name} <span className="mono" style={{ fontWeight: 400, color: "var(--text-faint)", fontSize: 11 }}>{c.id.slice(0, 8)}</span></div>
                <div className="last">{c.last}</div>
              </div>
              <TempBadge temp={c.temp} />
              {c.status === "paused_for_human" ? <Badge tone="warm" icon="pause">paused</Badge> : <Badge tone="accent" icon="zap">agent</Badge>}
              <span className="when">{c.at}</span>
            </div>
          ))}
          {live.length === 0 && <div className="placeholder" style={{ margin: 16 }}><div className="mono">no conversations yet</div></div>}
        </div>
      </div>
      {autonomy != null && (
        <p className="muted" style={{ fontSize: 12.5, marginTop: 14, lineHeight: 1.5 }}>
          The agent handles {pct(autonomy)}% of conversations end-to-end. They surface in your inbox only when the guard
          layer holds a high-stakes action — discounts over 5%, refunds, or contract sends.
        </p>
      )}
    </div>
  );
}

function EvalsView({ e }: { e: EvalRun | null }) {
  if (!e) return <div className="view-pad"><div className="placeholder"><div className="mono">no eval runs yet — run `make eval`</div></div></div>;
  return (
    <div>
      <div className="evalwrap">
        <div className="eval">
          <div className="panel-h">
            <Icon name="sparkle" className="ic" /><span className="t">Agent quality · evaluation set</span><span className="grow" />
            <Badge tone="accent">{e.passed ? "PASS" : "FAIL"}</Badge>
            <span className="mono" style={{ fontSize: 11, color: "var(--text-faint)", marginLeft: 8 }}>{e.provider} · {e.model || "mock"} · {e.num_cases} cases</span>
          </div>
          <div className="eval-grid">
            {Object.entries(EVAL_META).map(([key, meta]) => {
              const value = e.metrics[key] ?? 0;
              const isRatio = meta.unit === "%";
              const display = isRatio ? pct(value) : value;
              const tgt = isRatio ? pct(meta.target) : meta.target;
              const fill = isRatio ? value * 100 : (value / 5) * 100;
              const ok = value >= meta.target;
              return (
                <div className="eval-cell" key={key}>
                  <div className="k"><Icon name={ok ? "checkCircle" : "x"} style={{ width: 12, height: 12, color: ok ? "var(--ok)" : "var(--danger)" }} />{meta.label}</div>
                  <div className="v">{display}<span style={{ fontSize: 12, color: "var(--text-faint)", fontWeight: 500 }}>{meta.unit}</span></div>
                  <div className="bar"><i style={{ width: fill + "%", background: ok ? "var(--accent)" : "var(--danger)" }} /></div>
                  <div className="tgt">target ≥ {tgt}{meta.unit}</div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
      <div className="view-pad" style={{ paddingTop: 0 }}>
        <p className="muted" style={{ fontSize: 12.5, lineHeight: 1.5 }}>
          Every metric is scored against a checked-in ground-truth eval set and gated in CI (<span className="mono">make eval</span>).
          A failing gate blocks deploy — escalation precision/recall guard against both over- and under-escalating.
        </p>
      </div>
    </div>
  );
}
