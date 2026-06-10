/* App shell: rail nav, topbar, views, state, Tweaks. */

const TWEAK_DEFAULTS = /*EDITMODE-BEGIN*/{
  "theme": "night",
  "density": "regular",
  "accent": "default",
  "grid": true
}/*EDITMODE-END*/;

const ACCENTS = {
  default: null,
  emerald: ["oklch(0.62 0.12 162)", "oklch(0.54 0.13 162)", "oklch(0.95 0.04 162)"],
  indigo: ["oklch(0.55 0.14 268)", "oklch(0.47 0.15 268)", "oklch(0.95 0.04 268)"],
  terracotta: ["oklch(0.62 0.13 42)", "oklch(0.54 0.14 40)", "oklch(0.95 0.04 50)"],
  azure: ["oklch(0.6 0.13 235)", "oklch(0.52 0.14 235)", "oklch(0.95 0.04 235)"],
};

function LiveView() {
  return (
    <div className="view-pad">
      <div className="panel">
        <div className="panel-h">
          <Icon name="activity" className="ic" />
          <span className="t">Live conversations</span>
          <span className="grow" />
          <span className="live-pill"><span className="beat" />on autopilot</span>
        </div>
        <div>
          {OPS.live.map((c) => (
            <div className="live-row" key={c.id}>
              <div className="av">{c.customer.name.split(" ").map((w) => w[0]).join("").slice(0, 2)}</div>
              <div className="mid">
                <div className="who">{c.customer.name} <span className="mono" style={{ fontWeight: 400, color: "var(--text-faint)", fontSize: 11 }}>{c.id}</span></div>
                <div className="last">{c.last}</div>
              </div>
              <TempBadge temp={c.temp} />
              {c.status === "paused_for_human"
                ? <Badge tone="warm" icon="pause">paused</Badge>
                : <Badge tone="accent" icon="zap">agent</Badge>}
              <span className="when">{c.at}</span>
            </div>
          ))}
        </div>
      </div>
      <p className="muted" style={{ fontSize: 12.5, marginTop: 14, lineHeight: 1.5 }}>
        The agent handles {pct(OPS.metrics.autonomy_rate)}% of turns end-to-end. Conversations only surface in your inbox
        when the guard layer holds a high-stakes action — discounts over 5%, refunds, or contract sends.
      </p>
    </div>
  );
}

function EvalsView() {
  return (
    <div>
      <EvalDrawer />
      <div className="view-pad" style={{ paddingTop: 0 }}>
        <p className="muted" style={{ fontSize: 12.5, lineHeight: 1.5 }}>
          Every metric is scored against a checked-in ground-truth eval set and gated in CI (<span className="mono">make eval</span>).
          A failing gate blocks deploy — escalation precision/recall guard against both over- and under-escalating.
        </p>
      </div>
    </div>
  );
}

