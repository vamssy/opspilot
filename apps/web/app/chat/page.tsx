"use client";

import { useEffect, useRef, useState } from "react";
import { api, wsBase } from "@/lib/api";

type Msg = {
  direction: string;
  sender_role: string;
  content: string;
  message_type: string;
  created_at: string;
};

// A stable per-browser phone number → one persistent conversation (FR-CHAT-2).
function getPhone(): string {
  if (typeof window === "undefined") return "+971500000000";
  let p = localStorage.getItem("sme_phone");
  if (!p) {
    p = "+9715" + Math.floor(10_000_000 + Math.random() * 89_999_999);
    localStorage.setItem("sme_phone", p);
  }
  return p;
}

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
      // Create/reuse a conversation, load its history, then open the socket.
      const conv = await api.createConversation(getPhone());
      const detail = await api.conversation(conv.id);
      if (cancelled) return;
      setMessages(detail.messages as Msg[]);

      const ws = new WebSocket(`${wsBase()}/ws/chat/${conv.id}`);
      wsRef.current = ws;
      ws.onopen = () => setConnected(true);
      ws.onclose = () => setConnected(false);
      ws.onmessage = (ev) => {
        const frame = JSON.parse(ev.data);
        if (frame.type === "typing") setTyping(true);
        else if (frame.type === "message") {
          setTyping(false);
          setMessages((m) => [...m, frame.message]);
        } else if (frame.type === "error") {
          setTyping(false);
          setMessages((m) => [
            ...m,
            { direction: "outbound", sender_role: "system", content: frame.message, message_type: "system_notice", created_at: new Date().toISOString() },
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
    scrollRef.current?.scrollTo(0, scrollRef.current.scrollHeight);
  }, [messages, typing]);

  function send() {
    const text = input.trim();
    if (!text || wsRef.current?.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({ type: "message", content: text }));
    setInput("");
  }

  return (
    <main className="min-h-screen bg-whatsapp-bg flex justify-center">
      <div className="w-full max-w-md flex flex-col h-screen bg-white shadow-xl">
        <header className="bg-whatsapp-header text-white px-4 py-3 flex items-center justify-between">
          <div>
            <div className="font-semibold">JLT Brokerage</div>
            <div className="text-xs opacity-80">AI agent · typically replies instantly</div>
          </div>
          <span className={`text-[10px] ${connected ? "text-green-200" : "text-red-200"}`}>
            {connected ? "● online" : "○ connecting"}
          </span>
        </header>

        <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-2">
          {messages.length === 0 && (
            <div className="text-center text-xs text-slate-400 mt-6">
              Say hi — try “Looking to rent a 2BR in Marina under 150k”.
            </div>
          )}
          {messages.map((m, i) => (
            <Bubble key={i} m={m} />
          ))}
          {typing && <div className="text-xs text-slate-400 italic">agent is typing…</div>}
        </div>

        <div className="p-3 border-t border-slate-200 flex gap-2">
          <input
            className="flex-1 rounded-full border border-slate-300 px-4 py-2 text-sm outline-none focus:border-whatsapp-accent"
            placeholder="Type a message"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
          />
          <button
            onClick={send}
            className="rounded-full bg-whatsapp-accent text-white px-5 text-sm font-medium"
          >
            Send
          </button>
        </div>
      </div>
    </main>
  );
}

function Bubble({ m }: { m: Msg }) {
  const mine = m.direction === "inbound";
  const isCard = m.message_type === "quote_card";
  const isNotice = m.message_type === "system_notice";
  const cls = mine
    ? "bg-whatsapp-bubbleOut"
    : isCard
      ? "bg-blue-50 border border-blue-200"
      : isNotice
        ? "bg-amber-50 border border-amber-200"
        : "bg-white border border-slate-100";
  return (
    <div className={mine ? "flex justify-end" : "flex justify-start"}>
      <div className={`max-w-[78%] rounded-lg px-3 py-2 text-sm shadow-sm ${cls}`}>
        {isCard && <div className="text-[10px] font-semibold text-blue-600 mb-0.5">QUOTE (DRAFT)</div>}
        <div>{m.content}</div>
        <div className="text-[10px] text-slate-400 text-right mt-1">
          {new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </div>
      </div>
    </div>
  );
}
