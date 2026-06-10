"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import "../console.css";
import "../chat.css";
import { api, wsBase } from "@/lib/api";
import { Icon } from "@/components/console/icons";
import { IOSDevice } from "@/components/console/IOSDevice";

type Msg = { direction: string; sender_role: string; content: string; message_type: string; created_at: string };

const SUGGESTIONS = [
  "🏠 2BR in Dubai Marina, ~150k",
  "What's the commission on a rental?",
  "Can I get a quote with a discount?",
];

function getPhone(): string {
  if (typeof window === "undefined") return "+971500000000";
  let p = localStorage.getItem("sme_phone");
  if (!p) {
    p = "+9715" + Math.floor(10_000_000 + Math.random() * 89_999_999);
    localStorage.setItem("sme_phone", p);
  }
  return p;
}

function Ticks() {
  return (
    <svg viewBox="0 0 18 12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M1 7l3.5 3.5L11 4" /><path d="M10.5 7L17 .5" />
    </svg>
  );
}

export default function Chat() {
  const [theme, setTheme] = useState("night");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => { document.documentElement.setAttribute("data-theme", theme); }, [theme]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const conv = await api.createConversation(getPhone());
      const detail = await api.conversation(conv.id);
      if (cancelled) return;
      setMessages(detail.messages as Msg[]);
      const ws = new WebSocket(`${wsBase()}/ws/chat/${conv.id}`);
      wsRef.current = ws;
      ws.onopen = () => setConnected(true);
      ws.onclose = () => setConnected(false);
      ws.onmessage = (ev) => {
        const f = JSON.parse(ev.data);
        if (f.type === "typing") setTyping(true);
        else if (f.type === "message") { setTyping(false); setMessages((m) => [...m, f.message]); }
        else if (f.type === "error") {
          setTyping(false);
          setMessages((m) => [...m, { direction: "outbound", sender_role: "system", content: f.message, message_type: "system_notice", created_at: new Date().toISOString() }]);
        }
      };
    })();
    return () => { cancelled = true; wsRef.current?.close(); };
  }, []);

  useEffect(() => { scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" }); }, [messages, typing]);

  function send(text?: string) {
    const t = (text ?? input).trim();
    if (!t || wsRef.current?.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({ type: "message", content: t }));
    setInput("");
  }

  const showSuggs = messages.length <= 1;

  return (
    <div className="cp">
      <div className="stage-top">
        <Link className="brand" href="/"><span className="logo">O</span><span className="nm">OpsPilot</span></Link>
        <span className="grow" />
        <div className="theme-seg" role="group" aria-label="Theme">
          {["night", "calm", "console", "editorial"].map((th) => (
            <button key={th} className={theme === th ? "on" : ""} aria-pressed={theme === th} onClick={() => setTheme(th)}>{th}</button>
          ))}
        </div>
        <Link href="/dashboard" style={{ marginLeft: 12 }}>Operator console →</Link>
      </div>

      <IOSDevice dark={theme === "console" || theme === "night"}>
        <div className="chat-root">
          <div className="chat-hd">
            <span className="back"><Icon name="chevron" style={{ transform: "rotate(180deg)" }} /></span>
            <span className="av"><Icon name="bot" /></span>
            <div className="meta">
              <div className="nm">JLT Brokerage</div>
              <div className="st"><span className="beat" />{connected ? "AI agent · online" : "connecting…"}</div>
            </div>
            <span className="info"><Icon name="search" /></span>
          </div>

          <div className="chat-scroll" ref={scrollRef}>
            <div className="day">Today</div>
            {messages.map((m, i) => <Bubble key={i} m={m} />)}
            {typing && <div className="row agent"><div className="msg agent" style={{ padding: 0 }}><div className="typing"><i /><i /><i /></div></div></div>}
          </div>

          {showSuggs && (
            <div className="suggs">
              {SUGGESTIONS.map((s) => <button key={s} className="sugg" onClick={() => send(s)}>{s}</button>)}
            </div>
          )}

          <div className="composer">
            <span className="c-tools"><Icon name="sparkle" /></span>
            <input className="c-input" placeholder="Message" value={input}
              onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send()} />
            <button className="c-send" onClick={() => send()} disabled={!input.trim()}><Icon name="send" /></button>
          </div>
        </div>
      </IOSDevice>

      <div className="stage-cap">
        Customer-facing agent channel — wired live to the real LangGraph agent over WebSocket. It qualifies, grounds
        answers in the knowledge base, drafts quotes, and routes discounts through <span className="mono">human-in-the-loop</span> approval.
      </div>
    </div>
  );
}

function Bubble({ m }: { m: Msg }) {
  const mine = m.direction === "inbound";
  const time = new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  if (m.message_type === "system_notice") {
    return (
      <div className="notice hold">
        <Icon name="shield" />
        <span><b>Held for review · </b>{m.content}</span>
      </div>
    );
  }

  // A delivered quote renders as a dedicated card (chrome around the rendered
  // quotation text the backend sends).
  if (m.message_type === "quote_card") {
    return (
      <div className="qc">
        <div className="qc-h"><Icon name="file" /><span className="t">Quotation</span><span className="v">JLT Brokerage</span></div>
        <div className="qc-b"><div className="qc-text">{m.content}</div></div>
        <div className="qc-time">{time}</div>
      </div>
    );
  }

  return (
    <div className={"row " + (mine ? "me" : "agent")}>
      <div className={"msg " + (mine ? "me" : "agent")}>
        <div>{m.content}</div>
        <div className="time">{time}{mine && <Ticks />}</div>
      </div>
    </div>
  );
}
