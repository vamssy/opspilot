"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import "./console.css";
import "./landing.css";
import { Icon } from "@/components/console/icons";

const SPECS = [
  { ix: "01", ic: "route", h: "LangGraph agent loop", p: "An explicit, replayable state machine — ingest → classify → retrieve → plan → guard → act. Every transition is inspectable." },
  { ix: "02", ic: "wrench", h: "Typed tool-calling", p: "Every side effect is a Pydantic-validated tool call. Malformed calls are caught at the schema layer, not executed." },
  { ix: "03", ic: "shield", h: "Human-in-the-loop", p: "Discounts, refunds and contract sends route to an approval queue. Escalation is a deterministic guard in code — the LLM can't override it." },
  { ix: "04", ic: "search", h: "Grounded RAG", p: "A pgvector knowledge base means prices and policies are cited from source — never invented by the model." },
  { ix: "05", ic: "sparkle", h: "Evaluation framework", p: "Tool-call success, escalation precision/recall, grounding and CSAT — scored on a labelled set and gated in CI." },
  { ix: "06", ic: "activity", h: "Auditable & observable", p: "Every tool call carries a trace id and is logged for replay. Quotes render to VAT-compliant PDFs. Full audit trail, PII masked." },
];
const PIPE = [
  { ic: "download", nm: "ingest", ds: "inbound message" },
  { ic: "tag", nm: "classify", ds: "intent & fields" },
  { ic: "search", nm: "retrieve", ds: "grounded RAG" },
  { ic: "route", nm: "plan", ds: "choose tools" },
  { ic: "shield", nm: "guard", ds: "escalation as code", cls: "guard" },
  { ic: "zap", nm: "act", ds: "typed tool call", cls: "act" },
];
const STATS = [
  ["98", "%", "Tool-call success", "≥ 95%"],
  ["96", "%", "Grounding pass rate", "≥ 85%"],
  ["91", "%", "Escalation precision", "≥ 85%"],
  ["94", "%", "Intent accuracy", "≥ 85%"],
  ["4.5", "/5", "CSAT proxy", "≥ 4.0"],
];
const STACK: [string, string, string][] = [
  ["LLM", "Mock by default", "· Claude / Groq adapter"],
  ["Orchestration", "LangGraph", ""],
  ["Backend", "FastAPI", "· Pydantic v2 · SQLAlchemy"],
  ["Database", "Postgres 16", "· pgvector"],
  ["Cache / broker", "Redis 7", ""],
  ["Frontend", "Next.js 14", "· Tailwind"],
];
const GH = "https://github.com/vamssy/sme-ops-agent";

