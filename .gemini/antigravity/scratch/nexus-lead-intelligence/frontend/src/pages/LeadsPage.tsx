import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, Sparkles } from "lucide-react";
import { apiFetch } from "../api/client";
import { Lead } from "../types";
import { Card, ErrorBanner, LoadingState, StatusBadge } from "../components/UI";

export const LeadsPage: React.FC = () => {
  const navigate = useNavigate();
  const [leads, setLeads] = useState<Lead[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [leadType, setLeadType] = useState("");
  const [sortBy, setSortBy] = useState("priority_index");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const q = new URLSearchParams({ sort_by: sortBy, limit: "200" });
      if (search) q.set("search", search);
      if (category) q.set("category", category);
      if (leadType) q.set("lead_type", leadType);
      const res = await apiFetch<{ total: number; items: Lead[] }>(`/api/leads?${q.toString()}`);
      setLeads(res.items);
      setTotal(res.total);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [category, leadType, sortBy]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-100">Lead Intelligence & Priority Ranking</h1>
          <p className="text-xs text-slate-400">Showing {leads.length} of {total} leads. Click any record to inspect its full intelligence profile.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
              placeholder="Search name, email, company..."
              className="rounded-lg border border-[#1e2d4a] bg-[#0d1424] py-1.5 pl-8 pr-3 text-xs text-slate-100 focus:border-sky-400 focus:outline-none"
            />
          </div>
          <select
            value={leadType}
            onChange={(e) => setLeadType(e.target.value)}
            className="rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="">All Lead Types</option>
            <option value="BUYER">BUYER</option>
            <option value="PARTNER">PARTNER</option>
            <option value="SPAM">SPAM</option>
            <option value="JOB_SEEKER">JOB_SEEKER</option>
          </select>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="">All Categories</option>
            <option value="HIGH_PRIORITY">HIGH_PRIORITY</option>
            <option value="QUALIFIED">QUALIFIED</option>
            <option value="NURTURE">NURTURE</option>
            <option value="LOW_PRIORITY">LOW_PRIORITY</option>
          </select>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="rounded-lg border border-[#1e2d4a] bg-[#0d1424] px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="priority_index">Sort: Priority Index</option>
            <option value="qualification_score">Sort: Qualification Score</option>
            <option value="created_at">Sort: Newest</option>
          </select>
          <button
            onClick={load}
            className="rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400"
          >
            Filter
          </button>
        </div>
      </div>

      <ErrorBanner message={error} />

      <Card>
        {loading ? (
          <LoadingState />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#1e2d4a] text-[11px] uppercase text-slate-400">
                <tr>
                  <th className="py-2.5 pr-3">Lead</th>
                  <th className="py-2.5 pr-3">Company / Industry</th>
                  <th className="py-2.5 pr-3">Category</th>
                  <th className="py-2.5 pr-3">Qual Score</th>
                  <th className="py-2.5 pr-3">Priority Index</th>
                  <th className="py-2.5 pr-3">Assigned Rep</th>
                  <th className="py-2.5 pr-3">Outcome</th>
                  <th className="py-2.5">Flags</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1e2d4a]/60">
                {leads.map((l) => (
                  <tr
                    key={l.id}
                    onClick={() => navigate(`/leads/${l.id}`)}
                    className="cursor-pointer transition hover:bg-sky-500/5"
                  >
                    <td className="py-3 pr-3">
                      <div className="font-semibold text-slate-100">{l.full_name}</div>
                      <div className="text-[11px] text-slate-400">{l.email}</div>
                    </td>
                    <td className="py-3 pr-3">
                      <div className="text-slate-200">{l.company_name || "—"}</div>
                      <div className="text-[11px] text-slate-500">{l.industry}</div>
                    </td>
                    <td className="py-3 pr-3">
                      <StatusBadge value={l.qualification_category} />
                    </td>
                    <td className="py-3 pr-3 font-semibold text-sky-400">{l.qualification_score.toFixed(1)}</td>
                    <td className="py-3 pr-3 font-semibold text-cyan-300">{l.priority_index.toFixed(1)}</td>
                    <td className="py-3 pr-3 text-slate-300">{l.assigned_rep_name || "UNASSIGNED"}</td>
                    <td className="py-3 pr-3">
                      <StatusBadge value={l.outcome_status} />
                    </td>
                    <td className="py-3">
                      <div className="flex flex-wrap gap-1">
                        {l.is_duplicate_suspect && <StatusBadge value="DUPLICATE?" />}
                        {l.is_synthetic && (
                          <span className="inline-flex items-center gap-0.5 rounded border border-indigo-500/30 bg-indigo-500/10 px-1.5 py-0.5 text-[10px] text-indigo-300">
                            <Sparkles className="h-2.5 w-2.5" /> DEMO
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
