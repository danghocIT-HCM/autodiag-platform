import React, { useEffect, useState } from "react";
import { CheckSquare, Save, Square } from "lucide-react";
import { autoDiagApi } from "../services/api";

const extractItems = (payload) => {
  if (Array.isArray(payload)) return payload;
  if (payload && typeof payload === "object") {
    const nestedList = Object.values(payload).find(Array.isArray);
    if (nestedList) return nestedList;
  }
  return [];
};

const parseStepDescription = (desc) => {
  if (!desc) return { step: null, action: "", standardSpec: "" };
  if (typeof desc === "string") {
    try {
      const parsed = JSON.parse(desc);
      if (parsed && typeof parsed === "object") {
        return {
          step: parsed.step ?? null,
          action: parsed.action || desc,
          standardSpec: parsed.standard_spec || "",
        };
      }
    } catch {
      return { step: null, action: desc, standardSpec: "" };
    }
    return { step: null, action: desc, standardSpec: "" };
  }
  if (typeof desc === "object") {
    return {
      step: desc.step ?? null,
      action: desc.action || JSON.stringify(desc),
      standardSpec: desc.standard_spec || "",
    };
  }
  return { step: null, action: String(desc), standardSpec: "" };
};

export default function ChecklistTab({ vehicleId, refreshSignal }) {
  const [items, setItems] = useState([]);
  const [edits, setEdits] = useState({});
  const [savingId, setSavingId] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  const loadChecklist = () => {
    if (!vehicleId) return;
    setErrorMsg("");
    autoDiagApi
      .getChecklist(vehicleId)
      .then((res) => {
        const rows = extractItems(res);
        setItems(rows);
        const initEdits = {};
        rows.forEach((r) => {
          initEdits[r.id] = {
            measured_value: r.measured_value || "",
            technician_note: r.technician_note || "",
          };
        });
        setEdits(initEdits);
      })
      .catch((err) => {
        setItems([]);
        setErrorMsg(
          err.response?.data?.detail ||
            `Không tải được checklist (${err.response?.status || err.message})`
        );
      });
  };

  useEffect(() => {
    loadChecklist();
  }, [vehicleId, refreshSignal]);

  const handleToggle = async (item) => {
    setSavingId(item.id);
    try {
      const updated = await autoDiagApi.updateChecklistItem(item.id, {
        is_checked: !item.is_checked,
        measured_value: edits[item.id]?.measured_value || null,
        technician_note: edits[item.id]?.technician_note || null,
      });
      setItems((prev) =>
        prev.map((row) =>
          row.id === item.id ? { ...row, ...(updated || {}), is_checked: !item.is_checked } : row
        )
      );
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || "Lỗi khi cập nhật trạng thái bước kiểm tra.");
    } finally {
      setSavingId(null);
    }
  };

  const handleSaveNote = async (item) => {
    setSavingId(item.id);
    try {
      const updated = await autoDiagApi.updateChecklistItem(item.id, {
        is_checked: item.is_checked,
        measured_value: edits[item.id]?.measured_value || null,
        technician_note: edits[item.id]?.technician_note || null,
      });
      setItems((prev) =>
        prev.map((row) => (row.id === item.id ? { ...row, ...(updated || {}) } : row))
      );
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || "Lỗi khi lưu thông số đo.");
    } finally {
      setSavingId(null);
    }
  };

  const safeItems = Array.isArray(items) ? items : [];
  const completedCount = safeItems.filter((i) => i.is_checked).length;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-200">
            Quy trình kiểm tra & khắc phục theo mã lỗi DTC
          </h3>
          <p className="text-xs text-slate-400">
            Tự động đồng bộ từ kho chuẩn đoán SAE J2012 sau mỗi phiên quét lỗi.
          </p>
        </div>
        <div className="font-mono text-sm font-bold text-emerald-400">
          Hoàn thành: {completedCount}/{safeItems.length} bước
        </div>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-red-500/40 bg-red-950/30 px-4 py-3 text-xs text-red-200">
          {errorMsg}
        </div>
      )}

      {safeItems.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6 text-center text-sm text-slate-400">
          Chưa có danh sách kiểm tra cho xe này. Hãy chạy một phiên quét ở tab{" "}
          <strong className="text-slate-200">Chẩn đoán & AI</strong>.
        </div>
      ) : (
        <div className="space-y-3">
          {safeItems.map((item) => {
            const { step, action, standardSpec } = parseStepDescription(item.step_description);
            const displayStep = item.step_index ?? step ?? 1;

            return (
              <div
                key={item.id}
                className={`rounded-xl border p-4 transition ${
                  item.is_checked
                    ? "border-emerald-500/40 bg-emerald-950/15"
                    : "border-slate-800 bg-slate-900/60"
                }`}
              >
                <div className="flex items-start gap-3">
                  <button
                    onClick={() => handleToggle(item)}
                    disabled={savingId === item.id}
                    className="mt-0.5 text-sky-400 hover:text-sky-300"
                  >
                    {item.is_checked ? (
                      <CheckSquare className="h-5 w-5 text-emerald-400" />
                    ) : (
                      <Square className="h-5 w-5" />
                    )}
                  </button>

                  <div className="flex-1 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-xs font-bold text-amber-300">
                        {item.dtc_code} • Bước {displayStep}
                      </span>
                      <span className="text-xs text-slate-400">{item.title_vi}</span>
                    </div>

                    <p
                      className={`text-sm ${
                        item.is_checked ? "text-slate-400 line-through" : "text-slate-100"
                      }`}
                    >
                      {action}
                    </p>

                    {standardSpec && (
                      <p className="font-mono text-xs text-sky-300">
                        Tiêu chuẩn kỹ thuật: {standardSpec}
                      </p>
                    )}

                    <div className="grid grid-cols-1 gap-2 pt-1 sm:grid-cols-12">
                      <input
                        type="text"
                        placeholder="Thông số đo (VD: 12.6V, 3.5 bar)"
                        value={edits[item.id]?.measured_value || ""}
                        onChange={(e) =>
                          setEdits((prev) => ({
                            ...prev,
                            [item.id]: { ...prev[item.id], measured_value: e.target.value },
                          }))
                        }
                        className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-xs text-slate-100 sm:col-span-4"
                      />
                      <input
                        type="text"
                        placeholder="Ghi chú kỹ thuật viên..."
                        value={edits[item.id]?.technician_note || ""}
                        onChange={(e) =>
                          setEdits((prev) => ({
                            ...prev,
                            [item.id]: { ...prev[item.id], technician_note: e.target.value },
                          }))
                        }
                        className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 sm:col-span-6"
                      />
                      <button
                        onClick={() => handleSaveNote(item)}
                        disabled={savingId === item.id}
                        className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700 sm:col-span-2"
                      >
                        <Save className="h-3.5 w-3.5" />
                        Lưu
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}