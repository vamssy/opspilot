import Link from "next/link";

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-50 flex items-center justify-center p-8">
      <div className="max-w-xl w-full space-y-6">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">
            SME AI Operations Agent
          </h1>
          <p className="text-slate-600 mt-2">
            WhatsApp-native AI agent + lightweight CRM for UAE SMEs. Sprint 1
            skeleton — chat surface and dashboard are built out in later sprints.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <Link
            href="/chat"
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm hover:shadow-md transition"
          >
            <div className="text-lg font-semibold text-slate-900">Chat →</div>
            <div className="text-sm text-slate-500 mt-1">
              WhatsApp-style customer surface
            </div>
          </Link>
          <Link
            href="/dashboard"
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm hover:shadow-md transition"
          >
            <div className="text-lg font-semibold text-slate-900">Dashboard →</div>
            <div className="text-sm text-slate-500 mt-1">
              Leads, conversations, metrics
            </div>
          </Link>
        </div>
      </div>
    </main>
  );
}
