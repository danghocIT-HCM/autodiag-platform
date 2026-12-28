import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_health_and_five_subsystems() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 0. Kiểm tra Health & TimescaleDB Hypertable
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["timescaledb_hypertable_ready"] is True

        # 1. Phân hệ Vehicles & Maintenance
        vehicles_resp = await client.get("/api/v1/vehicles")
        assert vehicles_resp.status_code == 200
        vehicles = vehicles_resp.json()
        assert len(vehicles) >= 2
        vehicle_id = vehicles[0]["id"]

        maint_resp = await client.get(f"/api/v1/vehicles/{vehicle_id}/maintenance")
        assert maint_resp.status_code == 200

        # 2. Phân hệ Diagnostics Scan (tiêm kịch bản overheat)
        scan_resp = await client.post(
            "/api/v1/diagnostics/scan",
            json={"vehicle_id": vehicle_id, "inject_scenario": "overheat"},
        )
        assert scan_resp.status_code == 200
        scan_data = scan_resp.json()
        assert "P0217" in scan_data["session"]["active_dtcs"]
        assert scan_data["ai_report"]["severity"] == "CRITICAL"

        # 3. Phân hệ Telemetry History
        tel_resp = await client.get(f"/api/v1/telemetry/{vehicle_id}/history?limit=10")
        assert tel_resp.status_code == 200

        # 4. Phân hệ Repair Checklist (đọc và đánh dấu hoàn thành 1 bước nếu có)
        chk_resp = await client.get(f"/api/v1/checklists/{vehicle_id}")
        assert chk_resp.status_code == 200
        chk_items = chk_resp.json()
        if chk_items:
            toggle_resp = await client.patch(
                f"/api/v1/checklists/items/{chk_items[0]['id']}",
                json={"is_checked": True, "technician_note": "Đã kiểm tra đạt chuẩn"},
            )
            assert toggle_resp.status_code == 200
            assert toggle_resp.json()["is_checked"] is True

        # 5A. Phân hệ Actuator Test - Chặn khi xe đang di chuyển (Safety Interlock BLOCKED)
        await client.post(
            "/api/v1/diagnostics/scan",
            json={"vehicle_id": vehicle_id, "inject_scenario": "moving_vehicle"},
        )
        act_blocked = await client.post(
            "/api/v1/actuators/test",
            json={
                "vehicle_id": vehicle_id,
                "actuator_id": "cooling_fan",
                "action": "ON",
                "confirmed_by_user": True,
            },
        )
        assert act_blocked.status_code == 200
        assert act_blocked.json()["allowed"] is False
        assert act_blocked.json()["status"] == "BLOCKED"

        # 5B. Phân hệ Actuator Test - Cho phép khi xe dừng nổ máy không tải (COMPLETED)
        await client.post(
            "/api/v1/diagnostics/scan",
            json={"vehicle_id": vehicle_id, "inject_scenario": "normal"},
        )
        act_ok = await client.post(
            "/api/v1/actuators/test",
            json={
                "vehicle_id": vehicle_id,
                "actuator_id": "cooling_fan",
                "action": "ON",
                "confirmed_by_user": True,
            },
        )
        assert act_ok.status_code == 200
        assert act_ok.json()["allowed"] is True
        assert act_ok.json()["status"] == "COMPLETED"

        # Xác nhận Audit Logs đã ghi nhận đầy đủ
        logs_resp = await client.get(f"/api/v1/actuators/logs?vehicle_id={vehicle_id}")
        assert logs_resp.status_code == 200
        assert len(logs_resp.json()) >= 2