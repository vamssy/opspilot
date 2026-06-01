"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ConversationDetail } from "@/lib/api";

export default function ConversationDetailPage({ params }: { params: { id: string } }) {
  const [conv, setConv] = useState<ConversationDetail | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api.conversation(params.id).then(setConv).catch((e) => setErr(String(e)));
  }, [params.id]);

  return (
    <main className="min-h-screen bg-slate-50 p-6">
      <div className="max-w-3xl mx-auto space-y-4">
        <Link href="/dashboard" className="text-sm text-whatsapp-header hover:underline">
          ← Back to dashboard
        </Link>

        {err && <div className="text-sm text-red-600">{err}</div>}

        {conv && (
          <>
            <header className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center justify-between">
                <h1 className="font-semibold text-slate-900">Conversation</h1>
                <span className="text-xs rounded px-2 py-0.5 bg-slate-100 text-slate-600">
                  {conv.status}
                </span>
              </div>
              <div className="text-xs text-slate-400 mt-1 font-mono">{conv.id}</div>
            </header>

            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-2">
              {conv.messages.map((m) => (
                <div
                  key={m.id}
                  className={m.direction === "outbound" ? "flex justify-end" : "flex justify-start"}
                >
                  <div
                    className={
                      "max-w-[75%] rounded-lg px-3 py-2 text-sm " +
                      (m.direction === "outbound"
                        ? "bg-whatsapp-bubbleOut"
                        : "bg-slate-100")
                    }
                  >
                    <div className="text-[10px] uppercase tracking-wide text-slate-400">
                      {m.sender_role}
                    </div>
                    <div>{m.content}</div>
                  </div>
                </div>
              ))}
              {conv.messages.length === 0 && (
                <div className="text-sm text-slate-400 text-center py-4">No messages</div>
              )}
            </div>
          </>
        )}
      </div>
    </main>
  );
}
