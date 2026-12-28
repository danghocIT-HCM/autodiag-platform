from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.diagnostic import ChecklistToggleRequest

router = APIRouter(tags=["4. Repair Checklist Progress"])


@router.get("/checklists/{vehicle_id}")
async def get_vehicle_checklist(
    vehicle_id: int,
    dtc_code: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    params: Dict[str, Any] = {"vid": vehicle_id}
    extra_clause = ""
    if dtc_code:
        extra_clause = "AND p.dtc_code = :code"
        params["code"] = dtc_code.strip().upper()

    stmt = text(
        f"""
        SELECT p.*, c.title_vi, c.severity, c.repair_steps
        FROM repair_checklist_progress p
        JOIN dtc_catalog c ON c.code = p.dtc_code
        WHERE p.vehicle_id = :vid {extra_clause}
        ORDER BY p.dtc_code ASC, p.step_index ASC
        """
    )
    result = await db.execute(stmt, params)
    items: List[Dict[str, Any]] = []
    for row in result.fetchall():
        data = dict(row._mapping)
        steps = data.pop("repair_steps", None) or []
        idx = data["step_index"] - 1
        data["step_description"] = (
            steps[idx] if 0 <= idx < len(steps) else f"Bước kiểm tra số {data['step_index']} cho mã {data['dtc_code']}"
        )
        items.append(data)
    return items


@router.patch("/checklists/items/{item_id}")
async def update_checklist_item(
    item_id: int,
    payload: ChecklistToggleRequest,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    stmt = text(
        """
        UPDATE repair_checklist_progress
        SET is_checked = :is_checked,
            measured_value = COALESCE(:measured_value, measured_value),
            technician_note = COALESCE(:technician_note, technician_note),
            updated_at = NOW()
        WHERE id = :iid
        RETURNING *
        """
    )
    result = await db.execute(
        stmt,
        {
            "is_checked": payload.is_checked,
            "measured_value": payload.measured_value,
            "technician_note": payload.technician_note,
            "iid": item_id,
        },
    )
    await db.commit()
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy mục checklist id={item_id}")
    return dict(row._mapping)