-- AutoDiag MVP Database Schema (PostgreSQL 16 + TimescaleDB)
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- 1. Danh mục phương tiện
CREATE TABLE IF NOT EXISTS vehicles (
    id SERIAL PRIMARY KEY,
    vin VARCHAR(32) UNIQUE NOT NULL,
    make VARCHAR(64) NOT NULL,
    model VARCHAR(64) NOT NULL,
    year INTEGER NOT NULL CHECK (year >= 1980 AND year <= 2100),
    engine_type VARCHAR(64) NOT NULL,
    odometer_km INTEGER NOT NULL DEFAULT 0 CHECK (odometer_km >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Kho mã lỗi OBD-II chuẩn SAE J2012 (P/C/B/U)
CREATE TABLE IF NOT EXISTS dtc_catalog (
    code VARCHAR(16) PRIMARY KEY,
    category CHAR(1) NOT NULL CHECK (category IN ('P', 'C', 'B', 'U')),
    ecu_module VARCHAR(32) NOT NULL,
    title_vi VARCHAR(255) NOT NULL,
    technical_description TEXT NOT NULL,
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    symptoms JSONB NOT NULL DEFAULT '[]'::jsonb,
    probable_causes JSONB NOT NULL DEFAULT '[]'::jsonb,
    repair_steps JSONB NOT NULL DEFAULT '[]'::jsonb,
    required_tools JSONB NOT NULL DEFAULT '[]'::jsonb
);

-- 3. Phiên quét chẩn đoán, Freeze-Frame & phân tích AI (JSONB)
CREATE TABLE IF NOT EXISTS diagnostic_sessions (
    id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    adapter_mode VARCHAR(32) NOT NULL,
    protocol VARCHAR(64) NOT NULL DEFAULT 'ISO 15765-4 CAN (11/500)',
    active_dtcs JSONB NOT NULL DEFAULT '[]'::jsonb,
    freeze_frames JSONB NOT NULL DEFAULT '{}'::jsonb,
    ai_analysis JSONB,
    scanned_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_diag_sessions_vehicle_time
    ON diagnostic_sessions (vehicle_id, scanned_at DESC);

-- 4. Chuỗi thời gian cảm biến Live Data (TimescaleDB Hypertable)
CREATE TABLE IF NOT EXISTS telemetry_samples (
    id BIGSERIAL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    rpm DOUBLE PRECISION NOT NULL,
    coolant_temp_c DOUBLE PRECISION NOT NULL,
    maf_gs DOUBLE PRECISION NOT NULL,
    stft_pct DOUBLE PRECISION NOT NULL,
    ltft_pct DOUBLE PRECISION NOT NULL,
    o2_voltage_v DOUBLE PRECISION NOT NULL,
    battery_voltage_v DOUBLE PRECISION NOT NULL,
    throttle_pos_pct DOUBLE PRECISION NOT NULL,
    vehicle_speed_kmh DOUBLE PRECISION NOT NULL DEFAULT 0,
    alerts JSONB NOT NULL DEFAULT '[]'::jsonb,
    PRIMARY KEY (id, recorded_at)
);

SELECT create_hypertable('telemetry_samples', 'recorded_at', if_not_exists => TRUE);

CREATE INDEX IF NOT EXISTS idx_telemetry_vehicle_time
    ON telemetry_samples (vehicle_id, recorded_at DESC);

-- 5. Tiến độ checklist kiểm tra & sửa chữa theo xe và mã lỗi
CREATE TABLE IF NOT EXISTS repair_checklist_progress (
    id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    dtc_code VARCHAR(16) NOT NULL REFERENCES dtc_catalog(code) ON DELETE CASCADE,
    step_index INTEGER NOT NULL CHECK (step_index >= 1),
    is_checked BOOLEAN NOT NULL DEFAULT FALSE,
    measured_value VARCHAR(128),
    technician_note TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (vehicle_id, dtc_code, step_index)
);

-- 6. Lịch sử bảo dưỡng định kỳ phục vụ Bảo trì dự đoán
CREATE TABLE IF NOT EXISTS maintenance_records (
    id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    system_name VARCHAR(32) NOT NULL CHECK (system_name IN ('ENGINE', 'FUEL', 'COOLING', 'ELECTRICAL')),
    service_item VARCHAR(128) NOT NULL,
    service_km INTEGER NOT NULL CHECK (service_km >= 0),
    recommended_interval_km INTEGER NOT NULL CHECK (recommended_interval_km > 0),
    serviced_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_maintenance_vehicle_system
    ON maintenance_records (vehicle_id, system_name, serviced_at DESC);

-- 7. Nhật ký kiểm soát an toàn kích hoạt cơ cấu chấp hành (Active Test Audit Log)
CREATE TABLE IF NOT EXISTS actuator_audit_logs (
    id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    actuator_id VARCHAR(64) NOT NULL,
    actuator_name VARCHAR(128) NOT NULL,
    action VARCHAR(32) NOT NULL,
    adapter_mode VARCHAR(32) NOT NULL,
    ignition_on BOOLEAN NOT NULL,
    vehicle_speed_kmh DOUBLE PRECISION NOT NULL,
    confirmed_by_user BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(32) NOT NULL CHECK (status IN ('PENDING', 'BLOCKED', 'COMPLETED', 'FAILED')),
    safety_message TEXT,
    execution_result JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_actuator_logs_vehicle_time
    ON actuator_audit_logs (vehicle_id, created_at DESC);