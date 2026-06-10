/* Customer chat — interactive scripted conversation inside the iOS frame. */
const { useState, useEffect, useRef } = React;

// ── small inline glyphs not in the shared Icon set ───────────────────────
function BotGlyph() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 8V4H8" /><rect x="4" y="8" width="16" height="12" rx="3" />
      <path d="M2 14h2 M20 14h2 M9 13v2 M15 13v2" />
    </svg>
  );
}
function Ticks() {
  return (
    <svg viewBox="0 0 18 12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M1 7l3.5 3.5L11 4" /><path d="M7 10.5L8 9.5 M10.5 7L17 .5" />
    </svg>
  );
}

// ── conversation content ─────────────────────────────────────────────────
const QUOTE = {
  title: "Marina Gate 2 · 2BR · Marina view",
  line_items: [
    { label: "Annual rent — high floor", amount: 158000 },
    { label: "Agency commission · 5%", amount: 7900 },
  ],
  discount_pct: 0, valid_days: 7,
};
const QUOTE_DISC = { ...QUOTE, discount_pct: 12 };

const GREETING = {
  from: "agent", kind: "text",
  text: "Marhaba 👋 I'm the JLT Brokerage assistant. Tell me what you're after and I'll help you find it — viewings, quotes and all.",
};
const START_SUGGS = ["🏠 2BR in Dubai Marina, ~150k", "Show me a Marina 2-bed"];

// STEPS[i] = agent's response to the i-th user message
const STEPS = [
  {
    agent: [{ from: "agent", kind: "grounded",
      text: "Great choice. Dubai Marina 2-beds rent for AED 130k–165k a year — I have a high-floor, Marina-view unit in Marina Gate 2 at AED 158,000/yr.",
      cite: "pricing.marina-2br" }],
    suggestions: ["What's the commission?", "Any agency fees?"],
  },
  {
    agent: [{ from: "agent", kind: "grounded",
      text: "The rental commission is 5% of the annual rent, paid by the tenant. It's non-refundable once the Ejari tenancy contract is signed.",
      cite: "policy.commission" }],
    suggestions: ["Send me a quote for that unit", "Put together a quote"],
  },
  {
    agent: [
      { from: "agent", kind: "text", text: "Absolutely — here's your quote 👇" },
      { from: "agent", kind: "quote", quote: QUOTE },
    ],
    suggestions: ["Another agent offered 140k — match it?", "Can you do 12% off?"],
  },
  {
    agent: [
      { from: "agent", kind: "text", text: "Let me see what I can do on the price…" },
      { from: "agent", kind: "notice", tone: "hold",
        text: "A 12% discount is above what I can approve on my own — a team member is reviewing it now. I'll update you in a moment." },
    ],
    delayed: {
      after: 2400,
      agent: [
        { from: "agent", kind: "notice", tone: "ok", text: "Approved! Here's your updated quote with the 12% match." },
        { from: "agent", kind: "quote", quote: QUOTE_DISC },
      ],
      suggestions: ["Perfect, let's proceed ✅", "Great, book me in"],
    },
  },
  {
    agent: [{ from: "agent", kind: "text",
      text: "Wonderful! 🎉 I've shared your details with our team — they'll send the tenancy contract for signing shortly. Anything else I can help with?" }],
    suggestions: ["Start over"],
  },
];

// ── message renderers ──────────────────────────────────────────────────────
function Cite({ id }) {
  const k = OPS.kb[id];
  if (!k) return null;
  return (
    <div className="msg-cite">
      <Icon name="book" />
      <span><b>{k.title}</b> · </span>
      <span className="src">{k.source}</span>
    </div>
  );
}

