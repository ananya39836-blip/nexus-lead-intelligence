import React, { Suspense, lazy, useEffect, useState } from "react";
import { BrowserRouter, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity,
  Bot,
  Cpu,
  FlaskConical,
  GitBranch,
  Inbox,
  Kanban,
  LayoutDashboard,
  Network,
  PlayCircle,
  Search,
  ShieldCheck,
  Users,
  Workflow,
} from "lucide-react";
import { apiFetch, getToken, setToken } from "./api/client";
import { UserInfo } from "./types";
import { OverviewPage } from "./pages/OverviewPage";
import { LeadsPage } from "./pages/LeadsPage";
import { LeadProfilePage } from "./pages/LeadProfilePage";
import { IntakePage } from "./pages/IntakePage";
import { QualificationPage } from "./pages/QualificationPage";
import { RoutingPage } from "./pages/RoutingPage";
import { AutomationPage } from "./pages/AutomationPage";
import { PipelinePage } from "./pages/PipelinePage";
import { AgentsCenterPage } from "./pages/AgentsCenterPage";
import { PredictiveLabPage } from "./pages/PredictiveLabPage";
import { ScenarioTwinPage } from "./pages/ScenarioTwinPage";
import { GovernancePage } from "./pages/GovernancePage";
import { ObservabilityPage } from "./pages/ObservabilityPage";

const NexusIntro = lazy(() =>
  import("./components/intro/NexusIntro").then((m) => ({ default: m.NexusIntro }))
);

const NAV_CORE = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/leads", label: "Lead Intelligence", icon: Users },
  { to: "/intake", label: "Lead Intake", icon: Inbox },
  { to: "/qualification", label: "Qualification Engine", icon: Cpu },
  { to: "/routing", label: "Intelligent Routing", icon: GitBranch },
  { to: "/automation", label: "Follow-up Automation", icon: Workflow },
  { to: "/pipeline", label: "Pipeline Management", icon: Kanban },
];

const NAV_INTEL = [
  { to: "/agents", label: "Agent Operations", icon: Bot },
  { to: "/predictive", label: "Predictive & Research Lab", icon: FlaskConical },
  { to: "/twin", label: "Digital Twin & Graph", icon: Network },
  { to: "/governance", label: "Governance & Approvals", icon: ShieldCheck },
  { to: "/observability", label: "Observability & Logs", icon: Activity },
];

const ROLE_CREDENTIALS: Record<string, string> = {
  admin: "admin123",
  manager: "manager123",
  rep: "rep123",
  analyst: "analyst123",
  viewer: "viewer123",
};

