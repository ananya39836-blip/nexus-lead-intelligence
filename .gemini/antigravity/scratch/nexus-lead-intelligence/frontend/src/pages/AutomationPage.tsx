import React, { useEffect, useState } from "react";
import { Check, Copy, Send } from "lucide-react";
import { apiFetch } from "../api/client";
import { Lead } from "../types";
import { Card, ErrorBanner, StatusBadge } from "../components/UI";

export const AutomationPage: React.FC = () => {
  const [tasks, setTasks] = useState<any[]>([]);
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [mailCatcher, setMailCatcher] = useState<any[]>([]);
  const [draftLeadId, setDraftLeadId] = useState<number>(1);
  const [objective, setObjective] = useState("Initial Outreach");
  const [tone, setTone] = useState("Professional");
  const [generated, setGenerated] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [t, w, l, mc] = await Promise.all([
        apiFetch<any[]>("/api/follow-ups"),
        apiFetch<any[]>("/api/workflows"),
        apiFetch<{ items: Lead[] }>("/api/leads?limit=30"),
        apiFetch<any[]>("/api/mail-catcher"),
      ]);
      setTasks(t);
      setWorkflows(w);
      setLeads(l.items);
      setMailCatcher(mc);
      if (l.items.length > 0) setDraftLeadId(l.items[0].id);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const generateDraft = async () => {
    try {
      setError(null);
      const res = await apiFetch<any>("/api/follow-ups/generate-draft", {
        method: "POST",
        body: JSON.stringify({ lead_id: draftLeadId, objective, tone }),
      });
      setGenerated(res);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const approveTask = async (id: number) => {
    try {
      await apiFetch(`/api/follow-ups/${id}/approve`, { method: "POST" });
      setMsg(`Draft #${id} approved. Ready to send to local Mail Catcher.`);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const sendMailCatcher = async (id: number) => {
    try {
      const res = await apiFetch<any>(`/api/follow-ups/${id}/send-mail-catcher`, { method: "POST" });
      setMsg(`Reply sent to Mail Catcher for ${res.to} (smtp_delivered=${res.smtp_delivered}).`);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const recordOutcome = async (id: number, outcome: string) => {
    try {
      const res = await apiFetch<any>(`/api/follow-ups/${id}/outcome`, {
        method: "POST",
        body: JSON.stringify({ outcome }),
      });
      setMsg(res.recommendation);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-100">Follow-up Automation & AI Communication Studio</h1>
        <p className="text-xs text-slate-400">Adaptive workflow branching and approval-gated simulated outreach drafts.</p>
      </div>

      <ErrorBanner message={error} />
      {msg && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs text-emerald-300">{msg}</div>}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card title="AI Communication Generation Studio" subtitle="Deterministic template provider (external sending disabled without credentials)">
          <div className="grid grid-cols-3 gap-2 text-xs">
            <select value={draftLeadId} onChange={(e) => setDraftLeadId(Number(e.target.value))} className="rounded border border-[#1e2d4a] bg-[#070b14] px-2.5 py-1.5 text-slate-100">
              {leads.map((l) => <option key={l.id} value={l.id}>{l.full_name}</option>)}
            </select>
            <select value={objective} onChange={(e) => setObjective(e.target.value)} className="rounded border border-[#1e2d4a] bg-[#070b14] px-2.5 py-1.5 text-slate-100">
              <option>Initial Outreach</option>
              <option>Meeting Request</option>
              <option>Demo Invitation</option>
              <option>Information Request</option>
              <option>Re-engagement</option>
              <option>Internal Briefing</option>
            </select>
            <select value={tone} onChange={(e) => setTone(e.target.value)} className="rounded border border-[#1e2d4a] bg-[#070b14] px-2.5 py-1.5 text-slate-100">
              <option>Professional</option>
              <option>Consultative</option>
              <option>Concise</option>
              <option>Enterprise</option>
            </select>
          </div>
          <button onClick={generateDraft} className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400">
            <Send className="h-3.5 w-3.5" /> Generate Contextual Draft
          </button>
          {generated && (
            <div className="mt-3 space-y-2 rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sky-300">{generated.subject}</span>
                <button
                  onClick={() => navigator.clipboard?.writeText(`${generated.subject}\n\n${generated.draft_content}`)}
                  className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-slate-200"
                >
                  <Copy className="h-3 w-3" /> Copy
                </button>
              </div>
              <pre className="whitespace-pre-wrap font-sans text-slate-300">{generated.draft_content}</pre>
            </div>
          )}
        </Card>

        <Card title="Configured Adaptive Workflows" subtitle="Versioned automation sequences">
          <div className="space-y-2.5 text-xs">
            {workflows.map((w) => (
              <div key={w.id} className="rounded-lg border border-[#1e2d4a] bg-[#070b14] p-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-100">{w.name} (v{w.version})</span>
                  <StatusBadge value={w.condition_category} />
                </div>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {w.steps.map((s: string, idx: number) => (
                    <span key={idx} className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                      {idx + 1}. {s}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card title="Follow-Up Task Queue & Adaptive Outcome Branching">
        <div className="max-h-96 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#1e2d4a] text-[11px] uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-3">Lead</th>
                <th className="py-2 pr-3">Task / Subject</th>
                <th className="py-2 pr-3">Approval</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e2d4a]/60">
              {tasks.map((t) => (
                <tr key={t.id}>
                  <td className="py-2.5 pr-3 font-medium text-slate-200">{t.lead_name}</td>
                  <td className="py-2.5 pr-3">
                    <div className="text-slate-200">{t.task_type}</div>
                    <div className="text-[11px] text-slate-400">{t.subject}</div>
                  </td>
                  <td className="py-2.5 pr-3"><StatusBadge value={t.approval_status} /></td>
                  <td className="py-2.5 pr-3"><StatusBadge value={t.status} /></td>
                  <td className="py-2.5">
                    <div className="flex flex-wrap gap-1">
                      {t.approval_status === "PENDING_APPROVAL" && (
                        <button onClick={() => approveTask(t.id)} className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2 py-1 text-[11px] text-emerald-300 hover:bg-emerald-500/30">
                          <Check className="h-3 w-3" /> Approve
                        </button>
                      )}
                      {t.approval_status === "APPROVED" && (
                        <button onClick={() => sendMailCatcher(t.id)} className="inline-flex items-center gap-1 rounded bg-cyan-500/20 px-2 py-1 text-[11px] text-cyan-300 hover:bg-cyan-500/30">
                          <Send className="h-3 w-3" /> Send to Mail Catcher
                        </button>
                      )}
                      {t.status === "PENDING" && (
                        <>
                          <button onClick={() => recordOutcome(t.id, "POSITIVE_RESPONSE")} className="rounded bg-sky-500/20 px-2 py-1 text-[11px] text-sky-300">Positive</button>
                          <button onClick={() => recordOutcome(t.id, "NO_RESPONSE")} className="rounded bg-amber-500/20 px-2 py-1 text-[11px] text-amber-300">No Resp</button>
                          <button onClick={() => recordOutcome(t.id, "DO_NOT_CONTACT")} className="rounded bg-rose-500/20 px-2 py-1 text-[11px] text-rose-300">DNC</button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title="Local Mail Catcher Inbox" subtitle="Every approved reply sent to Mailpit / local mail catcher is logged here and in the lead's history">
        <div className="max-h-64 space-y-2 overflow-y-auto text-xs">
          {mailCatcher.length === 0 ? (
            <p className="text-slate-500">No replies sent to the mail catcher yet. Approve a draft above and click Send to Mail Catcher.</p>
          ) : (
            mailCatcher.map((m) => (
              <div key={m.task_id} className="rounded border border-[#1e2d4a] bg-[#070b14] p-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-cyan-300">{m.subject}</span>
                  <span className="text-[11px] text-slate-400">To: {m.to}</span>
                </div>
                <pre className="mt-1 whitespace-pre-wrap font-sans text-[11px] text-slate-300">{m.body}</pre>
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
};
