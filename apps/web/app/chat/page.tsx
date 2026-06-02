"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Bot, Check, CheckCheck, Gauge, Send } from "lucide-react";
import { api, wsBase } from "@/lib/api";

type Msg = {
  direction: string;
  sender_role: string;
  content: string;
  message_type: string;
  created_at: string;
};

function getPhone(): string {
  if (typeof window === "undefined") return "+971500000000";
  let p = localStorage.getItem("sme_phone");
  if (!p) {
    p = "+9715" + Math.floor(10_000_000 + Math.random() * 89_999_999);
    localStorage.setItem("sme_phone", p);
  }
  return p;
}

const SUGGESTIONS = [
  "Looking to rent a 2BR in Marina under 150k",
  "What's the commission on a rental?",
  "Can I get a quote for the Marina unit with a discount?",
];

export default function Chat() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);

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
        else if (f.type === "message") {
          setTyping(false);
          setMessages((m) => [...m, f.message]);
        } else if (f.type === "error") {
          setTyping(false);
          setMessages((m) => [
            ...m,
            { direction: "outbound", sender_role: "system", content: f.message, message_type: "system_notice", created_at: new Date().toISOString() },
          ]);
        }
      };
    })();
    return () => {
      cancelled = true;
      wsRef.current?.close();
    };
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, typing]);

  function send(text?: string) {
    const t = (text ?? input).trim();
    if (!t || wsRef.current?.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({ type: "message", content: t }));
    setInput("");
  }

  return (
    <main className="flex min-h-screen flex-col items-center bg-gradient-to-br from-ink-900 via-slate-800 to-ink-950 p-4 sm:p-8">
      <div className="mb-4 flex w-full max-w-md items-center justify-between text-slate-300">
        <Link href="/" className="text-sm font-medium hover:text-white">← Home</Link>
        <Link href="/dashboard" className="inline-flex items-center gap-1.5 text-sm font-medium hover:text-white">
          <Gauge size={15} /> Dashboard
        </Link>
      </div>

      {/* Phone frame */}
      <div className="flex h-[78vh] w-full max-w-md flex-col overflow-hidden rounded-[2rem] border border-slate-700 bg-[#ECE5DD] shadow-2xl ring-1 ring-black/20">
        {/* Header */}
        <header className="flex items-center gap-3 bg-brand-700 px-4 py-3 text-white">
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-white/15">
            <Bot size={20} />
          </div>
          <div className="flex-1">
            <div className="font-semibold leading-tight">JLT Brokerage</div>
            <div className="flex items-center gap-1.5 text-xs text-emerald-100/90">
              <span className={`h-1.5 w-1.5 rounded-full ${connected ? "bg-emerald-300" : "bg-slate-300"}`} />
              {connected ? "AI agent · online" : "connecting…"}
            </div>
          </div>
        </header>

        {/* Messages */}
        <div ref={scrollRef} className="flex-1 space-y-2 overflow-y-auto px-3 py-4">
          {messages.length === 0 && (
            <div className="mx-auto mt-6 max-w-[85%] rounded-xl bg-white/70 p-3 text-center text-xs text-slate-500">
              👋 Start a conversation with the AI agent. Try a suggestion below.
            </div>
          )}
          {messages.map((m, i) => (
            <Bubble key={i} m={m} />
          ))}
          {typing && (
            <div className="flex justify-start">
              <div className="flex items-center gap-1 rounded-2xl rounded-tl-sm bg-white px-3 py-2.5 shadow-sm">
                {[0, 1, 2].map((d) => (
                  <span
                    key={d}
                    className="h-1.5 w-1.5 rounded-full bg-slate-400 animate-bounce2"
                    style={{ animationDelay: `${d * 0.15}s` }}
                  />
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Suggestions */}
        {messages.length <= 1 && (
          <div className="flex flex-wrap gap-1.5 px-3 pb-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => send(s)}
                className="rounded-full border border-brand-200 bg-white px-2.5 py-1 text-[11px] text-brand-700 hover:bg-brand-50"
              >
                {s}
              </button>
            ))}
          </div>
        )}

        {/* Composer */}
        <div className="flex items-center gap-2 border-t border-black/5 bg-[#F0F0F0] p-2.5">
          <input
            className="flex-1 rounded-full border border-slate-200 bg-white px-4 py-2.5 text-sm outline-none focus:border-brand-400"
            placeholder="Type a message"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
          />
          <button
            onClick={() => send()}
            className="flex h-10 w-10 items-center justify-center rounded-full bg-brand-600 text-white shadow-sm transition hover:bg-brand-700"
          >
            <Send size={17} />
          </button>
        </div>
      </div>
      <p className="mt-3 text-xs text-slate-400">Powered by the SME AI Operations Agent</p>
    </main>
  );
}

function Bubble({ m }: { m: Msg }) {
  const mine = m.direction === "inbound";
  const isCard = m.message_type === "quote_card";
  const isNotice = m.message_type === "system_notice";

  if (isNotice) {
    return (
      <div className="flex justify-center">
        <div className="max-w-[85%] rounded-lg bg-amber-50 px-3 py-1.5 text-center text-xs text-amber-700 shadow-sm">
          {m.content}
        </div>
      </div>
    );
  }

  return (
    <div className={mine ? "flex justify-end" : "flex justify-start"}>
      <div
        className={
          "max-w-[80%] whitespace-pre-line rounded-2xl px-3 py-2 text-sm shadow-sm " +
          (mine
            ? "rounded-tr-sm bg-[#D9FDD3] text-slate-800"
            : isCard
              ? "rounded-tl-sm border border-brand-200 bg-white text-slate-800"
              : "rounded-tl-sm bg-white text-slate-800")
        }
      >
        {isCard && (
          <div className="mb-1 inline-flex items-center gap-1 rounded bg-brand-50 px-1.5 py-0.5 text-[10px] font-semibold text-brand-700">
            QUOTATION
          </div>
        )}
        <div>{m.content}</div>
        <div className="mt-1 flex items-center justify-end gap-1 text-[10px] text-slate-400">
          {new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
          {mine && <CheckCheck size={13} className="text-sky-500" />}
          {!mine && <Check size={12} className="opacity-0" />}
        </div>
      </div>
    </div>
  );
}
