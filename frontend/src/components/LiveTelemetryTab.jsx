import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BatteryCharging,
  Gauge,
  Radio,
  Thermometer,
  Wind,
} from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { autoDiagApi, getTelemetryWsUrl } from "../services/api";

export default function LiveTelemetryTab({ vehicleId }) {
  const [samples, setSamples] = useState([]);
  const [latest, setLatest] = useState(null);
  const [wsStatus, setWsStatus] = useState("CONNECTING");
  const wsRef = useRef(null);

  useEffect(() => {
    if (!vehicleId) return;
    let isMounted = true;

    // 1. Nạp dữ liệu lịch sử từ TimescaleDB trước khi mở luồng Live
    autoDiagApi
      .getTelemetryHistory(vehicleId, 30)
      .then((rows) => {
        if (!isMounted) return;
        const formatted = rows.map((r) => ({
          ...r,
          timeLabel: new Date(r.recorded_at).toLocaleTimeString("vi-VN", {
            hour12: false,
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
          }),
        }));
        setSamples(formatted);
        if (formatted.length > 0) setLatest(formatted[formatted.length - 1]);
      })
      .catch(() => {});

    // 2. Kết nối WebSocket 1Hz
    setWsStatus("CONNECTING");
    const ws = new WebSocket(getTelemetryWsUrl(vehicleId));
    wsRef.current = ws;

    ws.onopen = () => isMounted && setWsStatus("LIVE");
    ws.onclose = () => isMounted && setWsStatus("DISCONNECTED");
    ws.onerror = () => isMounted && setWsStatus("ERROR");

    ws.onmessage = (event) => {
      if (!isMounted) return;
      const data = JSON.parse(event.data);
      const point = {
        ...data,
        timeLabel: new Date(data.recorded_at).toLocaleTimeString("vi-VN", {
          hour12: false,
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        }),
      };
      setLatest(point);
      setSamples((prev) => [...prev.slice(-39), point]);
    };

    return () => {
      isMounted = false;
      ws.close();
    };
  }, [vehicleId]);

  const metrics = [
    {
      label: "Vòng tua máy (RPM)",
      value: latest ? `${latest.rpm.toFixed(0)} rpm` : "--",
      warn: latest && latest.rpm > 3500,
      icon: Gauge,
    },
    {
      label: "Nhiệt độ nước làm mát",
      value: latest ? `${latest.coolant_temp_c.toFixed(1)} °C` : "--",
      warn: latest && latest.coolant_temp_c >= 105,
      icon: Thermometer,
    },
    {
      label: "Điện áp ắc quy",
      value: latest ? `${latest.battery_voltage_v.toFixed(2)} V` : "--",
      warn: latest && latest.battery_voltage_v < 11.8,
      icon: BatteryCharging,
    },
    {
      label: "Lưu lượng khí nạp (MAF)",
      value: latest ? `${Number(latest.maf_gs || 0).toFixed(2)} g/s` : "--",
      warn: false,
      icon: Wind,
    },
    {
      label: "Hiệu chỉnh nhiên liệu (STFT / LTFT)",
      value: latest
        ? `${Number(latest.stft_pct || 0).toFixed(1)}% / ${Number(latest.ltft_pct || 0).toFixed(1)}%`
        : "--",
      warn: latest && Number(latest.stft_pct || 0) + Number(latest.ltft_pct || 0) > 15,
      icon: Activity,
    },
    {
      label: "Tốc độ xe / Bướm ga",
      value: latest
        ? `${latest.vehicle_speed_kmh.toFixed(0)} km/h • ${latest.throttle_pos_pct.toFixed(0)}%`
        : "--",
      warn: false,
      icon: Radio,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Thanh trạng thái luồng WebSocket */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex items-center gap-3">
          <span
            className={`h-3 w-3 rounded-full ${
              wsStatus === "LIVE" ? "animate-pulse bg-emerald-400" : "bg-amber-400"
            }`}
          />
          <span className="text-sm font-medium text-slate-200">
            Luồng cảm biến thời gian thực (1 Hz):{" "}
            <strong className="font-mono text-emerald-400">{wsStatus}</strong>
          </span>
          {latest?.scenario && (
            <span className="rounded-md bg-slate-800 px-2.5 py-1 font-mono text-xs text-sky-300">
              Scenario: {latest.scenario}
            </span>
          )}
        </div>

        {latest?.alerts?.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            {latest.alerts.map((alert) => (
              <span
                key={alert}
                className="inline-flex items-center gap-1 rounded-full bg-red-500/20 px-3 py-1 text-xs font-semibold text-red-300 ring-1 ring-red-500/40"
              >
                <AlertTriangle className="h-3.5 w-3.5" />
                {alert}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* 6 thẻ thông số cảm biến chính */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {metrics.map((m) => {
          const Icon = m.icon;
          return (
            <div
              key={m.label}
              className={`rounded-xl border p-4 transition ${
                m.warn
                  ? "border-red-500/60 bg-red-950/20"
                  : "border-slate-800 bg-slate-900/60"
              }`}
            >
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-xs uppercase tracking-wider">{m.label}</span>
                <Icon className={`h-4 w-4 ${m.warn ? "text-red-400" : "text-sky-400"}`} />
              </div>
              <div
                className={`mt-2 font-mono text-2xl font-bold ${
                  m.warn ? "text-red-300" : "text-white"
                }`}
              >
                {m.value}
              </div>
            </div>
          );
        })}
      </div>

      {/* Biểu đồ diễn biến chuỗi thời gian TimescaleDB */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-300">
            Biểu đồ Vòng tua máy (RPM) & Tốc độ xe (km/h)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={samples}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="timeLabel" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="rpm"
                  name="RPM"
                  stroke="#38bdf8"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="vehicle_speed_kmh"
                  name="Tốc độ (km/h)"
                  stroke="#34d399"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-300">
            Biểu đồ Nhiệt độ nước (°C) & Hiệu chỉnh nhiên liệu STFT (%)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={samples}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="timeLabel" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="coolant_temp_c"
                  name="Nước làm mát (°C)"
                  stroke="#f97316"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="stft_pct"
                  name="STFT (%)"
                  stroke="#a78bfa"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}