import React, { useEffect, useState } from "react";
import { GitBranch, Play } from "lucide-react";
import { apiFetch } from "../api/client";
import { Representative } from "../types";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

export const RoutingPage: React.FC = () => {
  const [reps, setReps] = useState<Representative[]>([]);
  const [assignments, setAssignments] = useState<any[]>([]);
  const [strategy, setStrategy] = useState("composite");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [r, a] = await Promise.all([
        apiFetch<Representative[]>("/api/representatives"),
        apiFetch<any[]>("/api/routing/assignments"),
      ]);
      setReps(r);
      setAssignments(a);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const toggleRep = async (rep: Representative) => {
    try {
      await apiFetch(`/api/representatives/${rep.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_available: !rep.is_available }),
      });
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const batchRoute = async () => {
    try {
      setMsg(null);
      const res = await apiFetch<any>(`/api/routing/batch-unassigned?strategy=${strategy}`, { method: "POST" });
      setMsg(`Batch routing complete: ${res.assigned} assigned, ${res.queued} placed in UNASSIGNED QUEUE.`);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-100">Intelligent Lead Routing Center</h1>
          <p className="text-xs text-slate-400">Strategy-based allocation with capacity safeguards and UNASSIGNED REVIEW QUEUE.</p>
        </div>
        <div className="flex items-center gap-2">
          <select value={strategy} onChange={(e) => setStrategy(e.target.value)} className="rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200">
            <option value="composite">Composite Strategy</option>
            <option value="round_robin">Round Robin</option>
            <option value="industry">Industry Expertise</option>
            <option value="geographic">Geographic Territory</option>
            <option value="workload">Workload Balanced</option>
            <option value="priority">Priority Speed</option>
          </select>
          <button onClick={batchRoute} className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400">
            <Play className="h-3.5 w-3.5" /> Route All Unassigned
          </button>
        </div>
      </div>

      <ErrorBanner message={error} />
      {msg && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs text-emerald-300">{msg}</div>}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {reps.map((r) => (
          <Card key={r.id}>
            <div className="flex items-start justify-between">
              <div>
                <div className="font-semibold text-slate-100">{r.name}</div>
                <div className="text-[11px] text-slate-400">{r.email}</div>
              </div>
              <button onClick={() => toggleRep(r)} className="text-xs">
                <StatusBadge value={r.is_available ? "ACTIVE" : "OFFLINE"} />
              </button>
            </div>
            <div className="mt-3 space-y-1 text-xs text-slate-300">
              <div>Workload: <b>{r.current_workload}/{r.max_capacity}</b> • Avg Resp: {r.avg_response_hours}h</div>
              <div className="text-[11px] text-slate-400">Industries: {r.industries.join(", ")}</div>
              <div className="text-[11px] text-slate-400">Territories: {r.territories.join(", ")}</div>
            </div>
          </Card>
        ))}
      </div>

      <Card title="Transparent Assignment History" subtitle="Every routing decision includes its explanatory reasoning">
        <div className="max-h-96 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#1e2d4a] text-[11px] uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-3">Lead</th>
                <th className="py-2 pr-3">Representative</th>
                <th className="py-2 pr-3">Strategy</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Explanation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e2d4a]/60">
              {assignments.map((a) => (
                <tr key={a.id}>
                  <td className="py-2.5 pr-3 font-medium text-slate-200">{a.lead_name}</td>
                  <td className="py-2.5 pr-3 text-sky-300">{a.representative_name}</td>
                  <td className="py-2.5 pr-3 text-slate-400">{a.strategy}</td>
                  <td className="py-2.5 pr-3"><StatusBadge value={a.status} /></td>
                  <td className="py-2.5 text-slate-300">{a.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
