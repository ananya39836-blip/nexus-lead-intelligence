import React from "react";
import { Loader2, AlertCircle } from "lucide-react";

export const Card: React.FC<{
  title?: string;
  subtitle?: string;
  right?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}> = ({ title, subtitle, right, children, className = "" }) => (
  <div
    className={`rounded-xl border border-[#1e2d4a] bg-[#0d1424]/90 p-5 shadow-lg shadow-black/20 ${className}`}
  >
    {(title || right) && (
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          {title && <h3 className="text-sm font-semibold tracking-wide text-slate-100">{title}</h3>}
          {subtitle && <p className="mt-0.5 text-xs text-slate-400">{subtitle}</p>}
        </div>
        {right}
      </div>
    )}
    {children}
  </div>
);

export const KpiCard: React.FC<{
  label: string;
  value: string | number;
  sub?: string;
  accent?: string;
}> = ({ label, value, sub, accent = "text-sky-400" }) => (
  <div className="rounded-xl border border-[#1e2d4a] bg-[#0d1424] p-4 transition hover:border-sky-500/40">
    <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</p>
    <p className={`mt-2 text-2xl font-bold ${accent}`}>{value}</p>
    {sub && <p className="mt-1 text-xs text-slate-500">{sub}</p>}
  </div>
);

export const StatusBadge: React.FC<{ value: string }> = ({ value }) => {
  const v = (value || "").toUpperCase();
  let cls = "bg-slate-800 text-slate-300 border-slate-700";
  if (["HIGH_PRIORITY", "OPTIMAL", "COMPLETED", "APPROVED", "CONNECTED", "CONVERTED", "VERIFIED"].includes(v)) {
    cls = "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
  } else if (["QUALIFIED", "HEALTHY", "ASSIGNED", "ACTIVE", "SIMULATED", "RESPONDED"].includes(v)) {
    cls = "bg-sky-500/15 text-sky-300 border-sky-500/30";
  } else if (["NURTURE", "PENDING", "PENDING_APPROVAL", "DEGRADED", "UNASSIGNED_QUEUE", "MEDIUM"].includes(v)) {
    cls = "bg-amber-500/15 text-amber-300 border-amber-500/30";
  } else if (["LOW_PRIORITY", "FAILED", "CRITICAL", "REJECTED", "HIGH", "OVERDUE"].includes(v)) {
    cls = "bg-rose-500/15 text-rose-300 border-rose-500/30";
  }
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-medium ${cls}`}>
      {value}
    </span>
  );
};

export const ScoreRing: React.FC<{ score: number; size?: number; label?: string }> = ({
  score,
  size = 88,
  label = "Score",
}) => {
  const r = (size - 10) / 2;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, score));
  const offset = c - (pct / 100) * c;
  const stroke = pct >= 80 ? "#34d399" : pct >= 60 ? "#38bdf8" : pct >= 40 ? "#fbbf24" : "#f87171";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} stroke="#1e2d4a" strokeWidth="8" fill="none" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={stroke}
          strokeWidth="8"
          fill="none"
          strokeDasharray={c}
          strokeDashoffset={offset}
          strokeLinecap="round"
        />
      </svg>
      <div className="absolute text-center">
        <div className="text-lg font-bold text-slate-100">{Math.round(score)}</div>
        <div className="text-[10px] uppercase text-slate-400">{label}</div>
      </div>
    </div>
  );
};

export const LoadingState: React.FC<{ text?: string }> = ({ text = "Loading intelligence..." }) => (
  <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-400">
    <Loader2 className="h-4 w-4 animate-spin text-sky-400" />
    <span>{text}</span>
  </div>
);

export const ErrorBanner: React.FC<{ message: string | null }> = ({ message }) => {
  if (!message) return null;
  return (
    <div className="mb-4 flex items-center gap-2 rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300">
      <AlertCircle className="h-4 w-4 shrink-0" />
      <span>{message}</span>
    </div>
  );
};
