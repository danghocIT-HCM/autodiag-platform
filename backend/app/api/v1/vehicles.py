from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.diagnostic import MaintenanceCreate, VehicleCreate

router = APIRouter(tags=["1. Vehicles & Maintenance"])


@router.get("/vehicles")
async def list_vehicles(db: AsyncSession = Depends(get_db)) -> List[Dict[str, Any]]:
    result = await db.execute(text("SELECT * FROM vehicles ORDER BY id ASC"))
    return [dict(row._mapping) for row in result.fetchall()]


@router.post("/vehicles", status_code=201)
async def create_vehicle(
    payload: VehicleCreate, db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    stmt = text(
        """
        INSERT INTO vehicles (vin, make, model, year, engine_type, odometer_km)
        VALUES (:vin, :make, :model, :year, :engine_type, :odometer_km)
        RETURNING *
        """
    )
    try:
        result = await db.execute(stmt, payload.model_dump())
        await db.commit()
        return dict(result.fetchone()._mapping)
    except Exception as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Không thể thêm xe mới: {exc}")


@router.get("/vehicles/{vehicle_id}/maintenance")
async def get_vehicle_maintenance(
    vehicle_id: int, db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    stmt = text(
        """
        SELECT * FROM maintenance_records
        WHERE vehicle_id = :vid
        ORDER BY serviced_at DESC
        """
    )
    result = await db.execute(stmt, {"vid": vehicle_id})
    return [dict(row._mapping) for row in result.fetchall()]


@router.post("/maintenance", status_code=201)
async def add_maintenance_record(
    payload: MaintenanceCreate, db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    stmt = text(
        """
        INSERT INTO maintenance_records
            (vehicle_id, system_name, service_item, service_km, recommended_interval_km, notes)
        VALUES
            (:vehicle_id, :system_name, :service_item, :service_km, :recommended_interval_km, :notes)
        RETURNING *
        """
    )
    try:
        result = await db.execute(stmt, payload.model_dump())
        await db.commit()
        return dict(result.fetchone()._mapping)
    except Exception as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Không thể lưu lịch sử bảo dưỡng: {exc}")