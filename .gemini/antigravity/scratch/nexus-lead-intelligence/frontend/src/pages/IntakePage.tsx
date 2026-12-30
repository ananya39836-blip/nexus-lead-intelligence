import React, { useEffect, useState } from "react";
import { Upload, UserPlus, CheckCircle2 } from "lucide-react";
import { apiFetch } from "../api/client";
import { Lead } from "../types";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

export const IntakePage: React.FC = () => {
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    company_name: "",
    job_title: "",
    industry: "Technology & SaaS",
    company_website: "",
    geography: "North America",
    source_name: "Website Form",
    campaign_id: "",
    acquisition_channel: "Inbound",
    business_requirement: "",
    estimated_budget: 50000,
    purchase_timeline: "1-3 Months (Q1)",
    additional_info: "",
    consent_status: true,
    auto_orchestrate: true,
  });
  const [duplicates, setDuplicates] = useState<Lead[]>([]);
  const [resultMsg, setResultMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadDuplicates = async () => {
    try {
      const res = await apiFetch<{ items: Lead[] }>("/api/leads?duplicates_only=true&limit=50");
      setDuplicates(res.items);
    } catch {
      // ignore on viewer
    }
  };

  useEffect(() => {
    loadDuplicates();
  }, []);

  const submitLead = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setError(null);
      setResultMsg(null);
      const res = await apiFetch<any>("/api/leads", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setResultMsg(
        `Lead ${res.lead.lead_uid} ingested! Quality: ${res.validation_meta.data_quality_score}/100 • Category: ${res.lead.qualification_category} (${res.lead.qualification_score}/100)`
      );
      loadDuplicates();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      setError(null);
      const res = await apiFetch<any>("/api/leads/import-csv", { method: "POST", body: fd });
      setResultMsg(`CSV imported: ${res.imported_count} leads, ${res.duplicate_suspects} duplicates flagged, ${res.error_count} row errors.`);
      loadDuplicates();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const clearDup = async (leadId: number) => {
    try {
      await apiFetch(`/api/leads/${leadId}/resolve-duplicate`, { method: "POST" });
      loadDuplicates();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-100">Multi-Source Lead Intake Center</h1>
        <p className="text-xs text-slate-400">Validation, normalization, duplicate detection, and automated orchestration.</p>
      </div>

      <ErrorBanner message={error} />
      {resultMsg && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300">
          <CheckCircle2 className="h-4 w-4" />
          <span>{resultMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card title="Submit New Lead" className="lg:col-span-2">
          <form onSubmit={submitLead} className="grid grid-cols-1 gap-3 text-xs md:grid-cols-2">
            <input required placeholder="Full Name *" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <input required type="email" placeholder="Email Address *" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <input placeholder="Phone Number" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <input placeholder="Company Name" value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <input placeholder="Job Title" value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <input placeholder="Industry" value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <input placeholder="Company Website" value={form.company_website} onChange={(e) => setForm({ ...form, company_website: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <input placeholder="Geography" value={form.geography} onChange={(e) => setForm({ ...form, geography: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <select value={form.source_name} onChange={(e) => setForm({ ...form, source_name: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100">
              <option>Website Form</option>
              <option>Campaign Landing Page</option>
              <option>Partner Referral</option>
              <option>API Webhook</option>
              <option>Manual Entry</option>
            </select>
            <input placeholder="Campaign ID" value={form.campaign_id} onChange={(e) => setForm({ ...form, campaign_id: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <input type="number" placeholder="Estimated Budget ($)" value={form.estimated_budget} onChange={(e) => setForm({ ...form, estimated_budget: Number(e.target.value) })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100" />
            <select value={form.purchase_timeline} onChange={(e) => setForm({ ...form, purchase_timeline: e.target.value })} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100">
              <option>Immediate (30 days)</option>
              <option>1-3 Months (Q1)</option>
              <option>3-6 Months</option>
              <option>Exploratory (6+ months)</option>
            </select>
            <textarea
              rows={3}
              placeholder="Business Requirement..."
              value={form.business_requirement}
              onChange={(e) => setForm({ ...form, business_requirement: e.target.value })}
              className="rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-2 text-slate-100 md:col-span-2"
            />
            <label className="flex items-center gap-2 text-slate-300">
              <input type="checkbox" checked={form.consent_status} onChange={(e) => setForm({ ...form, consent_status: e.target.checked })} />
              Communication consent granted
            </label>
            <label className="flex items-center gap-2 text-slate-300">
              <input type="checkbox" checked={form.auto_orchestrate} onChange={(e) => setForm({ ...form, auto_orchestrate: e.target.checked })} />
              Auto-run Multi-Agent Orchestrator
            </label>
            <div className="md:col-span-2">
              <button type="submit" className="inline-flex items-center gap-2 rounded-lg bg-sky-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-sky-400">
                <UserPlus className="h-4 w-4" /> Submit & Validate Lead
              </button>
            </div>
          </form>
        </Card>

        <div className="space-y-5">
          <Card title="CSV Bulk Import" subtitle="Upload CSV with full_name, email, company_name, industry, estimated_budget">
            <label className="flex cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed border-[#1e2d4a] bg-[#070b14] p-6 text-center hover:border-sky-400">
              <Upload className="h-6 w-6 text-sky-400" />
              <span className="mt-2 text-xs text-slate-300">Select CSV file to import</span>
              <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
            </label>
          </Card>

          <Card title="Potential Duplicate Review Queue" subtitle="Uncertain duplicates are never auto-merged">
            <div className="max-h-64 space-y-2 overflow-y-auto text-xs">
              {duplicates.length === 0 ? (
                <p className="text-slate-500">No pending duplicate suspects.</p>
              ) : (
                duplicates.map((d) => (
                  <div key={d.id} className="flex items-center justify-between rounded border border-amber-500/30 bg-amber-500/5 p-2">
                    <div>
                      <div className="font-semibold text-slate-200">{d.full_name}</div>
                      <div className="text-[11px] text-slate-400">{d.email}</div>
                    </div>
                    <button onClick={() => clearDup(d.id)} className="rounded bg-slate-800 px-2 py-1 text-[11px] text-slate-200 hover:bg-slate-700">
                      Clear Flag
                    </button>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};
