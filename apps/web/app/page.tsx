import Link from "next/link";
import {
  ArrowRight,
  Bot,
  ClipboardCheck,
  Database,
  FileText,
  Gauge,
  MessageSquare,
  ShieldCheck,
  Workflow,
} from "lucide-react";

const FEATURES = [
  { icon: Workflow, title: "LangGraph agent loop", body: "An explicit, replayable state machine — ingest → classify → retrieve → plan → guard → act." },
  { icon: ClipboardCheck, title: "Typed tool-calling", body: "Every side effect is a Pydantic-validated tool call. Malformed calls are caught, not executed." },
  { icon: ShieldCheck, title: "Human-in-the-loop", body: "Discounts, refunds and contracts route to an approval queue. Escalation is code, not a prompt." },
  { icon: Database, title: "Grounded RAG", body: "pgvector knowledge base means prices and policies are cited, never invented." },
  { icon: Gauge, title: "Evaluation framework", body: "Tool-call success, escalation precision/recall, grounding & CSAT — gated in CI." },
  { icon: FileText, title: "Auditable & observable", body: "Every tool call logged with a trace id; quotes render to PDF; full audit trail." },
];

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-50">
      <div className="grid-pattern">
        {/* Nav */}
        <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
          <div className="flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white shadow-glow">
              <Bot size={20} />
            </div>
            <span className="text-lg font-semibold tracking-tight">SME Ops Agent</span>
          </div>
          <a
            href="https://github.com/vamssy/sme-ops-agent"
            target="_blank"
            rel="noreferrer"
            className="text-sm font-medium text-slate-500 hover:text-slate-900"
          >
            GitHub ↗
          </a>
        </header>

        {/* Hero */}
        <section className="mx-auto max-w-4xl px-6 pb-16 pt-12 text-center">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">
            <span className="h-1.5 w-1.5 rounded-full bg-brand-500" /> WhatsApp-native AI for UAE SMEs
          </div>
          <h1 className="text-balance text-4xl font-bold leading-tight tracking-tight text-slate-900 sm:text-5xl">
            The AI operations agent that <span className="gradient-text">qualifies, quotes &amp; closes</span> — with a human in the loop.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-lg text-slate-600">
            An autonomous WhatsApp agent backed by a lightweight CRM. It qualifies leads,
            grounds answers in a policy knowledge base, drafts quotes, and escalates the
            risky stuff to a human — every action typed, logged and replayable.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/chat"
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-5 py-3 text-sm font-semibold text-white shadow-glow transition hover:bg-brand-700"
            >
              <MessageSquare size={18} /> Try the chat
            </Link>
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              <Gauge size={18} /> Open the dashboard <ArrowRight size={16} />
            </Link>
          </div>
        </section>
      </div>

      {/* Features */}
      <section className="mx-auto max-w-6xl px-6 pb-20">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <div
              key={f.title}
              className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-card transition hover:-translate-y-0.5 hover:shadow-soft"
            >
              <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                <f.icon size={20} />
              </div>
              <h3 className="font-semibold text-slate-900">{f.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{f.body}</p>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-slate-200 py-8 text-center text-sm text-slate-400">
        Built with FastAPI · LangGraph · pgvector · Next.js — a portfolio project.
      </footer>
    </main>
  );
}
