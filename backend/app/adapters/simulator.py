import math
import random
import time
from datetime import datetime, timezone
from typing import Any, Dict, List
from app.adapters.base import BaseDiagnosticAdapter


class SimulatorAdapter(BaseDiagnosticAdapter):
    """Bộ giả lập động cơ thời gian thực khớp đầy đủ cột cảm biến của telemetry_samples."""

    mode_name = "SIMULATOR"

    SCENARIOS: Dict[str, Dict[str, Any]] = {
        "normal": {
            "dtcs": ["P0420"],
            "rpm_base": 820.0,
            "coolant_base": 89.0,
            "speed_base": 0.0,
            "throttle_base": 14.5,
            "maf_base": 3.4,
            "o2_base": 0.45,
            "battery_base": 14.1,
            "stft_base": 1.5,
            "ltft_base": 2.1,
        },
        "overheat": {
            "dtcs": ["P0217", "P0118"],
            "rpm_base": 1050.0,
            "coolant_base": 114.5,
            "speed_base": 0.0,
            "throttle_base": 18.0,
            "maf_base": 4.8,
            "o2_base": 0.62,
            "battery_base": 13.5,
            "stft_base": -4.2,
            "ltft_base": -1.5,
        },
        "lean_mixture": {
            "dtcs": ["P0171", "P0300", "P0101"],
            "rpm_base": 760.0,
            "coolant_base": 91.0,
            "speed_base": 0.0,
            "throttle_base": 16.2,
            "maf_base": 2.1,
            "o2_base": 0.14,
            "battery_base": 13.9,
            "stft_base": 19.8,
            "ltft_base": 16.4,
        },
        "battery_weak": {
            "dtcs": ["P0562", "U0100", "C0035"],
            "rpm_base": 790.0,
            "coolant_base": 86.0,
            "speed_base": 0.0,
            "throttle_base": 15.0,
            "maf_base": 3.2,
            "o2_base": 0.42,
            "battery_base": 10.9,
            "stft_base": 3.0,
            "ltft_base": 2.5,
        },
        "moving_vehicle": {
            "dtcs": ["P0171"],
            "rpm_base": 2450.0,
            "coolant_base": 93.0,
            "speed_base": 62.0,
            "throttle_base": 34.0,
            "maf_base": 18.5,
            "o2_base": 0.52,
            "battery_base": 14.3,
            "stft_base": 14.0,
            "ltft_base": 11.2,
        },
    }

    def __init__(self) -> None:
        self.connected: bool = True
        self.current_scenario: str = "lean_mixture"
        self.active_dtcs: List[str] = list(self.SCENARIOS[self.current_scenario]["dtcs"])
        self.actuator_states: Dict[str, str] = {
            "cooling_fan": "OFF",
            "fuel_pump": "ON",
            "egr_valve": "OFF",
            "evap_purge": "OFF",
            "ac_clutch": "OFF",
            "injector_1": "NORMAL",
        }
        self._t0 = time.monotonic()

    def set_scenario(self, scenario_name: str) -> str:
        key = scenario_name.strip().lower()
        if key not in self.SCENARIOS:
            raise ValueError(
                f"Kịch bản '{scenario_name}' không hợp lệ. Chọn một trong: {list(self.SCENARIOS.keys())}"
            )
        self.current_scenario = key
        self.active_dtcs = list(self.SCENARIOS[key]["dtcs"])
        return key

    async def connect(self) -> bool:
        self.connected = True
        return True

    async def disconnect(self) -> None:
        self.connected = False

    async def read_dtcs(self) -> List[str]:
        return list(self.active_dtcs)

    async def clear_dtcs(self) -> bool:
        self.active_dtcs = []
        return True

    async def read_live_telemetry(self) -> Dict[str, Any]:
        cfg = self.SCENARIOS[self.current_scenario]
        elapsed = time.monotonic() - self._t0
        wave = math.sin(elapsed * 1.4)

        rpm = round(max(0.0, cfg["rpm_base"] + wave * 35.0 + random.uniform(-12, 12)), 1)
        coolant = round(cfg["coolant_base"] + math.sin(elapsed * 0.2) * 0.8 + random.uniform(-0.2, 0.2), 1)
        speed = round(max(0.0, cfg["speed_base"] + (wave * 2.5 if cfg["speed_base"] > 0 else 0.0)), 1)
        throttle = round(max(0.0, min(100.0, cfg["throttle_base"] + wave * 1.2 + random.uniform(-0.4, 0.4))), 1)
        maf = round(max(0.2, cfg["maf_base"] + wave * 0.3 + random.uniform(-0.1, 0.1)), 2)
        o2 = round(max(0.05, min(0.95, cfg["o2_base"] + math.sin(elapsed * 3.0) * 0.15)), 3)
        battery = round(cfg["battery_base"] + random.uniform(-0.08, 0.08), 2)
        stft = round(cfg["stft_base"] + random.uniform(-1.1, 1.1), 2)
        ltft = round(cfg["ltft_base"] + random.uniform(-0.4, 0.4), 2)

        alerts: List[str] = []
        if coolant >= 105.0:
            alerts.append("COOLANT_OVERHEAT")
        if battery < 11.8:
            alerts.append("LOW_BATTERY_VOLTAGE")
        if (stft + ltft) > 15.0:
            alerts.append("LEAN_FUEL_TRIM")

        return {
            "recorded_at": datetime.now(timezone.utc),
            "rpm": rpm,
            "coolant_temp_c": coolant,
            "maf_gs": maf,
            "stft_pct": stft,
            "ltft_pct": ltft,
            "o2_voltage_v": o2,
            "battery_voltage_v": battery,
            "throttle_pos_pct": throttle,
            "vehicle_speed_kmh": speed,
            "ignition_on": True,
            "alerts": alerts,
            "mode": self.mode_name,
            "scenario": self.current_scenario,
            "actuator_states": dict(self.actuator_states),
        }

    async def read_freeze_frame(self) -> Dict[str, Any]:
        live = await self.read_live_telemetry()
        return {
            "captured_at": live["recorded_at"].isoformat(),
            "scenario": self.current_scenario,
            "trigger_dtc": self.active_dtcs[0] if self.active_dtcs else None,
            "rpm": live["rpm"],
            "coolant_temp_c": live["coolant_temp_c"],
            "maf_gs": live["maf_gs"],
            "o2_voltage_v": live["o2_voltage_v"],
            "vehicle_speed_kmh": live["vehicle_speed_kmh"],
            "throttle_pos_pct": live["throttle_pos_pct"],
            "battery_voltage_v": live["battery_voltage_v"],
            "stft_pct": live["stft_pct"],
            "ltft_pct": live["ltft_pct"],
            "short_term_fuel_trim_pct": live["stft_pct"],
            "long_term_fuel_trim_pct": live["ltft_pct"],
        }

    async def execute_actuator(self, actuator_name: str, command: str) -> Dict[str, Any]:
        self.actuator_states[actuator_name] = command
        return {
            "actuator": actuator_name,
            "command": command,
            "acknowledged": True,
            "ecu_response": f"7E8 03 7F_OK {actuator_name.upper()}_{command}",
        }