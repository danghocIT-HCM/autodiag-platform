import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.adapters.factory import get_diagnostic_adapter
from app.adapters.simulator import SimulatorAdapter
from app.core.database import get_db
from app.schemas.diagnostic import ScanRequest
from app.services.ai_service import DiagnosticAIService

router = APIRouter(tags=["2. Diagnostics, DTC & AI Analysis"])


@router.get("/dtc")
async def list_dtc_catalog(
    category: Optional[str] = Query(default=None, description="P | C | B | U"),
    search: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    clauses: List[str] = []
    params: Dict[str, Any] = {}
    if category:
        clauses.append("UPPER(category) = :cat")
        params["cat"] = category.strip().upper()
    if search:
        clauses.append("UPPER(code) LIKE :kw")
        params["kw"] = f"%{search.strip().upper()}%"

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    result = await db.execute(text(f"SELECT * FROM dtc_catalog {where_sql} ORDER BY code ASC"), params)
    return [dict(row._mapping) for row in result.fetchall()]


@router.get("/diagnostics/sessions")
async def list_diagnostic_sessions(
    vehicle_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    if vehicle_id is not None:
        stmt = text(
            "SELECT * FROM diagnostic_sessions WHERE vehicle_id = :vid ORDER BY scanned_at DESC LIMIT 20"
        )
        result = await db.execute(stmt, {"vid": vehicle_id})
    else:
        result = await db.execute(text("SELECT * FROM diagnostic_sessions ORDER BY scanned_at DESC LIMIT 20"))
    return [dict(row._mapping) for row in result.fetchall()]


@router.post("/diagnostics/scan")
async def run_diagnostic_scan(
    payload: ScanRequest, db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    adapter = get_diagnostic_adapter()

    if payload.inject_scenario and isinstance(adapter, SimulatorAdapter):
        try:
            adapter.set_scenario(payload.inject_scenario)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    await adapter.connect()
    dtc_codes = await adapter.read_dtcs()
    freeze_frame = await adapter.read_freeze_frame()

    # Tra cứu chi tiết mã lỗi có trong dtc_catalog
    found_map: Dict[str, Dict[str, Any]] = {}
    dtc_details: List[Dict[str, Any]] = []
    if dtc_codes:
        res = await db.execute(text("SELECT * FROM dtc_catalog WHERE code = ANY(:codes)"), {"codes": dtc_codes})
        found_map = {row._mapping["code"]: dict(row._mapping) for row in res.fetchall()}
        for code in dtc_codes:
            dtc_details.append(
                found_map.get(
                    code,
                    {
                        "code": code,
                        "category": code[0],
                        "ecu_module": "ECU",
                        "title_vi": f"Mã lỗi mở rộng {code}",
                        "technical_description": f"Mã lỗi chưa có trong danh mục mẫu ({code}).",
                        "severity": "MEDIUM",
                        "repair_steps": [],
                    },
                )
            )

    # Phân tích bằng AI hoặc Rule-Based Fallback
    ai_report = await DiagnosticAIService.analyze(dtc_details, freeze_frame)

    # Lưu phiên chẩn đoán khớp 100% cột của diagnostic_sessions
    insert_session_stmt = text(
        """
        INSERT INTO diagnostic_sessions
            (vehicle_id, adapter_mode, protocol, active_dtcs, freeze_frames, ai_analysis)
        VALUES
            (:vehicle_id, :adapter_mode, :protocol,
             CAST(:active_dtcs AS jsonb), CAST(:freeze_frames AS jsonb), CAST(:ai_analysis AS jsonb))
        RETURNING *
        """
    )
    protocol_name = (
        "OBD-II SIMULATOR" if adapter.mode_name == "SIMULATOR" else "ISO 15765-4 CAN (11/500)"
    )
    session_res = await db.execute(
        insert_session_stmt,
        {
            "vehicle_id": payload.vehicle_id,
            "adapter_mode": adapter.mode_name,
            "protocol": protocol_name,
            "active_dtcs": json.dumps(dtc_codes, ensure_ascii=False),
            "freeze_frames": json.dumps(freeze_frame, ensure_ascii=False),
            "ai_analysis": json.dumps(ai_report, ensure_ascii=False),
        },
    )
    saved_session = dict(session_res.fetchone()._mapping)

    # Tự động khởi tạo tiến độ repair_checklist_progress cho các mã lỗi thuộc dtc_catalog
    upsert_chk_stmt = text(
        """
        INSERT INTO repair_checklist_progress (vehicle_id, dtc_code, step_index, is_checked)
        VALUES (:vehicle_id, :dtc_code, :step_index, FALSE)
        ON CONFLICT (vehicle_id, dtc_code, step_index) DO NOTHING
        """
    )
    valid_codes = list(found_map.keys())
    for code in valid_codes:
        steps = found_map[code].get("repair_steps") or []
        step_count = max(1, len(steps))
        for idx in range(1, step_count + 1):
            await db.execute(
                upsert_chk_stmt,
                {"vehicle_id": payload.vehicle_id, "dtc_code": code, "step_index": idx},
            )

    await db.commit()

    checklist_rows: List[Dict[str, Any]] = []
    if valid_codes:
        chk_res = await db.execute(
            text(
                """
                SELECT * FROM repair_checklist_progress
                WHERE vehicle_id = :vid AND dtc_code = ANY(:codes)
                ORDER BY dtc_code ASC, step_index ASC
                """
            ),
            {"vid": payload.vehicle_id, "codes": valid_codes},
        )
        checklist_rows = [dict(r._mapping) for r in chk_res.fetchall()]

    return {
        "session": saved_session,
        "dtc_codes": dtc_codes,
        "dtc_details": dtc_details,
        "freeze_frame": freeze_frame,
        "ai_report": ai_report,
        "checklist": checklist_rows,
    }


@router.post("/diagnostics/clear-dtc")
async def clear_vehicle_dtcs() -> Dict[str, Any]:
    adapter = get_diagnostic_adapter()
    cleared = await adapter.clear_dtcs()
    return {
        "cleared": cleared,
        "mode": adapter.mode_name,
        "message": "Đã gửi lệnh xóa mã lỗi (OBD Mode 04) và tắt đèn MIL.",
    }