export default function Landing() {
  const [theme, setTheme] = useState("calm");
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    document.documentElement.setAttribute("data-density", "regular");
  }, [theme]);

  return (
    <div className="lp" id="top">
      <nav className="nav">
        <div className="container nav-in">
          <a className="brand" href="#top"><span className="logo">S</span><span className="name">SME Ops Agent</span></a>
          <span className="grow" />
          <Link className="nav-link hide-sm" href="/dashboard">Operator console</Link>
          <a className="nav-link hide-sm" href={GH} target="_blank" rel="noreferrer">GitHub ↗</a>
          <div className="theme-sw" role="group" aria-label="Theme">
            {["calm", "console", "editorial"].map((th) => (
              <button key={th} className={`sw-${th}`} aria-pressed={theme === th} title={th} onClick={() => setTheme(th)} />
            ))}
          </div>
        </div>
      </nav>

      <main>
        <section className="container hero">
          <div>
            <span className="eyebrow"><span className="beat" />WhatsApp-native AI · UAE SMEs</span>
            <h1 className="title">The AI operations agent that <span className="acc">qualifies, quotes &amp; closes</span> — with a human in the loop.</h1>
            <p className="lead">An autonomous WhatsApp agent backed by a lightweight CRM. It qualifies leads, grounds answers in a policy knowledge base, drafts quotes, and escalates the risky stuff to a human — every action typed, logged and replayable.</p>
            <div className="cta-row">
              <Link className="btn primary" href="/dashboard"><span className="ic"><Icon name="gauge" /></span>Open the live console</Link>
              <Link className="btn ghost" href="/chat"><span className="ic"><Icon name="bot" /></span>Try the chat</Link>
            </div>
            <div className="proof">
              <div className="p"><span className="pv">82%</span><span className="pl">handled autonomously</span></div>
              <div className="sep" />
              <div className="p"><span className="pv">~8s</span><span className="pl">first response</span></div>
              <div className="sep" />
              <div className="p"><span className="pv">100%</span><span className="pl">actions typed &amp; logged</span></div>
            </div>
          </div>

          <div className="peek">
            <div className="peek-h">
              <span className="av"><Icon name="bot" /></span>
              <div><div className="nm">JLT Brokerage</div><div className="st"><span className="beat" />AI agent · online</div></div>
              <span className="grow" />
              <span className="trace">trc_9b21f0a4</span>
            </div>
            <div className="peek-body">
              <div className="bubble cust"><div className="lbl">Customer</div>Another agency offered me 140k for a similar 2BR in Marina. Can you do better?</div>
              <div className="bubble bot"><div className="lbl">AI agent</div>Let me prepare a quote with a 12% discount to match — one moment.</div>
              <div className="guard-note"><Icon name="shield" />guard hold · discount 12% &gt; 5% agent limit → manager approval</div>
            </div>
            <div className="peek-foot">
              <span style={{ width: 16, height: 16, color: "var(--accent-strong)", display: "grid", placeItems: "center" }}><Icon name="file" /></span>
              <span className="txt">Quote held in <b>pending&nbsp;approval</b> · AED&nbsp;153,292</span>
              <span className="mini-btn">Reject</span>
              <span className="mini-btn go">Approve &amp; send</span>
            </div>
          </div>
        </section>

        <section className="pipe-band">
          <div className="container">
            <div className="pipe">
              {PIPE.map((s) => (
                <div className={"pipe-step" + (s.cls ? " " + s.cls : "")} key={s.nm}>
                  <div className="pipe-node"><Icon name={s.ic} /></div>
                  <span className="nm">{s.nm}</span><span className="ds">{s.ds}</span>
                </div>
              ))}
            </div>
            <div className="pipe-cap">An explicit, replayable <b>LangGraph</b> state machine — the guard node holds high-stakes actions <b>before</b> they execute.</div>
          </div>
        </section>

        <section className="container section">
          <div className="center">
            <div className="kicker">MEASURED, NOT CLAIMED</div>
            <h2 className="h2">Quality gated in CI on a checked-in eval set</h2>
            <p className="sub">Every release runs <span className="mono">make eval</span> against ground-truth labels. A failing gate blocks deploy.</p>
          </div>
          <div className="stats" style={{ marginTop: 34 }}>
            {STATS.map(([n, u, l, t]) => (
              <div className="stat" key={l}><div className="num">{n}<span className="u">{u}</span></div><div className="lbl">{l}</div><div className="tgt">target {t}</div></div>
            ))}
          </div>
        </section>

        <section className="container section" style={{ paddingTop: 8 }}>
          <div className="kicker">WHAT MAKES IT MORE THAN A CHATBOT</div>
          <h2 className="h2">Six things a prompt alone can&apos;t give you</h2>
          <div className="specs" style={{ marginTop: 30 }}>
            {SPECS.map((s) => (
              <div className="spec" key={s.ix}>
                <div className="spec-top"><span className="ix">{s.ix}</span><span className="ic"><Icon name={s.ic} /></span></div>
                <h3>{s.h}</h3><p>{s.p}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="container section" style={{ paddingTop: 8 }}>
          <div className="kicker">PORTFOLIO-OPTIMIZED STACK</div>
          <h2 className="h2">Lean infra, production-shaped</h2>
          <div className="stack" style={{ marginTop: 26 }}>
            {STACK.map(([l, v, s]) => (
              <div className="stk" key={l}><div className="l">{l}</div><div className="v">{v} {s && <span>{s}</span>}</div></div>
            ))}
          </div>
        </section>

        <section className="container section" style={{ paddingTop: 8 }}>
          <div className="cta-band">
            <div className="kicker">SEE IT RUN</div>
            <h2 className="h2">Step into the operator console</h2>
            <p className="sub center">Watch the approval inbox, expand a live agent trace, and release a held action — with realistic UAE-brokerage data.</p>
            <div className="cta-row" style={{ marginTop: 26 }}>
              <Link className="btn primary" href="/dashboard"><span className="ic"><Icon name="gauge" /></span>Open the live console</Link>
              <a className="btn ghost" href={GH} target="_blank" rel="noreferrer"><span className="ic"><Icon name="book" /></span>View the repository</a>
            </div>
          </div>
        </section>

        <footer className="container footer">
          <a className="brand" href="#top"><span className="logo">S</span><span className="name">SME Ops Agent</span></a>
          <span className="grow" />
          <span className="txt">Built with <span className="mono">FastAPI · LangGraph · pgvector · Next.js</span> — a portfolio project.</span>
        </footer>
      </main>
    </div>
  );
}
