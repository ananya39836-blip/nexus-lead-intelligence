import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  CartesianGrid,
} from "recharts";
import { apiFetch } from "../api/client";
import { DashboardData } from "../types";
import { Card, ErrorBanner, KpiCard, LoadingState, StatusBadge } from "../components/UI";

const COLORS = ["#34d399", "#38bdf8", "#fbbf24", "#f87171", "#94a3b8"];

export const OverviewPage: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [health, setHealth] = useState<any>(null);
  const [source, setSource] = useState("");
  const [days, setDays] = useState(30);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      setError(null);
      const q = new URLSearchParams({ days: String(days) });
      if (source) q.set("source", source);
      const [dash, h] = await Promise.all([
        apiFetch<DashboardData>(`/api/analytics/dashboard?${q.toString()}`),
        apiFetch<any>("/api/governance/health-index"),
      ]);
      setData(dash);
      setHealth(h);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, [source, days]);

  if (!data) return <LoadingState text="Loading Executive Intelligence Dashboard..." />;

  const { kpis } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-100">Executive Intelligence Overview</h1>
          <p className="text-xs text-slate-400">{data.synthetic_disclaimer}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={source}
            onChange={(e) => setSource(e.target.value)}
            className="rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="">All Sources</option>
            <option value="Website Form">Website Form</option>
            <option value="Campaign Landing Page">Campaign Landing Page</option>
            <option value="Partner Referral">Partner Referral</option>
            <option value="API Webhook">API Webhook</option>
            <option value="CSV Import">CSV Import</option>
          </select>
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200"
          >
            <option value={7}>Last 7 Days</option>
            <option value={30}>Last 30 Days</option>
            <option value={90}>Last 90 Days</option>
          </select>
        </div>
      </div>

      <ErrorBanner message={error} />

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <KpiCard label="Total Leads" value={kpis.total_leads} sub={`${kpis.new_leads} newly received`} />
        <KpiCard label="Qualified Leads" value={kpis.qualified_leads} accent="text-emerald-400" sub="Score >= 60" />
        <KpiCard label="High Priority" value={kpis.high_priority_leads} accent="text-cyan-400" sub="Score >= 80" />
        <KpiCard label="Awaiting Assignment" value={kpis.awaiting_assignment} accent="text-amber-400" />
        <KpiCard label="Pending Follow-ups" value={kpis.pending_followups} accent="text-sky-300" />
        <KpiCard label="Completed Automations" value={kpis.completed_automations} accent="text-emerald-400" />
        <KpiCard label="Failed Automations" value={kpis.failed_automations} accent="text-rose-400" />
        <KpiCard
          label="System Health Index"
          value={health ? `${health.composite_index}%` : "—"}
          accent="text-emerald-400"
          sub={health ? `${health.status} • ${health.pending_approvals} approvals` : ""}
        />
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card title="Qualification Distribution" subtitle="Live category breakdown from QualificationResults">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.qualification_distribution}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={86}
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {data.qualification_distribution.map((_, idx) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: "#0d1424", borderColor: "#1e2d4a" }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Conversion & Engagement Funnel" subtitle="Acquisition → Validation → Qualification → Assignment → Conversion">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.conversion_funnel} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                <YAxis dataKey="stage" type="category" stroke="#94a3b8" fontSize={11} width={115} />
                <Tooltip contentStyle={{ backgroundColor: "#0d1424", borderColor: "#1e2d4a" }} />
                <Bar dataKey="count" fill="#38bdf8" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Lead Source Performance" subtitle="Volume & average qualification score by acquisition channel">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.source_performance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" />
                <XAxis dataKey="source" stroke="#94a3b8" fontSize={10} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#0d1424", borderColor: "#1e2d4a" }} />
                <Bar dataKey="count" name="Leads" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="avg_score" name="Avg Score" fill="#34d399" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Representative Workload & Capacity" subtitle="Active assignments vs configured capacity">
          <div className="space-y-3">
            {data.representative_workload.map((rep) => {
              const pct = Math.min(100, Math.round((rep.workload / Math.max(rep.capacity, 1)) * 100));
              return (
                <div key={rep.name} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-200">{rep.name}</span>
                    <span className="text-slate-400">
                      {rep.workload}/{rep.capacity} ({pct}%) • <StatusBadge value={rep.is_available ? "ACTIVE" : "OFFLINE"} />
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
                    <div className="h-full rounded-full bg-sky-400" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      </div>
    </div>
  );
};
