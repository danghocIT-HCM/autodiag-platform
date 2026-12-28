import asyncio
import json
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.adapters.factory import get_diagnostic_adapter
from app.core.database import AsyncSessionLocal, get_db

router = APIRouter(tags=["3. Real-Time Telemetry & TimescaleDB"])


@router.get("/telemetry/{vehicle_id}/history")
async def get_telemetry_history(
    vehicle_id: int,
    limit: int = Query(default=60, ge=5, le=500),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    stmt = text(
        """
        SELECT * FROM telemetry_samples
        WHERE vehicle_id = :vid
        ORDER BY recorded_at DESC
        LIMIT :lim
        """
    )
    result = await db.execute(stmt, {"vid": vehicle_id, "lim": limit})
    rows = [dict(row._mapping) for row in result.fetchall()]
    rows.reverse()
    return rows


@router.websocket("/ws/telemetry/{vehicle_id}")
async def websocket_telemetry_stream(websocket: WebSocket, vehicle_id: int) -> None:
    """Luồng cảm biến trực tiếp 1 Hz đẩy lên Dashboard và ghi vào TimescaleDB Hypertable."""
    await websocket.accept()
    adapter = get_diagnostic_adapter()
    await adapter.connect()

    insert_stmt = text(
        """
        INSERT INTO telemetry_samples
            (recorded_at, vehicle_id, rpm, coolant_temp_c, maf_gs, stft_pct, ltft_pct,
             o2_voltage_v, battery_voltage_v, throttle_pos_pct, vehicle_speed_kmh, alerts)
        VALUES
            (:recorded_at, :vehicle_id, :rpm, :coolant_temp_c, :maf_gs, :stft_pct, :ltft_pct,
             :o2_voltage_v, :battery_voltage_v, :throttle_pos_pct, :vehicle_speed_kmh, CAST(:alerts AS jsonb))
        """
    )

    try:
        while True:
            sample = await adapter.read_live_telemetry()
            payload = {
                "vehicle_id": vehicle_id,
                "recorded_at": sample["recorded_at"].isoformat(),
                "rpm": sample["rpm"],
                "coolant_temp_c": sample["coolant_temp_c"],
                "maf_gs": sample.get("maf_gs", 3.5),
                "stft_pct": sample.get("stft_pct", 0.0),
                "ltft_pct": sample.get("ltft_pct", 0.0),
                "o2_voltage_v": sample.get("o2_voltage_v", 0.45),
                "battery_voltage_v": sample["battery_voltage_v"],
                "throttle_pos_pct": sample["throttle_pos_pct"],
                "vehicle_speed_kmh": sample["vehicle_speed_kmh"],
                "alerts": sample.get("alerts", []),
                "mode": sample["mode"],
                "scenario": sample["scenario"],
            }
            await websocket.send_json(payload)

            try:
                async with AsyncSessionLocal() as db:
                    await db.execute(
                        insert_stmt,
                        {
                            "recorded_at": sample["recorded_at"],
                            "vehicle_id": vehicle_id,
                            "rpm": sample["rpm"],
                            "coolant_temp_c": sample["coolant_temp_c"],
                            "maf_gs": sample.get("maf_gs", 3.5),
                            "stft_pct": sample.get("stft_pct", 0.0),
                            "ltft_pct": sample.get("ltft_pct", 0.0),
                            "o2_voltage_v": sample.get("o2_voltage_v", 0.45),
                            "battery_voltage_v": sample["battery_voltage_v"],
                            "throttle_pos_pct": sample["throttle_pos_pct"],
                            "vehicle_speed_kmh": sample["vehicle_speed_kmh"],
                            "alerts": json.dumps(sample.get("alerts", []), ensure_ascii=False),
                        },
                    )
                    await db.commit()
            except Exception:
                pass

            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        return