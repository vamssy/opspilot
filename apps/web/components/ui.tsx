import { ReactNode } from "react";
import { cn } from "@/lib/cn";

export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div className={cn("rounded-2xl border border-slate-200/80 bg-white shadow-card", className)}>
      {children}
    </div>
  );
}

export function Panel({
  title,
  icon,
  action,
  children,
  id,
}: {
  title: string;
  icon?: ReactNode;
  action?: ReactNode;
  children: ReactNode;
  id?: string;
}) {
  return (
    <Card className="overflow-hidden">
      <div id={id} className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
        <div className="flex items-center gap-2.5">
          {icon && <span className="text-brand-600">{icon}</span>}
          <h2 className="text-sm font-semibold text-slate-800">{title}</h2>
        </div>
        {action}
      </div>
      <div className="p-5">{children}</div>
    </Card>
  );
}

type Tone = "slate" | "green" | "amber" | "red" | "blue" | "orange" | "sky";

const TONES: Record<Tone, string> = {
  slate: "bg-slate-100 text-slate-600",
  green: "bg-emerald-100 text-emerald-700",
  amber: "bg-amber-100 text-amber-700",
  red: "bg-red-100 text-red-700",
  blue: "bg-blue-100 text-blue-700",
  orange: "bg-orange-100 text-orange-700",
  sky: "bg-sky-100 text-sky-700",
};

export function Badge({ tone = "slate", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium", TONES[tone])}>
      {children}
    </span>
  );
}

export function StatCard({
  label,
  value,
  icon,
  tone = "slate",
}: {
  label: string;
  value: ReactNode;
  icon: ReactNode;
  tone?: Tone;
}) {
  return (
    <Card className="p-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-500">{label}</span>
        <span className={cn("rounded-lg p-1.5", TONES[tone])}>{icon}</span>
      </div>
      <div className="mt-2 text-2xl font-bold tracking-tight text-slate-900">{value ?? "—"}</div>
    </Card>
  );
}

export function Button({
  children,
  onClick,
  variant = "primary",
  size = "sm",
  href,
  className,
}: {
  children: ReactNode;
  onClick?: () => void;
  variant?: "primary" | "ghost" | "soft" | "danger";
  size?: "sm" | "md";
  href?: string;
  className?: string;
}) {
  const variants = {
    primary: "bg-brand-600 text-white hover:bg-brand-700 shadow-sm",
    soft: "bg-slate-100 text-slate-700 hover:bg-slate-200",
    danger: "bg-white text-red-600 border border-red-200 hover:bg-red-50",
    ghost: "text-slate-500 hover:text-slate-800 hover:bg-slate-100",
  };
  const sizes = { sm: "px-2.5 py-1 text-xs", md: "px-4 py-2 text-sm" };
  const cls = cn("inline-flex items-center gap-1.5 rounded-lg font-medium transition", variants[variant], sizes[size], className);
  if (href) {
    return (
      <a href={href} target="_blank" rel="noreferrer" className={cls}>
        {children}
      </a>
    );
  }
  return (
    <button onClick={onClick} className={cls}>
      {children}
    </button>
  );
}

export function EmptyRow({ cols, label = "Nothing here yet" }: { cols: number; label?: string }) {
  return (
    <tr>
      <td colSpan={cols} className="py-8 text-center text-sm text-slate-400">
        {label}
      </td>
    </tr>
  );
}
