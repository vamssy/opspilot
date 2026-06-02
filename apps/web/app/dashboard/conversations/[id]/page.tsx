"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, Wrench } from "lucide-react";
import { api, ConversationDetail, ToolCall } from "@/lib/api";
import { AppShell } from "@/components/AppShell";
import { Badge, Panel } from "@/components/ui";

export default function ConversationDetailPage({ params }: { params: { id: string } }) {
  const [conv, setConv] = useState<ConversationDetail | null>(null);
  const [tools, setTools] = useState<ToolCall[]>([]);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api.conversation(params.id).then(setConv).catch((e) => setErr(String(e)));
    api.toolCalls(params.id).then(setTools).catch(() => {});
  }, [params.id]);

  return (
    <AppShell
      title="Conversation"
      subtitle={params.id}
      right={
        <Link href="/dashboard" className="inline-flex items-center gap-1.5 text-sm font-medium text-brand-600 hover:underline">
          <ArrowLeft size={15} /> Back
        </Link>
      }
    >
      {err && <div className="text-sm text-red-600">{err}</div>}

      {conv && (
        <div className="grid gap-5 lg:grid-cols-5">
          <div className="lg:col-span-3">
            <Panel title="Message log" action={<Badge tone={conv.status === "paused_for_human" ? "amber" : "green"}>{conv.status}</Badge>}>
              <div className="space-y-2.5">
                {conv.messages.map((m) => {
                  const mine = m.direction === "outbound";
                  return (
                    <div key={m.id} className={mine ? "flex justify-end" : "flex justify-start"}>
                      <div className={`max-w-[78%] whitespace-pre-line rounded-2xl px-3.5 py-2 text-sm shadow-sm ${mine ? "bg-brand-50 text-slate-800" : "bg-slate-100 text-slate-800"}`}>
                        <div className="mb-0.5 text-[10px] uppercase tracking-wide text-slate-400">{m.sender_role}</div>
                        {m.content}
                      </div>
                    </div>
                  );
                })}
                {conv.messages.length === 0 && <div className="py-6 text-center text-sm text-slate-400">No messages</div>}
              </div>
            </Panel>
          </div>

          <div className="lg:col-span-2">
            <Panel title={`Tool calls · ${tools.length}`} icon={<Wrench size={16} />}>
              <div className="space-y-2">
                {tools.map((t) => (
                  <details key={t.id} className="rounded-lg border border-slate-100 bg-slate-50/50 p-2.5 text-sm">
                    <summary className="flex cursor-pointer items-center gap-2">
                      <ToolStatus status={t.status} />
                      <span className="font-mono text-xs font-medium text-slate-700">{t.tool_name}</span>
                      {t.requires_approval && <Badge tone="amber">approval</Badge>}
                      {t.duration_ms != null && <span className="ml-auto text-[10px] text-slate-400">{t.duration_ms}ms</span>}
                    </summary>
                    <pre className="mt-2 overflow-x-auto rounded bg-white p-2 text-[11px] leading-relaxed text-slate-600 ring-1 ring-slate-100">
{JSON.stringify({ args: t.arguments, output: t.output, error: t.error_message }, null, 2)}
                    </pre>
                    <div className="mt-1.5 text-[10px] text-slate-400">trace: {t.trace_id}</div>
                  </details>
                ))}
                {tools.length === 0 && <div className="py-6 text-center text-sm text-slate-400">No tool calls</div>}
              </div>
            </Panel>
          </div>
        </div>
      )}
    </AppShell>
  );
}

function ToolStatus({ status }: { status: string }) {
  const tone = status === "success" ? "green" : status === "requires_approval" ? "amber" : "red";
  return <Badge tone={tone as "green" | "amber" | "red"}>{status}</Badge>;
}
