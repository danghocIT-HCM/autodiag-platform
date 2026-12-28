import React, { useEffect, useState } from "react";
import { Bot, Cpu, Eraser, Play, ShieldAlert } from "lucide-react";
import { autoDiagApi } from "../services/api";

const SCENARIOS = [
  { value: "", label: "Giữ kịch bản hiện tại của Simulator" },
  { value: "lean_mixture", label: "Hỗn hợp nghèo nhiên liệu (P0171, P0300, P0101)" },
  { value: "overheat", label: "Động cơ quá nhiệt nghiêm trọng (P0217, P0118)" },
  { value: "battery_weak", label: "Sụt áp ắc quy & mất CAN (P0562, U0100, C0035)" },
  { value: "moving_vehicle", label: "Xe đang chạy 62 km/h (Test khóa an toàn)" },
  { value: "normal", label: "Vận hành chuẩn / Lỗi xúc tác nhẹ (P0420)" },
];

const SEVERITY_BADGE = {
  LOW: "bg-slate-700 text-slate-200",
  MEDIUM: "bg-amber-500/20 text-amber-300 ring-1 ring-amber-500/40",
  HIGH: "bg-orange-500/20 text-orange-300 ring-1 ring-orange-500/40",
  CRITICAL: "bg-red-500/20 text-red-300 ring-1 ring-red-500/50",
};