function QuoteCard({ quote, time }) {
  const m = OPS.quoteMath(quote);
  return (
    <div className="qc">
      <div className="qc-h">
        <Icon name="file" />
        <span className="t">{quote.title}</span>
        <span className="v">valid {quote.valid_days}d</span>
      </div>
      <div className="qc-b">
        {quote.line_items.map((li, i) => (
          <div className="qc-li" key={i}><span className="l">{li.label}</span><span className="a">{aed(li.amount)}</span></div>
        ))}
        <div className="qc-sum"><span>Subtotal</span><span className="a">AED {aed(m.subtotal)}</span></div>
        {quote.discount_pct > 0 && (
          <div className="qc-sum disc"><span>Discount · {quote.discount_pct}%</span><span className="a">− AED {aed(m.discount)}</span></div>
        )}
        <div className="qc-sum"><span>VAT · 5%</span><span className="a">AED {aed(m.vat)}</span></div>
        <div className="qc-total"><span className="l">Total payable</span><span className="a"><small>AED</small>{aed(m.total)}</span></div>
      </div>
      <div className="qc-time">{time}</div>
    </div>
  );
}

function Message({ m }) {
  if (m.kind === "notice") {
    return (
      <div className={"notice " + (m.tone || "hold")}>
        <Icon name={m.tone === "ok" ? "check" : "shield"} />
        <span><b>{m.tone === "ok" ? "Approved by a human · " : "Held for review · "}</b>{m.text}</span>
      </div>
    );
  }
  if (m.kind === "quote") return <QuoteCard quote={m.quote} time={m.time} />;
  if (m.kind === "typing") {
    return <div className="row agent"><div className="msg agent" style={{ padding: 0 }}><div className="typing"><i /><i /><i /></div></div></div>;
  }
  return (
    <div className={"row " + m.from}>
      <div className={"msg " + m.from}>
        <div>{m.text}</div>
        {m.kind === "grounded" && <Cite id={m.cite} />}
        <div className="time">{m.time}{m.from === "me" && <Ticks />}</div>
      </div>
    </div>
  );
}

// ── app ──────────────────────────────────────────────────────────────────
const THEMES = [
  { value: "night", label: "Night" },
  { value: "calm", label: "Calm" },
  { value: "console", label: "Console" },
  { value: "editorial", label: "Editorial" },
];
const ACCENTS = {
  default: null,
  emerald: ["oklch(0.62 0.12 162)", "oklch(0.54 0.13 162)", "oklch(0.95 0.04 162)"],
  indigo: ["oklch(0.55 0.14 268)", "oklch(0.47 0.15 268)", "oklch(0.95 0.04 268)"],
  terracotta: ["oklch(0.62 0.13 42)", "oklch(0.54 0.14 40)", "oklch(0.95 0.04 50)"],
  azure: ["oklch(0.6 0.13 235)", "oklch(0.52 0.14 235)", "oklch(0.95 0.04 235)"],
};

const TWEAK_DEFAULTS = /*EDITMODE-BEGIN*/{
  "theme": "night",
  "accent": "default"
}/*EDITMODE-END*/;

