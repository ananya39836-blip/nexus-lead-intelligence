import React, { useEffect, useState } from "react";
import { Check, RefreshCw, X } from "lucide-react";
import { apiFetch } from "../api/client";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

export const GovernancePage: React.FC = () => {
  const [approvals, setApprovals] = useState<any[]>([]);
  const [naie, setNaie] = useState<any[]>([]);
  const [anomalies, setAnomalies] = useState<any[]>([]);
  const [labs, setLabs] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [app, n, anom, cons, adv, rai] = await Promise.all([
        apiFetch<any[]>("/api/governance/approvals"),
        apiFetch<any[]>("/api/governance/naie"),
        apiFetch<any[]>("/api/governance/anomalies"),
        apiFetch<any>("/api/labs/consistency"),
        apiFetch<any>("/api/labs/adversarial"),
        apiFetch<any>("/api/labs/responsible-ai"),
      ]);
      setApprovals(app);
      setNaie(n);
      setAnomalies(anom);
      setLabs({ cons, adv, rai });
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const decideApproval = async (id: number, status: string) => {
    try {
      await apiFetch(`/api/governance/approvals/${id}/decide`, {
        method: "POST",
        body: JSON.stringify({ status }),
      });
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const refreshNaie = async () => {
    try {
      await apiFetch("/api/governance/naie/refresh", { method: "POST" });
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const resolveAnomaly = async (id: number) => {
    try {
      await apiFetch(`/api/governance/anomalies/${id}/resolve`, { method: "POST" });
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-100">Human-in-the-Loop Governance, NAIE & Anomaly Center</h1>
          <p className="text-xs text-slate-400">Approval queues, self-optimizing recommendations, anomaly alerts, and Responsible AI audits.</p>
        </div>
        <button onClick={refreshNaie} className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400">
          <RefreshCw className="h-3.5 w-3.5" /> Refresh NAIE Analysis
        </button>
      </div>

      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card title="Human Approval Queue" subtitle="High-impact AI recommendations requiring explicit authorization">
          <div className="max-h-80 space-y-2.5 overflow-y-auto text-xs">
            {approvals.map((a) => (
              <div key={a.id} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sky-300">{a.decision_type}</span>
                  <StatusBadge value={a.status} />
                </div>
                <p className="mt-1 text-slate-200">{a.ai_recommendation}</p>
                <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
                  <span>{a.agent_name} • Confidence {(a.confidence * 100).toFixed(0)}%</span>
                  {a.status === "PENDING" && (
                    <div className="flex gap-1.5">
                      <button onClick={() => decideApproval(a.id, "APPROVED")} className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2 py-1 text-emerald-300">
                        <Check className="h-3 w-3" /> Approve
                      </button>
                      <button onClick={() => decideApproval(a.id, "REJECTED")} className="inline-flex items-center gap-1 rounded bg-rose-500/20 px-2 py-1 text-rose-300">
                        <X className="h-3 w-3" /> Reject
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card title="NAIE Adaptive Intelligence Recommendations" subtitle="Observe → Analyze → Identify → Recommend">
          <div className="max-h-80 space-y-2.5 overflow-y-auto text-xs">
            {naie.map((n) => (
              <div key={n.id} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-cyan-300">{n.category}</span>
                  <StatusBadge value={n.status} />
                </div>
                <p className="mt-1 font-medium text-slate-200">{n.problem}</p>
                <p className="mt-1 text-slate-400">Intervention: {n.proposed_intervention}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card title="Operational Anomaly Alerts">
          <div className="space-y-2 text-xs">
            {anomalies.length === 0 ? (
              <p className="text-slate-500">No anomalies detected.</p>
            ) : (
              anomalies.map((al) => (
                <div key={al.id} className="flex items-center justify-between rounded border border-[#1e2d4a] bg-[#070b14] p-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <StatusBadge value={al.severity} />
                      <span className="font-semibold text-slate-200">{al.title}</span>
                    </div>
                    <p className="mt-1 text-slate-400">{al.suggested_action}</p>
                  </div>
                  {al.status === "OPEN" ? (
                    <button onClick={() => resolveAnomaly(al.id)} className="rounded bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200 hover:bg-slate-700">Resolve</button>
                  ) : (
                    <StatusBadge value={al.status} />
                  )}
                </div>
              ))
            )}
          </div>
        </Card>

        {labs && (
          <Card title="Consistency, Adversarial & Responsible AI Audits">
            <div className="space-y-2 text-xs text-slate-300">
              <div>Consistency Lab: Email {labs.cons.email_normalization_consistency}, Phone {labs.cons.phone_normalization_consistency}, Policy Violations: <b>{labs.cons.policy_violations_detected}</b></div>
              <div>Adversarial Robustness: <b>{labs.adv.passed}/{labs.adv.total_cases}</b> security & prompt-injection checks passed</div>
              <div>Responsible AI Audit: Evaluated across <b>{labs.rai.dataset_size}</b> records (complete mean={labs.rai.completeness_gap.complete_records_mean}, incomplete mean={labs.rai.completeness_gap.incomplete_records_mean})</div>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
};
