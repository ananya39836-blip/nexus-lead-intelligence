import React, { useEffect, useState } from "react";
import { RefreshCw, RotateCcw } from "lucide-react";
import { apiFetch } from "../api/client";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

export const ObservabilityPage: React.FC = () => {
  const [events, setEvents] = useState<any[]>([]);
  const [execs, setExecs] = useState<any[]>([]);
  const [integrations, setIntegrations] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [ev, ex, intg, h] = await Promise.all([
        apiFetch<any[]>("/api/observability/events?limit=40"),
        apiFetch<any[]>("/api/automation/executions"),
        apiFetch<any[]>("/api/integrations"),
        apiFetch<any>("/api/governance/health-index"),
      ]);
      setEvents(ev);
      setExecs(ex);
      setIntegrations(intg);
      setHealth(h);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const syncInt = async (id: number) => {
    try {
      await apiFetch(`/api/integrations/${id}/sync`, { method: "POST" });
      setMsg("Integration sync completed (safe local simulation).");
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const resetDemo = async () => {
    try {
      setMsg("Resetting 55-lead demonstration dataset...");
      await apiFetch("/api/demo/reset", { method: "POST" });
      setMsg("Demonstration dataset reset successfully.");
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-100">System Observability, Automation Logs & Integrations</h1>
          <p className="text-xs text-slate-400">Correlation-ID event tracing, execution history, integration health, and demo dataset controls.</p>
        </div>
        <button onClick={resetDemo} className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/20">
          <RotateCcw className="h-3.5 w-3.5" /> Reset 55-Lead Demo Dataset
        </button>
      </div>

      <ErrorBanner message={error} />
      {msg && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs text-emerald-300">{msg}</div>}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card title="Enterprise Integration Center" subtitle="Modular adapters (local-safe simulation without paid keys)">
          <div className="space-y-2 text-xs">
            {integrations.map((i) => (
              <div key={i.id} className="flex items-center justify-between rounded border border-[#1e2d4a] bg-[#070b14] p-2.5">
                <div>
                  <div className="font-semibold text-slate-200">{i.name}</div>
                  <div className="text-[11px] text-slate-400">{i.adapter_type} • Syncs: {i.exported_count}</div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge value={i.status} />
                  <button onClick={() => syncInt(i.id)} className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-1 text-[11px] text-slate-200 hover:bg-slate-700">
                    <RefreshCw className="h-3 w-3" /> Sync
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Card>

        {health && (
          <Card title="NEXUS System Health Index" right={<StatusBadge value={health.status} />}>
            <div className="mb-3 text-2xl font-bold text-emerald-400">{health.composite_index}%</div>
            <p className="mb-3 text-[11px] text-slate-400">{health.methodology}</p>
            <div className="space-y-2 text-xs">
              {Object.entries(health.components).map(([k, v]) => (
                <div key={k} className="flex justify-between rounded bg-[#070b14] px-3 py-1.5">
                  <span className="capitalize text-slate-300">{k.replace(/_/g, " ")}</span>
                  <span className="font-semibold text-sky-300">{String(v)}%</span>
                </div>
              ))}
            </div>
          </Card>
        )}
      </div>

      <Card title="Automation Execution History">
        <div className="max-h-72 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#1e2d4a] text-[11px] uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-3">Trigger</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Action Performed</th>
                <th className="py-2 pr-3">Duration</th>
                <th className="py-2">Correlation ID</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e2d4a]/60">
              {execs.map((e) => (
                <tr key={e.id}>
                  <td className="py-2 pr-3 text-slate-200">{e.trigger_event}</td>
                  <td className="py-2 pr-3"><StatusBadge value={e.status} /></td>
                  <td className="py-2 pr-3 text-slate-300">{e.action_performed}</td>
                  <td className="py-2 pr-3 text-slate-400">{e.duration_ms} ms</td>
                  <td className="py-2 font-mono text-[11px] text-slate-400">{e.correlation_id}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title="Centralized Event & Correlation Trace">
        <div className="max-h-72 space-y-1.5 overflow-y-auto text-xs">
          {events.map((ev) => (
            <div key={ev.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#1e2d4a]/60 bg-[#070b14] px-3 py-2">
              <div>
                <span className="font-semibold text-sky-300">{ev.event_type}</span>
                <span className="mx-2 text-slate-500">•</span>
                <span className="text-slate-300">{ev.description}</span>
              </div>
              <span className="font-mono text-[10px] text-slate-500">{ev.correlation_id}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};
