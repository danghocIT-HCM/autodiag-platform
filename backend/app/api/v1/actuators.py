import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.adapters.factory import get_diagnostic_adapter
from app.core.database import get_db
from app.schemas.diagnostic import ActuatorTestRequest
from app.services.safety_service import SafetyInterlockService

router = APIRouter(tags=["5. Actuator Test & Safety Interlock"])


@router.get("/actuators/supported")
async def list_supported_actuators() -> Dict[str, str]:
    return SafetyInterlockService.SUPPORTED_ACTUATORS


@router.get("/actuators/logs")
async def list_actuator_audit_logs(
    vehicle_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    if vehicle_id is not None:
        stmt = text(
            "SELECT * FROM actuator_audit_logs WHERE vehicle_id = :vid ORDER BY created_at DESC LIMIT 50"
        )
        result = await db.execute(stmt, {"vid": vehicle_id})
    else:
        result = await db.execute(text("SELECT * FROM actuator_audit_logs ORDER BY created_at DESC LIMIT 50"))
    return [dict(row._mapping) for row in result.fetchall()]


@router.post("/actuators/test")
async def execute_actuator_test(
    payload: ActuatorTestRequest, db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    adapter = get_diagnostic_adapter()
    await adapter.connect()
    telemetry = await adapter.read_live_telemetry()

    passed, reasons = SafetyInterlockService.evaluate(
        actuator_name=payload.actuator_id,
        command=payload.action,
        telemetry=telemetry,
        operator_confirm=payload.confirmed_by_user,
    )

    if passed:
        exec_result = await adapter.execute_actuator(payload.actuator_id, payload.action)
        status = "COMPLETED"
        safety_message = "Đạt đủ điều kiện khóa liên động an toàn vật lý."
        completed_at = datetime.now(timezone.utc)
    else:
        exec_result = {"acknowledged": False, "ecu_response": "BLOCKED_BY_SAFETY_INTERLOCK"}
        status = "BLOCKED"
        safety_message = " | ".join(reasons)
        completed_at = None

    actuator_display_name = SafetyInterlockService.SUPPORTED_ACTUATORS.get(
        payload.actuator_id, payload.actuator_id
    )

    insert_stmt = text(
        """
        INSERT INTO actuator_audit_logs
            (vehicle_id, actuator_id, actuator_name, action, adapter_mode,
             ignition_on, vehicle_speed_kmh, confirmed_by_user, status,
             safety_message, execution_result, completed_at)
        VALUES
            (:vehicle_id, :actuator_id, :actuator_name, :action, :adapter_mode,
             :ignition_on, :vehicle_speed_kmh, :confirmed_by_user, :status,
             :safety_message, CAST(:execution_result AS jsonb), :completed_at)
        RETURNING *
        """
    )
    res = await db.execute(
        insert_stmt,
        {
            "vehicle_id": payload.vehicle_id,
            "actuator_id": payload.actuator_id,
            "actuator_name": actuator_display_name,
            "action": payload.action,
            "adapter_mode": adapter.mode_name,
            "ignition_on": bool(telemetry.get("ignition_on", True)),
            "vehicle_speed_kmh": float(telemetry.get("vehicle_speed_kmh", 0.0)),
            "confirmed_by_user": payload.confirmed_by_user,
            "status": status,
            "safety_message": safety_message,
            "execution_result": json.dumps(exec_result, ensure_ascii=False),
            "completed_at": completed_at,
        },
    )
    await db.commit()
    audit_record = dict(res.fetchone()._mapping)

    return {
        "allowed": passed,
        "status": status,
        "safety_reasons": reasons,
        "telemetry_snapshot": {
            "vehicle_speed_kmh": telemetry["vehicle_speed_kmh"],
            "rpm": telemetry["rpm"],
            "battery_voltage_v": telemetry["battery_voltage_v"],
            "coolant_temp_c": telemetry["coolant_temp_c"],
        },
        "ecu_result": exec_result,
        "audit_log": audit_record,
    }