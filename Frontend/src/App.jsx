import { useEffect, useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import { Activity, BellRing, Compass, MapPin, ShieldAlert } from "lucide-react";
import { getHealth, getLiveAlerts } from "./api/client";
import Dashboard from "./pages/Dashboard";
import Predict from "./pages/Predict";
import Relocation from "./pages/Relocation";
import LiveAlerts from "./pages/LiveAlerts";
import HeaderClock from "./components/HeaderClock";

export default function App() {
  const [backendStatus, setBackendStatus] = useState("checking");
  const [alertCount, setAlertCount] = useState(0);

  useEffect(() => {
    getHealth()
      .then((res) => {
        setBackendStatus(res?.status === "running" ? "online" : "offline");
      })
      .catch(() => setBackendStatus("offline"));

    getLiveAlerts()
      .then((res) => {
        setAlertCount((res?.alerts || []).length);
      })
      .catch(() => {});
  }, []);

  const navClass = ({ isActive }) =>
    `flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-medium transition-colors ${
      isActive
        ? "bg-sky-500/20 text-sky-300 border border-sky-500/40"
        : "text-slate-300 hover:bg-slate-800 hover:text-white"
    }`;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-sky-500/20 border border-sky-400/30 flex items-center justify-center text-sky-400">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white">
                SURAKSHA-DRISHTI
              </h1>
              <p className="text-xs text-slate-400">
                Flood Risk Intelligence &amp; Safe Relocation
              </p>
            </div>
          </div>

          <nav className="flex items-center gap-2">
            <NavLink to="/" end className={navClass}>
              <Activity className="w-4 h-4" />
              <span>Dashboard</span>
            </NavLink>
            <NavLink to="/predict" className={navClass}>
              <MapPin className="w-4 h-4" />
              <span>Predict</span>
            </NavLink>
            <NavLink to="/relocation" className={navClass}>
              <Compass className="w-4 h-4" />
              <span>Relocation</span>
            </NavLink>
            <NavLink to="/alerts" className={navClass}>
              <BellRing className="w-4 h-4 text-rose-400" />
              <span>Live Alerts</span>
              <span className="ml-0.5 px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-rose-600 text-white leading-none">
                {alertCount}
              </span>
            </NavLink>
          </nav>

          <div className="hidden sm:flex items-center gap-2">
            <HeaderClock />
            <div className="flex items-center gap-2 text-xs px-3 py-1.5 rounded-full bg-slate-800 border border-slate-700">
              <span
                className={`w-2 h-2 rounded-full ${
                  backendStatus === "online"
                    ? "bg-emerald-400"
                    : backendStatus === "checking"
                    ? "bg-amber-400 animate-pulse"
                    : "bg-rose-500"
                }`}
              />
              <span className="text-slate-300">
                API: {backendStatus === "online" ? "Connected" : backendStatus}
              </span>
            </div>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/predict" element={<Predict />} />
          <Route path="/relocation" element={<Relocation />} />
          <Route path="/alerts" element={<LiveAlerts />} />
        </Routes>
      </main>
    </div>
  );
}
