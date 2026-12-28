import React, { useEffect, useState } from "react";
import {
  Activity,
  Car,
  ClipboardCheck,
  Database,
  SearchCode,
  ShieldCheck,
} from "lucide-react";
import ActuatorsTab from "./components/ActuatorsTab";
import ChecklistTab from "./components/ChecklistTab";
import DiagnosticsTab from "./components/DiagnosticsTab";
import LiveTelemetryTab from "./components/LiveTelemetryTab";
import MaintenanceTab from "./components/MaintenanceTab";
import { autoDiagApi } from "./services/api";

const TABS = [
  { id: "telemetry", label: "Live Telemetry", icon: Activity },
  { id: "diagnostics", label: "Chẩn đoán & AI", icon: SearchCode },
  { id: "checklist", label: "Checklist Sửa chữa", icon: ClipboardCheck },
  { id: "actuators", label: "Actuator & An toàn", icon: ShieldCheck },
  { id: "maintenance", label: "Bảo dưỡng & Kho DTC", icon: Database },
];

export default function App() {
  const [vehicles, setVehicles] = useState([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState(null);
  const [activeTab, setActiveTab] = useState("telemetry");
  const [health, setHealth] = useState(null);
  const [refreshSignal, setRefreshSignal] = useState(0);

  useEffect(() => {
    autoDiagApi.getHealth().then(setHealth).catch(() => setHealth({ status: "offline" }));
    autoDiagApi
      .getVehicles()
      .then((list) => {
        setVehicles(list);
        if (list.length > 0) setSelectedVehicleId(list[0].id);
      })
      .catch(() => {});
  }, []);

  const currentVehicle = vehicles.find((v) => v.id === selectedVehicleId);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Header điều hướng chính */}
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-600/20 text-sky-400 ring-1 ring-sky-500/40">
              <Car className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">
                AutoDiag <span className="text-sky-400">Platform</span>
              </h1>
              <p className="text-xs text-slate-400">
                Real-Time Automotive Diagnostics & Telemetry
              </p>
            </div>
          </div>

          {/* Bộ chọn xe + Trạng thái Backend/TimescaleDB */}
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedVehicleId || ""}
              onChange={(e) => setSelectedVehicleId(Number(e.target.value))}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
            >
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.year} {v.make} {v.model} ({v.vin})
                </option>
              ))}
            </select>

            <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-950 px-3 py-1.5 font-mono text-xs">
              <span
                className={`h-2 w-2 rounded-full ${
                  health?.status === "ok" ? "bg-emerald-400" : "bg-red-500"
                }`}
              />
              <span>
                {health?.status === "ok"
                  ? `${health.diag_mode} • ${health.ai_mode}`
                  : "Backend Offline"}
              </span>
            </div>
          </div>
        </div>

        {/* Thanh 5 phân hệ chức năng */}
        <div className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4">
          {TABS.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex items-center gap-2 whitespace-nowrap border-b-2 px-4 py-2.5 text-sm font-medium transition ${
                  active
                    ? "border-sky-400 text-sky-400"
                    : "border-transparent text-slate-400 hover:text-slate-200"
                }`}
              >
                <Icon className="h-4 w-4" />
                {tab.label}
              </button>
            );
          })}
        </div>
      </header>

      {/* Thông tin tóm tắt xe đang kết nối */}
      <main className="mx-auto max-w-7xl px-4 py-6">
        {currentVehicle && (
          <div className="mb-5 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800/80 bg-slate-900/40 px-4 py-2.5 text-xs text-slate-400">
            <span>
              VIN: <strong className="font-mono text-slate-200">{currentVehicle.vin}</strong>
            </span>
            <span>
              Động cơ: <strong className="text-slate-200">{currentVehicle.engine_type}</strong>
            </span>
            <span>
              ODO:{" "}
              <strong className="font-mono text-slate-200">
                {Number(currentVehicle.odometer_km).toLocaleString("vi-VN")} km
              </strong>
            </span>
          </div>
        )}

        {activeTab === "telemetry" && <LiveTelemetryTab vehicleId={selectedVehicleId} />}
        {activeTab === "diagnostics" && (
          <DiagnosticsTab
            vehicleId={selectedVehicleId}
            onScanCompleted={() => setRefreshSignal((n) => n + 1)}
          />
        )}
        {activeTab === "checklist" && (
          <ChecklistTab vehicleId={selectedVehicleId} refreshSignal={refreshSignal} />
        )}
        {activeTab === "actuators" && <ActuatorsTab vehicleId={selectedVehicleId} />}
        {activeTab === "maintenance" && <MaintenanceTab vehicleId={selectedVehicleId} />}
      </main>
    </div>
  );
}