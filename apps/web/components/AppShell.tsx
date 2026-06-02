"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ReactNode } from "react";
import { Bot, Code2, Gauge, Github, MessageSquare } from "lucide-react";
import { cn } from "@/lib/cn";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: Gauge },
  { href: "/chat", label: "Chat surface", icon: MessageSquare },
  { href: "http://localhost:8000/docs", label: "API docs", icon: Code2, external: true },
  { href: "https://github.com/vamssy/sme-ops-agent", label: "GitHub", icon: Github, external: true },
];

export function AppShell({ title, subtitle, children, right }: {
  title: string;
  subtitle?: string;
  children: ReactNode;
  right?: ReactNode;
}) {
  const pathname = usePathname();
  return (
    <div className="min-h-screen bg-slate-50 lg:grid lg:grid-cols-[240px_1fr]">
      {/* Sidebar */}
      <aside className="hidden flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="flex items-center gap-2 px-5 py-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white shadow-glow">
            <Bot size={18} />
          </div>
          <div className="leading-tight">
            <div className="text-sm font-semibold">SME Ops Agent</div>
            <div className="text-[11px] text-slate-400">JLT Brokerage</div>
          </div>
        </div>
        <nav className="flex-1 space-y-1 px-3">
          {NAV.map((n) => {
            const active = !n.external && pathname === n.href;
            return (
              <Link
                key={n.href}
                href={n.href}
                target={n.external ? "_blank" : undefined}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition",
                  active ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-100"
                )}
              >
                <n.icon size={17} /> {n.label}
              </Link>
            );
          })}
        </nav>
        <div className="px-5 py-4 text-[11px] text-slate-400">
          Portfolio demo · mock &amp; Groq LLM
        </div>
      </aside>

      {/* Main */}
      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-200 bg-white/80 px-6 py-4 backdrop-blur">
          <div>
            <h1 className="text-lg font-bold tracking-tight text-slate-900">{title}</h1>
            {subtitle && <p className="text-sm text-slate-500">{subtitle}</p>}
          </div>
          <div className="flex items-center gap-3">
            {right}
            <Link href="/chat" className="lg:hidden text-sm font-medium text-brand-600">
              Chat →
            </Link>
          </div>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 space-y-5 p-6">{children}</main>
      </div>
    </div>
  );
}
