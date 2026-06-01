"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ConversationDetail, ToolCall } from "@/lib/api";

export default function ConversationDetailPage({ params }: { params: { id: string } }) {
  const [conv, setConv] = useState<ConversationDetail | null>(null);
  const [tools, setTools] = useState<ToolCall[]>([]);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api.conversation(params.id).then(setConv).catch((e) => setErr(String(e)));
    api.toolCalls(params.id).then(setTools).catch(() => {});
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

            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="font-semibold text-slate-900 mb-2">
                Tool calls <span className="text-slate-400 font-normal">({tools.length})</span>
              </h2>
              <div className="space-y-1">
                {tools.map((t) => (
                  <details key={t.id} className="text-sm border-b border-slate-100 pb-1">
                    <summary className="cursor-pointer flex items-center gap-2">
                      <ToolStatus status={t.status} />
                      <span className="font-mono text-slate-700">{t.tool_name}</span>
                      {t.requires_approval && (
                        <span className="text-[10px] rounded bg-amber-100 text-amber-700 px-1">
                          needs approval
                        </span>
                      )}
                      {t.duration_ms != null && (
                        <span className="text-[10px] text-slate-400">{t.duration_ms}ms</span>
                      )}
                    </summary>
                    <pre className="mt-1 bg-slate-50 rounded p-2 text-[11px] overflow-x-auto">
{JSON.stringify({ arguments: t.arguments, output: t.output, error: t.error_message }, null, 2)}
                    </pre>
                  </details>
                ))}
                {tools.length === 0 && (
                  <div className="text-sm text-slate-400 py-2">No tool calls</div>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </main>
  );
}

function ToolStatus({ status }: { status: string }) {
  const color =
    status === "success"
      ? "bg-green-100 text-green-700"
      : status === "requires_approval"
        ? "bg-amber-100 text-amber-700"
        : "bg-red-100 text-red-700";
  return <span className={`rounded px-1.5 text-[10px] ${color}`}>{status}</span>;
}
