import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import serial
from app.adapters.base import BaseDiagnosticAdapter
from app.core.config import settings


class ELM327Adapter(BaseDiagnosticAdapter):
    """Adapter giao tiếp phần cứng thực tế qua cổng nối tiếp UART/Bluetooth/USB ELM327."""

    mode_name = "ELM327"

    def __init__(self, port: Optional[str] = None, baudrate: Optional[int] = None) -> None:
        self.port = port or settings.ELM327_PORT
        self.baudrate = baudrate or settings.ELM327_BAUDRATE
        self._ser: Optional[serial.Serial] = None

    def _send_cmd_sync(self, cmd: str) -> str:
        if not self._ser or not self._ser.is_open:
            raise ConnectionError(f"Chưa kết nối được cổng ELM327 ({self.port}).")
        self._ser.reset_input_buffer()
        self._ser.write((cmd.strip() + "\r").encode("ascii"))
        raw = self._ser.read_until(b">").decode("ascii", errors="ignore")
        lines = [line.strip() for line in raw.replace(">", "").splitlines() if line.strip()]
        return " ".join(lines)

    async def connect(self) -> bool:
        def _open() -> bool:
            self._ser = serial.Serial(self.port, self.baudrate, timeout=2.0)
            for init_cmd in ("ATZ", "ATE0", "ATL0", "ATSP0"):
                self._send_cmd_sync(init_cmd)
            return True

        return await asyncio.to_thread(_open)

    async def disconnect(self) -> None:
        if self._ser and self._ser.is_open:
            self._ser.close()

    @staticmethod
    def _decode_dtc_bytes(hex_response: str) -> List[str]:
        tokens = hex_response.split()
        if "43" not in tokens:
            return []
        idx = tokens.index("43") + 1
        data = tokens[idx:]
        prefixes = ["P", "C", "B", "U"]
        codes: List[str] = []
        for i in range(0, len(data) - 1, 2):
            b1, b2 = int(data[i], 16), int(data[i + 1], 16)
            if b1 == 0 and b2 == 0:
                continue
            cat = prefixes[(b1 & 0xC0) >> 6]
            d1 = (b1 & 0x30) >> 4
            d2 = b1 & 0x0F
            d3 = (b2 & 0xF0) >> 4
            d4 = b2 & 0x0F
            codes.append(f"{cat}{d1}{d2:X}{d3:X}{d4:X}")
        return codes

    async def read_dtcs(self) -> List[str]:
        resp = await asyncio.to_thread(self._send_cmd_sync, "03")
        return self._decode_dtc_bytes(resp)

    async def clear_dtcs(self) -> bool:
        resp = await asyncio.to_thread(self._send_cmd_sync, "04")
        return "44" in resp

    async def read_live_telemetry(self) -> Dict[str, Any]:
        def _poll() -> Dict[str, Any]:
            rpm_raw = self._send_cmd_sync("010C").split()
            coolant_raw = self._send_cmd_sync("0105").split()
            speed_raw = self._send_cmd_sync("010D").split()
            throttle_raw = self._send_cmd_sync("0111").split()
            volt_raw = self._send_cmd_sync("ATRV")

            rpm = ((int(rpm_raw[-2], 16) * 256) + int(rpm_raw[-1], 16)) / 4.0 if len(rpm_raw) >= 4 else 0.0
            coolant = float(int(coolant_raw[-1], 16) - 40) if len(coolant_raw) >= 3 else 0.0
            speed = float(int(speed_raw[-1], 16)) if len(speed_raw) >= 3 else 0.0
            throttle = round((int(throttle_raw[-1], 16) * 100.0) / 255.0, 1) if len(throttle_raw) >= 3 else 0.0
            try:
                battery = float(volt_raw.replace("V", "").strip())
            except ValueError:
                battery = 12.6

            return {
                "recorded_at": datetime.now(timezone.utc),
                "rpm": rpm,
                "coolant_temp_c": coolant,
                "vehicle_speed_kmh": speed,
                "throttle_pos_pct": throttle,
                "engine_load_pct": 0.0,
                "battery_voltage_v": battery,
                "intake_air_temp_c": 30.0,
                "short_term_fuel_trim_pct": 0.0,
                "long_term_fuel_trim_pct": 0.0,
                "mode": self.mode_name,
                "scenario": "hardware_live",
                "actuator_states": {},
            }

        return await asyncio.to_thread(_poll)

    async def read_freeze_frame(self) -> Dict[str, Any]:
        live = await self.read_live_telemetry()
        live["recorded_at"] = live["recorded_at"].isoformat()
        return live

    async def execute_actuator(self, actuator_name: str, command: str) -> Dict[str, Any]:
        raise NotImplementedError(
            "ELM327 tiêu chuẩn chỉ hỗ trợ đọc/xóa OBD-II; hãy chuyển sang HIL_ESP32 hoặc SIMULATOR để chạy UDS Actuator Test."
        )