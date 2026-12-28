import React, { useEffect, useState } from "react";
import { BookOpen, PlusCircle, Wrench } from "lucide-react";
import { autoDiagApi } from "../services/api";

export default function MaintenanceTab({ vehicleId }) {
  const [records, setRecords] = useState([]);
  const [dtcList, setDtcList] = useState([]);
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");

  const [form, setForm] = useState({
    system_name: "ENGINE",
    service_item: "",
    service_km: 50000,
    recommended_interval_km: 10000,
    notes: "",
  });

  const loadMaintenance = () => {
    if (!vehicleId) return;
    autoDiagApi
      .getMaintenance(vehicleId)
      .then(setRecords)
      .catch(() => {});
  };

  const loadDtc = () => {
    autoDiagApi
      .getDtcCatalog({
        ...(category ? { category } : {}),
        ...(search ? { search } : {}),
      })
      .then(setDtcList)
      .catch(() => {});
  };

  useEffect(() => {
    loadMaintenance();
  }, [vehicleId]);

  useEffect(() => {
    loadDtc();
  }, [category, search]);

  const handleAddMaintenance = async (e) => {
    e.preventDefault();
    if (!vehicleId || !form.service_item.trim()) return;
    await autoDiagApi.addMaintenance({
      vehicle_id: vehicleId,
      ...form,
      service_km: Number(form.service_km),
      recommended_interval_km: Number(form.recommended_interval_km),
    });
    setForm((prev) => ({ ...prev, service_item: "", notes: "" }));
    loadMaintenance();
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {/* Cột 1: Lịch sử & Thêm mới bảo dưỡng định kỳ */}
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-200">
            <Wrench className="h-4 w-4 text-sky-400" />
            Ghi nhận hạng mục bảo dưỡng mới
          </h3>

          <form onSubmit={handleAddMaintenance} className="space-y-3 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-slate-400">Hệ thống</label>
                <select
                  value={form.system_name}
                  onChange={(e) => setForm({ ...form, system_name: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                >
                  <option value="ENGINE">ENGINE (Động cơ)</option>
                  <option value="FUEL">FUEL (Nhiên liệu)</option>
                  <option value="COOLING">COOLING (Làm mát)</option>
                  <option value="ELECTRICAL">ELECTRICAL (Hệ thống điện)</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Số ODO lúc bảo dưỡng (km)</label>
                <input
                  type="number"
                  value={form.service_km}
                  onChange={(e) => setForm({ ...form, service_km: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-slate-100"
                />
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div className="col-span-2">
                <label className="mb-1 block text-slate-400">Hạng mục thực hiện</label>
                <input
                  type="text"
                  required
                  placeholder="VD: Thay bugi Iridium & vệ sinh họng ga"
                  value={form.service_item}
                  onChange={(e) => setForm({ ...form, service_item: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Chu kỳ (km)</label>
                <input
                  type="number"
                  value={form.recommended_interval_km}
                  onChange={(e) =>
                    setForm({ ...form, recommended_interval_km: e.target.value })
                  }
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-slate-100"
                />
              </div>
            </div>

            <button
              type="submit"
              className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 px-3.5 py-2 font-semibold text-white hover:bg-sky-500"
            >
              <PlusCircle className="h-4 w-4" />
              Lưu hồ sơ bảo dưỡng
            </button>
          </form>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-300">
            Hồ sơ bảo dưỡng phương tiện ({records.length})
          </h3>
          <div className="space-y-2.5">
            {records.map((rec) => (
              <div
                key={rec.id}
                className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-sky-300">
                    {rec.system_name}
                  </span>
                  <span className="font-mono text-slate-400">
                    {Number(rec.service_km).toLocaleString("vi-VN")} km •{" "}
                    {new Date(rec.serviced_at).toLocaleDateString("vi-VN")}
                  </span>
                </div>
                <p className="mt-1.5 font-medium text-slate-100">{rec.service_item}</p>
                {rec.notes && <p className="mt-0.5 text-slate-400">{rec.notes}</p>}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Cột 2: Tra cứu kho mã lỗi chuẩn SAE J2012 (P/C/B/U) */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
        <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-200">
          <BookOpen className="h-4 w-4 text-emerald-400" />
          Kho tra cứu mã lỗi OBD-II ({dtcList.length} mã)
        </h3>

        <div className="mb-3 flex gap-2">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100"
          >
            <option value="">Tất cả nhóm (P/C/B/U)</option>
            <option value="P">P - Powertrain (Động cơ/Hộp số)</option>
            <option value="C">C - Chassis (Khung gầm/ABS)</option>
            <option value="B">B - Body (Thân vỏ/Túi khí)</option>
            <option value="U">U - Network (Mạng CAN Bus)</option>
          </select>

          <input
            type="text"
            placeholder="Tìm mã (VD: P0171, U0100)..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-xs text-slate-100"
          />
        </div>

        <div className="max-h-[480px] space-y-2.5 overflow-y-auto pr-1">
          {dtcList.map((d) => (
            <div
              key={d.code}
              className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-sm font-bold text-sky-400">{d.code}</span>
                <span className="text-[11px] text-slate-400">
                  {d.ecu_module} • {d.severity}
                </span>
              </div>
              <p className="mt-1 font-medium text-slate-100">{d.title_vi}</p>
              <p className="mt-0.5 text-slate-400">{d.technical_description}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}