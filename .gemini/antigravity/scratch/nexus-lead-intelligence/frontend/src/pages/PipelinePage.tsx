import React, { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { Lead } from "../types";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

const STAGES = ["NEW", "CONTACTED", "RESPONDED", "MEETING_SCHEDULED", "CONVERTED", "LOST"];

export const PipelinePage: React.FC = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const res = await apiFetch<{ items: Lead[] }>("/api/leads?limit=100");
      setLeads(res.items);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const updateStage = async (leadId: number, outcome_status: string) => {
    try {
      await apiFetch(`/api/leads/${leadId}`, {
        method: "PATCH",
        body: JSON.stringify({ outcome_status }),
      });
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-100">Pipeline Management & Outcome Attribution</h1>
        <p className="text-xs text-slate-400">Track observed lead progression across lifecycle stages.</p>
      </div>
      <ErrorBanner message={error} />
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3 lg:grid-cols-6">
        {STAGES.map((stage) => {
          const stageLeads = leads.filter((l) => l.outcome_status === stage);
          return (
            <Card key={stage} title={stage} subtitle={`${stageLeads.length} leads`}>
              <div className="max-h-96 space-y-2 overflow-y-auto text-xs">
                {stageLeads.map((l) => (
                  <div key={l.id} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] p-2.5">
                    <div className="font-semibold text-slate-200">{l.full_name}</div>
                    <div className="text-[11px] text-slate-400">{l.company_name || "—"}</div>
                    <div className="mt-1.5 flex items-center justify-between">
                      <StatusBadge value={l.qualification_category} />
                      <span className="text-[11px] text-sky-400">{l.qualification_score.toFixed(0)}</span>
                    </div>
                    <select
                      value={l.outcome_status}
                      onChange={(e) => updateStage(l.id, e.target.value)}
                      className="mt-2 w-full rounded border border-[#1e2d4a] bg-[#0d1424] px-1.5 py-1 text-[11px] text-slate-300"
                    >
                      {STAGES.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </div>
                ))}
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
};
