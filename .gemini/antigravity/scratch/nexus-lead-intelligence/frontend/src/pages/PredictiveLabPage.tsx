import React, { useEffect, useState } from "react";
import { Beaker, Cpu, Network, Rocket } from "lucide-react";
import { apiFetch } from "../api/client";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

export const PredictiveLabPage: React.FC = () => {
  const [models, setModels] = useState<any[]>([]);
  const [drift, setDrift] = useState<any>(null);
  const [causal, setCausal] = useState<any>(null);
  const [expResult, setExpResult] = useState<any>(null);
  const [banditResult, setBanditResult] = useState<any>(null);
  const [fedResult, setFedResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [m, d, c] = await Promise.all([
        apiFetch<any[]>("/api/ml/models"),
        apiFetch<any>("/api/ml/drift"),
        apiFetch<any>("/api/labs/causal"),
      ]);
      setModels(m);
      setDrift(d);
      setCausal(c);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const trainModels = async () => {
    try {
      await apiFetch("/api/ml/train", { method: "POST" });
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const deployModel = async (id: number) => {
    try {
      await apiFetch(`/api/ml/models/${id}/deploy`, { method: "POST" });
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const runRoutingExp = async () => {
    try {
      const res = await apiFetch<any>("/api/v1/experiments/run?category=routing&seed=42", { method: "POST" });
      setExpResult(res);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const runBandit = async () => {
    try {
      const res = await apiFetch<any>("/api/v1/experiments/bandit?seed=42&rounds=200", { method: "POST" });
      setBanditResult(res);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const runFed = async () => {
    try {
      const res = await apiFetch<any>("/api/v1/federation/learning?n_nodes=3&rounds=3&seed=42", { method: "POST" });
      setFedResult(res);
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-100">Predictive Intelligence, Model Governance & Research Lab</h1>
          <p className="text-xs text-slate-400">Model Registry, Drift Monitoring, Causal Analysis, Contextual Bandit & FedAvg Simulation.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={trainModels} className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400">
            <Cpu className="h-3.5 w-3.5" /> Train & Compare ML Models
          </button>
          <button onClick={runRoutingExp} className="inline-flex items-center gap-1.5 rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200 hover:border-sky-400">
            <Beaker className="h-3.5 w-3.5 text-sky-400" /> Routing Experiment
          </button>
          <button onClick={runBandit} className="inline-flex items-center gap-1.5 rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200 hover:border-sky-400">
            Contextual Bandit Sim
          </button>
          <button onClick={runFed} className="inline-flex items-center gap-1.5 rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200 hover:border-sky-400">
            <Network className="h-3.5 w-3.5 text-cyan-400" /> Run FedAvg Sim
          </button>
        </div>
      </div>

      <ErrorBanner message={error} />

      <Card title="ML Model Registry & Evaluation Metrics" subtitle="Synthetic benchmark models are explicitly labeled and never presented as production conversion accuracy">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#1e2d4a] text-[11px] uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-3">Model</th>
                <th className="py-2 pr-3">Version</th>
                <th className="py-2 pr-3">Accuracy</th>
                <th className="py-2 pr-3">F1</th>
                <th className="py-2 pr-3">ROC-AUC</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e2d4a]/60">
              {models.map((m) => (
                <tr key={m.id}>
                  <td className="py-2.5 pr-3">
                    <div className="font-semibold text-slate-100">{m.model_name}</div>
                    <div className="text-[11px] text-amber-300/80">{m.is_synthetic_data ? "Synthetic Benchmark" : "Production Outcomes"}</div>
                  </td>
                  <td className="py-2.5 pr-3 text-slate-300">{m.version}</td>
                  <td className="py-2.5 pr-3 text-sky-300">{(m.metrics.accuracy * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pr-3 text-emerald-300">{(m.metrics.f1_score * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pr-3 text-cyan-300">{(m.metrics.roc_auc * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pr-3"><StatusBadge value={m.deployment_status} /></td>
                  <td className="py-2.5">
                    {m.deployment_status !== "ACTIVE" && (
                      <button onClick={() => deployModel(m.id)} className="inline-flex items-center gap-1 rounded bg-sky-500/20 px-2 py-1 text-[11px] text-sky-300 hover:bg-sky-500/30">
                        <Rocket className="h-3 w-3" /> Promote Active
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {drift && (
          <Card title="Model & Feature Drift Monitor" right={<StatusBadge value={drift.status} />}>
            <pre className="overflow-x-auto text-xs text-slate-300">{JSON.stringify(drift, null, 2)}</pre>
          </Card>
        )}
        {causal && (
          <Card title="Causal & Statistical Correlation Analyzer" right={<StatusBadge value={causal.status} />}>
            <pre className="overflow-x-auto text-xs text-slate-300">{JSON.stringify(causal, null, 2)}</pre>
          </Card>
        )}
      </div>

      {(expResult || banditResult || fedResult) && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          {expResult && (
            <Card title="Reproducible Routing Experiment">
              <pre className="overflow-x-auto text-xs text-slate-300">{JSON.stringify(expResult, null, 2)}</pre>
            </Card>
          )}
          {banditResult && (
            <Card title="Offline Contextual Bandit Simulation">
              <pre className="overflow-x-auto text-xs text-slate-300">{JSON.stringify(banditResult, null, 2)}</pre>
            </Card>
          )}
          {fedResult && (
            <Card title="Federated Learning (FedAvg Simulation)">
              <pre className="overflow-x-auto text-xs text-cyan-300">{JSON.stringify(fedResult, null, 2)}</pre>
            </Card>
          )}
        </div>
      )}
    </div>
  );
};