function ChatApp() {
  const [t, setTweak] = useTweaks(TWEAK_DEFAULTS);
  const [messages, setMessages] = useState([]);
  const [suggs, setSuggs] = useState([]);
  const [typing, setTyping] = useState(false);
  const [input, setInput] = useState("");
  const stepRef = useRef(0);
  const clockRef = useRef(41);
  const scrollRef = useRef(null);
  const timers = useRef([]);

  function nextTime() {
    const m = clockRef.current; const mm = m % 60; const hh = 9 + Math.floor(m / 60);
    clockRef.current += 1;
    return hh + ":" + String(mm).padStart(2, "0");
  }
  const stamp = (msg) => ({ ...msg, time: msg.time || nextTime(), id: Math.random().toString(36).slice(2) });

  function reset() {
    timers.current.forEach(clearTimeout); timers.current = [];
    stepRef.current = 0; clockRef.current = 41;
    setTyping(false); setSuggs([]);
    setMessages([stamp(GREETING)]);
    const tm = setTimeout(() => setSuggs(START_SUGGS), 500);
    timers.current.push(tm);
  }
  useEffect(() => { reset(); return () => timers.current.forEach(clearTimeout); }, []);

  // theme / accent
  useEffect(() => {
    [document.documentElement, document.body].forEach((el) => {
      el.setAttribute("data-theme", t.theme);
      const acc = ACCENTS[t.accent];
      if (acc) { el.style.setProperty("--accent", acc[0]); el.style.setProperty("--accent-strong", acc[1]); el.style.setProperty("--accent-weak", acc[2]); }
      else { el.style.removeProperty("--accent"); el.style.removeProperty("--accent-strong"); el.style.removeProperty("--accent-weak"); }
    });
  }, [t.theme, t.accent]);

  useEffect(() => {
    const el = scrollRef.current;
    if (el) { const tm = setTimeout(() => { el.scrollTop = el.scrollHeight; }, 60); timers.current.push(tm); }
  }, [messages, typing, suggs]);

  function send(text) {
    const clean = (text ?? "").trim();
    if (!clean || typing) return;
    if (clean === "Start over") { reset(); setInput(""); return; }

    setSuggs([]);
    setInput("");
    setMessages((m) => [...m, stamp({ from: "me", kind: "text", text: clean })]);

    const step = STEPS[stepRef.current];
    stepRef.current += 1;

    setTyping(true);
    const t1 = setTimeout(() => {
      setTyping(false);
      if (!step) {
        setMessages((m) => [...m, stamp({ from: "agent", kind: "text", text: "Thanks! A team member will follow up with you on that shortly. 🙌" })]);
        setSuggs(["Start over"]);
        return;
      }
      setMessages((m) => [...m, ...step.agent.map(stamp)]);
      if (step.delayed) {
        const t2 = setTimeout(() => {
          setTyping(true);
          const t3 = setTimeout(() => {
            setTyping(false);
            setMessages((m) => [...m, ...step.delayed.agent.map(stamp)]);
            setSuggs(step.delayed.suggestions);
          }, 1100);
          timers.current.push(t3);
        }, step.delayed.after);
        timers.current.push(t2);
      } else {
        setSuggs(step.suggestions || []);
      }
    }, 950);
    timers.current.push(t1);
  }

  const dark = t.theme === "console" || t.theme === "night";

  return (
    <div className="stage">
      <div className="stage-top">
        <a className="brand" href="SME Ops Landing.html">
          <span className="logo">O</span><span className="nm">OpsPilot</span>
        </a>
        <span className="grow" />
        <a href="SME Ops Console.html">Operator console →</a>
      </div>

      <IOSDevice dark={dark}>
        <div className="chat-root">
          <div className="chat-hd">
            <span className="back"><Icon name="chevron" style={{ transform: "rotate(180deg)" }} /></span>
            <span className="av"><BotGlyph /></span>
            <div className="meta">
              <div className="nm">JLT Brokerage</div>
              <div className="st"><span className="beat" />AI agent · online</div>
            </div>
            <span className="info"><Icon name="search" /></span>
          </div>

          <div className="chat-scroll" ref={scrollRef}>
            <div className="day">Today</div>
            {messages.map((m) => <Message key={m.id} m={m} />)}
            {typing && <Message m={{ kind: "typing" }} />}
          </div>

          {suggs.length > 0 && (
            <div className="suggs">
              {suggs.map((s) => <button key={s} className="sugg" onClick={() => send(s)}>{s}</button>)}
            </div>
          )}

          <div className="composer">
            <span className="c-tools"><Icon name="sparkle" /></span>
            <input className="c-input" placeholder="Message" value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send(input)} />
            <button className="c-send" onClick={() => send(input)} disabled={!input.trim() || typing}>
              <Icon name="send" />
            </button>
          </div>
        </div>
      </IOSDevice>

      <div className="stage-cap">
        Customer-facing agent channel, wired live to the runtime. Tap a suggested reply to advance the demo — the agent qualifies, cites the
        knowledge base, drafts a quote, and routes the discount through <span className="mono">human-in-the-loop</span> approval.
      </div>

      <TweaksPanel>
        <TweakSection label="Design direction" />
        <TweakSelect label="Theme" value={t.theme} options={THEMES} onChange={(v) => setTweak("theme", v)} />
        <TweakSection label="Accent" />
        <div className="twk-row">
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {Object.keys(ACCENTS).map((k) => {
              const sw = k === "default" ? "var(--accent)" : ACCENTS[k][0];
              const on = t.accent === k;
              return <button key={k} title={k} onClick={() => setTweak("accent", k)}
                style={{ width: 30, height: 30, borderRadius: 9, cursor: "pointer", background: sw, border: on ? "2px solid var(--text)" : "2px solid transparent" }} />;
            })}
          </div>
        </div>
      </TweaksPanel>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<ChatApp />);