export default function DiagnosticsTab({ vehicleId, onScanCompleted }) {
  const [scenario, setScenario] = useState("lean_mixture");
  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [statusMsg, setStatusMsg] = useState("");

  const loadSessions = () => {
    if (!vehicleId) return;
    autoDiagApi
      .getSessions(vehicleId)
      .then(setHistory)
      .catch(() => {});
  };

  useEffect(() => {
    loadSessions();
  }, [vehicleId]);

  const handleScan = async () => {
    if (!vehicleId) return;
    setScanning(true);
    setStatusMsg("");
    try {
      const payload = { vehicle_id: vehicleId };
      if (scenario) payload.inject_scenario = scenario;
      const res = await autoDiagApi.runScan(payload);
      setScanResult(res);
      loadSessions();
      if (onScanCompleted) onScanCompleted();
    } catch (err) {
      setStatusMsg(err.response?.data?.detail || "Lỗi khi quét chẩn đoán ECU.");
    } finally {
      setScanning(false);
    }
  };

  const handleClearDtc = async () => {
    try {
      const res = await autoDiagApi.clearDtc();
      setStatusMsg(res.message);
    } catch {
      setStatusMsg("Không thể gửi lệnh xóa mã lỗi.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Bảng điều khiển quét lỗi & tiêm kịch bản */}
      <div className="flex flex-wrap items-end justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="min-w-[260px] flex-1">
          <label className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-slate-400">
            Kịch bản mô phỏng ECU (Simulator Injection)
          </label>
          <select
            value={scenario}
            onChange={(e) => setScenario(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
          >
            {SCENARIOS.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            onClick={handleScan}
            disabled={scanning}
            className="inline-flex items-center gap-2 rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-sky-500 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {scanning ? "Đang quét ECU..." : "Quét lỗi & Phân tích AI"}
          </button>

          <button
            onClick={handleClearDtc}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800 px-4 py-2 text-sm font-medium text-slate-200 transition hover:bg-slate-700"
          >
            <Eraser className="h-4 w-4" />
            Xóa lỗi (Mode 04)
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="rounded-lg border border-sky-500/40 bg-sky-950/30 px-4 py-2.5 text-sm text-sky-200">
          {statusMsg}
        </div>
      )}

      {scanResult && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Cột trái: Danh sách mã lỗi DTC */}
          <div className="space-y-3 lg:col-span-2">
            <h3 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-slate-300">
              <ShieldAlert className="h-4 w-4 text-amber-400" />
              Mã lỗi DTC phát hiện ({scanResult.dtc_details?.length || 0})
            </h3>

            {scanResult.dtc_details?.length === 0 ? (
              <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-sm text-emerald-400">
                ECU không ghi nhận mã lỗi hiện hành.
              </div>
            ) : (
              scanResult.dtc_details.map((dtc) => (
                <div
                  key={dtc.code}
                  className="rounded-xl border border-slate-800 bg-slate-900/70 p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <span className="rounded bg-slate-800 px-2.5 py-1 font-mono text-base font-bold text-sky-400">
                        {dtc.code}
                      </span>
                      <span className="text-xs text-slate-400">
                        Hệ thống: <strong>{dtc.category}</strong> • Module: {dtc.ecu_module}
                      </span>
                    </div>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        SEVERITY_BADGE[dtc.severity] || SEVERITY_BADGE.MEDIUM
                      }`}
                    >
                      {dtc.severity}
                    </span>
                  </div>
                  <p className="mt-2 font-medium text-slate-100">{dtc.title_vi}</p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-400">
                    {dtc.technical_description}
                  </p>
                </div>
              ))
            )}

            {/* Báo cáo chẩn đoán AI / Expert Fallback */}
            {scanResult.ai_report && (
              <div className="rounded-xl border border-indigo-500/40 bg-indigo-950/20 p-4">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-2 text-sm font-semibold text-indigo-300">
                    <Bot className="h-4 w-4" />
                    Phân tích nguyên nhân gốc rễ ({scanResult.ai_report.engine})
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                      SEVERITY_BADGE[scanResult.ai_report.severity] || SEVERITY_BADGE.MEDIUM
                    }`}
                  >
                    Mức độ: {scanResult.ai_report.severity}
                  </span>
                </div>
                <p className="mt-2.5 text-sm leading-relaxed text-slate-200">
                  {scanResult.ai_report.summary}
                </p>
                {scanResult.ai_report.freeze_frame_insights?.length > 0 && (
                  <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-indigo-200">
                    {scanResult.ai_report.freeze_frame_insights.map((ins, i) => (
                      <li key={i}>{ins}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>

          {/* Cột phải: Thông số Freeze-Frame */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-slate-300">
              <Cpu className="h-4 w-4 text-sky-400" />
              Dữ liệu đóng băng (Freeze-Frame)
            </h3>
            <dl className="divide-y divide-slate-800 text-sm">
              {Object.entries(scanResult.freeze_frame || {})
                .filter(([k]) => !["short_term_fuel_trim_pct", "long_term_fuel_trim_pct"].includes(k))
                .map(([key, val]) => (
                  <div key={key} className="flex justify-between py-2">
                    <dt className="font-mono text-xs text-slate-400">{key}</dt>
                    <dd className="font-mono text-xs font-semibold text-slate-100">
                      {val === null ? "N/A" : String(val)}
                    </dd>
                  </div>
                ))}
            </dl>
          </div>
        </div>
      )}

      {/* Lịch sử các phiên quét đã lưu */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
        <h3 className="mb-3 text-sm font-semibold text-slate-300">
          Lịch sử phiên quét gần đây ({history.length})
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2 pr-4">ID</th>
                <th className="py-2 pr-4">Thời gian</th>
                <th className="py-2 pr-4">Adapter</th>
                <th className="py-2 pr-4">Mã lỗi phát hiện</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {history.slice(0, 6).map((s) => (
                <tr key={s.id}>
                  <td className="py-2 pr-4 font-mono text-slate-400">#{s.id}</td>
                  <td className="py-2 pr-4">
                    {new Date(s.scanned_at).toLocaleString("vi-VN")}
                  </td>
                  <td className="py-2 pr-4 font-mono text-sky-400">{s.adapter_mode}</td>
                  <td className="py-2 pr-4 font-mono">
                    {Array.isArray(s.active_dtcs) && s.active_dtcs.length > 0
                      ? s.active_dtcs.join(", ")
                      : "Không có lỗi"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}