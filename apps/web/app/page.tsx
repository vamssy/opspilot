"use client";

import Link from "next/link";
import "./console.css";
import "./landing.css";
import { Icon } from "@/components/console/icons";

const GH = "https://github.com/vamssy/opspilot";

const LOOP = [
  { ic: "download", nm: "ingest", ds: "inbound message" },
  { ic: "tag", nm: "classify", ds: "intent & fields" },
  { ic: "search", nm: "retrieve", ds: "grounded RAG" },
  { ic: "route", nm: "plan", ds: "choose tools" },
  { ic: "shield", nm: "guard", ds: "escalation as code", cls: "guard" },
  { ic: "zap", nm: "act", ds: "typed tool call", cls: "act" },
];

export default function Landing() {
  return (
    <div className="lp" id="top">
      {/* ── Nav ─────────────────────────────────────────────────────────── */}
      <nav className="nav">
        <div className="container nav-in">
          <a className="brand" href="#top"><span className="logo">O</span><span className="name">OpsPilot</span></a>
          <div className="nav-links">
            <a className="nav-link" href="#loop">How it works</a>
            <a className="nav-link" href="#capabilities">Capabilities</a>
            <a className="nav-link" href="#evals">Evaluation</a>
            <Link className="nav-link" href="/dashboard">Console</Link>
          </div>
          <div className="nav-actions">
            <a className="btn outline sm" href={GH} target="_blank" rel="noreferrer"><span className="ic"><Icon name="github" /></span>GitHub</a>
            <Link className="btn primary sm" href="/dashboard">Open console</Link>
          </div>
        </div>
      </nav>

      <main>
        {/* ── Hero ──────────────────────────────────────────────────────── */}
        <section className="hero">
          <div className="arc-wrap"><div className="arc bottom" /></div>
          <div className="container">
            <Link className="pill" href="/dashboard"><span className="dot" />Live operator console demo<span className="chev"><Icon name="chevron" /></span></Link>
            <h1 className="display">What will your <span className="em">agent</span> close today?</h1>
            <p className="lead">OpsPilot is an AI customer operations agent for SMEs — it drafts quotes, answers customers and takes real actions, with policy-as-code guardrails and human approval on every high-stakes move.</p>

            <div className="cmd">
              <div className="cmd-top">
                <span className="tenant">JLT Brokerage</span><span className="sep">·</span><span className="meta">trc_9b21f0a4</span>
                <span className="grow" />
                <span className="live"><span className="dot" />agent online</span>
              </div>
              <div className="cmd-body">
                <p className="cmd-draft"><span className="muted">draft action ·</span> Send quote for <b>2BR Dubai Marina</b> with a 12% discount to match competitor — <b>AED&nbsp;153,292</b>.</p>
                <span className="cmd-guard"><Icon name="shield" />guard hold · discount 12% &gt; 5% agent limit → manager approval</span>
              </div>
              <div className="cmd-foot">
                <span className="add"><Icon name="plus" /></span>
                <span className="grow" />
                <span className="plan"><Icon name="bulb" />Guarded</span>
                <button className="btn outline sm" type="button">Reject</button>
                <button className="btn primary sm" type="button">Approve &amp; send<Icon name="send" /></button>
              </div>
            </div>

            <div className="jump">
              <span className="lbl">or jump to</span>
              <Link className="opt" href="/dashboard"><Icon name="gauge" />Console</Link>
              <a className="opt" href={GH} target="_blank" rel="noreferrer"><Icon name="github" />GitHub</a>
            </div>
          </div>
        </section>

        {/* ── Stack cloud ───────────────────────────────────────────────── */}
        <section className="cloud">
          <div className="container">
            <div className="eyebrow">A production-grade runtime, built on</div>
            <div className="cloud-row">
              <span className="item">FastAPI</span>
              <span className="item">LangGraph</span>
              <span className="item"><span className="mono">pgvector</span></span>
              <span className="item">Postgres</span>
              <span className="item">Redis</span>
              <span className="item">Next.js</span>
            </div>
          </div>
        </section>

        {/* ── Statement + node + loop ───────────────────────────────────── */}
        <section className="section" id="loop">
          <div className="container statement">
            <div className="node-area"><div className="node" /></div>
            <div className="glow-head">
              <div className="eyebrow" style={{ marginBottom: 18 }}>The agent loop</div>
              <h2 className="h-grad">An explicit, <span className="em">replayable</span> state machine</h2>
            </div>
            <p className="sub" style={{ fontSize: 17, color: "var(--text-muted)", maxWidth: "50ch", margin: "18px auto 0", lineHeight: 1.6 }}>Every transition is inspectable. The guard node holds high-stakes actions before they ever execute.</p>
            <div className="loop">
              {LOOP.map((s) => (
                <div className={"lstep" + (s.cls ? " " + s.cls : "")} key={s.nm}>
                  <div className="lnode"><Icon name={s.ic} /></div>
                  <span className="nm">{s.nm}</span><span className="ds">{s.ds}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── Eval split ────────────────────────────────────────────────── */}
        <section className="section tight" id="evals">
          <div className="container">
            <div className="sec-head" style={{ marginBottom: 48 }}>
              <div className="eyebrow">Measured, not claimed</div>
              <h2 className="h-grad glow-head">Quality gated <span className="em">in CI</span></h2>
              <p className="sub">Every release runs the eval harness against checked-in ground-truth labels. A failing gate blocks deploy.</p>
            </div>
            <div className="split">
              <div className="card stat-card">
                <div className="big">98<span style={{ fontSize: ".5em", color: "var(--text-faint)" }}>%</span></div>
                <div className="cap">tool-call success</div>
                <div className="ds">Typed, validated calls that execute exactly as planned — measured on every run.</div>
              </div>
              <div className="card text-card">
                <h3>Regressions stop at the gate</h3>
                <p>The runtime ships with a checked-in eval set covering grounding, escalation and intent. <b>make eval</b> runs in CI on every release — drop below target and the deploy is blocked, not shipped.</p>
                <div className="metric-row">
                  <div className="metric"><span className="v">96%</span><span className="k">Grounding pass</span></div>
                  <div className="metric"><span className="v">91%</span><span className="k">Escalation precision</span></div>
                  <div className="metric"><span className="v">94%</span><span className="k">Intent accuracy</span></div>
                  <div className="metric"><span className="v">4.5</span><span className="k">CSAT proxy /5</span></div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── Bento capabilities ────────────────────────────────────────── */}
        <section className="section tight" id="capabilities">
          <div className="container">
            <div className="sec-head" style={{ marginBottom: 48 }}>
              <div className="eyebrow">More than a prompt</div>
              <h2 className="h-grad glow-head">Everything a safe agent needs. <span className="em">Built in.</span></h2>
            </div>
            <div className="bento">
              <div className="tile">
                <h3>Typed tool calls</h3>
                <p>Every side effect is a Pydantic-validated function.</p>
                <div className="viz-code">
                  <div><span className="b">SendQuote</span>(</div>
                  <div>&nbsp;&nbsp;amount=<span className="g">153292</span>,</div>
                  <div>&nbsp;&nbsp;discount=<span className="g">0.12</span>,</div>
                  <div>&nbsp;&nbsp;approved_by=<span className="b">manager</span>)</div>
                </div>
              </div>
              <div className="tile">
                <h3>Policy-as-code guard</h3>
                <p>Discounts, refunds and sends route to human approval through a deterministic guard the model can&apos;t override.</p>
              </div>
              <div className="tile tall">
                <div className="viz"><div className="glow-blob" style={{ width: 200, height: 200, right: -40, top: 30 }} /></div>
                <h3>Full audit trail</h3>
                <p>Every action carries a trace id and is logged for replay — reconstruct any decision, step by step.</p>
                <div className="viz-trace">
                  <div className="row"><span className="dot" />ingest · 4ms</div>
                  <div className="row"><span className="dot" />classify · 210ms</div>
                  <div className="row"><span className="dot" />retrieve · 88ms</div>
                  <div className="row dim"><span className="dot" />guard · hold</div>
                  <div className="row dim"><span className="dot" />act · pending</div>
                </div>
              </div>
              <div className="tile">
                <h3>Grounded retrieval</h3>
                <p>Prices and policies cited from a pgvector knowledge base — quoted from source, never invented.</p>
                <div className="viz"><div className="glow-blob" style={{ width: 160, height: 160, left: -30, bottom: -30, opacity: .5 }} /></div>
              </div>
              <div className="tile">
                <h3>CI-gated evals</h3>
                <p>Ground-truth eval set blocks regressions before deploy.</p>
                <div className="viz-num">96<span className="u">%</span></div>
              </div>
            </div>
          </div>
        </section>

        {/* ── Workflow cards ────────────────────────────────────────────── */}
        <section className="section">
          <div className="container">
            <div className="sec-head" style={{ marginBottom: 52 }}>
              <div className="eyebrow">The operator console</div>
              <h2 className="h-grad glow-head">A human in the loop, <span className="em">in command</span></h2>
              <p className="sub">Watch the approval queue, expand a live trace, and track quality — with realistic UAE-brokerage data.</p>
            </div>
            <div className="work">
              <div className="work-card">
                <h3>Approval inbox</h3>
                <p className="ds">Held actions queue for a human. Approve or reject — the runtime executes only what you release.</p>
                <div className="mini">
                  <div className="mh"><span className="t">Pending approval</span><span className="badge2">3 held</span></div>
                  <div className="mini-row"><span className="ico"><Icon name="file" /></span><span className="tx"><div className="a">Quote · 12% discount</div><div className="b">JLT Brokerage</div></span><span className="st hold">hold</span></div>
                  <div className="mini-row"><span className="ico"><Icon name="route" /></span><span className="tx"><div className="a">Refund · AED 4,200</div><div className="b">conv_71</div></span><span className="st hold">hold</span></div>
                  <div className="mini-row"><span className="ico"><Icon name="zap" /></span><span className="tx"><div className="a">Follow-up scheduled</div><div className="b">conv_88</div></span><span className="st ok">sent</span></div>
                </div>
              </div>
              <div className="work-card">
                <h3>Live trace</h3>
                <p className="ds">Expand any conversation to replay the agent&apos;s exact path through the graph, node by node.</p>
                <div className="mini">
                  <div className="mh"><span className="t">trc_9b21f0a4</span><span className="badge2">replay</span></div>
                  <div className="mini-trace" style={{ marginTop: 8 }}>
                    <div className="tr done"><span className="d" /><span className="lab">ingest</span><span className="ms">4ms</span></div>
                    <div className="tr done"><span className="d" /><span className="lab">classify</span><span className="ms">210ms</span></div>
                    <div className="tr done"><span className="d" /><span className="lab">retrieve</span><span className="ms">88ms</span></div>
                    <div className="tr"><span className="d" /><span className="lab">guard · hold</span><span className="ms">—</span></div>
                    <div className="tr"><span className="d" /><span className="lab">act</span><span className="ms">—</span></div>
                  </div>
                </div>
              </div>
              <div className="work-card">
                <h3>Quality dashboard</h3>
                <p className="ds">Track autonomy, latency and eval scores over time — every release plotted against its gate.</p>
                <div className="mini">
                  <div className="mh"><span className="t">Autonomous resolution</span><span className="badge2">30d</span></div>
                  <div className="mini-chart">
                    <svg viewBox="0 0 240 96" preserveAspectRatio="none">
                      <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3d87f5" stopOpacity=".5" /><stop offset="1" stopColor="#3d87f5" stopOpacity="0" /></linearGradient></defs>
                      <path d="M0,72 C30,66 50,58 78,50 C108,42 130,46 160,30 C190,16 214,18 240,10 L240,96 L0,96 Z" fill="url(#g)" />
                      <path d="M0,72 C30,66 50,58 78,50 C108,42 130,46 160,30 C190,16 214,18 240,10" fill="none" stroke="#6ba6ff" strokeWidth="2" />
                    </svg>
                  </div>
                  <div className="mini-foot"><span className="v">82%</span><span className="k">handled autonomously</span></div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── CTA ───────────────────────────────────────────────────────── */}
        <section className="cta">
          <div className="arc-wrap"><div className="arc top" /></div>
          <div className="container">
            <h2 className="display">Ready to see it <span className="em">run</span>?</h2>
            <p className="lead">Step into the operator console — release a held action, expand a live trace, and watch the guard do its job.</p>
            <div className="cta-actions">
              <Link className="btn primary" href="/dashboard"><Icon name="gauge" />Open the live console</Link>
              <a className="btn outline" href={GH} target="_blank" rel="noreferrer"><Icon name="github" />View the repository</a>
            </div>
          </div>
        </section>

        {/* ── Footer ────────────────────────────────────────────────────── */}
        <footer className="footer">
          <div className="container">
            <div className="footer-grid">
              <div>
                <a className="brand" href="#top"><span className="logo">O</span><span className="name">OpsPilot</span></a>
                <p className="tag">An AI customer operations agent for SMEs that safely executes high-stakes business actions, with a human in the loop.</p>
              </div>
              <div className="fcol">
                <h4>Product</h4>
                <Link href="/dashboard">Operator console</Link>
                <a href="#loop">How it works</a>
                <a href="#capabilities">Capabilities</a>
                <a href="#evals">Evaluation</a>
              </div>
              <div className="fcol">
                <h4>Resources</h4>
                <a href={GH} target="_blank" rel="noreferrer"><Icon name="github" />GitHub</a>
                <a href={GH} target="_blank" rel="noreferrer"><Icon name="book" />Documentation</a>
              </div>
              <div className="fcol">
                <h4>Demo tenant</h4>
                <Link href="/chat">Customer chat</Link>
                <Link href="/dashboard">JLT Brokerage</Link>
              </div>
            </div>
            <div className="footer-base">
              <span className="copy">© 2026 OpsPilot — a portfolio project.</span>
              <div className="stack">
                <span className="chip">FastAPI</span>
                <span className="chip">LangGraph</span>
                <span className="chip">pgvector</span>
                <span className="chip">Next.js</span>
              </div>
            </div>
          </div>
        </footer>
      </main>
    </div>
  );
}
