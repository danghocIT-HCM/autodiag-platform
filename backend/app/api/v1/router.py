from fastapi import APIRouter
from app.api.v1 import actuators, checklists, diagnostics, telemetry, vehicles

api_router = APIRouter()
api_router.include_router(vehicles.router)
api_router.include_router(diagnostics.router)
api_router.include_router(telemetry.router)
api_router.include_router(checklists.router)
api_router.include_router(actuators.router)