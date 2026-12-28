from contextlib import asynccontextmanager
from typing import Any, Dict
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import engine, load_schema_metadata


@asynccontextmanager
async def lifespan(app: FastAPI):
    await load_schema_metadata()
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Hệ thống Chẩn đoán & Giám sát Kỹ thuật Ô tô Thời gian thực AutoDiag",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["System"])
async def health_check() -> Dict[str, Any]:
    async with engine.connect() as conn:
        res = await conn.execute(
            text("SELECT COUNT(*) FROM timescaledb_information.hypertables WHERE hypertable_name = 'telemetry_samples'")
        )
        hypertable_ok = (res.scalar() or 0) == 1

    return {
        "status": "ok",
        "system": "AutoDiag",
        "diag_mode": settings.DIAG_MODE,
        "timescaledb_hypertable_ready": hypertable_ok,
        "ai_mode": "LLM" if settings.LLM_API_KEY.strip() else "RULE_BASED_FALLBACK",
    }