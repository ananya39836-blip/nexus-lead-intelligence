import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { ArrowLeft, Cpu, ShieldCheck, Sliders } from "lucide-react";
import { apiFetch } from "../api/client";
import { Card, ErrorBanner, LoadingState, ScoreRing, StatusBadge } from "../components/UI";

export const LeadProfilePage: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<any>(null);
  const [cognitive, setCognitive] = useState<any>(null);
  const [prediction, setPrediction] = useState<any>(null);
  const [verification, setVerification] = useState<any>(null);
  const [cfBudget, setCfBudget] = useState(120000);
  const [cfThreshold, setCfThreshold] = useState(80);
  const [cfResult, setCfResult] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      setError(null);
      const [p, cog, pred, ver] = await Promise.all([
        apiFetch<any>(`/api/leads/${id}`),
        apiFetch<any>(`/api/cognitive/reason/${id}`),
        apiFetch<any>(`/api/ml/predict/${id}`),
        apiFetch<any>(`/api/v1/verification/${id}`),
      ]);
      setProfile(p);
      setCognitive(cog);
      setPrediction(pred);
      setVerification(ver);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const runOrchestrator = async () => {
    try {
      setMsg(null);
      await apiFetch(`/api/agents/orchestrate/${id}`, { method: "POST" });
      setMsg("OrchestratorAgent pipeline executed across all specialized agents.");
      await load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const runCounterfactual = async () => {
    try {
      const res = await apiFetch<any>(`/api/cognitive/counterfactual/${id}`, {
        method: "POST",
        body: JSON.stringify({
          high_priority_threshold: cfThreshold,
          simulated_budget: cfBudget,
        }),
      });
      setCfResult(res);
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (!profile) return <LoadingState text="Loading Lead Intelligence Profile..." />;

  const { lead, qualifications, assignments, follow_up_tasks, timeline, lineage } = profile;
  const latestQual = qualifications[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate("/leads")}
            className="rounded-lg border border-[#1e2d4a] bg-[#0d1424] p-2 text-slate-300 hover:border-sky-400"
          >
            <ArrowLeft className="h-4 w-4" />
          </button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold text-slate-100">{lead.full_name}</h1>
              <StatusBadge value={lead.qualification_category} />
              {lead.is_synthetic && <StatusBadge value="SYNTHETIC_DEMO" />}
            </div>
            <p className="text-xs text-slate-400">
              {lead.lead_uid} • {lead.company_name || "No Company"} • {lead.industry} • Corr: {lead.correlation_id}
            </p>
          </div>
        </div>
        <button
          onClick={runOrchestrator}
          className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-sky-400"
        >
          <Cpu className="h-3.5 w-3.5" /> Re-Run Multi-Agent Orchestrator
        </button>
      </div>

      <ErrorBanner message={error} />
      {msg && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs text-emerald-300">{msg}</div>}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Card title="Identity & Commercial Context">
          <dl className="space-y-2 text-xs">
            <div className="flex justify-between"><dt className="text-slate-400">Email</dt><dd className="text-slate-200">{lead.email}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-400">Phone</dt><dd className="text-slate-200">{lead.phone || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-400">Job Title</dt><dd className="text-slate-200">{lead.job_title || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-400">Geography</dt><dd className="text-slate-200">{lead.geography}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-400">Source</dt><dd className="text-slate-200">{lead.source_name}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-400">Budget</dt><dd className="text-emerald-300">${lead.estimated_budget.toLocaleString()}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-400">Timeline</dt><dd className="text-slate-200">{lead.purchase_timeline}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-400">Assigned Rep</dt><dd className="text-sky-300">{lead.assigned_rep_name || "UNASSIGNED QUEUE"}</dd></div>
          </dl>
          <div className="mt-4 rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3 text-xs text-slate-300">
            <span className="font-semibold text-slate-400">Requirement: </span>
            {lead.business_requirement || "None provided"}
          </div>
        </Card>

        <Card title="Qualification Scorecard" subtitle={latestQual ? `Model ${latestQual.model_version} (v${latestQual.version})` : ""}>
          <div className="flex items-center gap-5">
            <ScoreRing score={lead.qualification_score} label="Qual" />
            <ScoreRing score={lead.priority_index} label="Priority" />
          </div>
          {latestQual && (
            <div className="mt-4 space-y-2 text-xs">
              {[
                ["Business Fit (25%)", latestQual.business_fit],
                ["Engagement Quality (20%)", latestQual.engagement_quality],
                ["Purchase Intent (25%)", latestQual.purchase_intent],
                ["Commercial Potential (20%)", latestQual.commercial_potential],
                ["Data Confidence (10%)", latestQual.data_confidence],
              ].map(([label, val]) => (
                <div key={String(label)}>
                  <div className="flex justify-between text-[11px] text-slate-300">
                    <span>{label}</span>
                    <span>{Number(val).toFixed(1)}</span>
                  </div>
                  <div className="mt-0.5 h-1.5 w-full rounded bg-slate-800">
                    <div className="h-full rounded bg-sky-400" style={{ width: `${Number(val)}%` }} />
                  </div>
                </div>
              ))}
              <p className="pt-2 text-[11px] text-slate-300">{latestQual.explanation}</p>
            </div>
          )}
        </Card>

        <Card title="Cognitive Reasoning & ML Prediction" subtitle="NCRE + Predictive + 10-Point Verification">
          {cognitive && (
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">NCRE Action</span>
                <StatusBadge value={cognitive.selected_action} />
              </div>
              <p className="text-slate-300">{cognitive.explanation}</p>
            </div>
          )}
          {prediction && (
            <div className="mt-3 rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-400">Conversion Probability</span>
                <span className="font-bold text-cyan-300">{(prediction.conversion_probability * 100).toFixed(1)}%</span>
              </div>
              <p className="mt-1 text-[11px] text-slate-400">Model: {prediction.model_version}</p>
              <p className="mt-1 text-[11px] text-amber-300/90">{prediction.limitations}</p>
            </div>
          )}
          {verification && (
            <div className="mt-3 flex items-center justify-between rounded-lg border border-[#1e2d4a] px-3 py-2 text-xs">
              <span className="inline-flex items-center gap-1 text-slate-300">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" /> Verification ({verification.passed_checks})
              </span>
              <StatusBadge value={verification.verification_outcome} />
            </div>
          )}
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card title="Counterfactual Decision Simulator" subtitle="Simulated what-if analysis (does not alter production records)">
          <div className="grid grid-cols-2 gap-3 text-xs">
            <label className="space-y-1">
              <span className="text-slate-400">Simulated Budget ($)</span>
              <input
                type="number"
                value={cfBudget}
                onChange={(e) => setCfBudget(Number(e.target.value))}
                className="w-full rounded border border-[#1e2d4a] bg-[#070b14] px-2.5 py-1.5 text-slate-100"
              />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">High-Priority Threshold</span>
              <input
                type="number"
                value={cfThreshold}
                onChange={(e) => setCfThreshold(Number(e.target.value))}
                className="w-full rounded border border-[#1e2d4a] bg-[#070b14] px-2.5 py-1.5 text-slate-100"
              />
            </label>
          </div>
          <button
            onClick={runCounterfactual}
            className="mt-3 inline-flex items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-1.5 text-xs font-medium text-sky-300 hover:bg-sky-500/20"
          >
            <Sliders className="h-3.5 w-3.5" /> Run Counterfactual Simulation
          </button>
          {cfResult && (
            <div className="mt-3 rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3 text-xs">
              <div className="flex justify-between">
                <span>Original: <b>{cfResult.original.score}</b> ({cfResult.original.category})</span>
                <span>Simulated: <b className="text-cyan-300">{cfResult.alternative.score}</b> ({cfResult.alternative.category})</span>
              </div>
              <p className="mt-1 text-[11px] text-amber-300/80">{cfResult.limitations}</p>
            </div>
          )}
        </Card>

        <Card title="Data Lineage & Chronological Timeline" subtitle={`${lineage.length} normalized fields • ${timeline.length} audit events`}>
          <div className="max-h-56 space-y-2 overflow-y-auto pr-1 text-xs">
            {timeline.map((ev: any) => (
              <div key={ev.id} className="rounded border border-[#1e2d4a]/70 bg-[#070b14] p-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sky-300">{ev.event_type}</span>
                  <span className="text-[10px] text-slate-500">{new Date(ev.created_at).toLocaleString()}</span>
                </div>
                <p className="mt-1 text-slate-300">{ev.description}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};
