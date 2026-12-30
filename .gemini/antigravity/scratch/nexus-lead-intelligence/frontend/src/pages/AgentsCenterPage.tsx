import React, { useEffect, useState } from "react";
import { Activity, ShieldAlert, Wrench } from "lucide-react";
import { apiFetch } from "../api/client";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

export const AgentsCenterPage: React.FC = () => {
  const [registry, setRegistry] = useState<any>(null);
  const [executions, setExecutions] = useState<any[]>([]);
  const [auditResult, setAuditResult] = useState<any>(null);
  const [qaResult, setQaResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [reg, execs] = await Promise.all([
        apiFetch<any>("/api/agents/registry"),
        apiFetch<any[]>("/api/agents/executions"),
      ]);
      setRegistry(reg);
      setExecutions(execs);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const runPerf = async () => {
    try {
      const res = await apiFetch<any>("/api/agents/performance-audit", { method: "POST" });
      setAuditResult(res);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const runQa = async () => {
    try {
      const res = await apiFetch<any>("/api/agents/qa-heal", { method: "POST" });
      setQaResult(res);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-100">Agent Operations Center</h1>
          <p className="text-xs text-slate-400">Coordinated multi-agent capability registry, policy boundaries, and execution logs.</p>
        </div>
        <div className="flex gap-2">
          <button onClick={runPerf} className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-1.5 text-xs font-semibold text-sky-300 hover:bg-sky-500/20">
            <Activity className="h-3.5 w-3.5" /> Run Performance Agent
          </button>
          <button onClick={runQa} className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400">
            <Wrench className="h-3.5 w-3.5" /> Run QA Self-Heal Agent
          </button>
        </div>
      </div>

      <ErrorBanner message={error} />

      {(auditResult || qaResult) && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {auditResult && (
            <Card title="PerformanceIntelligenceAgent Report">
              <pre className="overflow-x-auto text-xs text-slate-300">{JSON.stringify(auditResult, null, 2)}</pre>
            </Card>
          )}
          {qaResult && (
            <Card title="AutonomousQAAgent Recovery Report">
              <pre className="overflow-x-auto text-xs text-emerald-300">{JSON.stringify(qaResult, null, 2)}</pre>
            </Card>
          )}
        </div>
      )}

      {registry && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <Card title="Registered Specialized Agents">
            <div className="space-y-2.5 text-xs">
              {Object.entries(registry.agents).map(([name, info]: [string, any]) => (
                <div key={name} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-sky-300">{name}</span>
                    <span className="text-[11px] text-slate-400">v{info.version} • Timeout {info.timeout_ms}ms</span>
                  </div>
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {info.capabilities.map((c: string) => (
                      <span key={c} className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">{c}</span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card title="Action Authorization Matrix" subtitle="Backend-enforced agent permission boundaries">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#1e2d4a] text-[11px] uppercase text-slate-400">
                <tr>
                  <th className="py-2 pr-2">Action</th>
                  <th className="py-2 pr-2">AI Agent</th>
                  <th className="py-2">Human Approval</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1e2d4a]/60">
                {registry.auth_matrix.map((row: any, i: number) => (
                  <tr key={i}>
                    <td className="py-2 pr-2 text-slate-200">{row.action}</td>
                    <td className="py-2 pr-2 text-sky-300">{row.ai_agent}</td>
                    <td className="py-2 text-amber-300">{row.human_approval}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>
      )}

      <Card title="Agent Execution History">
        <div className="max-h-80 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#1e2d4a] text-[11px] uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-3">Agent</th>
                <th className="py-2 pr-3">Task</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Confidence</th>
                <th className="py-2 pr-3">Latency</th>
                <th className="py-2">Correlation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e2d4a]/60">
              {executions.map((ex) => (
                <tr key={ex.id}>
                  <td className="py-2 pr-3 font-medium text-sky-300">{ex.agent_name}</td>
                  <td className="py-2 pr-3 text-slate-200">{ex.task_type}</td>
                  <td className="py-2 pr-3"><StatusBadge value={ex.status} /></td>
                  <td className="py-2 pr-3 text-slate-300">{(ex.confidence * 100).toFixed(0)}%</td>
                  <td className="py-2 pr-3 text-slate-400">{ex.duration_ms} ms</td>
                  <td className="py-2 font-mono text-[11px] text-slate-400">{ex.correlation_id}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
