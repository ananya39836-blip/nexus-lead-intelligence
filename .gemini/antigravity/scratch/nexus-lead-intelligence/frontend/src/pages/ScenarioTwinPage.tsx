import React, { useEffect, useState } from "react";
import { Play, Share2 } from "lucide-react";
import { apiFetch } from "../api/client";
import { Card, ErrorBanner, KpiCard, StatusBadge } from "../components/UI";

export const ScenarioTwinPage: React.FC = () => {
  const [snapshot, setSnapshot] = useState<any>(null);
  const [scenarioType, setScenarioType] = useState("volume_increase");
  const [paramVal, setParamVal] = useState(50);
  const [simResult, setSimResult] = useState<any>(null);
  const [graph, setGraph] = useState<any>(null);
  const [entities, setEntities] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiFetch<any>("/api/twin/snapshot"),
      apiFetch<any>("/api/v1/knowledge-graph"),
      apiFetch<any[]>("/api/v1/entity-resolution"),
    ])
      .then(([s, g, e]) => {
        setSnapshot(s);
        setGraph(g);
        setEntities(e);
      })
      .catch((err) => setError(err.message));
  }, []);

  const runSim = async () => {
    try {
      const params =
        scenarioType === "volume_increase"
          ? { increase_pct: paramVal }
          : scenarioType === "rep_unavailability"
          ? { unavailable_reps: paramVal }
          : scenarioType === "threshold_change"
          ? { high_priority: paramVal }
          : { failure_rate_pct: paramVal };
      const res = await apiFetch<any>("/api/twin/simulate", {
        method: "POST",
        body: JSON.stringify({ scenario_type: scenarioType, params }),
      });
      setSimResult(res);
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-100">Operational Digital Twin, Scenario Lab & Knowledge Graph</h1>
        <p className="text-xs text-slate-400">Live operational twin state, non-destructive scenario simulations, and persisted entity relationships.</p>
      </div>

      <ErrorBanner message={error} />

      {snapshot && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <KpiCard label="Live Total Leads" value={snapshot.total_leads} />
          <KpiCard label="Available Rep Slots" value={snapshot.representative_capacity.available_slots} accent="text-emerald-400" sub={`${snapshot.representative_capacity.utilization_pct}% utilized`} />
          <KpiCard label="Unassigned Queue" value={snapshot.unassigned_queue_depth} accent="text-amber-400" />
          <KpiCard label="Pending Tasks" value={snapshot.follow_up_queue.pending} sub={`${snapshot.follow_up_queue.overdue} overdue`} />
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card title="NEXUS Scenario Laboratory" subtitle="Simulated projections are isolated from production records">
          <div className="flex flex-wrap gap-2 text-xs">
            <select value={scenarioType} onChange={(e) => setScenarioType(e.target.value)} className="rounded border border-[#1e2d4a] bg-[#070b14] px-3 py-1.5 text-slate-100">
              <option value="volume_increase">Scenario A: Lead Volume Surge (%)</option>
              <option value="rep_unavailability">Scenario B: Unavailable Reps (count)</option>
              <option value="threshold_change">Scenario C: High-Priority Threshold</option>
              <option value="automation_failure">Scenario D: Automation Failure Rate (%)</option>
            </select>
            <input type="number" value={paramVal} onChange={(e) => setParamVal(Number(e.target.value))} className="w-24 rounded border border-[#1e2d4a] bg-[#070b14] px-2.5 py-1.5 text-slate-100" />
            <button onClick={runSim} className="inline-flex items-center gap-1 rounded-lg bg-sky-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-sky-400">
              <Play className="h-3.5 w-3.5" /> Simulate
            </button>
          </div>
          {simResult && (
            <div className="mt-4 space-y-2 rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-cyan-300">{simResult.summary}</span>
                <StatusBadge value="SIMULATION" />
              </div>
              <pre className="overflow-x-auto text-slate-300">{JSON.stringify(simResult.simulated, null, 2)}</pre>
              <p className="text-[11px] text-amber-300/80">{simResult.limitations}</p>
            </div>
          )}
        </Card>

        <Card title="Enterprise Knowledge Graph (NEKG)" subtitle={graph ? `${graph.node_count} real entities • ${graph.edge_count} persisted edges` : ""}>
          {graph && (
            <div className="max-h-72 space-y-1.5 overflow-y-auto text-xs">
              {graph.edges.slice(0, 25).map((e: any, idx: number) => (
                <div key={idx} className="flex items-center justify-between rounded border border-[#1e2d4a]/70 bg-[#070b14] px-2.5 py-1.5">
                  <span className="inline-flex items-center gap-1 text-slate-200">
                    <Share2 className="h-3 w-3 text-sky-400" /> {e.source}
                  </span>
                  <span className="rounded bg-sky-500/15 px-1.5 py-0.5 text-[10px] text-sky-300">{e.relation}</span>
                  <span className="text-slate-300">{e.target}</span>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Card title="Entity Resolution Candidates" subtitle="Fuzzy & exact duplicate candidate pairs requiring human authorization">
        <div className="space-y-2 text-xs">
          {entities.length === 0 ? (
            <p className="text-slate-500">No unresolved entity pairs above similarity threshold.</p>
          ) : (
            entities.map((c, idx) => (
              <div key={idx} className="flex flex-wrap items-center justify-between gap-2 rounded border border-amber-500/30 bg-amber-500/5 p-2.5">
                <div>
                  <span className="font-semibold text-slate-200">{c.lead_a_name}</span>
                  <span className="mx-2 text-slate-500">↔</span>
                  <span className="font-semibold text-slate-200">{c.lead_b_name}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-amber-300">Similarity: {(c.similarity_score * 100).toFixed(0)}%</span>
                  <span className="text-[11px] text-slate-400">{c.evidence.join(", ")}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
};