function App() {
  const [t, setTweak] = useTweaks(TWEAK_DEFAULTS);
  const [view, setView] = useState("inbox");
  const [filter, setFilter] = useState("all");
  const [items, setItems] = useState(OPS.items);
  const [selId, setSelId] = useState(OPS.items[0].id);

  // apply theme + density + accent to <html>
  useEffect(() => {
    const r = document.documentElement;
    r.setAttribute("data-theme", t.theme);
    r.setAttribute("data-density", t.density);
    document.body.setAttribute("data-theme", t.theme);
    document.body.setAttribute("data-density", t.density);
    const acc = ACCENTS[t.accent];
    [r, document.body].forEach((el) => {
      if (acc) {
        el.style.setProperty("--accent", acc[0]);
        el.style.setProperty("--accent-strong", acc[1]);
        el.style.setProperty("--accent-weak", acc[2]);
      } else {
        el.style.removeProperty("--accent");
        el.style.removeProperty("--accent-strong");
        el.style.removeProperty("--accent-weak");
      }
    });
    document.body.style.backgroundImage = t.grid
      ? "linear-gradient(var(--grid-line) 1px, transparent 1px), linear-gradient(90deg, var(--grid-line) 1px, transparent 1px)" : "none";
    document.body.style.backgroundSize = "60px 60px";
  }, [t.theme, t.density, t.accent, t.grid]);

  const sel = items.find((i) => i.id === selId) || items[0];

  function resolveItem(id) {
    const rest = items.filter((i) => i.id !== id);
    setItems(rest);
    if (rest.length) setSelId(rest[0].id);
  }

  const NAV = [
    { id: "inbox", icon: "inbox", badge: items.length },
    { id: "live", icon: "activity" },
    { id: "evals", icon: "gauge" },
  ];

  const titles = {
    inbox: ["Approval inbox", "High-stakes actions the agent held for you"],
    live: ["Live conversations", "Everything the agent is handling right now"],
    evals: ["Agent quality", "Evaluation metrics, gated in CI"],
  };

  return (
    <div className="app">
      <nav className="rail">
        <div className="logo">O</div>
        {NAV.map((n) => (
          <button key={n.id} className={"rail-btn" + (view === n.id ? " active" : "")} onClick={() => setView(n.id)} title={n.id}>
            <Icon name={n.icon} />
            {n.badge ? <span className="dot">{n.badge}</span> : null}
          </button>
        ))}
        <div className="spacer" />
        <button className="rail-btn" title="settings"><Icon name="settings" /></button>
        <div className="avatar">RA</div>
      </nav>

      <div className="main">
        <header className="topbar">
          <div>
            <h1>{titles[view][0]}</h1>
            <div className="sub">{titles[view][1]}</div>
          </div>
          <div className="grow" />
          <span className="live-pill"><span className="beat" />JLT Brokerage · live</span>
        </header>

        {view === "inbox" && (
          <>
            <MetricsStrip />
            <div className="workspace">
              <Inbox items={items} selectedId={selId} onSelect={setSelId} filter={filter} setFilter={setFilter} />
              {sel
                ? <Detail item={sel} onResolve={resolveItem} />
                : <div className="detail"><div className="resolved"><div>
                    <div className="big"><Icon name="check" /></div>
                    <div style={{ fontFamily: "var(--font-display)", fontWeight: "var(--display-weight)", fontSize: 20, color: "var(--text)" }}>Inbox zero</div>
                    <p style={{ marginTop: 8 }}>No actions awaiting you. The agent has it from here.</p>
                  </div></div></div>}
            </div>
          </>
        )}
        {view === "live" && <div style={{ overflowY: "auto" }}><LiveView /></div>}
        {view === "evals" && <div style={{ overflowY: "auto" }}><EvalsView /></div>}
      </div>

      <TweaksPanel>
        <TweakSection label="Design direction" />
        <TweakSelect label="Theme" value={t.theme}
          options={[{ value: "night", label: "Night — cool dark (default)" }, { value: "calm", label: "Calm — light & airy" }, { value: "console", label: "Console — dark terminal" }, { value: "editorial", label: "Editorial — warm serif" }]}
          onChange={(v) => setTweak("theme", v)} />
        <TweakRadio label="Density" value={t.density} options={["compact", "regular", "comfy"]} onChange={(v) => setTweak("density", v)} />
        <TweakSection label="Accent" />
        <div className="twk-row">
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {["default", "emerald", "indigo", "terracotta", "azure"].map((k) => {
              const swatch = k === "default" ? "var(--accent)" : ACCENTS[k][0];
              const on = t.accent === k;
              return (
                <button key={k} title={k} onClick={() => setTweak("accent", k)}
                  style={{ width: 30, height: 30, borderRadius: 9, cursor: "pointer", background: swatch,
                    border: on ? "2px solid var(--text)" : "2px solid transparent",
                    boxShadow: on ? "0 0 0 2px var(--surface) inset" : "none" }} />
              );
            })}
          </div>
        </div>
        <TweakSection label="Surface" />
        <TweakToggle label="Dot grid background" value={t.grid} onChange={(v) => setTweak("grid", v)} />
      </TweaksPanel>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
