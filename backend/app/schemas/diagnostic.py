from typing import List, Optional
from pydantic import BaseModel, Field


class VehicleCreate(BaseModel):
    vin: str = Field(..., min_length=5, max_length=32, examples=["1HGCM82633A004352"])
    make: str = Field(..., examples=["Toyota"])
    model: str = Field(..., examples=["Camry 2.5Q"])
    year: int = Field(..., ge=1980, le=2100, examples=[2022])
    engine_type: str = Field(default="2.5L I4 Atkinson", examples=["2.5L I4"])
    odometer_km: int = Field(default=0, ge=0)


class MaintenanceCreate(BaseModel):
    vehicle_id: int
    system_name: str = Field(..., pattern="^(ENGINE|FUEL|COOLING|ELECTRICAL)$", examples=["ENGINE"])
    service_item: str = Field(..., examples=["Thay dầu động cơ & lọc nhớt"])
    service_km: int = Field(..., ge=0)
    recommended_interval_km: int = Field(default=10000, gt=0)
    notes: Optional[str] = None


class ScanRequest(BaseModel):
    vehicle_id: int
    inject_scenario: Optional[str] = Field(
        default=None,
        description="normal | overheat | lean_mixture | battery_weak | moving_vehicle",
    )


class ChecklistToggleRequest(BaseModel):
    is_checked: bool
    measured_value: Optional[str] = None
    technician_note: Optional[str] = None


class ActuatorTestRequest(BaseModel):
    vehicle_id: int
    actuator_id: str = Field(
        ...,
        examples=["cooling_fan"],
        description="cooling_fan | fuel_pump | egr_valve | evap_purge | ac_clutch | injector_1",
    )
    action: str = Field(..., pattern="^(ON|OFF|PULSE)$", examples=["ON"])
    confirmed_by_user: bool = Field(
        default=True, description="Xác nhận kỹ thuật viên đã kiểm tra an toàn khoang máy"
    )