const Shell: React.FC<{
  user: UserInfo | null;
  backendOffline: boolean;
  onSwitchRole: (username: string) => void;
  onReplayIntro: () => void;
}> = ({ user, backendOffline, onSwitchRole, onReplayIntro }) => {
  const navigate = useNavigate();
  const [healthStatus, setHealthStatus] = useState("OPTIMAL");
  const [nowStr, setNowStr] = useState(new Date().toLocaleString());

  useEffect(() => {
    if (backendOffline) {
      setHealthStatus("BACKEND OFFLINE");
      return;
    }
    apiFetch<any>("/api/governance/health-index")
      .then((h) => setHealthStatus(`${h.status} (${h.composite_index}%)`))
      .catch(() => setHealthStatus("ONLINE"));
    const timer = setInterval(() => setNowStr(new Date().toLocaleString()), 30000);
    return () => clearInterval(timer);
  }, [backendOffline]);

  const linkCls = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
      isActive
        ? "bg-sky-500/15 text-sky-300 border border-sky-500/30"
        : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-200"
    }`;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.6 }}
      className="flex min-h-screen bg-[#070b14] text-slate-100"
    >
      <aside className="hidden w-64 shrink-0 flex-col border-r border-[#1e2d4a] bg-[#0a101e] p-4 lg:flex">
        <div className="mb-6 px-2">
          <div className="text-[10px] font-bold uppercase tracking-widest text-sky-400">NEXUS v5.0</div>
          <div className="text-base font-bold text-slate-100">Lead Intelligence</div>
        </div>
        <div className="space-y-1">
          <div className="px-2 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Core Operations
          </div>
          {NAV_CORE.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.to === "/"} className={linkCls}>
              <item.icon className="h-4 w-4" />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </div>
        <div className="mt-6 space-y-1">
          <div className="px-2 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Intelligence & Governance
          </div>
          {NAV_INTEL.map((item) => (
            <NavLink key={item.to} to={item.to} className={linkCls}>
              <item.icon className="h-4 w-4" />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1e2d4a] bg-[#0a101e]/90 px-6 py-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate("/leads")}
              className="inline-flex items-center gap-2 rounded-lg border border-[#1e2d4a] bg-[#070b14] px-3 py-1.5 text-xs text-slate-400 hover:border-sky-400"
            >
              <Search className="h-3.5 w-3.5" /> Global Lead Search...
            </button>
            <span
              className={`rounded-md border px-2.5 py-1 text-[11px] font-medium ${
                backendOffline
                  ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                  : "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
              }`}
            >
              Health: {healthStatus}
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <button
              onClick={onReplayIntro}
              className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/30 bg-sky-500/10 px-2.5 py-1 text-[11px] font-medium text-sky-300 hover:bg-sky-500/20"
            >
              <PlayCircle className="h-3.5 w-3.5" /> Replay 3D Intro
            </button>
            <span className="hidden text-slate-500 xl:inline">{nowStr}</span>
            <select
              value={user?.username || "admin"}
              onChange={(e) => onSwitchRole(e.target.value)}
              title="Switch active RBAC role"
              className="rounded border border-sky-500/30 bg-[#070b14] px-2 py-1 text-[11px] text-sky-300"
            >
              <option value="admin">admin (ADMINISTRATOR)</option>
              <option value="manager">manager (MANAGER)</option>
              <option value="rep">rep (SALES_REPRESENTATIVE)</option>
              <option value="analyst">analyst (ANALYST)</option>
              <option value="viewer">viewer (VIEWER)</option>
            </select>
          </div>
        </header>

        {backendOffline && (
          <div className="border-b border-amber-500/30 bg-amber-500/10 px-6 py-2 text-xs text-amber-200">
            Backend API on <code className="font-mono">http://localhost:8000</code> is not reachable. Start it with{" "}
            <code className="font-mono">uvicorn app.main:app --reload --port 8000</code> inside{" "}
            <code className="font-mono">backend/</code> to load live intelligence data.
          </div>
        )}

        <main className="flex-1 p-6">
          <Routes>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/leads" element={<LeadsPage />} />
            <Route path="/leads/:id" element={<LeadProfilePage />} />
            <Route path="/intake" element={<IntakePage />} />
            <Route path="/qualification" element={<QualificationPage />} />
            <Route path="/routing" element={<RoutingPage />} />
            <Route path="/automation" element={<AutomationPage />} />
            <Route path="/pipeline" element={<PipelinePage />} />
            <Route path="/agents" element={<AgentsCenterPage />} />
            <Route path="/predictive" element={<PredictiveLabPage />} />
            <Route path="/twin" element={<ScenarioTwinPage />} />
            <Route path="/governance" element={<GovernancePage />} />
            <Route path="/observability" element={<ObservabilityPage />} />
          </Routes>
        </main>
      </div>
    </motion.div>
  );
};

export default function App() {
  const [showIntro, setShowIntro] = useState<boolean>(() => {
    return localStorage.getItem("nexus_intro_seen") !== "1";
  });
  const [user, setUser] = useState<UserInfo | null>(null);
  const [backendOffline, setBackendOffline] = useState(false);

  const loginAs = async (username: string) => {
    try {
      const password = ROLE_CREDENTIALS[username] || "admin123";
      const res = await apiFetch<{ access_token: string; user: UserInfo }>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      setToken(res.access_token);
      setUser(res.user);
      setBackendOffline(false);
    } catch {
      setBackendOffline(true);
    }
  };

  useEffect(() => {
    const token = getToken();
    if (token) {
      apiFetch<UserInfo>("/api/auth/me")
        .then((u) => {
          setUser(u);
          setBackendOffline(false);
        })
        .catch(() => loginAs("admin"));
    } else {
      loginAs("admin");
    }
  }, []);

  const handleIntroComplete = () => {
    localStorage.setItem("nexus_intro_seen", "1");
    setShowIntro(false);
  };

  return (
    <BrowserRouter>
      {showIntro && (
        <Suspense
          fallback={
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#04070f] text-xs tracking-widest text-sky-400">
              INITIALIZING NEXUS 3D CORE...
            </div>
          }
        >
          <NexusIntro onComplete={handleIntroComplete} />
        </Suspense>
      )}
      <Shell
        user={user}
        backendOffline={backendOffline}
        onSwitchRole={loginAs}
        onReplayIntro={() => setShowIntro(true)}
      />
    </BrowserRouter>
  );
}
