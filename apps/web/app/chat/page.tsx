"use client";

import { useState } from "react";

type Msg = { id: number; from: "me" | "agent"; text: string; ts: string };

// Sprint 1 placeholder: the real conversation pipeline (WebSocket + agent loop)
// arrives in Sprint 3. For now we hit the hello-world LLM ping endpoint so the
// surface is interactive and proves the web↔API wiring works.
export default function Chat() {
  const [messages, setMessages] = useState<Msg[]>([
    {
      id: 0,
      from: "agent",
      text: "Hi! This is a Sprint 1 placeholder chat. Send a message.",
      ts: now(),
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  async function send() {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    setMessages((m) => [...m, { id: m.length, from: "me", text, ts: now() }]);
    setBusy(true);
    try {
      const res = await fetch("/api/v1/llm/ping");
      const data = await res.json();
      setMessages((m) => [
        ...m,
        { id: m.length, from: "agent", text: data.reply ?? "(no reply)", ts: now() },
      ]);
    } catch {
      setMessages((m) => [
        ...m,
        { id: m.length, from: "agent", text: "⚠️ API not reachable on :8000", ts: now() },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-whatsapp-bg flex justify-center">
      <div className="w-full max-w-md flex flex-col h-screen bg-white shadow-xl">
        <header className="bg-whatsapp-header text-white px-4 py-3">
          <div className="font-semibold">JLT Brokerage</div>
          <div className="text-xs opacity-80">AI agent · typically replies instantly</div>
        </header>

        <div className="flex-1 overflow-y-auto p-4 space-y-2">
          {messages.map((m) => (
            <div
              key={m.id}
              className={m.from === "me" ? "flex justify-end" : "flex justify-start"}
            >
              <div
                className={
                  "max-w-[75%] rounded-lg px-3 py-2 text-sm shadow-sm " +
                  (m.from === "me" ? "bg-whatsapp-bubbleOut" : "bg-white border border-slate-100")
                }
              >
                <div>{m.text}</div>
                <div className="text-[10px] text-slate-400 text-right mt-1">{m.ts}</div>
              </div>
            </div>
          ))}
          {busy && <div className="text-xs text-slate-400 italic">agent is typing…</div>}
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
            disabled={busy}
            className="rounded-full bg-whatsapp-accent text-white px-5 text-sm font-medium disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </div>
    </main>
  );
}

function now(): string {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
