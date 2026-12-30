import React, { useEffect, useState } from "react";
import { RefreshCw, Save } from "lucide-react";
import { apiFetch } from "../api/client";
import { Lead } from "../types";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

export const QualificationPage: React.FC = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLead, setSelectedLead] = useState<any>(null);
  const [settings, setSettings] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [lRes, sRes] = await Promise.all([
        apiFetch<{ items: Lead[] }>("/api/leads?limit=40"),
        apiFetch<any>("/api/settings"),
      ]);
      setLeads(lRes.items);
      setSettings(sRes);
      if (lRes.items.length > 0 && !selectedLead) {
        const prof = await apiFetch<any>(`/api/leads/${lRes.items[0].id}`);
        setSelectedLead(prof);
      }
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const inspectLead = async (id: number) => {
    try {
      const prof = await apiFetch<any>(`/api/leads/${id}`);
      setSelectedLead(prof);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const requalify = async (id: number) => {
    try {
      setMsg(null);
      const res = await apiFetch<any>(`/api/leads/${id}/qualify`, { method: "POST" });
      setMsg(`Re-evaluated lead #${id}: v${res.version}, score=${res.final_score} (${res.category})`);
      await inspectLead(id);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const saveSettings = async () => {
    try {
      await apiFetch("/api/settings", { method: "PUT", body: JSON.stringify(settings) });
      setMsg("Scoring weights and thresholds updated.");
    } catch (e: any) {
      setError(e.message);
    }
  };

  const latest = selectedLead?.qualifications?.[0];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-100">Qualification Engine & Decision Explanation Studio</h1>
        <p className="text-xs text-slate-400">5-dimension weighted scoring with versioned historical auditability.</p>
      </div>

      <ErrorBanner message={error} />
      {msg && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs text-emerald-300">{msg}</div>}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Card title="Select Lead to Explain">
          <div className="max-h-96 space-y-1.5 overflow-y-auto text-xs">
            {leads.map((l) => (
              <button
                key={l.id}
                onClick={() => inspectLead(l.id)}
                className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left transition ${
                  selectedLead?.lead?.id === l.id
                    ? "border-sky-400 bg-sky-500/10"
                    : "border-[#1e2d4a] bg-[#070b14] hover:border-slate-600"
                }`}
              >
                <div>
                  <div className="font-medium text-slate-200">{l.full_name}</div>
                  <div className="text-[11px] text-slate-400">{l.company_name || "No Company"}</div>
                </div>
                <span className="font-bold text-sky-400">{l.qualification_score.toFixed(1)}</span>
              </button>
            ))}
          </div>
        </Card>

        <Card
          title="Decision Explanation Panel"
          subtitle={selectedLead ? `${selectedLead.lead.full_name} • v${latest?.version || 1}` : ""}
          right={
            selectedLead && (
              <button
                onClick={() => requalify(selectedLead.lead.id)}
                className="inline-flex items-center gap-1 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400"
              >
                <RefreshCw className="h-3.5 w-3.5" /> Re-Score
              </button>
            )
          }
        >
          {latest ? (
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-2xl font-bold text-sky-400">{latest.final_score}/100</span>
                <StatusBadge value={latest.category} />
              </div>
              <p className="text-slate-300">{latest.explanation}</p>
              <div>
                <div className="font-semibold text-emerald-400">Positive Factors</div>
                <ul className="mt-1 list-disc pl-4 text-slate-300">
                  {latest.positive_factors.map((f: string, i: number) => <li key={i}>{f}</li>)}
                </ul>
              </div>
              <div>
                <div className="font-semibold text-amber-400">Negative / Missing Factors</div>
                <ul className="mt-1 list-disc pl-4 text-slate-300">
                  {latest.negative_factors.map((f: string, i: number) => <li key={i}>{f}</li>)}
                  {latest.missing_info.map((m: string, i: number) => <li key={`m-${i}`}>Missing: {m}</li>)}
                </ul>
              </div>
              <div className="rounded border border-[#1e2d4a] bg-[#070b14] p-2.5 text-slate-300">
                <b>Recommended Action:</b> {latest.recommended_action}
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-500">Select a lead to view its scoring explanation.</p>
          )}
        </Card>

        <Card title="Configurable Thresholds & Weights" subtitle="Admin-editable scoring parameters">
          {settings && (
            <div className="space-y-3 text-xs">
              <div className="font-semibold text-slate-300">Category Thresholds</div>
              {Object.entries(settings.qualification_thresholds).map(([k, v]) => (
                <label key={k} className="flex items-center justify-between">
                  <span className="capitalize text-slate-400">{k.replace("_", " ")}</span>
                  <input
                    type="number"
                    value={Number(v)}
                    onChange={(e) =>
                      setSettings({
                        ...settings,
                        qualification_thresholds: { ...settings.qualification_thresholds, [k]: Number(e.target.value) },
                      })
                    }
                    className="w-20 rounded border border-[#1e2d4a] bg-[#070b14] px-2 py-1 text-right text-slate-100"
                  />
                </label>
              ))}
              <button
                onClick={saveSettings}
                className="mt-2 inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-2 text-xs font-semibold text-sky-300 hover:bg-sky-500/20"
              >
                <Save className="h-3.5 w-3.5" /> Save Thresholds
              </button>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};
