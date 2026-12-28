import React, { useEffect, useState } from "react";
import { AlertOctagon, CheckCircle2, ShieldCheck, Wrench } from "lucide-react";
import { autoDiagApi } from "../services/api";

export default function ActuatorsTab({ vehicleId }) {
  const [actuators, setActuators] = useState({});
  const [selectedActuator, setSelectedActuator] = useState("cooling_fan");
  const [action, setAction] = useState("ON");
  const [confirmed, setConfirmed] = useState(true);
  const [testing, setTesting] = useState(false);
  const [lastResult, setLastResult] = useState(null);
  const [logs, setLogs] = useState([]);

  const loadLogs = () => {
    if (!vehicleId) return;
    autoDiagApi
      .getActuatorLogs(vehicleId)
      .then(setLogs)
      .catch(() => {});
  };

  useEffect(() => {
    autoDiagApi
      .getSupportedActuators()
      .then((map) => {
        setActuators(map);
        const keys = Object.keys(map);
        if (keys.length > 0) setSelectedActuator(keys[0]);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadLogs();
  }, [vehicleId]);

  const handleRunTest = async () => {
    if (!vehicleId) return;
    setTesting(true);
    try {
      const res = await autoDiagApi.testActuator({
        vehicle_id: vehicleId,
        actuator_id: selectedActuator,
        action,
        confirmed_by_user: confirmed,
      });
      setLastResult(res);
      loadLogs();
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Khung gửi lệnh kích hoạt có khóa liên động an toàn */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-4 flex items-center gap-2 text-amber-300">
          <ShieldCheck className="h-5 w-5" />
          <h3 className="text-sm font-semibold uppercase tracking-wider">
            Kiểm thử cơ cấu chấp hành chủ động (UDS Actuator Test & Safety Interlock)
          </h3>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs text-slate-400">Cơ cấu chấp hành</label>
            <select
              value={selectedActuator}
              onChange={(e) => setSelectedActuator(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            >
              {Object.entries(actuators).map(([id, label]) => (
                <option key={id} value={id}>
                  {label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs text-slate-400">Lệnh điều khiển</label>
            <select
              value={action}
              onChange={(e) => setAction(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-sm text-slate-100"
            >
              <option value="ON">ON (Kích hoạt bật)</option>
              <option value="OFF">OFF (Ngắt kích hoạt)</option>
              <option value="PULSE">PULSE (Kích xung thử)</option>
            </select>
          </div>

          <div className="flex items-end">
            <button
              onClick={handleRunTest}
              disabled={testing}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-amber-500 disabled:opacity-50"
            >
              <Wrench className="h-4 w-4" />
              {testing ? "Đang kiểm tra khóa an toàn..." : "Gửi lệnh kích hoạt"}
            </button>
          </div>
        </div>

        <label className="mt-4 inline-flex cursor-pointer items-center gap-2.5 text-xs text-slate-300">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(e) => setConfirmed(e.target.checked)}
            className="h-4 w-4 rounded border-slate-600 bg-slate-950 text-sky-500"
          />
          Tôi xác nhận xe đã kéo phanh tay, khoang máy an toàn và không có người thao tác gần bộ phận quay.
        </label>
      </div>

      {/* Kết quả đánh giá Safety Interlock */}
      {lastResult && (
        <div
          className={`rounded-xl border p-4 ${
            lastResult.allowed
              ? "border-emerald-500/50 bg-emerald-950/25"
              : "border-red-500/60 bg-red-950/30"
          }`}
        >
          <div className="flex items-center gap-2 font-semibold">
            {lastResult.allowed ? (
              <>
                <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                <span className="text-emerald-300">
                  LỆNH ĐƯỢC PHÉP THỰC THI ({lastResult.status})
                </span>
              </>
            ) : (
              <>
                <AlertOctagon className="h-5 w-5 text-red-400" />
                <span className="text-red-300">
                  BỊ KHÓA LIÊN ĐỘNG AN TOÀN CHẶN ({lastResult.status})
                </span>
              </>
            )}
          </div>

          {lastResult.safety_reasons?.length > 0 && (
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-red-200">
              {lastResult.safety_reasons.map((r, idx) => (
                <li key={idx}>{r}</li>
              ))}
            </ul>
          )}

          <div className="mt-3 flex flex-wrap gap-4 font-mono text-xs text-slate-300">
            <span>Speed: {lastResult.telemetry_snapshot?.vehicle_speed_kmh} km/h</span>
            <span>RPM: {lastResult.telemetry_snapshot?.rpm}</span>
            <span>Battery: {lastResult.telemetry_snapshot?.battery_voltage_v} V</span>
            <span>Coolant: {lastResult.telemetry_snapshot?.coolant_temp_c} °C</span>
            <span>ECU: {lastResult.ecu_result?.ecu_response}</span>
          </div>
        </div>
      )}

      {/* Bảng Audit Log truy vết */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
        <h3 className="mb-3 text-sm font-semibold text-slate-300">
          Nhật ký truy vết an toàn (Actuator Audit Logs)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2 pr-3">Thời gian</th>
                <th className="py-2 pr-3">Cơ cấu</th>
                <th className="py-2 pr-3">Lệnh</th>
                <th className="py-2 pr-3">Tốc độ</th>
                <th className="py-2 pr-3">Trạng thái</th>
                <th className="py-2">Lý do / Kết quả</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="py-2 pr-3 whitespace-nowrap">
                    {new Date(log.created_at).toLocaleString("vi-VN")}
                  </td>
                  <td className="py-2 pr-3 font-medium text-slate-200">{log.actuator_name}</td>
                  <td className="py-2 pr-3 font-mono text-sky-300">{log.action}</td>
                  <td className="py-2 pr-3 font-mono">{log.vehicle_speed_kmh} km/h</td>
                  <td className="py-2 pr-3">
                    <span
                      className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-semibold ${
                        log.status === "COMPLETED"
                          ? "bg-emerald-500/20 text-emerald-300"
                          : "bg-red-500/20 text-red-300"
                      }`}
                    >
                      {log.status}
                    </span>
                  </td>
                  <td className="py-2 text-slate-400">{log.safety_message}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}